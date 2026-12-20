from datetime import datetime
from pathlib import Path
import shlex
import sys

from primety import zapomni_primety


Vseimennik = {}
_veduny = {}


def _privesti_imya(imya):
    return imya.strip().lower().removeprefix(".")


def vnesi_vo_vseimennik(imya, primety, vedun):
    """Добавить или обновить расширение и его обработчик."""
    imya = _privesti_imya(imya)
    if not imya or not imya.isalnum():
        raise ValueError(f"Некорректное расширение: {imya!r}")
    if not callable(vedun):
        raise TypeError("Обработчик должен быть вызываемым")
    Vseimennik[imya] = zapomni_primety(primety)
    _veduny[imya] = vedun


def prizovi_veduna(imya):
    """Вернуть функцию чтения метаданных для указанного расширения."""
    return _veduny.get(_privesti_imya(imya), nevedomoe)


def nevedomoe(put):
    prizyv = shlex.join(["exiftool", "--", str(Path(put).absolute())])
    print(f"Для файла можно попробовать внешнюю программу: {prizyv}", file=sys.stderr)
    return {}


def obshchie_svedeniya(put):
    voploshchenie = Path(put)
    zapis = voploshchenie.stat()
    return {
        "size": zapis.st_size,
        "path": str(put),
        "ext": _privesti_imya(voploshchenie.suffix),
        "mtime": datetime.fromtimestamp(zapis.st_mtime).isoformat(sep=" ", timespec="seconds"),
        "ctime": datetime.fromtimestamp(zapis.st_ctime).isoformat(sep=" ", timespec="seconds"),
    }


def _likoved(put):
    from PIL import Image

    with Image.open(put) as lik:
        return {
            "width": lik.width,
            "height": lik.height,
            "color_mode": lik.mode,
            "frame_count": getattr(lik, "n_frames", 1),
        }


def _kinoved(put):
    import av

    with av.open(str(put)) as kovcheg:
        svedeniya = {
            "duration_seconds": (
                kovcheg.duration / av.time_base if kovcheg.duration is not None else None
            ),
        }
        if kovcheg.streams.video:
            kadr = kovcheg.streams.video[0]
            svedeniya.update(width=kadr.width, height=kadr.height, video_codec=kadr.codec_context.name)
        if kovcheg.streams.audio:
            svedeniya["audio_codec"] = kovcheg.streams.audio[0].codec_context.name
        return svedeniya


def _xlsx(put):
    from openpyxl import load_workbook

    kniga = load_workbook(put, read_only=True)
    try:
        return {
            "title": kniga.properties.title,
            "author": kniga.properties.creator,
            "sheet_count": len(kniga.sheetnames),
        }
    finally:
        kniga.close()


def _docx(put):
    from docx import Document

    gramota = Document(put)
    primety_gramoty = gramota.core_properties
    return {
        "title": primety_gramoty.title,
        "author": primety_gramoty.author,
        "paragraph_count": len(gramota.paragraphs),
    }


def _pptx(put):
    from pptx import Presentation

    pokaz = Presentation(put)
    primety_gramoty = pokaz.core_properties
    return {
        "title": primety_gramoty.title,
        "author": primety_gramoty.author,
        "slide_count": len(pokaz.slides),
    }


def _slovoschet(pisanie):
    return {"line_count": len(pisanie.splitlines()), "character_count": len(pisanie)}


def _txt(put):
    from charset_normalizer import from_path

    dogadka = from_path(put).best()
    if dogadka is None:
        return {}
    return {"encoding": dogadka.encoding, **_slovoschet(str(dogadka))}


def _rtf(put):
    from striprtf.striprtf import rtf_to_text

    istok = Path(put).read_bytes().decode("latin-1")
    return _slovoschet(rtf_to_text(istok))


def _pdf(put):
    from pypdf import PdfReader

    with Path(put).open("rb") as istok:
        chtets = PdfReader(istok)
        if chtets.is_encrypted:
            return {"encrypted": True}
        primety_gramoty = chtets.metadata
        return {
            "encrypted": False,
            "page_count": len(chtets.pages),
            "title": primety_gramoty.title if primety_gramoty else None,
            "author": primety_gramoty.author if primety_gramoty else None,
        }


def _html(put):
    from bs4 import BeautifulSoup

    svitok = BeautifulSoup(Path(put).read_bytes(), "html.parser")
    opisanie = svitok.find("meta", attrs={"name": "description"})
    return {
        "encoding": svitok.original_encoding,
        "title": svitok.title.get_text(strip=True) if svitok.title else None,
        "description": opisanie.get("content") if opisanie else None,
    }


for imya in ("jpg", "jpeg", "png", "gif", "webp"):
    vnesi_vo_vseimennik(
        imya, {"width": "INTEGER", "height": "INTEGER", "color_mode": "TEXT", "frame_count": "INTEGER"},
        _likoved,
    )

for imya in ("mp4", "mkv", "mov", "avi", "webm"):
    vnesi_vo_vseimennik(
        imya,
        {
            "width": "INTEGER", "height": "INTEGER", "duration_seconds": "REAL",
            "video_codec": "TEXT", "audio_codec": "TEXT",
        },
        _kinoved,
    )

vnesi_vo_vseimennik("xlsx", {"title": "TEXT", "author": "TEXT", "sheet_count": "INTEGER"}, _xlsx)
vnesi_vo_vseimennik("docx", {"title": "TEXT", "author": "TEXT", "paragraph_count": "INTEGER"}, _docx)
vnesi_vo_vseimennik("pptx", {"title": "TEXT", "author": "TEXT", "slide_count": "INTEGER"}, _pptx)
vnesi_vo_vseimennik("rtf", {"line_count": "INTEGER", "character_count": "INTEGER"}, _rtf)
vnesi_vo_vseimennik("txt", {"encoding": "TEXT", "line_count": "INTEGER", "character_count": "INTEGER"}, _txt)
vnesi_vo_vseimennik("pdf", {"title": "TEXT", "author": "TEXT", "page_count": "INTEGER", "encrypted": "INTEGER"}, _pdf)
for imya in ("html", "htm"):
    vnesi_vo_vseimennik(imya, {"encoding": "TEXT", "title": "TEXT", "description": "TEXT"}, _html)
