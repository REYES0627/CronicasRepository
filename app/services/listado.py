"""Funciones puras para el listado de respuestas del docente."""

from __future__ import annotations


def ultimas_versiones(filas: list[dict]) -> dict[tuple, int]:
    """Devuelve la version maxima por pareja (brigada, reto)."""
    ultimas: dict[tuple, int] = {}
    for fila in filas:
        clave = (fila["brigada_id"], fila["reto_id"])
        version = int(fila["version"])
        if clave not in ultimas or version > ultimas[clave]:
            ultimas[clave] = version
    return ultimas


def marcar_y_filtrar(
    filas: list[dict],
    ultimas: dict[tuple, int],
    estado: str | None,
    solo_ultimas: bool,
) -> list[dict]:
    """Marca la ultima version y filtra sin mutar la lista original."""
    resultado: list[dict] = []
    for fila in filas:
        copia = dict(fila)
        clave = (fila["brigada_id"], fila["reto_id"])
        es_ultima = int(fila["version"]) == ultimas.get(clave)
        copia["es_ultima_version"] = es_ultima
        if solo_ultimas and not es_ultima:
            continue
        if estado is not None and fila["estado"] != estado:
            continue
        resultado.append(copia)
    return resultado


def ordenar_listado(filas: list[dict]) -> list[dict]:
    """Ordena de la mas reciente a la mas antigua por fecha y version."""
    return sorted(
        filas,
        key=lambda fila: (
            str(fila["creada_en"]),
            int(fila["version"]),
        ),
        reverse=True,
    )


def paginar(
    filas: list[dict], limite: int, desplazamiento: int
) -> tuple[list[dict], int]:
    """Devuelve la pagina solicitada y el total de filas."""
    if limite < 1:
        raise ValueError("El límite debe ser mayor o igual a 1")
    if desplazamiento < 0:
        raise ValueError("El desplazamiento no puede ser negativo")
    total = len(filas)
    pagina = filas[desplazamiento : desplazamiento + limite]
    return pagina, total
