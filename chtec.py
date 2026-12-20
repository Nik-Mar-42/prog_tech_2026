"""Чтец берёт все сведения из Летописи, не обходя угодье заново."""

from pathlib import Path, PureWindowsPath
import sqlite3


def otkroy(put):
    adres = Path(put).resolve().as_uri() + "?mode=ro"
    return sqlite3.connect(adres, uri=True)


def primety(svyaz):
    polya = svyaz.execute("PRAGMA table_info(letopis)")
    imena = [pole[1] for pole in polya]
    if not {"path", "ext", "size"}.issubset(imena):
        raise ValueError("Нужна таблица letopis с полями path, ext и size.")
    return imena


def imya_fayla(put):
    # Летопись могла быть составлена на другой системе.
    return Path(put).name if "/" in put else PureWindowsPath(put).name


def svodka(svyaz):
    vsego = svyaz.execute("SELECT COUNT(*) FROM letopis").fetchone()[0]
    krupnye = svyaz.execute("""
        SELECT path, size FROM letopis
        ORDER BY size DESC, path LIMIT 10
    """)
    desyatka = [(imya_fayla(put), put, razmer) for put, razmer in krupnye]
    okonchaniya = svyaz.execute("""
        SELECT COALESCE(ext, '') AS okonchanie, COUNT(*) AS chislo
        FROM letopis GROUP BY okonchanie
        ORDER BY chislo DESC, okonchanie
    """)
    return vsego, desyatka, okonchaniya.fetchall()


def naydi(svyaz, primeta, znachenie):
    # Параметр ? годится для значения. Имя поля проверяем по схеме.
    if primeta not in primety(svyaz):
        raise ValueError("Такой приметы в Летописи нет.")
    pole = '"' + primeta.replace('"', '""') + '"'
    stroki = svyaz.execute(
        f"SELECT path, {pole}, size FROM letopis WHERE {pole} = ? ORDER BY path",
        (znachenie,),
    )
    return [(imya_fayla(put), zn, put, razmer) for put, zn, razmer in stroki]
