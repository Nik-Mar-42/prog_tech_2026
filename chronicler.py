from contextlib import closing
from pathlib import Path
import sqlite3
import sys

import info
from metadata_fields import get_schema
from scanner import FileScanner


def normalize_value(value):
    if isinstance(value, str) and not value.strip():
        return None
    return value


class Chronicler:
    """Собирает метаданные файлов и целиком обновляет таблицу letopis."""

    def __init__(self, directory, database_path):
        self.directory = Path(directory).resolve()
        self.database_path = Path(database_path).resolve()

    def refresh(self):
        if not self.directory.is_dir():
            raise NotADirectoryError(f"Каталог для обхода недоступен: {self.directory}")

        fields = get_schema(info.FILE_REGISTRY)
        headers = ", ".join(self.quote_name(field_name) for field_name in fields)
        schema = ", ".join(self.column_definition(name, field_type) for name, field_type in fields.items())
        placeholders = ", ".join("?" for _ in fields)

        with closing(sqlite3.connect(self.database_path)) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute("DROP TABLE IF EXISTS letopis")
            connection.execute(f"CREATE TABLE letopis ({schema})")
            cursor = connection.executemany(
                f"INSERT INTO letopis ({headers}) VALUES ({placeholders})",
                self.collect_rows(fields),
            )
            return cursor.rowcount

    def collect_rows(self, fields):
        excluded = {self.database_path}
        excluded.update(
            self.database_path.with_name(self.database_path.name + extension)
            for extension in ("-journal", "-wal", "-shm")
        )
        for path in FileScanner().scan(self.directory):
            try:
                if Path(path).resolve() in excluded:
                    continue
                metadata = info.get_file_info(path)
            except OSError as error:
                print(f"Пропущен файл {path}: {error}", file=sys.stderr)
                continue

            handler = info.get_handler(metadata["ext"])
            try:
                details = handler(path)
            except (ImportError, MemoryError):
                raise
            except Exception as error:
                # Библиотеки разных форматов используют собственные исключения.
                print(f"Сохранены только общие сведения о {path}: {error}", file=sys.stderr)
            else:
                metadata.update(details)

            metadata["path"] = Path(path).relative_to(self.directory).as_posix()
            yield tuple(normalize_value(metadata.get(name)) for name in fields)

    def column_definition(self, field_name, field_type):
        name = self.quote_name(field_name)
        if field_name == "path":
            return f"{name} {field_type} PRIMARY KEY NOT NULL"
        return f"{name} {field_type}" if field_type else name

    @staticmethod
    def quote_name(name):
        return '"' + name.replace('"', '""') + '"'
