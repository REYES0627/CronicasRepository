"""Simulacion completa de clase con cuatro brigadas contra la base real.

Ejecutar con: uv run python scripts/simular_clase.py

Solo escribe sobre las brigadas PRUEBA-TMP-S1 a PRUEBA-TMP-S4, las misiones y
el estado del juego. Todo se restaura y se borra en un bloque finally.
"""

from __future__ import annotations

import math
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import get_db
from app.main import app

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, OSError, ValueError):
    pass

CODIGOS_FIJOS = {"PRUEBA-1", "PRUEBA-2", "PRUEBA-3", "PRUEBA-4"}
BRIGADAS = [
    ("Sim Solida", "PRUEBA-TMP-S1"),
    ("Sim Consolidacion", "PRUEBA-TMP-S2"),
    ("Sim Refuerzo", "PRUEBA-TMP-S3"),
    ("Sim Desempate", "PRUEBA-TMP-S4"),
]
INTEGRANTES = [
    {"nombre": "Coordinacion", "rol": "coordinador"},
    {"nombre": "Analisis", "rol": "analista"},
    {"nombre": "Cronica", "rol": "cronista"},
]
PUNTAJES = {
    "Sim Solida": {
        1: {1: [4, 3, 3], 2: [4, 3, 3], 3: [4, 3, 3]},
        2: {3: [6]},
        3: {1: [5, 5], 2: [5, 5], 3: [5, 5]},
        4: {1: [15, 10, 10, 15, 10]},
    },
    "Sim Consolidacion": {
        1: {1: [4, 3, 3], 2: [4, 3, 3], 3: [4, 3, 3]},
        2: {3: [3]},
        3: {1: [4, 4], 2: [4, 4], 3: [4, 4]},
        4: {1: [10, 8, 8, 8, 6]},
    },
    "Sim Refuerzo": {
        1: {1: [2, 1, 1], 2: [2, 1, 1], 3: [2, 1, 1]},
        2: {3: [2]},
        3: {1: [2, 2], 2: [2, 2], 3: [2, 2]},
        4: {1: [5, 3, 3, 2, 2]},
    },
    "Sim Desempate": {
        1: {1: [3, 2, 2], 2: [3, 2, 2], 3: [2, 2, 2]},
        2: {},
        3: {1: [2, 2], 2: [2, 2], 3: [2, 2]},
        4: {},
    },
}
RESULTADOS_MISIONES = {
    "Sim Solida": {
        "puntos": {1: 30, 2: 30, 3: 30, 4: 60},
        "estados": {
            1: "calificada",
            2: "calificada",
            3: "calificada",
            4: "calificada",
        },
        "sellos": {1: True, 2: True, 3: True, 4: True},
    },
    "Sim Consolidacion": {
        "puntos": {1: 30, 2: 27, 3: 24, 4: 40},
        "estados": {
            1: "calificada",
            2: "calificada",
            3: "calificada",
            4: "calificada",
        },
        "sellos": {1: True, 2: True, 3: True, 4: False},
    },
    "Sim Refuerzo": {
        "puntos": {1: 12, 2: 10, 3: 12, 4: 15},
        "estados": {
            1: "calificada",
            2: "calificada",
            3: "calificada",
            4: "calificada",
        },
        "sellos": {1: False, 2: False, 3: False, 4: False},
    },
    "Sim Desempate": {
        "puntos": {1: 20, 2: 15, 3: 12, 4: 0},
        "estados": {
            1: "calificada",
            2: "enviada",
            3: "calificada",
            4: "abierta",
        },
        "sellos": {1: False, 2: False, 3: False, 4: False},
    },
}
RESULTADOS_RANKING = {
    "Sim Solida": (1, 165, "solido"),
    "Sim Consolidacion": (2, 126, "consolidacion"),
    "Sim Refuerzo": (3, 47, "por_reforzar"),
    "Sim Desempate": (4, 47, "por_reforzar"),
}
RESULTADOS_BASE = {
    "Sim Solida": (150, 15),
    "Sim Consolidacion": (121, 5),
    "Sim Refuerzo": (49, -2),
    "Sim Desempate": (47, 0),
}

resultados: list[bool] = []


def informar(nombre: str, correcto: bool, detalle: str) -> None:
    """Imprime el estado de una comprobacion y lo registra."""
    estado = "OK" if correcto else "FALLO"
    resultados.append(bool(correcto))
    print(f"[{nombre}] {estado} — {detalle}")


def cuerpo(respuesta):
    """Devuelve el JSON de una respuesta o un diccionario vacio."""
    try:
        return respuesta.json()
    except Exception:
        return {}


def json_seguro(respuesta, ruta: str, estado: dict):
    """Guarda el JSON de una ruta publica o de brigada."""
    datos = cuerpo(respuesta)
    estado["seguridad"].append((ruta, datos))
    return datos


def detalle_error(respuesta) -> str:
    """Resume el error sin imprimir identificadores completos."""
    datos = cuerpo(respuesta)
    if isinstance(datos, dict) and "detail" in datos:
        return f"detail={datos['detail']!r}"
    return respuesta.text[:120]


def claves_en(dato, nombre: str, ruta: str = "raiz") -> list[str]:
    """Busca recursivamente una clave en un JSON."""
    encontradas = []
    if isinstance(dato, dict):
        for clave, valor in dato.items():
            if clave == nombre:
                encontradas.append(f"{ruta}.{clave}")
            encontradas.extend(
                claves_en(valor, nombre, f"{ruta}.{clave}")
            )
    elif isinstance(dato, list):
        for indice, valor in enumerate(dato):
            encontradas.extend(
                claves_en(valor, nombre, f"{ruta}[{indice}]")
            )
    return encontradas


def textos_en(dato) -> list[str]:
    """Recoge todos los textos de un JSON."""
    textos = []
    if isinstance(dato, str):
        textos.append(dato)
    elif isinstance(dato, dict):
        for valor in dato.values():
            textos.extend(textos_en(valor))
    elif isinstance(dato, list):
        for valor in dato:
            textos.extend(textos_en(valor))
    return textos


def cabecera(codigo: str) -> dict:
    """Cabecera de brigada."""
    return {"X-Codigo-Brigada": codigo}


def misiones_de(cliente, estado: dict, brigada: dict) -> dict:
    """Devuelve las misiones de una brigada por numero."""
    respuesta = cliente.get(
        "/api/misiones", headers=brigada["cabeceras"]
    )
    datos = json_seguro(
        respuesta, "/api/misiones", estado
    )
    return {
        mision["numero"]: mision
        for mision in datos.get("misiones", [])
    }


def pendientes_de(cliente, docente, estado: dict, brigada_id=None):
    """Devuelve la bandeja del docente, opcionalmente filtrada."""
    ruta = "/api/docente/pendientes"
    if brigada_id is not None:
        ruta += "?brigada_id=" + brigada_id
    respuesta = cliente.get(ruta, headers=docente)
    return cuerpo(respuesta)


def cargar_estado_inicial(estado: dict) -> bool:
    """Guarda misiones y juego originales y obtiene ids de misiones."""
    cliente = get_db()
    misiones = (
        cliente.table("misiones")
        .select("id, numero, activa")
        .order("numero")
        .execute()
        .data
        or []
    )
    estado["misiones_originales"] = {
        fila["numero"]: bool(fila["activa"]) for fila in misiones
    }
    estado["ids_misiones"] = {
        fila["numero"]: fila["id"] for fila in misiones
    }
    juego = (
        cliente.table("juego")
        .select("estado")
        .limit(1)
        .execute()
        .data
        or []
    )
    estado["juego_original"] = (
        juego[0].get("estado") if juego else None
    )
    return len(misiones) == 4


def crear_brigadas(cliente, docente, estado) -> bool:
    """Crea las cuatro brigadas de la simulacion."""
    for nombre, codigo in BRIGADAS:
        respuesta = cliente.post(
            "/api/docente/brigadas",
            headers=docente,
            json={
                "nombre": nombre,
                "codigo": codigo,
                "integrantes": INTEGRANTES,
            },
        )
        datos = cuerpo(respuesta)
        if respuesta.status_code != 201 or not datos.get("id"):
            informar(
                "prep:crear",
                False,
                f"{codigo} -> {respuesta.status_code},"
                f" {detalle_error(respuesta)}",
            )
            return False
        brigada = {
            "nombre": nombre,
            "codigo": codigo,
            "id": datos["id"],
            "cabeceras": cabecera(codigo),
        }
        estado["brigadas"].append(brigada)
        estado["ids_brigadas"].append(datos["id"])
        estado["por_id"][datos["id"]] = brigada
    informar(
        "prep:crear",
        len(estado["brigadas"]) == 4,
        f"brigadas={len(estado['brigadas'])}",
    )
    return True


def activar_misiones(cliente, docente, estado) -> bool:
    """Activa las cuatro misiones y, si hace falta, abre el juego."""
    errores = []
    for numero, mision_id in estado["ids_misiones"].items():
        respuesta = cliente.patch(
            f"/api/docente/misiones/{mision_id}",
            headers=docente,
            json={"activa": True},
        )
        if respuesta.status_code != 200:
            errores.append(
                f"mision {numero}: {respuesta.status_code}"
            )
    if estado["juego_original"] != "en_curso":
        respuesta = cliente.post(
            "/api/docente/cierre",
            headers=docente,
            json={"cerrado": False},
        )
        if respuesta.status_code != 200:
            errores.append(
                f"abrir juego: {respuesta.status_code}"
            )
    informar(
        "prep:misiones",
        not errores,
        f"errores={errores}",
    )
    return not errores


def comprobar_ingresos(cliente, estado) -> None:
    """Comprueba que las cuatro brigadas pueden entrar."""
    problemas = []
    for brigada in estado["brigadas"]:
        respuesta = cliente.post(
            "/api/ingreso", headers=brigada["cabeceras"]
        )
        if respuesta.status_code != 200:
            problemas.append(
                f"{brigada['codigo']}: {respuesta.status_code}"
            )
    informar(
        "prep:ingreso",
        not problemas,
        f"problemas={problemas}",
    )


def descubrir_retos(cliente, estado) -> None:
    """Obtiene retos, tipos, orden y evidencias de cada brigada."""
    problemas = []
    for brigada in estado["brigadas"]:
        detalles = {}
        for numero in (1, 2, 3, 4):
            respuesta = cliente.get(
                f"/api/misiones/{estado['ids_misiones'][numero]}",
                headers=brigada["cabeceras"],
            )
            datos = json_seguro(
                respuesta,
                f"/api/misiones/{numero}",
                estado,
            )
            retos = sorted(
                datos.get("retos", []),
                key=lambda reto: reto.get("orden") or 0,
            )
            detalles[numero] = {
                "retos": retos,
                "evidencias": datos.get(
                    "evidencias_disponibles", []
                ),
            }
            if respuesta.status_code != 200:
                problemas.append(
                    f"{brigada['codigo']} mision {numero}:"
                    f" {respuesta.status_code}"
                )
        if len(detalles.get(1, {}).get("retos", [])) != 3:
            problemas.append(f"{brigada['codigo']}: M1 retos")
        if len(detalles.get(2, {}).get("retos", [])) != 3:
            problemas.append(f"{brigada['codigo']}: M2 retos")
        if len(detalles.get(3, {}).get("retos", [])) != 3:
            problemas.append(f"{brigada['codigo']}: M3 retos")
        if len(detalles.get(4, {}).get("retos", [])) != 1:
            problemas.append(f"{brigada['codigo']}: M4 retos")
        brigada["detalles"] = detalles
    informar(
        "prep:retos",
        not problemas,
        f"problemas={problemas}",
    )


def texto_para(nombre: str, mision: int, orden: int) -> str:
    """Genera un texto de tres frases distinto por brigada y reto."""
    return (
        f"El equipo {nombre} analiza la misión {mision} y el reto "
        f"{orden}. La tarjeta consultada permite explicar el "
        "proceso histórico y el papel de sus actores. El grupo "
        "sustenta su interpretación con la información revisada."
    )


def enviar(
    cliente,
    estado,
    brigada,
    mision,
    reto,
    contenido,
    etiqueta,
) -> tuple[bool, dict]:
    """Envia una respuesta y registra el resultado."""
    respuesta = cliente.post(
        "/api/respuestas",
        headers=brigada["cabeceras"],
        json={"reto_id": reto["id"], "contenido": contenido},
    )
    datos = json_seguro(
        respuesta, "/api/respuestas", estado
    )
    correcto = respuesta.status_code == 201
    estado["envios"].append(correcto)
    if correcto:
        estado["respuestas"][
            (brigada["nombre"], mision, reto["orden"])
        ] = datos.get("id")
    else:
        print(
            f"  envio {etiqueta}: {respuesta.status_code},"
            f" {detalle_error(respuesta)}"
        )
    return correcto, datos


def enviar_respuestas(cliente, estado) -> None:
    """Envia todos los retos del escenario."""
    for brigada in estado["brigadas"]:
        nombre = brigada["nombre"]
        detalles = brigada["detalles"]
        for orden in (1, 2, 3):
            reto = detalles[1]["retos"][orden - 1]
            enviar(
                cliente,
                estado,
                brigada,
                1,
                reto,
                {"texto": texto_para(nombre, 1, orden)},
                f"{nombre} M1 r{orden}",
            )

        orden_reto = next(
            (
                reto
                for reto in detalles[2]["retos"]
                if reto["tipo_respuesta"] == "orden"
            ),
            None,
        )
        lugar_reto = next(
            (
                reto
                for reto in detalles[2]["retos"]
                if reto["tipo_respuesta"] == "lugar"
            ),
            None,
        )
        texto_reto = next(
            (
                reto
                for reto in detalles[2]["retos"]
                if reto["tipo_respuesta"] == "texto"
            ),
            None,
        )
        if orden_reto is None or lugar_reto is None or texto_reto is None:
            print("  M2 incompleta; no se envian sus retos")
            continue

        orden = (
            ["T-02", "T-01", "T-03"]
            if nombre == "Sim Refuerzo"
            else ["T-01", "T-02", "T-03"]
        )
        correcto, datos = enviar(
            cliente,
            estado,
            brigada,
            2,
            orden_reto,
            {"orden": orden},
            f"{nombre} M2 orden",
        )
        if correcto:
            estado["auto"][(nombre, "orden")] = datos

        if nombre in ("Sim Solida", "Sim Consolidacion"):
            lugares = {
                "T-01": "sierra_central",
                "T-02": "valle_mantaro",
                "T-03": "huamachuco",
            }
        elif nombre == "Sim Refuerzo":
            lugares = {
                "T-01": "valle_mantaro",
                "T-02": "sierra_central",
                "T-03": "huamachuco",
            }
        else:
            lugares = {
                "T-01": "huamachuco",
                "T-02": "sierra_central",
                "T-03": "valle_mantaro",
            }
        correcto, datos = enviar(
            cliente,
            estado,
            brigada,
            2,
            lugar_reto,
            {"lugares": lugares},
            f"{nombre} M2 lugar",
        )
        if correcto:
            estado["auto"][(nombre, "lugar")] = datos

        if nombre != "Sim Desempate":
            enviar(
                cliente,
                estado,
                brigada,
                2,
                texto_reto,
                {"texto": texto_para(nombre, 2, 3)},
                f"{nombre} M2 r3",
            )

        for orden in (1, 2, 3):
            reto = detalles[3]["retos"][orden - 1]
            enviar(
                cliente,
                estado,
                brigada,
                3,
                reto,
                {"texto": texto_para(nombre, 3, orden)},
                f"{nombre} M3 r{orden}",
            )

        if nombre != "Sim Desempate":
            reto = detalles[4]["retos"][0]
            evidencias = [
                evidencia["codigo"]
                for evidencia in detalles[4]["evidencias"][:2]
            ]
            if len(evidencias) < 2:
                print(
                    f"  {nombre}: no hay evidencias suficientes"
                )
                estado["envios"].append(False)
                continue
            enviar(
                cliente,
                estado,
                brigada,
                4,
                reto,
                {
                    "texto": texto_para(nombre, 4, 1),
                    "evidencias": evidencias,
                },
                f"{nombre} M4",
            )

    informar(
        "a",
        bool(estado["envios"])
        and all(estado["envios"])
        and len(estado["envios"]) == 38,
        f"envios={len(estado['envios'])},"
        f" fallos={estado['envios'].count(False)}",
    )


def comprobar_autocorregidas(estado) -> None:
    """Comprueba los puntos automaticos de orden y lugar."""
    esperados = {
        "Sim Solida": (15, 9),
        "Sim Consolidacion": (15, 9),
        "Sim Refuerzo": (5, 3),
        "Sim Desempate": (15, 0),
    }
    problemas = []
    for nombre, (puntos_orden, puntos_lugar) in esperados.items():
        orden = estado["auto"].get((nombre, "orden"), {})
        lugar = estado["auto"].get((nombre, "lugar"), {})
        if (
            orden.get("estado") != "calificada"
            or orden.get("puntos") != puntos_orden
        ):
            problemas.append(
                f"{nombre} orden="
                f"{orden.get('estado')}/{orden.get('puntos')}"
            )
        if (
            lugar.get("estado") != "calificada"
            or lugar.get("puntos") != puntos_lugar
        ):
            problemas.append(
                f"{nombre} lugar="
                f"{lugar.get('estado')}/{lugar.get('puntos')}"
            )
    informar("b", not problemas, f"problemas={problemas}")


def comprobar_pendientes(cliente, docente, estado) -> None:
    """Comprueba el total y los pendientes por brigada."""
    datos = pendientes_de(cliente, docente, estado)
    por_brigada = {}
    for brigada in estado["brigadas"]:
        filtro = pendientes_de(
            cliente, docente, estado, brigada["id"]
        )
        por_brigada[brigada["nombre"]] = filtro.get("total")
    esperado = {
        "Sim Solida": 8,
        "Sim Consolidacion": 8,
        "Sim Refuerzo": 8,
        "Sim Desempate": 6,
    }
    informar(
        "c",
        datos.get("total") == 30
        and por_brigada == esperado,
        f"total={datos.get('total')},"
        f" por_brigada={por_brigada}",
    )


def comprobar_aislamiento(cliente, docente, estado) -> None:
    """Comprueba que cada brigada solo ve sus respuestas."""
    brigada = next(
        b for b in estado["brigadas"] if b["nombre"] == "Sim Desempate"
    )
    respuesta = cliente.get(
        "/api/respuestas?mision=1",
        headers=brigada["cabeceras"],
    )
    datos = json_seguro(
        respuesta, "/api/respuestas", estado
    )
    respuestas = datos.get("respuestas", [])
    ordenes = sorted(
        fila.get("reto_orden") for fila in respuestas
    )
    informar(
        "d",
        respuesta.status_code == 200
        and len(respuestas) == 3
        and ordenes == [1, 2, 3],
        f"respuestas={len(respuestas)}, ordenes={ordenes}",
    )


def calificar_respuesta(
    cliente,
    docente,
    respuesta_id,
    puntos,
    estado_final="calificada",
    retro_texto=None,
):
    """Califica una respuesta con los puntos indicados."""
    detalle = cliente.get(
        f"/api/docente/respuestas/{respuesta_id}",
        headers=docente,
    )
    if detalle.status_code != 200:
        return False, f"detalle {detalle.status_code}"
    datos = cuerpo(detalle)
    criterios = [
        criterio
        for criterio in datos.get("criterios", [])
        if criterio.get("califica") == "docente"
    ]
    if len(criterios) != len(puntos):
        return (
            False,
            f"criterios={len(criterios)} puntos={len(puntos)}",
        )
    items = []
    for indice, criterio in enumerate(criterios):
        item = {
            "criterio_id": criterio["id"],
            "puntos": puntos[indice],
        }
        if indice == 0 and retro_texto:
            item["retroalimentacion"] = retro_texto
        items.append(item)
    respuesta = cliente.put(
        f"/api/docente/respuestas/{respuesta_id}/calificacion",
        headers=docente,
        json={"estado": estado_final, "items": items},
    )
    if respuesta.status_code != 200:
        return False, detalle_error(respuesta)
    return True, ""


def probar_correccion(cliente, docente, estado) -> None:
    """Caso especial de S3: por_corregir, reenvio y comprobaciones."""
    brigada = next(
        b for b in estado["brigadas"] if b["nombre"] == "Sim Refuerzo"
    )
    datos = pendientes_de(
        cliente, docente, estado, brigada["id"]
    )
    pendiente = next(
        (
            fila
            for fila in datos.get("pendientes", [])
            if fila.get("mision") == 1
            and fila.get("reto_orden") == 1
        ),
        None,
    )
    if pendiente is None:
        informar("e", False, "no se encontro la v1 pendiente de S3")
        return
    v1_id = pendiente["respuesta_id"]

    correcto, error = calificar_respuesta(
        cliente,
        docente,
        v1_id,
        [1, 1, 1],
        "por_corregir",
        "Corrige la justificación con una evidencia más clara.",
    )
    if not correcto:
        informar("e", False, f"por_corregir: {error}")
        return

    despues = pendientes_de(
        cliente, docente, estado, brigada["id"]
    )
    sigue = any(
        fila.get("respuesta_id") == v1_id
        for fila in despues.get("pendientes", [])
    )

    reto = brigada["detalles"][1]["retos"][0]
    reenvio = cliente.post(
        "/api/respuestas",
        headers=brigada["cabeceras"],
        json={
            "reto_id": reto["id"],
            "contenido": {
                "texto": (
                    "El equipo Sim Refuerzo presenta una nueva versión "
                    "de la misión 1, reto 1. La explicación se apoya en "
                    "la tarjeta y precisa el papel del actor. El grupo "
                    "corrige su respuesta anterior con una justificación "
                    "más clara."
                )
            },
        },
    )
    datos_reenvio = json_seguro(
        reenvio, "/api/respuestas", estado
    )
    reenvio_ok = reenvio.status_code == 201
    v2_id = datos_reenvio.get("id") if reenvio_ok else None

    versiones_respuesta = cliente.get(
        "/api/respuestas?mision=1",
        headers=brigada["cabeceras"],
    )
    versiones = json_seguro(
        versiones_respuesta, "/api/respuestas", estado
    ).get("respuestas", [])
    v1 = next(
        (fila for fila in versiones if fila.get("id") == v1_id),
        {},
    )
    v2 = next(
        (fila for fila in versiones if fila.get("id") == v2_id),
        {},
    )

    misiones = misiones_de(cliente, estado, brigada)
    mision_uno = misiones.get(1, {})

    informar(
        "e",
        not sigue
        and reenvio_ok
        and datos_reenvio.get("version") == 2
        and datos_reenvio.get("estado") == "pendiente"
        and v1.get("es_vigente") is True
        and v1.get("puntos") == 3
        and v2.get("estado") == "pendiente"
        and v2.get("es_vigente") is False
        and mision_uno.get("puntos") == 3
        and mision_uno.get("retos_por_corregir") == 0,
        f"sale_bandeja={not sigue}, reenvio={reenvio.status_code},"
        f" version={datos_reenvio.get('version')},"
        f" v1_vigente={v1.get('es_vigente')},"
        f" v1_puntos={v1.get('puntos')},"
        f" v2_estado={v2.get('estado')!r},"
        f" v2_vigente={v2.get('es_vigente')},"
        f" m1_puntos={mision_uno.get('puntos')},"
        f" m1_corregir={mision_uno.get('retos_por_corregir')}",
    )


def calificar_pendientes(cliente, docente, estado) -> None:
    """Califica todas las respuestas pendientes con la tabla fija."""
    procesadas = set()
    calificadas = 0
    problemas = []
    while True:
        datos = pendientes_de(cliente, docente, estado)
        pendientes = datos.get("pendientes", [])
        if not pendientes:
            break
        pendiente = next(
            (
                fila
                for fila in pendientes
                if fila.get("respuesta_id") not in procesadas
            ),
            None,
        )
        if pendiente is None:
            problemas.append("quedan pendientes sin procesar")
            break
        procesadas.add(pendiente["respuesta_id"])
        brigada = estado["por_id"].get(
            pendiente.get("brigada_id")
        )
        if brigada is None:
            problemas.append("brigada inesperada")
            continue
        nombre = brigada["nombre"]
        mision = pendiente.get("mision")
        orden = pendiente.get("reto_orden")
        puntos = (
            PUNTAJES.get(nombre, {})
            .get(mision, {})
            .get(orden)
        )
        if puntos is None:
            problemas.append(
                f"respuesta inesperada {nombre} M{mision} r{orden}"
            )
            continue
        ok, error = calificar_respuesta(
            cliente,
            docente,
            pendiente["respuesta_id"],
            puntos,
            "calificada",
            "Revisa la evidencia citada." if orden % 2 == 1 else None,
        )
        if ok:
            calificadas += 1
        else:
            problemas.append(
                f"{nombre} M{mision} r{orden}: {error}"
            )

    final = pendientes_de(cliente, docente, estado)
    esperadas = 30
    informar(
        "f",
        not problemas
        and calificadas == esperadas
        and final.get("total") == 0,
        f"calificadas={calificadas}, esperadas={esperadas},"
        f" pendientes_final={final.get('total')},"
        f" problemas={problemas}",
    )


def crear_ajustes(cliente, docente, estado) -> None:
    """Crea los ajustes del escenario."""
    por_nombre = {
        brigada["nombre"]: brigada for brigada in estado["brigadas"]
    }
    ajustes = [
        ("Sim Solida", "desafio", 5, "Desafío bien sustentado"),
        ("Sim Solida", "desafio", 5, "Segundo desafío"),
        ("Sim Solida", "archivo", 5, "Aporte al archivo"),
        ("Sim Consolidacion", "desafio", 5, "Desafío del equipo"),
        ("Sim Refuerzo", "otro", -2, "descuento de simulación"),
    ]
    problemas = []
    for nombre, tipo, puntos, motivo in ajustes:
        brigada = por_nombre[nombre]
        respuesta = cliente.post(
            "/api/docente/ajustes",
            headers=docente,
            json={
                "brigada_id": brigada["id"],
                "tipo": tipo,
                "puntos": puntos,
                "motivo": motivo,
            },
        )
        if respuesta.status_code != 201:
            problemas.append(
                f"{nombre} {tipo}: {respuesta.status_code}"
            )
    informar("g.0", not problemas, f"problemas={problemas}")


def comprobar_misiones(cliente, estado) -> None:
    """Comprueba puntos, estados y sellos de cada brigada."""
    for indice, brigada in enumerate(estado["brigadas"], start=1):
        nombre = brigada["nombre"]
        misiones = misiones_de(cliente, estado, brigada)
        esperado = RESULTADOS_MISIONES[nombre]
        problemas = []
        for numero in (1, 2, 3, 4):
            mision = misiones.get(numero, {})
            if mision.get("puntos") != esperado["puntos"][numero]:
                problemas.append(
                    f"M{numero} puntos={mision.get('puntos')}"
                )
            if mision.get("estado") != esperado["estados"][numero]:
                problemas.append(
                    f"M{numero} estado={mision.get('estado')!r}"
                )
            if mision.get("sello") is not esperado["sellos"][numero]:
                problemas.append(
                    f"M{numero} sello={mision.get('sello')}"
                )
        informar(
            f"g.{indice}",
            not problemas,
            f"{nombre}: problemas={problemas}",
        )


def comprobar_ranking(cliente, estado) -> dict:
    """Comprueba el ranking publico y lo compara con las vistas."""
    respuesta = cliente.get("/api/ranking")
    datos = json_seguro(respuesta, "/api/ranking", estado)
    filas = {
        fila.get("nombre"): fila
        for fila in datos.get("brigadas", [])
    }
    problemas = []
    for nombre, (posicion, total, nivel) in RESULTADOS_RANKING.items():
        fila = filas.get(nombre, {})
        if (
            fila.get("posicion") != posicion
            or fila.get("total") != total
            or fila.get("nivel") != nivel
        ):
            problemas.append(
                f"{nombre}={fila.get('posicion')}/"
                f"{fila.get('total')}/{fila.get('nivel')}"
            )
    prueba_ok = True
    for fila in datos.get("brigadas", []):
        if fila.get("nombre") in (
            "Archivistas",
            "Cronistas",
            "Intérpretes",
            "Reconstruccionistas",
        ):
            if fila.get("total") != 0 or fila.get("posicion") != 5:
                prueba_ok = False
    informar(
        "g.5",
        respuesta.status_code == 200
        and not problemas
        and prueba_ok
        and datos.get("juego_cerrado") is False,
        f"problemas={problemas}, prueba_ok={prueba_ok},"
        f" juego_cerrado={datos.get('juego_cerrado')}",
    )

    base = get_db()
    ids = [brigada["id"] for brigada in estado["brigadas"]]
    try:
        vistas = (
            base.table("v_ranking")
            .select(
                "brigada_id, nombre, total, nivel, posicion"
            )
            .in_("brigada_id", ids)
            .execute()
            .data
            or []
        )
        puntajes = (
            base.table("v_puntaje_mision")
            .select("brigada_id, numero, porcentaje")
            .in_("brigada_id", ids)
            .execute()
            .data
            or []
        )
    except Exception as error:  # noqa: BLE001
        informar(
            "g.6",
            False,
            f"error de lectura en vistas: {type(error).__name__}",
        )
        return datos

    vista_por_id = {
        fila["brigada_id"]: fila for fila in vistas
    }
    porcentajes = {}
    for fila in puntajes:
        porcentajes.setdefault(fila["brigada_id"], {})[
            fila["numero"]
        ] = fila["porcentaje"]
    problemas_vistas = []
    for brigada in estado["brigadas"]:
        fila_api = filas.get(brigada["nombre"], {})
        fila_vista = vista_por_id.get(brigada["id"], {})
        if (
            fila_api.get("total") != fila_vista.get("total")
            or fila_api.get("nivel") != fila_vista.get("nivel")
            or fila_api.get("posicion")
            != fila_vista.get("posicion")
        ):
            problemas_vistas.append(
                f"{brigada['nombre']}: total/nivel/posicion"
            )
        avance_api = {
            mision.get("numero"): mision.get("porcentaje")
            for mision in fila_api.get("avance", [])
        }
        avance_vista = porcentajes.get(brigada["id"], {})
        if avance_api != avance_vista:
            problemas_vistas.append(
                f"{brigada['nombre']}: avance={avance_api}"
                f" vista={avance_vista}"
            )
    informar(
        "g.6",
        not problemas_vistas,
        f"problemas={problemas_vistas}",
    )
    return datos


def comprobar_resultados(cliente, docente) -> None:
    """Comprueba bases, ajustes y conteo de resultados."""
    respuesta = cliente.get(
        "/api/docente/resultados", headers=docente
    )
    datos = cuerpo(respuesta)
    filas = {
        fila.get("nombre"): fila
        for fila in datos.get("brigadas", [])
    }
    problemas = []
    for nombre, (base, ajustes) in RESULTADOS_BASE.items():
        fila = filas.get(nombre, {})
        if (
            fila.get("puntos_base") != base
            or fila.get("puntos_ajustes") != ajustes
        ):
            problemas.append(
                f"{nombre}={fila.get('puntos_base')}/"
                f"{fila.get('puntos_ajustes')}"
            )
    conteo = datos.get("conteo_niveles", {})
    conteo_ok = (
        conteo.get("solido") == 1
        and conteo.get("consolidacion") == 1
        and conteo.get("por_reforzar") == 6
        and sum(conteo.values()) == 8
    )
    informar(
        "g.7",
        respuesta.status_code == 200
        and not problemas
        and conteo_ok,
        f"problemas={problemas}, conteo={conteo}",
    )


def comprobar_cierre(cliente, docente, estado) -> None:
    """Cierra el juego, revisa finales, recalifica y reabre."""
    cierre = cliente.post(
        "/api/docente/cierre",
        headers=docente,
        json={"cerrado": True},
    )
    datos_cierre = cuerpo(cierre)
    ranking = cliente.get("/api/ranking")
    datos_ranking = json_seguro(
        ranking, "/api/ranking", estado
    )
    brigada_s4 = next(
        b for b in estado["brigadas"] if b["nombre"] == "Sim Desempate"
    )
    reto_m4 = brigada_s4["detalles"][4]["retos"][0]
    evidencias = [
        evidencia["codigo"]
        for evidencia in brigada_s4["detalles"][4]["evidencias"][:2]
    ]
    envio_cerrado = cliente.post(
        "/api/respuestas",
        headers=brigada_s4["cabeceras"],
        json={
            "reto_id": reto_m4["id"],
            "contenido": {
                "texto": "Envío con el juego cerrado para comprobar el bloqueo.",
                "evidencias": evidencias,
            },
        },
    )
    datos_cerrado = json_seguro(
        envio_cerrado, "/api/respuestas", estado
    )
    informar(
        "h.0",
        cierre.status_code == 200
        and datos_cierre.get("estado") == "cerrado"
        and datos_ranking.get("juego_cerrado") is True
        and envio_cerrado.status_code == 403
        and datos_cerrado.get("detail") == "El juego está cerrado",
        f"cierre={cierre.status_code},"
        f" estado={datos_cierre.get('estado')!r},"
        f" ranking_cerrado={datos_ranking.get('juego_cerrado')},"
        f" envio={envio_cerrado.status_code},"
        f" {detalle_error(envio_cerrado)}",
    )

    esperados = {
        "Sim Solida": (
            "solido",
            "¡Archivo restaurado!",
            "desaparece",
            None,
        ),
        "Sim Consolidacion": (
            "consolidacion",
            "Casi lo logras",
            "se_debilita",
            4,
        ),
        "Sim Refuerzo": (
            "por_reforzar",
            "El archivo todavía te necesita",
            "sigue",
            4,
        ),
        "Sim Desempate": (
            "por_reforzar",
            "El archivo todavía te necesita",
            "sigue",
            4,
        ),
    }
    for indice, brigada in enumerate(estado["brigadas"], start=1):
        respuesta = cliente.get(
            "/api/final", headers=brigada["cabeceras"]
        )
        datos = json_seguro(respuesta, "/api/final", estado)
        nombre = brigada["nombre"]
        nivel, titulo, sombra, reforzar = esperados[nombre]
        misiones = datos.get("misiones", [])
        numeros = [mision.get("numero") for mision in misiones]
        mision_reforzar = datos.get("mision_a_reforzar")
        numero_reforzar = (
            mision_reforzar.get("numero")
            if isinstance(mision_reforzar, dict)
            else None
        )
        textos = textos_en(datos)
        sin_perdiste = not any(
            "perdiste" in texto.lower() for texto in textos
        )
        informar(
            f"h.{indice}",
            respuesta.status_code == 200
            and datos.get("nivel") == nivel
            and datos.get("titulo") == titulo
            and datos.get("sombra_estado") == sombra
            and numero_reforzar == reforzar
            and numeros == [1, 2, 3, 4]
            and bool(datos.get("mensaje_cierre"))
            and bool(datos.get("nota_nivel"))
            and sin_perdiste,
            f"{nombre}: nivel={datos.get('nivel')},"
            f" titulo={datos.get('titulo')!r},"
            f" sombra={datos.get('sombra_estado')!r},"
            f" reforzar={numero_reforzar},"
            f" misiones={numeros},"
            f" sin_perdiste={sin_perdiste}",
        )

    relacion_s2 = estado["respuestas"].get(
        ("Sim Consolidacion", 2, 3)
    )
    if relacion_s2 is None:
        informar(
            "h.5",
            False,
            "no se encontro la respuesta de relacion de S2",
        )
    else:
        detalle = cliente.get(
            f"/api/docente/respuestas/{relacion_s2}",
            headers=docente,
        )
        criterios = [
            criterio
            for criterio in cuerpo(detalle).get("criterios", [])
            if criterio.get("califica") == "docente"
        ]
        if not criterios:
            informar(
                "h.5",
                False,
                "la respuesta de relacion no tiene criterio docente",
            )
        else:
            recalificacion = cliente.put(
                f"/api/docente/respuestas/{relacion_s2}/calificacion",
                headers=docente,
                json={
                    "estado": "calificada",
                    "items": [
                        {
                            "criterio_id": criterios[0]["id"],
                            "puntos": 3,
                        }
                    ],
                },
            )
            informar(
                "h.5",
                recalificacion.status_code == 200,
                f"recalificar con juego cerrado ->"
                f" {recalificacion.status_code}"
                + (
                    f", {detalle_error(recalificacion)}"
                    if recalificacion.status_code != 200
                    else ""
                ),
            )

    reapertura = cliente.post(
        "/api/docente/cierre",
        headers=docente,
        json={"cerrado": False},
    )
    datos_reapertura = cuerpo(reapertura)
    final_s1 = cliente.get(
        "/api/final",
        headers=next(
            b["cabeceras"]
            for b in estado["brigadas"]
            if b["nombre"] == "Sim Solida"
        ),
    )
    datos_final = json_seguro(
        final_s1, "/api/final", estado
    )
    informar(
        "h.6",
        reapertura.status_code == 200
        and datos_reapertura.get("estado") == "en_curso"
        and final_s1.status_code == 403
        and datos_final.get("detail")
        == "El juego aún no ha terminado",
        f"reapertura={reapertura.status_code},"
        f" estado={datos_reapertura.get('estado')!r},"
        f" final_S1={final_s1.status_code},"
        f" {detalle_error(final_s1)}",
    )


def comprobar_seguridad(estado) -> None:
    """Busca claves privadas en las respuestas publicas y de brigada."""
    problemas_clave = []
    problemas_ficticia = []
    problemas_ranking = []
    for ruta, datos in estado["seguridad"]:
        problemas_clave.extend(claves_en(datos, "clave"))
        problemas_ficticia.extend(
            claves_en(datos, "es_ficticia")
        )
        if ruta == "/api/ranking":
            for nombre in ("id", "brigada_id", "codigo"):
                problemas_ranking.extend(
                    claves_en(datos, nombre)
                )
    informar(
        "i",
        not problemas_clave
        and not problemas_ficticia
        and not problemas_ranking,
        f"json_revisados={len(estado['seguridad'])},"
        f" clave={len(problemas_clave)},"
        f" es_ficticia={len(problemas_ficticia)},"
        f" ranking_privado={len(problemas_ranking)}",
    )


def comprobar_carga(estado) -> None:
    """Ejecuta la carga ligera con ocho hilos."""
    codigos = [brigada["codigo"] for brigada in estado["brigadas"]]

    def tarea(indice: int):
        tipo = indice % 3
        codigo = codigos[indice % len(codigos)]
        inicio = time.perf_counter()
        try:
            cliente = TestClient(
                app, raise_server_exceptions=False
            )
            if tipo == 0:
                respuesta = cliente.get("/api/ranking")
            elif tipo == 1:
                respuesta = cliente.get(
                    "/api/misiones",
                    headers=cabecera(codigo),
                )
            else:
                respuesta = cliente.get(
                    "/api/respuestas?mision=1",
                    headers=cabecera(codigo),
                )
            correcto = respuesta.status_code == 200
        except Exception:  # noqa: BLE001
            correcto = False
        latencia = (time.perf_counter() - inicio) * 1000
        return correcto, latencia

    total_consultas = 160
    inicio = time.perf_counter()
    errores = 0
    latencias = []
    with ThreadPoolExecutor(max_workers=8) as ejecutor:
        futuros = [
            ejecutor.submit(tarea, indice)
            for indice in range(total_consultas)
        ]
        for futuro in as_completed(futuros):
            correcto, latencia = futuro.result()
            latencias.append(latencia)
            if not correcto:
                errores += 1
    transcurrido = time.perf_counter() - inicio
    latencias.sort()
    mediana = statistics.median(latencias)
    indice_p95 = max(
        0, math.ceil(0.95 * len(latencias)) - 1
    )
    p95 = latencias[indice_p95]
    maximo = latencias[-1]
    qps = total_consultas / transcurrido if transcurrido else 0
    print(
        f"  Carga: consultas={total_consultas},"
        f" tiempo={transcurrido:.2f} s,"
        f" qps={qps:.2f},"
        f" mediana={mediana:.1f} ms,"
        f" p95={p95:.1f} ms,"
        f" maximo={maximo:.1f} ms"
    )
    if p95 > 2000:
        print(
            "  AVISO: el p95 supera 2000 ms; revisa la latencia"
            " del entorno antes de la clase."
        )
    informar(
        "j",
        errores == 0,
        f"consultas={total_consultas}, errores={errores},"
        f" qps={qps:.2f}, p95={p95:.1f} ms",
    )


def limpiar(estado) -> None:
    """Restaura misiones y juego, borra brigadas y verifica."""
    base = get_db()
    errores_misiones = []
    for numero, activa in estado["misiones_originales"].items():
        mision_id = estado["ids_misiones"].get(numero)
        if mision_id is None:
            errores_misiones.append(f"mision {numero}: sin id")
            continue
        for intento in range(3):
            try:
                base.table("misiones").update(
                    {"activa": activa}
                ).eq("id", mision_id).execute()
                break
            except Exception as error:  # noqa: BLE001
                if intento == 2:
                    errores_misiones.append(
                        f"mision {numero}: {type(error).__name__}"
                    )
                else:
                    time.sleep(0.5)

    errores_juego = []
    if estado["juego_original"] is not None:
        for intento in range(3):
            try:
                base.rpc(
                    "cerrar_juego",
                    {
                        "p_cerrado": estado["juego_original"]
                        == "cerrado"
                    },
                ).execute()
                errores_juego = []
                break
            except Exception as error:  # noqa: BLE001
                errores_juego = [type(error).__name__]
                if intento < 2:
                    time.sleep(0.5)

    errores_borrado = []
    for brigada_id in estado["ids_brigadas"]:
        for intento in range(3):
            try:
                base.table("brigadas").delete().eq(
                    "id", brigada_id
                ).execute()
                break
            except Exception as error:  # noqa: BLE001
                if intento == 2:
                    errores_borrado.append(
                        f"brigada: {type(error).__name__}"
                    )
                else:
                    time.sleep(0.5)

    misiones_actuales = (
        base.table("misiones")
        .select("numero, activa")
        .order("numero")
        .execute()
        .data
        or []
    )
    actual_misiones = {
        fila["numero"]: bool(fila["activa"])
        for fila in misiones_actuales
    }
    juego = (
        base.table("juego")
        .select("estado")
        .limit(1)
        .execute()
        .data
        or []
    )
    actual_juego = juego[0].get("estado") if juego else None

    brigadas = (
        base.table("brigadas")
        .select("id, codigo")
        .execute()
        .data
        or []
    )
    ids = {fila["id"] for fila in brigadas}
    fuera = sorted(
        fila["codigo"]
        for fila in brigadas
        if fila["codigo"] not in CODIGOS_FIJOS
    )
    restantes = [
        brigada["codigo"]
        for brigada in estado["brigadas"]
        if brigada["id"] in ids
    ]
    respuestas = (
        base.table("respuestas").select("id").execute().data
        or []
    )
    calificaciones = (
        base.table("calificaciones").select("id").execute().data
        or []
    )
    ajustes = (
        base.table("ajustes").select("id").execute().data
        or []
    )

    informar(
        "k.1",
        not errores_misiones
        and actual_misiones == estado["misiones_originales"],
        f"misiones={actual_misiones},"
        f" originales={estado['misiones_originales']},"
        f" errores={errores_misiones}",
    )
    informar(
        "k.2",
        not errores_juego
        and actual_juego == estado["juego_original"],
        f"juego={actual_juego},"
        f" original={estado['juego_original']},"
        f" errores={errores_juego}",
    )
    informar(
        "k.3",
        not errores_borrado and not fuera and not restantes,
        f"fuera={fuera}, restantes={restantes},"
        f" errores={errores_borrado}",
    )
    informar(
        "k.4",
        len(respuestas) == 0
        and len(calificaciones) == 0
        and len(ajustes) == 0,
        f"respuestas={len(respuestas)},"
        f" calificaciones={len(calificaciones)},"
        f" ajustes={len(ajustes)}",
    )


def main() -> int:
    inicio = time.perf_counter()
    print("Simulacion de clase con cuatro brigadas")
    print("-" * 60)

    docente = {
        "X-Clave-Docente": get_settings().docente_clave
    }
    cliente = TestClient(app, raise_server_exceptions=False)
    estado = {
        "misiones_originales": {},
        "ids_misiones": {},
        "juego_original": None,
        "brigadas": [],
        "ids_brigadas": [],
        "por_id": {},
        "respuestas": {},
        "auto": {},
        "envios": [],
        "seguridad": [],
    }

    try:
        if not cargar_estado_inicial(estado):
            raise RuntimeError("no se leyeron las cuatro misiones")
        if not crear_brigadas(cliente, docente, estado):
            raise RuntimeError("no se crearon las brigadas")
        if not activar_misiones(cliente, docente, estado):
            raise RuntimeError("no se activaron las misiones")
        comprobar_ingresos(cliente, estado)
        descubrir_retos(cliente, estado)
        enviar_respuestas(cliente, estado)
        comprobar_autocorregidas(estado)
        comprobar_pendientes(cliente, docente, estado)
        comprobar_aislamiento(cliente, docente, estado)
        probar_correccion(cliente, docente, estado)
        calificar_pendientes(cliente, docente, estado)
        crear_ajustes(cliente, docente, estado)
        comprobar_misiones(cliente, estado)
        comprobar_ranking(cliente, estado)
        comprobar_resultados(cliente, docente)
        comprobar_cierre(cliente, docente, estado)
        comprobar_seguridad(estado)
        comprobar_carga(estado)
    except Exception as error:  # noqa: BLE001
        informar(
            "simulacion",
            False,
            f"error inesperado: {type(error).__name__}: {error}",
        )
    finally:
        try:
            limpiar(estado)
        except Exception as error:  # noqa: BLE001
            informar(
                "k",
                False,
                f"error inesperado durante la limpieza:"
                f" {type(error).__name__}: {error}",
            )

    correctas = sum(1 for resultado in resultados if resultado)
    total = len(resultados)
    print("-" * 60)
    print(f"Resumen: {correctas} de {total} comprobaciones correctas.")
    print(f"Tiempo total: {time.perf_counter() - inicio:.2f} s")
    return 0 if correctas == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
