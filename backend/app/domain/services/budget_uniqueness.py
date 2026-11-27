"""Regla de unicidad del Presupuesto (Req 15.1).

Un Propietario tiene como máximo un Presupuesto por Categoría y Período
(Req 15.7). ``find_duplicate`` compara un Presupuesto candidato con un
conjunto de Presupuestos existentes y devuelve el primero que ocupa su mismo
espacio de Propietario, Categoría, mes y año según ``Budget.same_slot_as``.
El Límite no influye.

Un Presupuesto nunca es duplicado de sí mismo: se descartan el propio
candidato y, cuando el candidato ya tiene Identificador, el Presupuesto con
ese Identificador. Así, un Presupuesto modificado puede conservar su propio
espacio (Req 15.3). El Caso_de_Uso traduce el duplicado encontrado a un
Error_de_Conflicto (Req 15.2, 15.3).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from collections.abc import Iterable

from app.domain.entities.budget import Budget


def find_duplicate(candidate: Budget, existing: Iterable[Budget]) -> Budget | None:
    """Devuelve el primer Presupuesto de ``existing`` que duplica a ``candidate`` (Req 15.1).

    Un Presupuesto duplica a ``candidate`` si es distinto de él y
    ``candidate.same_slot_as`` es verdadero. Se descartan el propio
    ``candidate`` y, si ``candidate.id`` no es ``None``, todo Presupuesto con
    el mismo ``id``. Devuelve ``None`` si ningún Presupuesto es duplicado.
    """
    for budget in existing:
        if budget is candidate:
            continue
        if candidate.id is not None and budget.id == candidate.id:
            continue
        if candidate.same_slot_as(budget):
            return budget
    return None
