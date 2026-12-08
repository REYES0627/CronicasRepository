"""Validacion pura de calificaciones del docente."""

ESTADOS_VALIDOS = ("calificada", "por_corregir")


def validar_calificacion(criterios, items, estado) -> list[dict]:
    """Valida los items de calificacion y los devuelve normalizados."""
    if estado not in ESTADOS_VALIDOS:
        raise ValueError("El estado de la calificación no es válido")

    if not isinstance(criterios, list) or not isinstance(items, list):
        raise ValueError("Los criterios y los items deben ser listas")

    criterios_por_id = {
        str(criterio.get("id")): criterio for criterio in criterios
    }

    vistos = set()
    items_por_id = {}
    for item in items:
        criterio_id = str(item.get("criterio_id"))
        if criterio_id in vistos:
            raise ValueError(
                "Hay criterios repetidos en la calificación"
            )
        vistos.add(criterio_id)

        criterio = criterios_por_id.get(criterio_id)
        if criterio is None:
            raise ValueError(
                "Uno de los criterios no pertenece al reto"
            )
        if criterio.get("califica") != "docente":
            raise ValueError(
                "Los criterios automáticos no se pueden calificar a mano"
            )

        items_por_id[criterio_id] = item

    criterios_docente = [
        criterio
        for criterio in criterios
        if criterio.get("califica") == "docente"
    ]
    faltantes = [
        criterio
        for criterio in criterios_docente
        if str(criterio.get("id")) not in vistos
    ]
    if faltantes:
        raise ValueError(
            f"Faltan {len(faltantes)} criterios de docente por calificar"
        )

    normalizados = []
    for criterio in criterios_docente:
        criterio_id = str(criterio.get("id"))
        item = items_por_id[criterio_id]
        puntos = item.get("puntos")

        if (
            not isinstance(puntos, int)
            or isinstance(puntos, bool)
            or puntos < 0
        ):
            raise ValueError("Los puntos deben ser un entero no negativo")

        puntos_max = int(criterio.get("puntos_max") or 0)
        if puntos > puntos_max:
            raise ValueError(
                f'Los puntos de "{criterio.get("descripcion")}" '
                f"superan su máximo ({puntos_max})"
            )

        retroalimentacion = item.get("retroalimentacion")
        if retroalimentacion is not None and not isinstance(
            retroalimentacion, str
        ):
            raise ValueError("La retroalimentación debe ser texto")
        if isinstance(retroalimentacion, str):
            retroalimentacion = retroalimentacion.strip() or None

        normalizados.append(
            {
                "criterio_id": criterio_id,
                "puntos": puntos,
                "retroalimentacion": retroalimentacion,
            }
        )

    if (
        estado == "por_corregir"
        and criterios_docente
        and not any(
            item["retroalimentacion"] for item in normalizados
        )
    ):
        raise ValueError(
            "Para pedir una corrección escribe al menos una "
            "retroalimentación"
        )

    return normalizados
