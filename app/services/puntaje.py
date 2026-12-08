"""Funciones puras de validacion y autocorreccion de respuestas."""

TIPOS_VALIDOS = ("texto", "orden", "lugar")


def _error(mensaje: str) -> ValueError:
    """Crea un ValueError con un mensaje en español."""
    return ValueError(mensaje)


def validar_contenido(
    tipo_respuesta,
    contenido,
    opciones,
    codigos_fuentes_mision,
    codigos_fuentes_existentes,
    es_mision_4,
) -> dict:
    """Valida y normaliza el contenido de una respuesta."""
    if tipo_respuesta not in TIPOS_VALIDOS:
        raise _error("El tipo de respuesta no es válido")

    if not isinstance(contenido, dict):
        raise _error("El contenido debe ser un objeto")

    if tipo_respuesta == "texto":
        texto = contenido.get("texto")
        if not isinstance(texto, str):
            raise _error("El campo 'texto' es obligatorio y debe ser texto")
        texto = texto.strip()
        if not texto:
            raise _error("El texto no puede estar vacío")
        if len(texto) > 5000:
            raise _error("El texto no puede superar los 5000 caracteres")

        if not es_mision_4:
            return {"texto": texto}

        evidencias = contenido.get("evidencias")
        if not isinstance(evidencias, list):
            raise _error(
                "La Misión 4 requiere una lista de evidencias"
            )
        if not 2 <= len(evidencias) <= 4:
            raise _error("Debes indicar entre 2 y 4 evidencias")

        normalizadas = []
        for evidencia in evidencias:
            if not isinstance(evidencia, str):
                raise _error("Cada evidencia debe ser un código de fuente")
            codigo = evidencia.strip().upper()
            if not codigo:
                raise _error("Cada evidencia debe ser un código de fuente")
            if codigo not in codigos_fuentes_existentes:
                raise _error(f"La fuente {codigo} no existe")
            normalizadas.append(codigo)

        if len(set(normalizadas)) != len(normalizadas):
            raise _error("Las evidencias deben ser distintas")

        return {"texto": texto, "evidencias": normalizadas}

    if tipo_respuesta == "orden":
        if not isinstance(opciones, list):
            raise _error("El reto no tiene opciones válidas")
        orden = contenido.get("orden")
        if not isinstance(orden, list):
            raise _error("El campo 'orden' debe ser una lista")
        if any(not isinstance(elemento, str) for elemento in orden):
            raise _error("El orden debe contener códigos de texto")
        if len(orden) != len(opciones) or sorted(orden) != sorted(opciones):
            raise _error(
                "El orden debe ser una permutación exacta de las opciones"
            )
        return {"orden": list(orden)}

    lugares = contenido.get("lugares")
    if not isinstance(lugares, dict):
        raise _error("El campo 'lugares' debe ser un objeto")

    codigos_mision = set(codigos_fuentes_mision)
    if set(lugares.keys()) != codigos_mision:
        raise _error(
            "Los lugares deben tener exactamente las fuentes de la misión"
        )

    if not isinstance(opciones, list):
        raise _error("El reto no tiene opciones válidas")
    ids_opciones = {
        opcion.get("id")
        for opcion in opciones
        if isinstance(opcion, dict)
    }
    for valor in lugares.values():
        if not isinstance(valor, str) or valor not in ids_opciones:
            raise _error("Uno de los lugares no es una opción válida")

    return {"lugares": dict(lugares)}


def autocorregir(tipo_respuesta, contenido, criterios) -> list[dict]:
    """Genera un item de calificacion por criterio, sin revelar la clave."""
    items = []

    if tipo_respuesta == "orden":
        orden = contenido.get("orden")
        if not isinstance(orden, list):
            raise _error("El contenido de orden no es válido")

        for criterio in criterios:
            clave = criterio.get("clave")
            if (
                not isinstance(clave, dict)
                or "fuente" not in clave
                or "posicion" not in clave
            ):
                raise _error("La clave del criterio de orden no es válida")
            fuente = clave["fuente"]
            posicion = clave["posicion"]
            if not isinstance(fuente, str) or not isinstance(
                posicion, int
            ) or isinstance(posicion, bool):
                raise _error("La clave del criterio de orden no es válida")

            try:
                posicion_real = orden.index(fuente) + 1
            except ValueError:
                posicion_real = None

            acierto = posicion_real == posicion
            items.append(
                {
                    "criterio_id": str(criterio.get("id")),
                    "puntos": int(criterio.get("puntos_max") or 0)
                    if acierto
                    else 0,
                    "retroalimentacion": (
                        "Correcto" if acierto else "Incorrecto"
                    ),
                }
            )
        return items

    if tipo_respuesta == "lugar":
        lugares = contenido.get("lugares")
        if not isinstance(lugares, dict):
            raise _error("El contenido de lugar no es válido")

        for criterio in criterios:
            clave = criterio.get("clave")
            if (
                not isinstance(clave, dict)
                or "fuente" not in clave
                or "lugar" not in clave
            ):
                raise _error("La clave del criterio de lugar no es válida")
            fuente = clave["fuente"]
            lugar = clave["lugar"]
            if not isinstance(fuente, str) or not isinstance(lugar, str):
                raise _error("La clave del criterio de lugar no es válida")

            acierto = lugares.get(fuente) == lugar
            items.append(
                {
                    "criterio_id": str(criterio.get("id")),
                    "puntos": int(criterio.get("puntos_max") or 0)
                    if acierto
                    else 0,
                    "retroalimentacion": (
                        "Correcto" if acierto else "Incorrecto"
                    ),
                }
            )
        return items

    raise _error("El tipo de respuesta no se puede autocorregir")


def es_autocorregible(criterios) -> bool:
    """Indica si todos los criterios de un reto son automaticos."""
    return bool(criterios) and all(
        criterio.get("califica") == "auto" for criterio in criterios
    )
