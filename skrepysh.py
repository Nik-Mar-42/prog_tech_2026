"""Скрепыш++ • окно Чтеца."""

from contextlib import closing
from pathlib import Path
import sqlite3
import sys

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication, QComboBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

import chtec


def tablitsa(zagolovki, shirokoe_pole):
    vid = QTableWidget(0, len(zagolovki))
    vid.setHorizontalHeaderLabels(zagolovki)
    vid.setEditTriggers(QTableWidget.NoEditTriggers)
    vid.setSelectionBehavior(QTableWidget.SelectRows)
    vid.setAlternatingRowColors(True)
    vid.setWordWrap(False)
    vid.verticalHeader().hide()
    vid.verticalHeader().setDefaultSectionSize(26)
    shapka = vid.horizontalHeader()
    shapka.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    shapka.setSectionResizeMode(shirokoe_pole, QHeaderView.Stretch)
    return vid


def zapolni(vid, stroki):
    vid.setRowCount(len(stroki))
    for i, stroka in enumerate(stroki):
        for j, znachenie in enumerate(stroka):
            tekst = str(znachenie)
            yacheyka = QTableWidgetItem(tekst)
            yacheyka.setToolTip(tekst)
            if isinstance(znachenie, (int, float)):
                yacheyka.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            vid.setItem(i, j, yacheyka)
    vid.scrollToTop()


class Skrepysh(QWidget):
    def __init__(self, svyaz):
        super().__init__()
        self.svyaz = svyaz
        self.setWindowTitle("Скрепыш++  ·  Чтец Летописи")
        self.resize(1100, 770)
        self.setStyleSheet("""
            QWidget { background: #f6f4ec; color: #183e38; font-size: 14px; }
            QLabel { font-size: 17px; font-weight: bold; }
            QLabel#pechat { background: #16483f; color: #fff6db;
                            padding: 12px 18px; font-size: 23px; }
            QLabel#vest { font-size: 14px; color: #805225; }
            QTableWidget, QComboBox, QLineEdit {
                background: white; border: 1px solid #d2dcd5;
                selection-background-color: #21675a; selection-color: white;
            }
            QTableWidget { alternate-background-color: #f1f6f3; gridline-color: #e5ece7; }
            QHeaderView::section { background: #dce9e2; padding: 6px; border: none; }
            QComboBox, QLineEdit, QPushButton { padding: 7px; }
            QPushButton { background: #16483f; color: white; padding: 9px 24px; }
            QPushButton:hover { background: #246758; }
        """)
        imena = chtec.primety(svyaz)
        vsego, krupnye, gruppy = chtec.svodka(svyaz)
        okno = QVBoxLayout(self)
        okno.setContentsMargins(20, 18, 20, 18)
        okno.setSpacing(10)
        pechat = QLabel(f'Скрепыш++  ·  Летопись &nbsp;&nbsp; Всего файлов '
                        f'<span style="color:#f4cd83; font-size:36px">{vsego}</span>')
        pechat.setObjectName("pechat")
        okno.addWidget(pechat)

        svodka = QHBoxLayout()
        okno.addLayout(svodka, 3)
        desyatka = tablitsa(["Имя файла", "Путь", "Размер, Б"], 1)
        desyatka.setColumnWidth(0, 195)
        zapolni(desyatka, krupnye)
        okonchaniya = tablitsa(["Расширение", "Файлов"], 0)
        okonchaniya.setColumnWidth(1, 80)
        zapolni(okonchaniya, [(ext or "Без расширения", n) for ext, n in gruppy])
        for imya, vid, dolya in [("Топ-10 по размеру", desyatka, 3),
                                ("По расширениям", okonchaniya, 1)]:
            stolbets = QVBoxLayout()
            stolbets.addWidget(QLabel(imya))
            stolbets.addWidget(vid)
            svodka.addLayout(stolbets, dolya)

        poisk = QHBoxLayout()
        okno.addLayout(poisk)
        poisk.addWidget(QLabel("Поиск по примете"))
        self.pole = QComboBox()
        self.pole.addItems(imena)
        self.pole.setCurrentText("ext")
        poisk.addWidget(self.pole)
        self.vvod = QLineEdit()
        poisk.addWidget(self.vvod, 1)
        knopka = QPushButton("Найти")
        poisk.addWidget(knopka)
        self.vest = QLabel()
        self.vest.setObjectName("vest")
        okno.addWidget(self.vest)
        self.itog = tablitsa(["Имя файла", "Значение", "Путь", "Размер, Б"], 2)
        self.itog.setColumnWidth(0, 195)
        self.itog.setColumnWidth(1, 180)
        okno.addWidget(self.itog, 2)

        self.pole.currentTextChanged.connect(self.smeni_primetu)
        self.smeni_primetu("ext")
        knopka.clicked.connect(self.ishchi)
        self.vvod.returnPressed.connect(self.ishchi)
        self.vvod.setFocus()

    def smeni_primetu(self, pole):
        self.vvod.clear()
        self.vvod.setPlaceholderText("Например, py" if pole == "ext" else "Точное значение")
        self.itog.setRowCount(0)
        self.itog.horizontalHeaderItem(1).setText(pole)
        self.vest.setText("Оставьте поле пустым для файлов без расширения." if pole == "ext"
                          else "Введите значение как в Летописи. Пробелы учитываются.")

    def ishchi(self):
        try:
            stroki = chtec.naydi(self.svyaz, self.pole.currentText(), self.vvod.text())
        except (sqlite3.Error, ValueError) as oshibka:
            self.itog.setRowCount(0)
            QMessageBox.warning(self, "Ошибка поиска", str(oshibka))
            return
        zapolni(self.itog, stroki)
        self.vest.setText(f"Найдено файлов — {len(stroki)}" if stroki
                          else "В Летописи нет точных совпадений.")


if __name__ == "__main__":
    prilozhenie = QApplication(sys.argv)
    put = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("sp.sqlite3")
    try:
        with closing(chtec.otkroy(put)) as svyaz:
            okno = Skrepysh(svyaz)
            okno.show()
            sys.exit(prilozhenie.exec_())
    except (sqlite3.Error, ValueError, OSError) as oshibka:
        QMessageBox.critical(None, "Чтец не открыл Летопись",
                             f"{put}\n{oshibka}\nПроверьте путь или запустите sp.py.")
        sys.exit(1)
