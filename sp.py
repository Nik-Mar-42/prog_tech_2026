from intro import zachin
from letopisets import Letopisets
from settings import UGODIE


if __name__ == "__main__":
    zachin()
    schet = Letopisets(UGODIE, "sp.sqlite3").obnovi_letopis()
    print(f"Итого обработано: {schet} файлов.")
