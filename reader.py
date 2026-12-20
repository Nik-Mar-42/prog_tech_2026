"""Чтец берёт все сведения из Летописи, не обходя угодье заново."""

from pathlib import Path, PureWindowsPath
import sqlite3


def open_database(path):
    uri = Path(path).resolve().as_uri() + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def get_fields(connection):
    columns = connection.execute("PRAGMA table_info(letopis)")
    names = [field[1] for field in columns]
    if not {"path", "ext", "size"}.issubset(names):
        raise ValueError("Нужна таблица letopis с полями path, ext и size.")
    return names


def file_name(path):
    # Летопись могла быть составлена на другой системе.
    return Path(path).name if "/" in path else PureWindowsPath(path).name


def summary(connection):
    total = connection.execute("SELECT COUNT(*) FROM letopis").fetchone()[0]
    largest = connection.execute("""
        SELECT path, size FROM letopis
        ORDER BY size DESC, path LIMIT 10
    """)
    top_files = [(file_name(path), path, size) for path, size in largest]
    extensions = connection.execute("""
        SELECT COALESCE(ext, '') AS extension, COUNT(*) AS count
        FROM letopis GROUP BY extension
        ORDER BY count DESC, extension
    """)
    return total, top_files, extensions.fetchall()


def search_files(connection, field_name, value):
    # Параметр ? годится для значения. Имя поля проверяем по схеме.
    if field_name not in get_fields(connection):
        raise ValueError("Такой приметы в Летописи нет.")
    field = '"' + field_name.replace('"', '""') + '"'
    if value is None:
        condition = f"{field} IS NULL"
        parameters = ()
    else:
        condition = f"{field} = ?"
        parameters = (value,)
    rows = connection.execute(
        f"SELECT path, {field}, size FROM letopis WHERE {condition} ORDER BY path",
        parameters,
    )
    return [(file_name(path), match_value, path, size) for path, match_value, size in rows]
