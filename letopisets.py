from contextlib import closing
from pathlib import Path
import sqlite3

import info as svedeniya_o_sushchnostyakh
from primety import svod_primet
from vseved import Vseved


class Letopisets:
    """Собирает метаданные файлов и целиком обновляет таблицу letopis."""

    def __init__(self, ugodie, khranilishche):
        self.ugodie = Path(ugodie)
        self.khranilishche = Path(khranilishche).resolve()

    def obnovi_letopis(self):
        if not self.ugodie.is_dir():
            raise NotADirectoryError(f"Каталог для обхода недоступен: {self.ugodie}")

        primety = svod_primet(svedeniya_o_sushchnostyakh.Vseimennik)
        zagolovki = ", ".join(self._zaklyuchi_v_kavychki(primeta) for primeta in primety)
        ustav = ", ".join(self._opishi_primetu(imya, tip) for imya, tip in primety.items())
        metki = ", ".join("?" for _ in primety)

        with closing(sqlite3.connect(self.khranilishche)) as svyaz, svyaz:
            svyaz.execute("BEGIN IMMEDIATE")
            svyaz.execute("DROP TABLE IF EXISTS letopis")
            svyaz.execute(f"CREATE TABLE letopis ({ustav})")
            pisets = svyaz.executemany(
                f"INSERT INTO letopis ({zagolovki}) VALUES ({metki})",
                self._sobery_svedeniya(primety),
            )
            return pisets.rowcount

    def _sobery_svedeniya(self, primety):
        khranilishche_i_sputniki = {self.khranilishche}
        khranilishche_i_sputniki.update(
            self.khranilishche.with_name(self.khranilishche.name + okonchanie)
            for okonchanie in ("-journal", "-wal", "-shm")
        )
        for put in Vseved().provedi(self.ugodie):
            if Path(put).resolve() in khranilishche_i_sputniki:
                continue
            svedeniya = svedeniya_o_sushchnostyakh.obshchie_svedeniya(put)
            vedun = svedeniya_o_sushchnostyakh.prizovi_veduna(svedeniya["ext"])
            svedeniya.update(vedun(put))
            yield tuple(svedeniya.get(primeta) for primeta in primety)

    def _opishi_primetu(self, primeta, tip):
        imya = self._zaklyuchi_v_kavychki(primeta)
        if primeta == "path":
            return f"{imya} {tip} PRIMARY KEY NOT NULL"
        return f"{imya} {tip}" if tip else imya

    @staticmethod
    def _zaklyuchi_v_kavychki(imya):
        return '"' + imya.replace('"', '""') + '"'
