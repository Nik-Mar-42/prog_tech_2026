from datetime import datetime
from pathlib import Path
import shlex
import sys

from metadata_fields import register_fields


FILE_REGISTRY = {}
_handlers = {}


def normalize_extension(name):
    return name.strip().lower().removeprefix(".")


def register_handler(name, fields, handler):
    """Добавить или обновить расширение и его обработчик."""
    name = normalize_extension(name)
    if not name or not name.isalnum():
        raise ValueError(f"Некорректное расширение: {name!r}")
    if not callable(handler):
        raise TypeError("Обработчик должен быть вызываемым")
    FILE_REGISTRY[name] = register_fields(fields)
    _handlers[name] = handler


def get_handler(name):
    """Вернуть функцию чтения метаданных для указанного расширения."""
    return _handlers.get(normalize_extension(name), unknown_file)


def unknown_file(path):
    command = shlex.join(["exiftool", "--", str(Path(path).absolute())])
    print(f"Для файла можно попробовать внешнюю программу: {command}", file=sys.stderr)
    return {}


def get_file_info(path):
    file_path = Path(path)
    record = file_path.stat()
    return {
        "size": record.st_size,
        "path": str(path),
        "ext": normalize_extension(file_path.suffix),
        "mtime": datetime.fromtimestamp(record.st_mtime).isoformat(sep=" ", timespec="seconds"),
        "ctime": datetime.fromtimestamp(record.st_ctime).isoformat(sep=" ", timespec="seconds"),
    }


def read_image(path):
    from PIL import Image

    with Image.open(path) as image:
        return {
            "width": image.width,
            "height": image.height,
            "color_mode": image.mode,
            "frame_count": getattr(image, "n_frames", 1),
        }


def read_video(path):
    import av

    with av.open(str(path)) as container:
        metadata = {
            "duration_seconds": (
                container.duration / av.time_base if container.duration is not None else None
            ),
        }
        if container.streams.video:
            codec = container.streams.video[0].codec_context
            metadata.update(width=codec.width, height=codec.height, video_codec=codec.name)
        if container.streams.audio:
            metadata["audio_codec"] = container.streams.audio[0].codec_context.name
        return metadata


def _xlsx(path):
    from openpyxl import load_workbook

    workbook = load_workbook(path, read_only=True)
    try:
        return {
            "title": workbook.properties.title,
            "author": workbook.properties.creator,
            "sheet_count": len(workbook.sheetnames),
        }
    finally:
        workbook.close()


def _docx(path):
    from docx import Document

    document = Document(path)
    properties = document.core_properties
    return {
        "title": properties.title,
        "author": properties.author,
        "paragraph_count": len(document.paragraphs),
    }


def _pptx(path):
    from pptx import Presentation

    presentation = Presentation(path)
    properties = presentation.core_properties
    return {
        "title": properties.title,
        "author": properties.author,
        "slide_count": len(presentation.slides),
    }


def count_text(text):
    return {"line_count": len(text.splitlines()), "character_count": len(text)}


def _txt(path):
    from charset_normalizer import from_path

    match = from_path(path).best()
    if match is None:
        return {}
    return {"encoding": match.encoding, **count_text(str(match))}


def _rtf(path):
    from striprtf.striprtf import rtf_to_text

    source = Path(path).read_bytes().decode("latin-1")
    return count_text(rtf_to_text(source))


def _pdf(path):
    from pypdf import PdfReader

    with Path(path).open("rb") as source:
        reader = PdfReader(source)
        if reader.is_encrypted:
            return {"encrypted": True}
        properties = reader.metadata
        return {
            "encrypted": False,
            "page_count": len(reader.pages),
            "title": properties.title if properties else None,
            "author": properties.author if properties else None,
        }


def _html(path):
    from bs4 import BeautifulSoup

    page = BeautifulSoup(Path(path).read_bytes(), "html.parser")
    description = page.find("meta", attrs={"name": "description"})
    return {
        "encoding": page.original_encoding,
        "title": page.title.get_text(strip=True) if page.title else None,
        "description": description.get("content") if description else None,
    }


for name in ("jpg", "jpeg", "png", "gif", "webp"):
    register_handler(
        name, {"width": "INTEGER", "height": "INTEGER", "color_mode": "TEXT", "frame_count": "INTEGER"},
        read_image,
    )

for name in ("mp4", "mkv", "mov", "avi", "webm"):
    register_handler(
        name,
        {
            "width": "INTEGER", "height": "INTEGER", "duration_seconds": "REAL",
            "video_codec": "TEXT", "audio_codec": "TEXT",
        },
        read_video,
    )

register_handler("xlsx", {"title": "TEXT", "author": "TEXT", "sheet_count": "INTEGER"}, _xlsx)
register_handler("docx", {"title": "TEXT", "author": "TEXT", "paragraph_count": "INTEGER"}, _docx)
register_handler("pptx", {"title": "TEXT", "author": "TEXT", "slide_count": "INTEGER"}, _pptx)
register_handler("rtf", {"line_count": "INTEGER", "character_count": "INTEGER"}, _rtf)
register_handler("txt", {"encoding": "TEXT", "line_count": "INTEGER", "character_count": "INTEGER"}, _txt)
register_handler("pdf", {"title": "TEXT", "author": "TEXT", "page_count": "INTEGER", "encrypted": "INTEGER"}, _pdf)
for name in ("html", "htm"):
    register_handler(name, {"encoding": "TEXT", "title": "TEXT", "description": "TEXT"}, _html)
