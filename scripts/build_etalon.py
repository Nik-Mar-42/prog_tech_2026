"""Собирает эталонный корпус. Используется только вручную."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageOps
from docx import Document
from openpyxl import Workbook
from pptx import Presentation
from pypdf import PdfWriter


KOREN = Path(__file__).resolve().parents[1] / "etalon"
PREDEL = 10 * 1024**2
FOTO = (
    "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4e/"
    "Picture_of_Flower.jpg/330px-Picture_of_Flower.jpg"
)
VIDEO = "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/"
AVTOR = "Летописец"


def zagruzi(ssylka):
    zapros = Request(ssylka, headers={"User-Agent": "SkrepyshEtalon/1.0 (educational sample)"})
    with urlopen(zapros, timeout=40) as istok:
        dannye = istok.read(PREDEL + 1)
    if len(dannye) > PREDEL:
        raise ValueError(f"Исходный файл слишком велик: {ssylka}")
    print(sha256(dannye).hexdigest(), ssylka)
    return dannye


def sotvori_liki(istok):
    with Image.open(BytesIO(istok)) as foto:
        lik = ImageOps.fit(ImageOps.exif_transpose(foto).convert("RGB"), (320, 240))
    for okonchanie in ("jpg", "png", "webp"):
        lik.save(KOREN / "images" / f"photo.{okonchanie}")
    kadr = lik.resize((160, 120))
    kadr.save(
        KOREN / "images" / "animation.gif", save_all=True,
        append_images=[ImageOps.mirror(kadr), ImageOps.flip(kadr)],
        duration=250, loop=0,
    )
    return lik


def sotvori_gramoty(lik):
    ugodie = KOREN / "documents"
    gramota = Document()
    gramota.core_properties.author = AVTOR
    gramota.core_properties.title = "Эталон DOCX"
    gramota.add_paragraph("Запись о цветке.")
    gramota.add_paragraph("Вторая строка Летописи.")
    gramota.save(ugodie / "example.docx")

    kniga = Workbook()
    kniga.properties.creator = AVTOR
    kniga.properties.title = "Эталон XLSX"
    kniga.active.append(["Цветы", 3])
    kniga.create_sheet("Приметы").append(["Высота", 240])
    kniga.save(ugodie / "example.xlsx")

    pokaz = Presentation()
    pokaz.core_properties.author = AVTOR
    pokaz.core_properties.title = "Эталон PPTX"
    for zagolovok in ("Всевед", "Летописец"):
        listok = pokaz.slides.add_slide(pokaz.slide_layouts[0])
        listok.shapes.title.text = zagolovok
    pokaz.save(ugodie / "example.pptx")

    with BytesIO() as listok:
        lik.save(listok, format="PDF")
        listok.seek(0)
        letopis = PdfWriter(clone_from=listok)
        letopis.add_metadata({"/Title": "Эталон PDF", "/Author": AVTOR})
        letopis.write(ugodie / "example.pdf")

    (ugodie / "example.rtf").write_text(
        r"{\rtf1\ansi\ansicpg1251 " + r"\'cf\'f0\'e8\'e2\'e5\'f2\par "
        + r"\'cc\'e8\'f0}", encoding="ascii",
    )


def sotvori_svitki():
    (KOREN / "text" / "example.txt").write_bytes("Привет\nМир".encode("utf-8-sig"))
    (KOREN / "text" / "example.html").write_text(
        '<!doctype html>\n<html lang="ru"><head><meta charset="utf-8">\n'
        '<title>Эталон HTML</title><meta name="description" content="Сказание о цветке">\n'
        '</head><body><p>Привет, Всевед!</p></body></html>\n',
        encoding="utf-8",
    )


def soberi():
    for imya in ("images", "videos", "documents", "text"):
        (KOREN / imya).mkdir(parents=True, exist_ok=True)
    lik = sotvori_liki(zagruzi(FOTO))
    for okonchanie in ("mp4", "webm"):
        imya = f"flower.{okonchanie}"
        (KOREN / "videos" / imya).write_bytes(zagruzi(VIDEO + imya))
    sotvori_gramoty(lik)
    sotvori_svitki()
    summa = 0
    for put in sorted(KOREN.rglob("*")):
        if put.is_file():
            dannye = put.read_bytes()
            summa += len(dannye)
            print(sha256(dannye).hexdigest(), len(dannye), put.relative_to(KOREN))
    if summa > PREDEL:
        raise ValueError(f"Корпус превышает 10 МиБ: {summa} байт")


if __name__ == "__main__":
    soberi()
