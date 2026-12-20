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


ROOT = Path(__file__).resolve().parents[1] / "etalon"
MAX_SIZE = 10 * 1024**2
PHOTO_URL = (
    "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4e/"
    "Picture_of_Flower.jpg/330px-Picture_of_Flower.jpg"
)
VIDEO = "https://interactive-examples.mdn.mozilla.net/media/cc0-videos/"
AUTHOR = "Летописец"


def download(url):
    request = Request(url, headers={"User-Agent": "SkrepyshEtalon/1.0 (educational sample)"})
    with urlopen(request, timeout=40) as source:
        data = source.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise ValueError(f"Исходный файл слишком велик: {url}")
    print(sha256(data).hexdigest(), url)
    return data


def create_images(source):
    with Image.open(BytesIO(source)) as photo:
        image = ImageOps.fit(ImageOps.exif_transpose(photo).convert("RGB"), (320, 240))
    for extension in ("jpg", "png", "webp"):
        image.save(ROOT / "images" / f"photo.{extension}")
    frame = image.resize((160, 120))
    frame.save(
        ROOT / "images" / "animation.gif", save_all=True,
        append_images=[ImageOps.mirror(frame), ImageOps.flip(frame)],
        duration=250, loop=0,
    )
    return image


def create_documents(image):
    directory = ROOT / "documents"
    document = Document()
    document.core_properties.author = AUTHOR
    document.core_properties.title = "Эталон DOCX"
    document.add_paragraph("Запись о цветке.")
    document.add_paragraph("Вторая строка Летописи.")
    document.save(directory / "example.docx")

    workbook = Workbook()
    workbook.properties.creator = AUTHOR
    workbook.properties.title = "Эталон XLSX"
    workbook.active.append(["Цветы", 3])
    workbook.create_sheet("Приметы").append(["Высота", 240])
    workbook.save(directory / "example.xlsx")

    presentation = Presentation()
    presentation.core_properties.author = AUTHOR
    presentation.core_properties.title = "Эталон PPTX"
    for title in ("Всевед", "Летописец"):
        sheet = presentation.slides.add_slide(presentation.slide_layouts[0])
        sheet.shapes.title.text = title
    presentation.save(directory / "example.pptx")

    with BytesIO() as sheet:
        image.save(sheet, format="PDF")
        sheet.seek(0)
        writer = PdfWriter(clone_from=sheet)
        writer.add_metadata({"/Title": "Эталон PDF", "/Author": AUTHOR})
        writer.write(directory / "example.pdf")

    (directory / "example.rtf").write_text(
        r"{\rtf1\ansi\ansicpg1251 " + r"\'cf\'f0\'e8\'e2\'e5\'f2\par "
        + r"\'cc\'e8\'f0}", encoding="ascii",
    )


def create_text_files():
    (ROOT / "text" / "example.txt").write_bytes("Привет\nМир".encode("utf-8-sig"))
    (ROOT / "text" / "example.html").write_text(
        '<!doctype html>\n<html lang="ru"><head><meta charset="utf-8">\n'
        '<title>Эталон HTML</title><meta name="description" content="Сказание о цветке">\n'
        '</head><body><p>Привет, Всевед!</p></body></html>\n',
        encoding="utf-8",
    )


def build():
    for name in ("images", "videos", "documents", "text"):
        (ROOT / name).mkdir(parents=True, exist_ok=True)
    image = create_images(download(PHOTO_URL))
    for extension in ("mp4", "webm"):
        name = f"flower.{extension}"
        (ROOT / "videos" / name).write_bytes(download(VIDEO + name))
    create_documents(image)
    create_text_files()
    total = 0
    for path in sorted(ROOT.rglob("*")):
        if path.is_file():
            data = path.read_bytes()
            total += len(data)
            print(sha256(data).hexdigest(), len(data), path.relative_to(ROOT))
    if total > MAX_SIZE:
        raise ValueError(f"Корпус превышает 10 МиБ: {total} байт")


if __name__ == "__main__":
    build()
