# Эталонный корпус

В `etalon/` входят 13 файлов. Для обычного запуска и тестов достаточно файлов из архива.

## Источники и преобразования

- **Изображения.** Waldemar Jan, Blue flower, [страница файла на Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Picture_of_Flower.jpg), [миниатюра 330 × 498](https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4e/Picture_of_Flower.jpg/330px-Picture_of_Flower.jpg), [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Миниатюра приведена к RGB, обрезана по центру до пропорций 4:3 и сохранена в JPG, PNG и WebP размером 320 × 240. Для GIF изображение уменьшено до 160 × 120, добавлены горизонтально и вертикально отражённые кадры.
- **Видео.** Два варианта одного демонстрационного ролика из [MDN HTML Demo](https://interactive-examples.mdn.mozilla.net/pages/tabbed/video.html), опубликованные в каталоге `cc0-videos` (CC0). [Исходный MP4](https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.mp4) и [исходный WebM](https://interactive-examples.mdn.mozilla.net/media/cc0-videos/flower.webm) сохранены побайтно.
- **Документы и текст.** Оригинальные учебные файлы, созданные для корпуса и распространяемые под CC0 1.0. Страница PDF содержит производное от фотографии Wikimedia Commons на тех же условиях. В DOCX два абзаца, в XLSX два заполненных листа, в PPTX два слайда с заголовками, в PDF одна страница. У всех четырёх задан автор «Летописец» и заголовок «Эталон» с названием формата. RTF и TXT содержат `Привет` и `Мир` на отдельных строках, всего 10 символов с учётом перевода строки. HTML содержит кириллицу, заголовок и описание.

Для повторной сборки после установки зависимостей выполните `python scripts/build_etalon.py`. Понадобится интернет. Скрипт печатает SHA-256 скачанных и итоговых файлов и проверяет лимит размера. Служебные даты в документах и версии библиотек могут влиять на хеши при повторной сборке.

SHA-256 скачанной миниатюры Wikimedia Commons: `eec54b94e85afdd339c11f9b29d1218789413d2ea8ae763a5c8fa625f0872f2e`.

## Файлы в поставке

| Путь в `etalon/` | Байт | SHA-256 |
| --- | ---: | --- |
| `documents/example.docx` | 36714 | `b063e145f3eea69ca11545945d778b36c0085afb48fba5f61abbfb0bff4bb2e6` |
| `documents/example.pdf` | 35056 | `b5e6ee640e91fed668616268284be1ed181444612379cffea7387819dd4d7b1b` |
| `documents/example.pptx` | 29171 | `4ccedeb54e1d3e9d2a4ea7854523e90b78a7021faab374bcb17d9ee6f5a8f90a` |
| `documents/example.rtf` | 66 | `41f903794bc929ce8c9c6be91f727972dbe9b0d7e705408b7af07331344cdb3d` |
| `documents/example.xlsx` | 5427 | `aa5457ac63513b9cf4a92539bca35c82b4c4ddc6092eeb9dc505c10f916290b2` |
| `images/animation.gif` | 73585 | `b83a06f5b8ac5559f1b28aae778b9fdaab1a7a46279b3f4f8dbdaf07e0bc2d11` |
| `images/photo.jpg` | 34047 | `fa7a55c5432f42058cb9d6c78760a7d003a64089625cb782648f910b090caccd` |
| `images/photo.png` | 206262 | `c73f15bfd6517a4fe33a3d04174194ba4e238ad356e195c4503dca59ea5af84d` |
| `images/photo.webp` | 37524 | `39b54d7b3e04c15f26c982485638a40e7abc8f617c2fd7667861a9c9bca397b2` |
| `text/example.html` | 224 | `5d36814d9ebbe12d19a9c9461a069de40c2ca0a9ccd64ddf83550c1779a374cb` |
| `text/example.txt` | 22 | `f09461bf9f6143b25a04cc40f226274cadb334d588967452e860a6586ba3ba74` |
| `videos/flower.mp4` | 1128375 | `0cd83d944a6ca7822b4a8306cecc60a36e859b041f6702c6a1ad9ead78924451` |
| `videos/flower.webm` | 554058 | `c6f8a348953395598a9a73b9bab1676436410797bce9f398f4be1531d6e76dda` |

Общий размер корпуса — 2140531 байт (2.04 МиБ).
