"""Pruebas de respuestas: unitarias y de extremo a extremo.

Ejecutar con: uv run python scripts/probar_respuestas.py

Las pruebas de extremo a extremo crean solo las brigadas PRUEBA-TMP-R1 y
PRUEBA-TMP-R2, activan misiones y cierran el juego temporalmente. Todo se
restaura y se borra en un bloque finally.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from uuid import uuid4

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import get_db
from app.main import app
from app.services.puntaje import (
    autocorregir,
    es_autocorregible,
    validar_contenido,
)

CODIGOS_FIJOS = {"PRUEBA-1", "PRUEBA-2", "PRUEBA-3", "PRUEBA-4"}
CODIGO_R1 = "PRUEBA-TMP-R1"
CODIGO_R2 = "PRUEBA-TMP-R2"

resultados: list[bool] = []


def informar(nombre: str, correcto: bool, detalle: str) -> None:
    """Imprime el estado de una comprobacion y lo registra para el resumen."""
    estado = "OK" if correcto else "FALLO"
    resultados.append(bool(correcto))
    print(f"[{nombre}] {estado} — {detalle}")


def cuerpo(respuesta):
    """Devuelve el JSON de una respuesta o un diccionario vacio."""
    try:
        return respuesta.json()
    except Exception:
        return {}


def json_de(respuesta, estado: dict):
    """Devuelve el JSON y lo guarda para la revision de seguridad."""
    datos = cuerpo(respuesta)
    estado["respuestas_json"].append(datos)
    return datos


def detalle_error(respuesta) -> str:
    """Resume el detalle de una respuesta sin imprimir datos sensibles."""
    datos = cuerpo(respuesta)
    if isinstance(datos, dict) and "detail" in datos:
        return f"detail={datos['detail']!r}"
    return respuesta.text[:120]


def rutas_de_clave(dato, nombre: str, ruta: str = "raiz") -> list[str]:
    """Busca recursivamente una clave en un JSON y devuelve sus rutas."""
    encontradas = []
    if isinstance(dato, dict):
        for clave, valor in dato.items():
            if clave == nombre:
                encontradas.append(f"{ruta}.{clave}")
            encontradas.extend(
                rutas_de_clave(valor, nombre, f"{ruta}.{clave}")
            )
    elif isinstance(dato, list):
        for indice, valor in enumerate(dato):
            encontradas.extend(
                rutas_de_clave(valor, nombre, f"{ruta}[{indice}]")
            )
    return encontradas


def lanza_value_error(funcion) -> bool:
    """Indica si la funcion lanza ValueError."""
    try:
        funcion()
    except ValueError:
        return True
    return False


def ejecutar_seguro(nombre: str, funcion, *argumentos) -> None:
    """Ejecuta una comprobacion y reporta excepciones inesperadas."""
    try:
        funcion(*argumentos)
    except Exception as error:
        informar(
            nombre,
            False,
            f"error inesperado: {type(error).__name__}: {error}",
        )


def fijar_mision(cliente, cabeceras, mision_id, activa):
    """Activa o cierra una mision con el PATCH del docente."""
    return cliente.patch(
        f"/api/docente/misiones/{mision_id}",
        headers=cabeceras,
        json={"activa": activa},
    )


def crear_brigada(cliente, cabeceras, estado, codigo, nombre):
    """Crea una brigada de prueba y guarda su id para la limpieza."""
    respuesta = cliente.post(
        "/api/docente/brigadas",
        headers=cabeceras,
        json={"nombre": nombre, "codigo": codigo},
    )
    datos = json_de(respuesta, estado)
    if respuesta.status_code == 201 and datos.get("id"):
        estado["ids_brigadas"].append(datos["id"])
        return datos["id"]
    return None


def cargar_estado_inicial(estado: dict) -> None:
    """Guarda el estado original de misiones y juego."""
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


def preparar(cliente, cabeceras_docente, estado) -> None:
    """Activa misiones, crea brigadas y obtiene retos y criterios."""
    for numero, activa in ((1, True), (2, True), (3, False), (4, True)):
        fijar_mision(
            cliente,
            cabeceras_docente,
            estado["ids_misiones"][numero],
            activa,
        )

    estado["id_r1"] = crear_brigada(
        cliente,
        cabeceras_docente,
        estado,
        CODIGO_R1,
        "Prueba Respuestas R1",
    )
    estado["id_r2"] = crear_brigada(
        cliente,
        cabeceras_docente,
        estado,
        CODIGO_R2,
        "Prueba Respuestas R2",
    )

    estado["cabeceras_r1"] = {"X-Codigo-Brigada": CODIGO_R1}
    estado["cabeceras_r2"] = {"X-Codigo-Brigada": CODIGO_R2}

    detalles = {}
    for numero in (1, 2, 4):
        respuesta = cliente.get(
            f"/api/misiones/{estado['ids_misiones'][numero]}",
            headers=estado["cabeceras_r1"],
        )
        detalles[numero] = json_de(respuesta, estado)
    estado["detalles"] = detalles

    retos_m1 = sorted(
        detalles.get(1, {}).get("retos", []),
        key=lambda reto: reto.get("orden", 0),
    )
    if retos_m1:
        estado["retos"]["m1"] = retos_m1[0]
        estado["criterios_m1"] = retos_m1[0].get("criterios", [])

    for reto in detalles.get(2, {}).get("retos", []):
        tipo = reto.get("tipo_respuesta")
        if tipo == "orden":
            estado["retos"]["m2_orden"] = reto
        elif tipo == "lugar":
            estado["retos"]["m2_lugar"] = reto
        elif tipo == "texto":
            estado["retos"]["m2_texto"] = reto

    retos_m4 = detalles.get(4, {}).get("retos", [])
    if retos_m4:
        estado["retos"]["m4"] = retos_m4[0]

    retos_m3 = (
        get_db()
        .table("retos")
        .select("id")
        .eq("mision_id", estado["ids_misiones"][3])
        .limit(1)
        .execute()
        .data
        or []
    )
    if retos_m3:
        estado["retos"]["m3"] = retos_m3[0]


def probar_unitarias() -> None:
    """Pruebas unitarias sin red de app/services/puntaje.py."""
    fuentes = ["E-01", "T-02", "A-01"]

    texto_ok = (
        validar_contenido(
            "texto",
            {"texto": "  hola  "},
            None,
            [],
            fuentes,
            False,
        )
        == {"texto": "hola"}
    )
    texto_vacio = lanza_value_error(
        lambda: validar_contenido(
            "texto", {"texto": "   "}, None, [], fuentes, False
        )
    )
    texto_largo = lanza_value_error(
        lambda: validar_contenido(
            "texto",
            {"texto": "a" * 5001},
            None,
            [],
            fuentes,
            False,
        )
    )
    texto_extra = (
        validar_contenido(
            "texto",
            {"texto": " x ", "otra": 1, "evidencias": ["NO"]},
            None,
            [],
            fuentes,
            False,
        )
        == {"texto": "x"}
    )
    m4_ok = (
        validar_contenido(
            "texto",
            {"texto": "x", "evidencias": ["e-01", " t-02 "]},
            None,
            [],
            fuentes,
            True,
        )
        == {"texto": "x", "evidencias": ["E-01", "T-02"]}
    )
    m4_invalidos = [
        {"texto": "x"},
        {"texto": "x", "evidencias": ["E-01"]},
        {
            "texto": "x",
            "evidencias": ["E-01", "T-02", "A-01", "E-01", "T-02"],
        },
        {"texto": "x", "evidencias": ["E-01", "e-01"]},
        {"texto": "x", "evidencias": ["E-01", "ZZ-99"]},
    ]
    m4_rechaza = all(
        lanza_value_error(
            lambda contenido=contenido: validar_contenido(
                "texto",
                contenido,
                None,
                [],
                fuentes,
                True,
            )
        )
        for contenido in m4_invalidos
    )
    informar(
        "u1",
        texto_ok
        and texto_vacio
        and texto_largo
        and texto_extra
        and m4_ok
        and m4_rechaza,
        f"texto strip={texto_ok}, vacio={texto_vacio},"
        f" largo={texto_largo}, extra={texto_extra},"
        f" m4_valido={m4_ok}, m4_rechaza={m4_rechaza}",
    )

    opciones_orden = ["T-01", "T-02", "T-03"]
    orden_ok = (
        validar_contenido(
            "orden",
            {"orden": ["T-02", "T-01", "T-03"]},
            opciones_orden,
            [],
            [],
            False,
        )
        == {"orden": ["T-02", "T-01", "T-03"]}
    )
    orden_invalidos = [
        {"orden": ["T-01", "T-01", "T-03"]},
        {"orden": ["T-01", "T-02"]},
        {"orden": ["T-01", "T-02", "T-03", "T-01"]},
        {"orden": "T-01"},
        {"orden": ["T-01", 2, "T-03"]},
    ]
    orden_rechaza = all(
        lanza_value_error(
            lambda contenido=contenido: validar_contenido(
                "orden",
                contenido,
                opciones_orden,
                [],
                [],
                False,
            )
        )
        for contenido in orden_invalidos
    )
    informar(
        "u2",
        orden_ok and orden_rechaza,
        f"orden valido={orden_ok}, casos invalidos rechazados={orden_rechaza}",
    )

    opciones_lugar = [
        {"id": "sierra_central", "etiqueta": "Sierra central"},
        {"id": "valle_mantaro", "etiqueta": "Valle del Mantaro"},
        {"id": "huamachuco", "etiqueta": "Huamachuco"},
    ]
    codigos_mision = ["T-01", "T-02", "T-03"]
    lugares_ok_datos = {
        "T-01": "sierra_central",
        "T-02": "valle_mantaro",
        "T-03": "huamachuco",
    }
    lugar_ok = (
        validar_contenido(
            "lugar",
            {"lugares": lugares_ok_datos},
            opciones_lugar,
            codigos_mision,
            [],
            False,
        )
        == {"lugares": lugares_ok_datos}
    )
    lugar_invalidos = [
        {
            "lugares": {
                "T-01": "sierra_central",
                "T-02": "valle_mantaro",
            }
        },
        {
            "lugares": {
                "T-01": "sierra_central",
                "T-02": "valle_mantaro",
                "T-03": "huamachuco",
                "T-04": "huamachuco",
            }
        },
        {
            "lugares": {
                "T-01": "sierra_central",
                "T-02": "valle_mantaro",
                "T-03": "lima",
            }
        },
    ]
    lugar_rechaza = all(
        lanza_value_error(
            lambda contenido=contenido: validar_contenido(
                "lugar",
                contenido,
                opciones_lugar,
                codigos_mision,
                [],
                False,
            )
        )
        for contenido in lugar_invalidos
    )
    informar(
        "u3",
        lugar_ok and lugar_rechaza,
        f"lugar valido={lugar_ok}, casos invalidos rechazados={lugar_rechaza}",
    )

    criterios_orden = [
        {
            "id": "c1",
            "puntos_max": 5,
            "califica": "auto",
            "clave": {"fuente": "T-01", "posicion": 1},
        },
        {
            "id": "c2",
            "puntos_max": 5,
            "califica": "auto",
            "clave": {"fuente": "T-02", "posicion": 2},
        },
        {
            "id": "c3",
            "puntos_max": 5,
            "califica": "auto",
            "clave": {"fuente": "T-03", "posicion": 3},
        },
    ]
    correcto = autocorregir(
        "orden",
        {"orden": ["T-01", "T-02", "T-03"]},
        criterios_orden,
    )
    mezcla = autocorregir(
        "orden",
        {"orden": ["T-02", "T-01", "T-03"]},
        criterios_orden,
    )
    inverso = autocorregir(
        "orden",
        {"orden": ["T-03", "T-02", "T-01"]},
        criterios_orden,
    )
    u4_ok = (
        sum(item["puntos"] for item in correcto) == 15
        and [item["retroalimentacion"] for item in correcto]
        == ["Correcto", "Correcto", "Correcto"]
        and sum(item["puntos"] for item in mezcla) == 5
        and mezcla[2]["puntos"] == 5
        and sum(1 for item in mezcla if item["puntos"] > 0) == 1
        and sum(item["puntos"] for item in inverso) == 5
        and inverso[1]["puntos"] == 5
        and sum(1 for item in inverso if item["puntos"] > 0) == 1
    )
    informar(
        "u4",
        u4_ok,
        f"orden correcto=15, mezcla={sum(item['puntos'] for item in mezcla)},"
        f" inverso={sum(item['puntos'] for item in inverso)}",
    )

    criterios_lugar = [
        {
            "id": "l1",
            "puntos_max": 3,
            "califica": "auto",
            "clave": {"fuente": "T-01", "lugar": "sierra_central"},
        },
        {
            "id": "l2",
            "puntos_max": 3,
            "califica": "auto",
            "clave": {"fuente": "T-02", "lugar": "valle_mantaro"},
        },
        {
            "id": "l3",
            "puntos_max": 3,
            "califica": "auto",
            "clave": {"fuente": "T-03", "lugar": "huamachuco"},
        },
    ]
    lugar_correcto = autocorregir(
        "lugar",
        {"lugares": lugares_ok_datos},
        criterios_lugar,
    )
    lugar_intercambiado = autocorregir(
        "lugar",
        {
            "lugares": {
                "T-01": "valle_mantaro",
                "T-02": "sierra_central",
                "T-03": "huamachuco",
            }
        },
        criterios_lugar,
    )
    clave_mal_formada = lanza_value_error(
        lambda: autocorregir(
            "lugar",
            {"lugares": lugares_ok_datos},
            [
                {
                    "id": "malo",
                    "puntos_max": 3,
                    "califica": "auto",
                    "clave": {"fuente": "T-01"},
                }
            ],
        )
    )
    u5_ok = (
        sum(item["puntos"] for item in lugar_correcto) == 9
        and sum(item["puntos"] for item in lugar_intercambiado) == 3
        and lugar_intercambiado[2]["puntos"] == 3
        and clave_mal_formada
    )
    informar(
        "u5",
        u5_ok,
        f"lugar correcto=9, intercambiado="
        f"{sum(item['puntos'] for item in lugar_intercambiado)},"
        f" clave mal formada detectada={clave_mal_formada}",
    )

    u6_ok = (
        es_autocorregible([]) is False
        and es_autocorregible(
            [{"califica": "auto"}, {"califica": "auto"}]
        )
        is True
        and es_autocorregible(
            [{"califica": "auto"}, {"califica": "docente"}]
        )
        is False
    )
    informar("u6", u6_ok, f"es_autocorregible casos basicos={u6_ok}")

    items = correcto + lugar_correcto
    retros_ok = all(
        item["retroalimentacion"] in ("Correcto", "Incorrecto")
        for item in items
    )
    texto_items = str(items)
    no_revela = (
        retros_ok
        and "T-0" not in texto_items
        and "posicion" not in texto_items
        and "sierra_central" not in texto_items
        and "fuente" not in texto_items
    )
    informar(
        "u7",
        no_revela,
        f"retroalimentacion solo Correcto/Incorrecto y sin clave="
        f"{no_revela}",
    )


def probar_a(cliente, estado) -> None:
    reto = estado["retos"]["m1"]
    respuesta = cliente.post(
        "/api/respuestas",
        json={"reto_id": reto["id"], "contenido": {"texto": "x"}},
    )
    json_de(respuesta, estado)
    informar(
        "a.1",
        respuesta.status_code == 401,
        f"POST sin cabecera -> {respuesta.status_code} (se esperaba 401)",
    )

    respuesta = cliente.get("/api/respuestas?mision=1")
    json_de(respuesta, estado)
    informar(
        "a.2",
        respuesta.status_code == 401,
        f"GET sin cabecera -> {respuesta.status_code} (se esperaba 401)",
    )


def probar_b(cliente, estado) -> None:
    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": estado["retos"]["m3"]["id"],
            "contenido": {"texto": "Respuesta a mision inactiva"},
        },
    )
    json_de(respuesta, estado)
    informar(
        "b.1",
        respuesta.status_code == 403
        and cuerpo(respuesta).get("detail")
        == "Esta misión aún no está activa",
        f"reto de mision inactiva -> {respuesta.status_code},"
        f" {detalle_error(respuesta)} (se esperaba 403)",
    )

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": str(uuid4()),
            "contenido": {"texto": "Reto inexistente"},
        },
    )
    json_de(respuesta, estado)
    informar(
        "b.2",
        respuesta.status_code == 404
        and cuerpo(respuesta).get("detail") == "El reto no existe",
        f"reto inexistente -> {respuesta.status_code},"
        f" {detalle_error(respuesta)} (se esperaba 404)",
    )

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={"reto_id": estado["retos"]["m1"]["id"]},
    )
    json_de(respuesta, estado)
    informar(
        "b.3",
        respuesta.status_code == 422,
        f"cuerpo sin contenido -> {respuesta.status_code} (se esperaba 422)",
    )

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={"reto_id": "abc", "contenido": {"texto": "x"}},
    )
    json_de(respuesta, estado)
    informar(
        "b.4",
        respuesta.status_code == 422,
        f"reto_id mal formado -> {respuesta.status_code} (se esperaba 422)",
    )


def probar_c(cliente, estado) -> None:
    reto = estado["retos"]["m1"]

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={"reto_id": reto["id"], "contenido": {"texto": "   "}},
    )
    json_de(respuesta, estado)
    informar(
        "c.1",
        respuesta.status_code == 422,
        f"texto vacio -> {respuesta.status_code},"
        f" {detalle_error(respuesta)} (se esperaba 422)",
    )

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": reto["id"],
            "contenido": {"texto": "  Respuesta de prueba R1  "},
        },
    )
    datos = json_de(respuesta, estado)
    if respuesta.status_code == 201:
        estado["id_respuesta_m1"] = datos.get("id")
    informar(
        "c.2",
        respuesta.status_code == 201
        and datos.get("version") == 1
        and datos.get("estado") == "pendiente"
        and datos.get("es_vigente") is False
        and datos.get("puntos") == 0
        and datos.get("calificaciones") == []
        and datos.get("contenido", {}).get("texto")
        == "Respuesta de prueba R1",
        f"texto valido -> {respuesta.status_code}, version="
        f"{datos.get('version')}, estado={datos.get('estado')},"
        f" es_vigente={datos.get('es_vigente')}, puntos={datos.get('puntos')}",
    )


def probar_d(cliente, estado) -> None:
    reto = estado["retos"]["m1"]
    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": reto["id"],
            "contenido": {"texto": "Otra respuesta mientras revisan"},
        },
    )
    json_de(respuesta, estado)
    informar(
        "d",
        respuesta.status_code == 409
        and cuerpo(respuesta).get("detail")
        == "Tu respuesta está en revisión",
        f"reenvio con pendiente -> {respuesta.status_code},"
        f" {detalle_error(respuesta)} (se esperaba 409)",
    )


def probar_e(cliente, estado) -> None:
    respuesta = cliente.get(
        "/api/respuestas?mision=1",
        headers=estado["cabeceras_r2"],
    )
    datos_r2 = json_de(respuesta, estado)
    respuestas_r2 = (
        datos_r2.get("respuestas", [])
        if isinstance(datos_r2, dict)
        else []
    )
    informar(
        "e.1",
        respuesta.status_code == 200 and respuestas_r2 == [],
        f"R2 ve mision 1 -> {respuesta.status_code},"
        f" respuestas={len(respuestas_r2)} (se esperaba lista vacia)",
    )

    respuesta = cliente.get(
        "/api/respuestas?mision=1",
        headers=estado["cabeceras_r1"],
    )
    datos = json_de(respuesta, estado)
    respuestas = (
        datos.get("respuestas", []) if isinstance(datos, dict) else []
    )
    version_uno = next(
        (
            item
            for item in respuestas
            if item.get("version") == 1
        ),
        {},
    )
    informar(
        "e.2",
        respuesta.status_code == 200
        and len(respuestas) == 1
        and version_uno.get("estado") == "pendiente"
        and version_uno.get("es_vigente") is False,
        f"R1 ve mision 1 -> {respuesta.status_code},"
        f" respuestas={len(respuestas)}, version1="
        f"{version_uno.get('version')}, es_vigente="
        f"{version_uno.get('es_vigente')}",
    )

    respuesta = cliente.get(
        "/api/misiones", headers=estado["cabeceras_r1"]
    )
    datos = json_de(respuesta, estado)
    misiones = (
        datos.get("misiones", []) if isinstance(datos, dict) else []
    )
    mision_uno = next(
        (m for m in misiones if m.get("numero") == 1), {}
    )
    informar(
        "e.3",
        respuesta.status_code == 200
        and mision_uno.get("retos_enviados") == 1
        and mision_uno.get("retos_calificados") == 0
        and mision_uno.get("puntos") == 0,
        f"mision 1 en listado -> retos_enviados="
        f"{mision_uno.get('retos_enviados')}, retos_calificados="
        f"{mision_uno.get('retos_calificados')}, puntos="
        f"{mision_uno.get('puntos')}",
    )


def probar_f(cliente, estado) -> None:
    criterios = estado["criterios_m1"]
    if len(criterios) != 3 or not estado.get("id_respuesta_m1"):
        informar(
            "f",
            False,
            "no se pudieron obtener los criterios o la respuesta de R1",
        )
        return

    items = [
        {
            "criterio_id": criterios[0]["id"],
            "puntos": 3,
            "retroalimentacion": "Revisado por el docente",
        },
        {
            "criterio_id": criterios[1]["id"],
            "puntos": 3,
            "retroalimentacion": "Revisado por el docente",
        },
        {
            "criterio_id": criterios[2]["id"],
            "puntos": 1,
            "retroalimentacion": "Revisado por el docente",
        },
    ]
    get_db().rpc(
        "calificar_respuesta",
        {
            "p_respuesta": estado["id_respuesta_m1"],
            "p_items": items,
            "p_estado": "por_corregir",
        },
    ).execute()

    respuesta = cliente.get(
        "/api/respuestas?mision=1",
        headers=estado["cabeceras_r1"],
    )
    datos = json_de(respuesta, estado)
    respuestas = (
        datos.get("respuestas", []) if isinstance(datos, dict) else []
    )
    version_uno = next(
        (item for item in respuestas if item.get("version") == 1), {}
    )
    informar(
        "f.1",
        respuesta.status_code == 200
        and version_uno.get("estado") == "por_corregir"
        and version_uno.get("es_vigente") is True
        and version_uno.get("puntos") == 7
        and version_uno.get("puntos_max") == 10
        and len(version_uno.get("calificaciones", [])) == 3
        and all(
            calificacion.get("descripcion")
            for calificacion in version_uno.get("calificaciones", [])
        ),
        f"version 1 calificada -> estado={version_uno.get('estado')},"
        f" es_vigente={version_uno.get('es_vigente')},"
        f" puntos={version_uno.get('puntos')},"
        f" puntos_max={version_uno.get('puntos_max')},"
        f" calificaciones={len(version_uno.get('calificaciones', []))}",
    )

    respuesta = cliente.get(
        "/api/misiones", headers=estado["cabeceras_r1"]
    )
    datos = json_de(respuesta, estado)
    misiones = (
        datos.get("misiones", []) if isinstance(datos, dict) else []
    )
    mision_uno = next(
        (m for m in misiones if m.get("numero") == 1), {}
    )
    informar(
        "f.2",
        respuesta.status_code == 200
        and mision_uno.get("retos_por_corregir") == 1
        and mision_uno.get("puntos") == 7,
        f"mision 1 tras calificar -> retos_por_corregir="
        f"{mision_uno.get('retos_por_corregir')}, puntos="
        f"{mision_uno.get('puntos')}",
    )


def probar_g(cliente, estado) -> None:
    reto = estado["retos"]["m1"]
    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": reto["id"],
            "contenido": {"texto": "Segunda version R1"},
        },
    )
    datos = json_de(respuesta, estado)
    informar(
        "g.1",
        respuesta.status_code == 201
        and datos.get("version") == 2
        and datos.get("estado") == "pendiente",
        f"reenvio permitido -> {respuesta.status_code}, version="
        f"{datos.get('version')}, estado={datos.get('estado')}",
    )

    respuesta = cliente.get(
        "/api/respuestas?mision=1",
        headers=estado["cabeceras_r1"],
    )
    datos = json_de(respuesta, estado)
    respuestas = (
        datos.get("respuestas", []) if isinstance(datos, dict) else []
    )
    versiones = [item.get("version") for item in respuestas]
    version_uno = next(
        (item for item in respuestas if item.get("version") == 1), {}
    )
    version_dos = next(
        (item for item in respuestas if item.get("version") == 2), {}
    )
    informar(
        "g.2",
        respuesta.status_code == 200
        and versiones == [1, 2]
        and version_uno.get("es_vigente") is True
        and version_uno.get("puntos") == 7
        and version_dos.get("es_vigente") is False
        and version_dos.get("puntos") == 0,
        f"versiones={versiones}, v1_vigente="
        f"{version_uno.get('es_vigente')}, v1_puntos="
        f"{version_uno.get('puntos')}, v2_vigente="
        f"{version_dos.get('es_vigente')}, v2_puntos="
        f"{version_dos.get('puntos')}",
    )

    respuesta = cliente.get(
        "/api/misiones", headers=estado["cabeceras_r1"]
    )
    datos = json_de(respuesta, estado)
    misiones = (
        datos.get("misiones", []) if isinstance(datos, dict) else []
    )
    mision_uno = next(
        (m for m in misiones if m.get("numero") == 1), {}
    )
    informar(
        "g.3",
        respuesta.status_code == 200 and mision_uno.get("puntos") == 7,
        f"mision 1 conserva puntos -> {mision_uno.get('puntos')}"
        " (se esperaba 7)",
    )


def probar_h(cliente, estado) -> None:
    reto = estado["retos"]["m2_orden"]

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": reto["id"],
            "contenido": {"orden": ["T-01", "T-01", "T-03"]},
        },
    )
    json_de(respuesta, estado)
    informar(
        "h.1",
        respuesta.status_code == 422,
        f"orden no permutacion -> {respuesta.status_code} (se esperaba 422)",
    )

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": reto["id"],
            "contenido": {"orden": ["T-01", "T-02", "T-03"]},
        },
    )
    datos = json_de(respuesta, estado)
    calificaciones = datos.get("calificaciones", [])
    informar(
        "h.2",
        respuesta.status_code == 201
        and datos.get("estado") == "calificada"
        and datos.get("puntos") == 15
        and datos.get("puntos_max") == 15
        and len(calificaciones) == 3
        and all(
            calificacion.get("retroalimentacion") == "Correcto"
            for calificacion in calificaciones
        )
        and datos.get("es_vigente") is True,
        f"orden correcto -> {respuesta.status_code}, estado="
        f"{datos.get('estado')}, puntos={datos.get('puntos')},"
        f" puntos_max={datos.get('puntos_max')},"
        f" calificaciones={len(calificaciones)}",
    )

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": reto["id"],
            "contenido": {"orden": ["T-01", "T-02", "T-03"]},
        },
    )
    json_de(respuesta, estado)
    informar(
        "h.3",
        respuesta.status_code == 409
        and cuerpo(respuesta).get("detail")
        == "Esta respuesta ya fue calificada",
        f"reenvio calificada -> {respuesta.status_code},"
        f" {detalle_error(respuesta)} (se esperaba 409)",
    )


def probar_i(cliente, estado) -> None:
    reto = estado["retos"]["m2_orden"]
    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r2"],
        json={
            "reto_id": reto["id"],
            "contenido": {"orden": ["T-02", "T-01", "T-03"]},
        },
    )
    datos = json_de(respuesta, estado)
    calificaciones = datos.get("calificaciones", [])
    retros = [
        calificacion.get("retroalimentacion")
        for calificacion in calificaciones
    ]
    no_revela = all(
        retro in ("Correcto", "Incorrecto") for retro in retros
    ) and all(
        "T-0" not in str(retro)
        and "fuente" not in str(retro)
        and "posicion" not in str(retro)
        for retro in retros
    )
    informar(
        "i",
        respuesta.status_code == 201
        and datos.get("estado") == "calificada"
        and datos.get("puntos") == 5
        and no_revela,
        f"orden parcial R2 -> {respuesta.status_code}, estado="
        f"{datos.get('estado')}, puntos={datos.get('puntos')},"
        f" retroalimentaciones={retros}",
    )


def probar_j(cliente, estado) -> None:
    reto = estado["retos"]["m2_lugar"]
    lugares_ok = {
        "T-01": "sierra_central",
        "T-02": "valle_mantaro",
        "T-03": "huamachuco",
    }

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": reto["id"],
            "contenido": {
                "lugares": {
                    "T-01": "sierra_central",
                    "T-02": "valle_mantaro",
                    "T-03": "lima",
                }
            },
        },
    )
    json_de(respuesta, estado)
    informar(
        "j.1",
        respuesta.status_code == 422,
        f"lugar con id invalido -> {respuesta.status_code}"
        " (se esperaba 422)",
    )

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": reto["id"],
            "contenido": {
                "lugares": {
                    "T-01": "sierra_central",
                    "T-02": "valle_mantaro",
                }
            },
        },
    )
    json_de(respuesta, estado)
    informar(
        "j.2",
        respuesta.status_code == 422,
        f"lugar con clave faltante -> {respuesta.status_code}"
        " (se esperaba 422)",
    )

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": reto["id"],
            "contenido": {"lugares": lugares_ok},
        },
    )
    datos = json_de(respuesta, estado)
    informar(
        "j.3",
        respuesta.status_code == 201
        and datos.get("estado") == "calificada"
        and datos.get("puntos") == 9,
        f"lugar correcto -> {respuesta.status_code}, estado="
        f"{datos.get('estado')}, puntos={datos.get('puntos')}",
    )


def probar_k(cliente, estado) -> None:
    reto = estado["retos"]["m2_texto"]
    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": reto["id"],
            "contenido": {
                "texto": "Explico una relacion entre los acontecimientos."
            },
        },
    )
    datos = json_de(respuesta, estado)
    informar(
        "k",
        respuesta.status_code == 201
        and datos.get("estado") == "pendiente",
        f"texto mision 2 -> {respuesta.status_code}, estado="
        f"{datos.get('estado')} (se esperaba pendiente)",
    )


def probar_l(cliente, estado) -> None:
    reto = estado["retos"]["m4"]
    casos = [
        ({"texto": "Sin evidencias"}, "sin evidencias"),
        (
            {"texto": "Una evidencia", "evidencias": ["E-01"]},
            "una evidencia",
        ),
        (
            {
                "texto": "Evidencia inexistente",
                "evidencias": ["E-01", "ZZ-99"],
            },
            "fuente inexistente",
        ),
    ]
    resultados_casos = []
    for contenido, descripcion in casos:
        respuesta = cliente.post(
            "/api/respuestas",
            headers=estado["cabeceras_r1"],
            json={"reto_id": reto["id"], "contenido": contenido},
        )
        json_de(respuesta, estado)
        resultados_casos.append(
            (descripcion, respuesta.status_code == 422)
        )

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r1"],
        json={
            "reto_id": reto["id"],
            "contenido": {
                "texto": "Expediente con evidencias.",
                "evidencias": ["e-01", "T-02"],
            },
        },
    )
    datos = json_de(respuesta, estado)
    evidencias = datos.get("contenido", {}).get("evidencias")

    informar(
        "l.1",
        all(correcto for _, correcto in resultados_casos),
        f"casos invalidos -> {resultados_casos}",
    )
    informar(
        "l.2",
        respuesta.status_code == 201
        and datos.get("estado") == "pendiente"
        and evidencias == ["E-01", "T-02"],
        f"evidencias normalizadas -> {respuesta.status_code}, estado="
        f"{datos.get('estado')}, evidencias={evidencias}",
    )


def probar_m(cliente, estado) -> None:
    respuesta = cliente.get(
        "/api/misiones", headers=estado["cabeceras_r1"]
    )
    datos = json_de(respuesta, estado)
    misiones = (
        datos.get("misiones", []) if isinstance(datos, dict) else []
    )
    mision_dos = next(
        (m for m in misiones if m.get("numero") == 2), {}
    )
    esperado = 15 + 9
    informar(
        "m",
        respuesta.status_code == 200
        and mision_dos.get("puntos") == esperado,
        f"mision 2 -> puntos={mision_dos.get('puntos')}"
        f" (se esperaba {esperado} = 15 de orden + 9 de lugar)",
    )


def probar_n(cliente, estado) -> None:
    base = get_db()
    base.rpc("cerrar_juego", {"p_cerrado": True}).execute()

    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_r2"],
        json={
            "reto_id": estado["retos"]["m2_texto"]["id"],
            "contenido": {"texto": "Intento con el juego cerrado."},
        },
    )
    json_de(respuesta, estado)
    informar(
        "n.1",
        respuesta.status_code == 403
        and cuerpo(respuesta).get("detail") == "El juego está cerrado",
        f"POST con juego cerrado -> {respuesta.status_code},"
        f" {detalle_error(respuesta)} (se esperaba 403)",
    )

    respuesta = cliente.get(
        "/api/respuestas?mision=1",
        headers=estado["cabeceras_r2"],
    )
    json_de(respuesta, estado)
    informar(
        "n.2",
        respuesta.status_code == 200,
        f"GET con juego cerrado -> {respuesta.status_code}"
        " (se esperaba 200)",
    )

    base.rpc("cerrar_juego", {"p_cerrado": False}).execute()


def probar_o(estado) -> None:
    rutas = []
    for indice, datos in enumerate(estado["respuestas_json"]):
        rutas.extend(
            rutas_de_clave(datos, "clave", f"respuesta[{indice}]")
        )
    informar(
        "o",
        bool(estado["respuestas_json"]) and not rutas,
        f"respuestas JSON revisadas={len(estado['respuestas_json'])},"
        f" apariciones de 'clave'={rutas}",
    )


def limpiar(cliente, cabeceras_docente, estado) -> None:
    """Restaura misiones y juego, borra brigadas y verifica la limpieza."""
    errores_misiones = []
    for numero, activa in estado["misiones_originales"].items():
        mision_id = estado["ids_misiones"].get(numero)
        if mision_id is None:
            errores_misiones.append(f"mision {numero}: sin id")
            continue
        ultimo = None
        for intento in range(3):
            try:
                respuesta = fijar_mision(
                    cliente, cabeceras_docente, mision_id, activa
                )
                if respuesta.status_code == 200:
                    ultimo = None
                    break
                ultimo = f"status {respuesta.status_code}"
            except Exception as error:
                ultimo = f"{type(error).__name__}: {error}"
            time.sleep(0.5)
        if ultimo is not None:
            errores_misiones.append(f"mision {numero}: {ultimo}")

    errores_juego = []
    if estado["juego_original"] is not None:
        for intento in range(3):
            try:
                get_db().rpc(
                    "cerrar_juego",
                    {
                        "p_cerrado": estado["juego_original"]
                        == "cerrado"
                    },
                ).execute()
                errores_juego = []
                break
            except Exception as error:
                errores_juego.append(f"{type(error).__name__}: {error}")
                time.sleep(0.5)

    errores_borrado = []
    for brigada_id in estado["ids_brigadas"]:
        for intento in range(3):
            try:
                get_db().table("brigadas").delete().eq(
                    "id", brigada_id
                ).execute()
                break
            except Exception as error:
                if intento == 2:
                    errores_borrado.append(
                        f"{brigada_id}: {type(error).__name__}: {error}"
                    )
                else:
                    time.sleep(0.5)

    base = get_db()
    misiones = (
        base.table("misiones")
        .select("id, numero, activa")
        .order("numero")
        .execute()
        .data
        or []
    )
    actual_misiones = {
        fila["numero"]: bool(fila["activa"]) for fila in misiones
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
    ids_brigadas = {fila["id"] for fila in brigadas}
    fuera = sorted(
        fila["codigo"]
        for fila in brigadas
        if fila["codigo"] not in CODIGOS_FIJOS
    )
    restantes = [
        identificador
        for identificador in estado["ids_brigadas"]
        if identificador in ids_brigadas
    ]
    respuestas = (
        base.table("respuestas").select("id").execute().data or []
    )
    calificaciones = (
        base.table("calificaciones").select("id").execute().data or []
    )

    informar(
        "p.1",
        not errores_misiones
        and actual_misiones == estado["misiones_originales"],
        f"misiones restauradas={actual_misiones}, originales="
        f"{estado['misiones_originales']}, errores={errores_misiones}",
    )
    informar(
        "p.2",
        not errores_juego and actual_juego == estado["juego_original"],
        f"juego restaurado={actual_juego}, original="
        f"{estado['juego_original']}, errores={errores_juego}",
    )
    informar(
        "p.3",
        not errores_borrado and not fuera and not restantes,
        f"fuera_de_PRUEBA_1_4={fuera}, brigadas_propias_restantes="
        f"{restantes}, errores={errores_borrado}",
    )
    informar(
        "p.4",
        len(respuestas) == 0 and len(calificaciones) == 0,
        f"respuestas={len(respuestas)},"
        f" calificaciones={len(calificaciones)}",
    )


def main() -> int:
    print("Pruebas de respuestas: unitarias y de extremo a extremo")
    print("-" * 60)

    cabeceras_docente = {
        "X-Clave-Docente": get_settings().docente_clave
    }
    cliente = TestClient(app, raise_server_exceptions=False)
    estado = {
        "misiones_originales": {},
        "ids_misiones": {},
        "juego_original": None,
        "ids_brigadas": [],
        "cabeceras_r1": {"X-Codigo-Brigada": CODIGO_R1},
        "cabeceras_r2": {"X-Codigo-Brigada": CODIGO_R2},
        "retos": {},
        "criterios_m1": [],
        "respuestas_json": [],
        "id_respuesta_m1": None,
    }

    cargar_estado_inicial(estado)
    ejecutar_seguro("unitarias", probar_unitarias)

    try:
        preparar(cliente, cabeceras_docente, estado)
        ejecutar_seguro("a", probar_a, cliente, estado)
        ejecutar_seguro("b", probar_b, cliente, estado)
        ejecutar_seguro("c", probar_c, cliente, estado)
        ejecutar_seguro("d", probar_d, cliente, estado)
        ejecutar_seguro("e", probar_e, cliente, estado)
        ejecutar_seguro("f", probar_f, cliente, estado)
        ejecutar_seguro("g", probar_g, cliente, estado)
        ejecutar_seguro("h", probar_h, cliente, estado)
        ejecutar_seguro("i", probar_i, cliente, estado)
        ejecutar_seguro("j", probar_j, cliente, estado)
        ejecutar_seguro("k", probar_k, cliente, estado)
        ejecutar_seguro("l", probar_l, cliente, estado)
        ejecutar_seguro("m", probar_m, cliente, estado)
        ejecutar_seguro("n", probar_n, cliente, estado)
        ejecutar_seguro("o", probar_o, estado)
    except Exception as error:
        informar(
            "pruebas",
            False,
            f"error inesperado durante las pruebas:"
            f" {type(error).__name__}: {error}",
        )
    finally:
        try:
            limpiar(cliente, cabeceras_docente, estado)
        except Exception as error:
            informar(
                "p",
                False,
                f"error inesperado durante la limpieza:"
                f" {type(error).__name__}: {error}",
            )

    correctas = sum(1 for resultado in resultados if resultado)
    total = len(resultados)
    print("-" * 60)
    print(f"Resumen: {correctas} de {total} comprobaciones correctas.")

    return 0 if correctas == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
