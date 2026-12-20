"""Скрепыш++ • окно Чтеца."""

from contextlib import closing
from pathlib import Path
import sqlite3
import sys

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

import reader
from settings import DATABASE_PATH


def make_table(headers, stretch_column):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QTableWidget.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectRows)
    table.setAlternatingRowColors(True)
    table.setWordWrap(False)
    table.verticalHeader().hide()
    table.verticalHeader().setDefaultSectionSize(26)
    header = table.horizontalHeader()
    header.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    header.setSectionResizeMode(stretch_column, QHeaderView.Stretch)
    return table


def fill_table(table, rows):
    table.setRowCount(len(rows))
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            text = "—" if value is None else str(value)
            item = QTableWidgetItem(text)
            item.setToolTip(text)
            if isinstance(value, (int, float)):
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            table.setItem(i, j, item)
    table.scrollToTop()


class Skrepysh(QWidget):
    def __init__(self, connection):
        super().__init__()
        self.connection = connection
        self.setWindowTitle("Скрепыш++  ·  Чтец Летописи")
        self.resize(1100, 770)
        self.setStyleSheet("""
            QWidget { background: #f6f4ec; color: #183e38; font-size: 14px; }
            QLabel { font-size: 17px; font-weight: bold; }
            QLabel#banner { background: #16483f; color: #fff6db;
                            padding: 12px 18px; font-size: 23px; }
            QLabel#message { font-size: 14px; color: #805225; }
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
        names = reader.get_fields(connection)
        total, largest, groups = reader.summary(connection)
        window = QVBoxLayout(self)
        window.setContentsMargins(20, 18, 20, 18)
        window.setSpacing(10)
        banner = QLabel(f'Скрепыш++  ·  Летопись &nbsp;&nbsp; Всего файлов '
                        f'<span style="color:#f4cd83; font-size:36px">{total}</span>')
        banner.setObjectName("banner")
        window.addWidget(banner)

        summary = QHBoxLayout()
        window.addLayout(summary, 3)
        top_files = make_table(["Имя файла", "Путь", "Размер, Б"], 1)
        top_files.setColumnWidth(0, 195)
        fill_table(top_files, largest)
        extensions = make_table(["Расширение", "Файлов"], 0)
        extensions.setColumnWidth(1, 80)
        fill_table(extensions, [(ext or "Без расширения", n) for ext, n in groups])
        for name, table, stretch in [("Топ-10 по размеру", top_files, 3),
                                ("По расширениям", extensions, 1)]:
            column = QVBoxLayout()
            column.addWidget(QLabel(name))
            column.addWidget(table)
            summary.addLayout(column, stretch)

        search_bar = QHBoxLayout()
        window.addLayout(search_bar)
        search_bar.addWidget(QLabel("Поиск по примете"))
        self.field = QComboBox()
        self.field.addItems(names)
        self.field.setCurrentText("ext")
        search_bar.addWidget(self.field)
        self.input_box = QLineEdit()
        search_bar.addWidget(self.input_box, 1)
        self.missing = QCheckBox("Нет значения (NULL)")
        self.missing.toggled.connect(self.input_box.setDisabled)
        search_bar.addWidget(self.missing)
        button = QPushButton("Найти")
        search_bar.addWidget(button)
        self.message = QLabel()
        self.message.setObjectName("message")
        window.addWidget(self.message)
        self.results = make_table(["Имя файла", "Значение", "Путь", "Размер, Б"], 2)
        self.results.setColumnWidth(0, 195)
        self.results.setColumnWidth(1, 180)
        window.addWidget(self.results, 2)

        self.field.currentTextChanged.connect(self.change_field)
        self.change_field("ext")
        button.clicked.connect(self.search)
        self.input_box.returnPressed.connect(self.search)
        self.input_box.setFocus()

    def change_field(self, field):
        self.missing.setChecked(False)
        self.input_box.clear()
        self.input_box.setPlaceholderText("Например, jpg" if field == "ext" else "Точное значение")
        self.results.setRowCount(0)
        self.results.horizontalHeaderItem(1).setText(field)
        self.message.setText("Для файлов без расширения отметьте «Нет значения»." if field == "ext"
                          else "Введите значение как в Летописи. Пробелы учитываются.")

    def search(self):
        try:
            value = None if self.missing.isChecked() else self.input_box.text()
            rows = reader.search_files(self.connection, self.field.currentText(), value)
        except (sqlite3.Error, ValueError) as error:
            self.results.setRowCount(0)
            QMessageBox.warning(self, "Ошибка поиска", str(error))
            return
        fill_table(self.results, rows)
        self.message.setText(f"Найдено файлов — {len(rows)}" if rows
                          else "В Летописи нет точных совпадений.")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DATABASE_PATH
    try:
        with closing(reader.open_database(path)) as connection:
            window = Skrepysh(connection)
            window.show()
            sys.exit(app.exec_())
    except (sqlite3.Error, ValueError, OSError) as error:
        QMessageBox.critical(None, "Чтец не открыл Летопись",
                             f"{path}\n{error}\nПроверьте путь или запустите sp.py.")
        sys.exit(1)
