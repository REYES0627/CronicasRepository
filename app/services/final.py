"""Textos y calculos puros de la pantalla final."""

MENSAJE_CIERRE = (
    "Un documento no cuenta toda la historia. Investigar significa "
    "preguntar, contrastar, reconocer límites y construir explicaciones "
    "que puedan defenderse con evidencias."
)

NOTA_NIVEL = (
    "El nivel describe la calidad del expediente y no sustituye la "
    "evaluación del docente."
)

TEXTOS_NIVEL = {
    "solido": {
        "titulo": "¡Archivo restaurado!",
        "mensaje": (
            "Felicitaciones, historiadores: su expediente es sólido y la "
            "historia de La Breña vuelve a estar en orden."
        ),
        "sombra_estado": "desaparece",
        "sombra_texto": (
            "La Sombra desaparece. El sello ERROR 404 se reemplaza por un "
            "sello dorado de archivo restaurado."
        ),
    },
    "consolidacion": {
        "titulo": "Casi lo logras",
        "mensaje": (
            "Han recuperado gran parte del archivo. Revisen lo que aún "
            "falta para completar el expediente."
        ),
        "sombra_estado": "se_debilita",
        "sombra_texto": (
            "La Sombra se debilita, pero todavía quedan documentos sin "
            "recuperar."
        ),
    },
    "por_reforzar": {
        "titulo": "El archivo todavía te necesita",
        "mensaje": (
            "Ya recuperaron parte de la historia. Con una nueva mirada a "
            "las evidencias pueden seguir reconstruyéndola."
        ),
        "sombra_estado": "sigue",
        "sombra_texto": (
            "La Sombra sigue en el archivo, pero ya le quitaron parte de "
            "sus alteraciones."
        ),
    },
}


def textos_nivel(nivel: str) -> dict:
    """Devuelve los textos de la pantalla final para un nivel."""
    try:
        return dict(TEXTOS_NIVEL[nivel])
    except KeyError:
        raise ValueError(f"Nivel desconocido: {nivel}") from None


def mision_a_reforzar(misiones: list[dict]) -> dict | None:
    """Devuelve la mision con menor porcentaje que aun no tiene sello."""
    pendientes = [
        mision for mision in misiones if not mision.get("sello")
    ]
    if not pendientes:
        return None

    elegida = min(
        pendientes,
        key=lambda mision: (
            mision["porcentaje"],
            mision["numero"],
        ),
    )
    return {
        "numero": elegida["numero"],
        "titulo": elegida["titulo"],
    }
