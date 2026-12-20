from collections.abc import Mapping


_obshchie_primety = {
    "path": "TEXT",
    "ext": "TEXT",
    "size": "INTEGER",
    "mtime": "TEXT",
    "ctime": "TEXT",
}

_tipy_primet = dict(_obshchie_primety)
_dopustimye_tipy = {"INTEGER", "REAL", "TEXT", "BLOB", "NUMERIC"}


def zapomni_primety(primety):
    """Запомнить имена полей и типы, если они указаны."""
    imena = tuple(primety)
    if any(not isinstance(imya, str) or not imya or "\x00" in imya for imya in imena):
        raise ValueError("Имя приметы должно быть непустой строкой без нулевого символа")

    if isinstance(primety, Mapping):
        novye_tipy = {}
        for imya, tip in primety.items():
            tip = tip.upper()
            if tip not in _dopustimye_tipy:
                raise ValueError(f"Недопустимый тип SQLite для {imya!r}: {tip!r}")
            if imya in _tipy_primet and _tipy_primet[imya] != tip:
                raise ValueError(f"У приметы {imya!r} уже объявлен другой тип")
            novye_tipy[imya] = tip
        _tipy_primet.update(novye_tipy)
    return imena


def svod_primet(vseimennik):
    """Вернуть имена и типы общих полей и полей действующих обработчиков."""
    primety = dict(_obshchie_primety)
    for primety_imeni in vseimennik.values():
        for imya in primety_imeni:
            primety[imya] = _tipy_primet.get(imya, "")
    return primety
