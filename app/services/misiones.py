"""Funciones puras para el calculo de estados y el mezclado estable."""

import hashlib
import json
from typing import TypeVar

T = TypeVar("T")


def _texto_orden(elemento) -> str:
    """Representacion determinista de un elemento para calcular su orden."""
    if isinstance(elemento, (dict, list)):
        return json.dumps(
            elemento,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
    return str(elemento)


def mezclar_estable(elementos: list[T], semilla: str) -> list[T]:
    """Mezcla una copia de la lista de forma determinista segun la semilla."""
    copia = list(elementos)
    mezclada = sorted(
        copia,
        key=lambda elemento: hashlib.sha256(
            f"{semilla}:{_texto_orden(elemento)}".encode("utf-8")
        ).hexdigest(),
    )

    if len(mezclada) >= 2 and mezclada == copia:
        mezclada = mezclada[1:] + mezclada[:1]

    return mezclada


def calcular_estado_mision(
    activa: bool, total_retos: int, ultimas: list[str]
) -> str:
    """Calcula el estado de una mision segun su actividad y sus envios."""
    if not activa:
        return "cerrada"
    if not ultimas:
        return "abierta"
    if len(ultimas) == total_retos and all(
        estado == "calificada" for estado in ultimas
    ):
        return "calificada"
    return "enviada"
