from intro import print_intro
from chronicler import Chronicler
from settings import DATABASE_PATH, SCAN_DIRECTORY


if __name__ == "__main__":
    print_intro()
    count = Chronicler(SCAN_DIRECTORY, DATABASE_PATH).refresh()
    print(f"Итого обработано: {count} файлов.")
