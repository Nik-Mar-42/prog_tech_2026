import os


class Vseved:
    def provedi(self, ugodie):
        for tropa, _, voploshcheniya in os.walk(ugodie, onerror=self._soobshchi_o_bede):
            for voploshchenie in voploshcheniya:
                yield f"{tropa}/{voploshchenie}"

    @staticmethod
    def _soobshchi_o_bede(oshibka):
        raise oshibka
