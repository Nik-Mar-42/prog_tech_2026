from collections.abc import Mapping


COMMON_FIELDS = {
    "path": "TEXT",
    "ext": "TEXT",
    "size": "INTEGER",
    "mtime": "TEXT",
    "ctime": "TEXT",
}

_field_types = dict(COMMON_FIELDS)
ALLOWED_TYPES = {"INTEGER", "REAL", "TEXT", "BLOB", "NUMERIC"}


def register_fields(fields):
    """Запомнить имена полей и типы, если они указаны."""
    names = tuple(fields)
    if any(not isinstance(name, str) or not name or "\x00" in name for name in names):
        raise ValueError("Имя приметы должно быть непустой строкой без нулевого символа")

    if isinstance(fields, Mapping):
        new_types = {}
        for name, field_type in fields.items():
            field_type = field_type.upper()
            if field_type not in ALLOWED_TYPES:
                raise ValueError(f"Недопустимый тип SQLite для {name!r}: {field_type!r}")
            if name in _field_types and _field_types[name] != field_type:
                raise ValueError(f"У приметы {name!r} уже объявлен другой тип")
            new_types[name] = field_type
        _field_types.update(new_types)
    return names


def get_schema(registry):
    """Вернуть имена и типы общих полей и полей действующих обработчиков."""
    fields = dict(COMMON_FIELDS)
    for handler_fields in registry.values():
        for name in handler_fields:
            fields[name] = _field_types.get(name, "")
    return fields
