"""Validación del rango de Identificadores de la Base_de_Datos (DT13).

SQLite guarda las claves primarias como ``INTEGER`` de 64 bits con signo, así
que el mayor Identificador representable es ``2**63 - 1``. Un Identificador
fuera de ``1..2**63-1`` no puede corresponder a ninguna fila; consultarlo
provocaría un ``OverflowError`` al enlazar el parámetro. ``is_valid_db_id`` lo
descarta antes de consultar para devolver 404 o una lista vacía en lugar de un
500 (Req 26.7, 27.10).
"""

_MIN_DB_ID = 1
_MAX_DB_ID = 2**63 - 1


def is_valid_db_id(value: object) -> bool:
    """Indica si ``value`` es un Identificador válido de 1 a 2**63 − 1.

    Un ``bool`` no cuenta como entero. ``None`` y cualquier otro tipo dan
    falso.
    """
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and _MIN_DB_ID <= value <= _MAX_DB_ID
    )
