"""Pruebas del listado de respuestas y de la gestion de brigadas.

Ejecutar con: uv run python scripts/probar_listado.py

Solo crea las brigadas PRUEBA-TMP-L1 a PRUEBA-TMP-L4, activa las misiones 1
y 2, y todo se restaura y se borra en un bloque finally.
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
from app.services.listado import (
    marcar_y_filtrar,
    ordenar_listado,
    paginar,
    ultimas_versiones,
)

CODIGOS_FIJOS = {"PRUEBA-1", "PRUEBA-2", "PRUEBA-3", "PRUEBA-4"}
CODIGO_L1 = "PRUEBA-TMP-L1"
CODIGO_L2 = "PRUEBA-TMP-L2"
CODIGO_L3 = "PRUEBA-TMP-L3"
CODIGO_L4 = "PRUEBA-TMP-L4"
NOMBRE_L1 = "Prueba Listado L1"
NOMBRE_L2 = "Prueba Listado L2"
NOMBRE_L3 = "Prueba Listado L3"
NOMBRE_L4 = "Prueba Listado L4"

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


def json_nueva(respuesta, estado: dict):
    """Guarda el JSON de una ruta nueva para revisar su seguridad."""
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


def error_de(funcion) -> str | None:
    """Devuelve el mensaje del ValueError o None si no lo lanza."""
    try:
        funcion()
    except ValueError as error:
        return str(error)
    return None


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


def probar_unitarias() -> None:
    """Pruebas unitarias sin red de app/services/listado.py."""
    filas_u1 = [
        {"brigada_id": "b1", "reto_id": "r1", "version": 1},
        {"brigada_id": "b1", "reto_id": "r1", "version": 2},
        {"brigada_id": "b1", "reto_id": "r1", "version": 3},
        {"brigada_id": "b2", "reto_id": "r1", "version": 4},
    ]
    ultimas_u1 = ultimas_versiones(filas_u1)
    u1_ok = (
        ultimas_u1.get(("b1", "r1")) == 3
        and ultimas_u1.get(("b2", "r1")) == 4
    )
    informar(
        "u1",
        u1_ok,
        f"ultimas_versiones={ultimas_u1}",
    )

    filas_u2 = [
        {
            "brigada_id": "b1",
            "reto_id": "r1",
            "version": 1,
            "estado": "por_corregir",
            "creada_en": "2026-01-01T00:00:00+00:00",
        },
        {
            "brigada_id": "b1",
            "reto_id": "r1",
            "version": 2,
            "estado": "pendiente",
            "creada_en": "2026-01-02T00:00:00+00:00",
        },
        {
            "brigada_id": "b2",
            "reto_id": "r2",
            "version": 1,
            "estado": "pendiente",
            "creada_en": "2026-01-03T00:00:00+00:00",
        },
    ]
    original_u2 = [dict(fila) for fila in filas_u2]
    ultimas_u2 = ultimas_versiones(filas_u2)
    solo_u2 = marcar_y_filtrar(
        filas_u2, ultimas_u2, None, True
    )
    todas_u2 = marcar_y_filtrar(
        filas_u2, ultimas_u2, None, False
    )
    correccion_solo = marcar_y_filtrar(
        filas_u2, ultimas_u2, "por_corregir", True
    )
    correccion_todas = marcar_y_filtrar(
        filas_u2, ultimas_u2, "por_corregir", False
    )
    estados_u2 = {
        (fila["brigada_id"], fila["version"]): fila[
            "es_ultima_version"
        ]
        for fila in todas_u2
    }
    u2_ok = (
        len(solo_u2) == 2
        and all(
            fila["es_ultima_version"] for fila in solo_u2
        )
        and len(todas_u2) == 3
        and estados_u2.get(("b1", 1)) is False
        and estados_u2.get(("b1", 2)) is True
        and estados_u2.get(("b2", 1)) is True
        and correccion_solo == []
        and len(correccion_todas) == 1
        and correccion_todas[0]["version"] == 1
        and correccion_todas[0]["estado"] == "por_corregir"
        and filas_u2 == original_u2
    )
    informar(
        "u2",
        u2_ok,
        f"solo_ultimas={len(solo_u2)}, todas={len(todas_u2)},"
        f" por_corregir_solo={len(correccion_solo)},"
        f" por_corregir_todas={len(correccion_todas)},"
        f" no_muta={filas_u2 == original_u2}",
    )

    filas_u3 = [
        {
            "id": "a",
            "version": 1,
            "creada_en": "2026-01-01T00:00:00+00:00",
        },
        {
            "id": "b",
            "version": 2,
            "creada_en": "2026-01-02T00:00:00+00:00",
        },
        {
            "id": "c",
            "version": 3,
            "creada_en": "2026-01-02T00:00:00+00:00",
        },
    ]
    ordenadas_u3 = ordenar_listado(filas_u3)
    u3_ok = [
        fila["id"] for fila in ordenadas_u3
    ] == ["c", "b", "a"]
    informar(
        "u3",
        u3_ok,
        f"orden={[fila['id'] for fila in ordenadas_u3]}",
    )

    filas_u4 = [{"id": indice} for indice in range(5)]
    pagina_uno, total_uno = paginar(filas_u4, 2, 0)
    pagina_dos, total_dos = paginar(filas_u4, 2, 2)
    pagina_tres, total_tres = paginar(filas_u4, 2, 4)
    pagina_vacia, total_vacia = paginar(filas_u4, 2, 10)
    limite_malo = error_de(lambda: paginar(filas_u4, 0, 0))
    limite_negativo = error_de(
        lambda: paginar(filas_u4, -1, 0)
    )
    desplazamiento_malo = error_de(
        lambda: paginar(filas_u4, 2, -1)
    )
    u4_ok = (
        [fila["id"] for fila in pagina_uno] == [0, 1]
        and [fila["id"] for fila in pagina_dos] == [2, 3]
        and [fila["id"] for fila in pagina_tres] == [4]
        and pagina_vacia == []
        and total_uno == total_dos == total_tres == total_vacia == 5
        and limite_malo is not None
        and limite_negativo is not None
        and desplazamiento_malo is not None
    )
    informar(
        "u4",
        u4_ok,
        f"paginas={[0, 1]}, {[2, 3]}, {[4]};"
        f" total={total_uno}; vacia={pagina_vacia};"
        f" errores=({limite_malo!r}, {limite_negativo!r},"
        f" {desplazamiento_malo!r})",
    )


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


def fijar_mision(cliente, cabeceras, mision_id, activa):
    """Activa o cierra una mision con el PATCH del docente."""
    return cliente.patch(
        f"/api/docente/misiones/{mision_id}",
        headers=cabeceras,
        json={"activa": activa},
    )


def crear_brigada(
    cliente, cabeceras, estado, codigo, nombre, integrantes=None
):
    """Crea una brigada de prueba y guarda su id para la limpieza."""
    carga = {"nombre": nombre, "codigo": codigo}
    if integrantes:
        carga["integrantes"] = integrantes
    respuesta = cliente.post(
        "/api/docente/brigadas", headers=cabeceras, json=carga
    )
    datos = cuerpo(respuesta)
    if respuesta.status_code == 201 and datos.get("id"):
        estado["ids_brigadas"].append(datos["id"])
        return datos["id"]
    return None


def items_docente(criterios, puntos, indice_retro=2):
    """Construye items de calificacion en el orden de los criterios."""
    items = []
    for indice, criterio in enumerate(criterios):
        item = {
            "criterio_id": criterio["id"],
            "puntos": puntos[indice],
        }
        if indice == indice_retro:
            item["retroalimentacion"] = (
                "Corrige la respuesta y vuelve a enviarla"
            )
        items.append(item)
    return items


def preparar(cliente, cabeceras, estado) -> None:
    """Activa misiones, crea brigadas y arma el escenario del listado."""
    for numero in (1, 2):
        fijar_mision(
            cliente,
            cabeceras,
            estado["ids_misiones"][numero],
            True,
        )

    estado["id_l1"] = crear_brigada(
        cliente, cabeceras, estado, CODIGO_L1, NOMBRE_L1
    )
    estado["id_l2"] = crear_brigada(
        cliente, cabeceras, estado, CODIGO_L2, NOMBRE_L2
    )
    estado["id_l3"] = crear_brigada(
        cliente,
        cabeceras,
        estado,
        CODIGO_L3,
        NOMBRE_L3,
        [
            {"nombre": "Ana Listado", "rol": "cronista"},
            {"nombre": "Beto Listado", "rol": "analista"},
        ],
    )
    estado["id_l4"] = crear_brigada(
        cliente, cabeceras, estado, CODIGO_L4, NOMBRE_L4
    )

    estado["cabeceras_l1"] = {"X-Codigo-Brigada": CODIGO_L1}
    estado["cabeceras_l2"] = {"X-Codigo-Brigada": CODIGO_L2}
    estado["cabeceras_l3"] = {"X-Codigo-Brigada": CODIGO_L3}

    detalle_uno = cuerpo(
        cliente.get(
            f"/api/misiones/{estado['ids_misiones'][1]}",
            headers=estado["cabeceras_l1"],
        )
    )
    retos_uno = sorted(
        detalle_uno.get("retos", []),
        key=lambda reto: reto.get("orden", 0),
    )
    if not retos_uno:
        raise RuntimeError("La mision 1 no tiene retos")
    estado["reto_m1"] = retos_uno[0]
    estado["criterios_m1"] = retos_uno[0].get("criterios", [])

    detalle_dos = cuerpo(
        cliente.get(
            f"/api/misiones/{estado['ids_misiones'][2]}",
            headers=estado["cabeceras_l1"],
        )
    )
    for reto in detalle_dos.get("retos", []):
        if reto.get("tipo_respuesta") == "orden":
            estado["reto_m2_orden"] = reto
            break

    if not estado.get("reto_m2_orden"):
        raise RuntimeError("La mision 2 no tiene reto de orden")

    envio = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_l1"],
        json={
            "reto_id": estado["reto_m1"]["id"],
            "contenido": {"texto": "Respuesta de L1 en la mision 1"},
        },
    )
    if envio.status_code == 201:
        estado["id_l1_m1"] = cuerpo(envio).get("id")
    time.sleep(0.05)

    envio = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_l1"],
        json={
            "reto_id": estado["reto_m2_orden"]["id"],
            "contenido": {
                "orden": ["T-01", "T-02", "T-03"]
            },
        },
    )
    if envio.status_code == 201:
        estado["id_l1_m2"] = cuerpo(envio).get("id")
    time.sleep(0.05)

    envio = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_l2"],
        json={
            "reto_id": estado["reto_m1"]["id"],
            "contenido": {"texto": "Respuesta inicial de L2"},
        },
    )
    if envio.status_code == 201:
        estado["id_l2_v1"] = cuerpo(envio).get("id")
    time.sleep(0.05)

    calificacion = cliente.put(
        "/api/docente/respuestas/"
        f"{estado.get('id_l2_v1')}/calificacion",
        headers=cabeceras,
        json={
            "estado": "por_corregir",
            "items": items_docente(
                estado["criterios_m1"], [3, 3, 1]
            ),
        },
    )
    time.sleep(0.05)

    reenvio = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_l2"],
        json={
            "reto_id": estado["reto_m1"]["id"],
            "contenido": {"texto": "Respuesta corregida de L2"},
        },
    )
    if reenvio.status_code == 201:
        estado["id_l2_v2"] = cuerpo(reenvio).get("id")
    time.sleep(0.05)

    ajuste = cliente.post(
        "/api/docente/ajustes",
        headers=cabeceras,
        json={
            "brigada_id": estado.get("id_l4"),
            "tipo": "otro",
            "puntos": 5,
            "motivo": "Ajuste de prueba del listado",
        },
    )
    if ajuste.status_code == 201:
        estado["id_ajuste_l4"] = cuerpo(ajuste).get("id")

    datos_calificacion = cuerpo(calificacion)
    puntos_calificacion = sum(
        int(criterio.get("puntos") or 0)
        for criterio in datos_calificacion.get("criterios", [])
    )
    estado["preparado"] = bool(
        estado.get("id_l1_m1")
        and estado.get("id_l1_m2")
        and estado.get("id_l2_v1")
        and estado.get("id_l2_v2")
        and estado.get("id_ajuste_l4")
        and datos_calificacion.get("estado") == "por_corregir"
        and puntos_calificacion == 7
    )
    informar(
        "prep",
        estado["preparado"],
        f"L1_m1={bool(estado.get('id_l1_m1'))},"
        f" L1_m2={bool(estado.get('id_l1_m2'))},"
        f" L2_v1={bool(estado.get('id_l2_v1'))},"
        f" L2_v2={bool(estado.get('id_l2_v2'))},"
        f" ajuste_L4={bool(estado.get('id_ajuste_l4'))},"
        f" calificacion={datos_calificacion.get('estado')},"
        f" puntos={puntos_calificacion}",
    )


def probar_a(cliente, cabeceras, estado) -> None:
    falso = str(uuid4())
    casos = [
        (
            "a.1",
            cliente.get("/api/docente/respuestas"),
        ),
        (
            "a.2",
            cliente.patch(
                f"/api/docente/brigadas/{falso}",
                json={"activa": False},
            ),
        ),
        (
            "a.3",
            cliente.delete(f"/api/docente/brigadas/{falso}"),
        ),
    ]
    for nombre, respuesta in casos:
        json_nueva(respuesta, estado)
        informar(
            nombre,
            respuesta.status_code == 401,
            f"sin clave -> {respuesta.status_code} (se esperaba 401)",
        )


def probar_b(cliente, cabeceras, estado) -> None:
    respuesta = cliente.get(
        "/api/docente/respuestas", headers=cabeceras
    )
    datos = json_nueva(respuesta, estado)
    respuestas = datos.get("respuestas", [])
    por_id = {
        fila.get("respuesta_id"): fila for fila in respuestas
    }
    esperadas = {
        estado.get("id_l1_m1"),
        estado.get("id_l1_m2"),
        estado.get("id_l2_v2"),
    }
    fechas = [fila.get("creada_en") for fila in respuestas]
    orden_fechas = fechas == sorted(fechas, reverse=True)
    orden = por_id.get(estado.get("id_l1_m2"), {})
    pendientes = [
        por_id.get(estado.get("id_l1_m1"), {}),
        por_id.get(estado.get("id_l2_v2"), {}),
    ]
    informar(
        "b",
        respuesta.status_code == 200
        and datos.get("total") == 3
        and datos.get("limite") == 50
        and datos.get("desplazamiento") == 0
        and len(respuestas) == 3
        and set(por_id) == esperadas
        and estado.get("id_l2_v1") not in por_id
        and all(
            fila.get("es_ultima_version") is True
            for fila in respuestas
        )
        and orden.get("puntos") == 15
        and orden.get("puntos_max") == 15
        and all(fila.get("puntos") is None for fila in pendientes)
        and orden_fechas,
        f"GET listado -> {respuesta.status_code},"
        f" total={datos.get('total')}, limite={datos.get('limite')},"
        f" desplazamiento={datos.get('desplazamiento')},"
        f" ids={len(por_id)}, v1_excluida="
        f"{estado.get('id_l2_v1') not in por_id},"
        f" ultimas={all(f.get('es_ultima_version') is True for f in respuestas)},"
        f" orden_puntos={orden.get('puntos')}/"
        f"{orden.get('puntos_max')},"
        f" pendientes_null={all(f.get('puntos') is None for f in pendientes)},"
        f" orden_fechas={orden_fechas}",
    )


def probar_c(cliente, cabeceras, estado) -> None:
    respuesta = cliente.get(
        "/api/docente/respuestas?solo_ultimas=false",
        headers=cabeceras,
    )
    datos = json_nueva(respuesta, estado)
    respuestas = datos.get("respuestas", [])
    v1 = next(
        (
            fila
            for fila in respuestas
            if fila.get("respuesta_id") == estado.get("id_l2_v1")
        ),
        {},
    )
    informar(
        "c",
        respuesta.status_code == 200
        and datos.get("total") == 4
        and len(respuestas) == 4
        and v1.get("es_ultima_version") is False
        and v1.get("estado") == "por_corregir"
        and v1.get("puntos") == 7
        and v1.get("puntos_max") == 10,
        f"total={datos.get('total')},"
        f" v1_ultima={v1.get('es_ultima_version')},"
        f" v1_estado={v1.get('estado')!r},"
        f" v1_puntos={v1.get('puntos')}/{v1.get('puntos_max')}",
    )


def probar_d(cliente, cabeceras, estado) -> None:
    pendientes = cliente.get(
        "/api/docente/respuestas?estado=pendiente",
        headers=cabeceras,
    )
    datos_pendientes = json_nueva(pendientes, estado)
    ids_pendientes = {
        fila.get("respuesta_id")
        for fila in datos_pendientes.get("respuestas", [])
    }
    calificadas = cliente.get(
        "/api/docente/respuestas?estado=calificada",
        headers=cabeceras,
    )
    datos_calificadas = json_nueva(calificadas, estado)
    ids_calificadas = {
        fila.get("respuesta_id")
        for fila in datos_calificadas.get("respuestas", [])
    }
    correccion = cliente.get(
        "/api/docente/respuestas?estado=por_corregir",
        headers=cabeceras,
    )
    datos_correccion = json_nueva(correccion, estado)
    correccion_todas = cliente.get(
        "/api/docente/respuestas?estado=por_corregir"
        "&solo_ultimas=false",
        headers=cabeceras,
    )
    datos_correccion_todas = json_nueva(
        correccion_todas, estado
    )
    ids_correccion_todas = {
        fila.get("respuesta_id")
        for fila in datos_correccion_todas.get(
            "respuestas", []
        )
    }
    informar(
        "d",
        pendientes.status_code == 200
        and datos_pendientes.get("total") == 2
        and ids_pendientes
        == {estado.get("id_l1_m1"), estado.get("id_l2_v2")}
        and calificadas.status_code == 200
        and datos_calificadas.get("total") == 1
        and ids_calificadas == {estado.get("id_l1_m2")}
        and correccion.status_code == 200
        and datos_correccion.get("total") == 0
        and correccion_todas.status_code == 200
        and datos_correccion_todas.get("total") == 1
        and ids_correccion_todas == {estado.get("id_l2_v1")},
        f"pendiente={datos_pendientes.get('total')},"
        f" calificada={datos_calificadas.get('total')},"
        f" por_corregir={datos_correccion.get('total')},"
        f" por_corregir_todas="
        f"{datos_correccion_todas.get('total')}",
    )


def probar_e(cliente, cabeceras, estado) -> None:
    totales = {}
    codigos = {}
    for numero in (1, 2, 3):
        respuesta = cliente.get(
            f"/api/docente/respuestas?mision={numero}",
            headers=cabeceras,
        )
        datos = json_nueva(respuesta, estado)
        codigos[numero] = respuesta.status_code
        totales[numero] = datos.get("total")
    invalidos = []
    for valor in ("0", "5", "abc"):
        respuesta = cliente.get(
            f"/api/docente/respuestas?mision={valor}",
            headers=cabeceras,
        )
        json_nueva(respuesta, estado)
        invalidos.append(respuesta.status_code)
    informar(
        "e",
        codigos == {1: 200, 2: 200, 3: 200}
        and totales == {1: 2, 2: 1, 3: 0}
        and invalidos == [422, 422, 422],
        f"mision1={totales.get(1)}, mision2={totales.get(2)},"
        f" mision3={totales.get(3)}, invalidos={invalidos}",
    )


def probar_f(cliente, cabeceras, estado) -> None:
    totales = {}
    for clave, brigada_id in (
        ("l1", estado.get("id_l1")),
        ("l2", estado.get("id_l2")),
        ("l3", estado.get("id_l3")),
    ):
        respuesta = cliente.get(
            f"/api/docente/respuestas?brigada_id={brigada_id}",
            headers=cabeceras,
        )
        datos = json_nueva(respuesta, estado)
        totales[clave] = (
            respuesta.status_code,
            datos.get("total"),
        )
    malo = cliente.get(
        "/api/docente/respuestas?brigada_id=abc",
        headers=cabeceras,
    )
    json_nueva(malo, estado)
    estado_malo = cliente.get(
        "/api/docente/respuestas?estado=revisar",
        headers=cabeceras,
    )
    json_nueva(estado_malo, estado)
    informar(
        "f",
        totales.get("l1") == (200, 2)
        and totales.get("l2") == (200, 1)
        and totales.get("l3") == (200, 0)
        and malo.status_code == 422
        and estado_malo.status_code == 422,
        f"L1={totales.get('l1')}, L2={totales.get('l2')},"
        f" L3={totales.get('l3')}, brigada_mala="
        f"{malo.status_code}, estado_malo="
        f"{estado_malo.status_code}",
    )


def probar_g(cliente, cabeceras, estado) -> None:
    uno = cliente.get(
        "/api/docente/respuestas?limite=1",
        headers=cabeceras,
    )
    datos_uno = json_nueva(uno, estado)
    primero = (datos_uno.get("respuestas") or [{}])[0].get(
        "respuesta_id"
    )
    dos = cliente.get(
        "/api/docente/respuestas?limite=1&desplazamiento=1",
        headers=cabeceras,
    )
    datos_dos = json_nueva(dos, estado)
    segundo = (datos_dos.get("respuestas") or [{}])[0].get(
        "respuesta_id"
    )
    limite_cero = cliente.get(
        "/api/docente/respuestas?limite=0",
        headers=cabeceras,
    )
    json_nueva(limite_cero, estado)
    limite_alto = cliente.get(
        "/api/docente/respuestas?limite=101",
        headers=cabeceras,
    )
    json_nueva(limite_alto, estado)
    desplazamiento_negativo = cliente.get(
        "/api/docente/respuestas?desplazamiento=-1",
        headers=cabeceras,
    )
    json_nueva(desplazamiento_negativo, estado)
    desplazamiento_lejos = cliente.get(
        "/api/docente/respuestas?desplazamiento=100",
        headers=cabeceras,
    )
    datos_lejos = json_nueva(desplazamiento_lejos, estado)
    informar(
        "g",
        uno.status_code == 200
        and datos_uno.get("total") == 3
        and len(datos_uno.get("respuestas", [])) == 1
        and dos.status_code == 200
        and datos_dos.get("total") == 3
        and len(datos_dos.get("respuestas", [])) == 1
        and primero != segundo
        and limite_cero.status_code == 422
        and limite_alto.status_code == 422
        and desplazamiento_negativo.status_code == 422
        and desplazamiento_lejos.status_code == 200
        and datos_lejos.get("total") == 3
        and datos_lejos.get("respuestas") == [],
        f"limite1={datos_uno.get('total')},"
        f" limite1_des1={datos_dos.get('total')},"
        f" distintos={primero != segundo},"
        f" limite0={limite_cero.status_code},"
        f" limite101={limite_alto.status_code},"
        f" des_negativo={desplazamiento_negativo.status_code},"
        f" des100_total={datos_lejos.get('total')},"
        f" des100_vacia={datos_lejos.get('respuestas') == []}",
    )


def probar_h(cliente, cabeceras, estado) -> None:
    respuesta = cliente.get(
        "/api/docente/respuestas?mision=1&estado=pendiente"
        f"&brigada_id={estado.get('id_l2')}",
        headers=cabeceras,
    )
    datos = json_nueva(respuesta, estado)
    ids = {
        fila.get("respuesta_id")
        for fila in datos.get("respuestas", [])
    }
    informar(
        "h",
        respuesta.status_code == 200
        and datos.get("total") == 1
        and ids == {estado.get("id_l2_v2")},
        f"combinacion -> {respuesta.status_code},"
        f" total={datos.get('total')}, ids_ok="
        f"{ids == {estado.get('id_l2_v2')}}",
    )


def probar_i(cliente, cabeceras, estado) -> None:
    ruta = (
        "/api/docente/respuestas/"
        f"{estado.get('id_l1_m2')}"
    )
    detalle = cliente.get(ruta, headers=cabeceras)
    datos_detalle = cuerpo(detalle)
    reapertura = cliente.put(
        ruta + "/calificacion",
        headers=cabeceras,
        json={"estado": "por_corregir", "items": []},
    )
    datos_reapertura = cuerpo(reapertura)
    listado = cliente.get(
        "/api/docente/respuestas?estado=por_corregir",
        headers=cabeceras,
    )
    datos_listado = json_nueva(listado, estado)
    ids = {
        fila.get("respuesta_id")
        for fila in datos_listado.get("respuestas", [])
    }
    informar(
        "i",
        detalle.status_code == 200
        and datos_detalle.get("es_ultima_version") is True
        and reapertura.status_code == 200
        and datos_reapertura.get("estado") == "por_corregir"
        and listado.status_code == 200
        and estado.get("id_l1_m2") in ids,
        f"detalle={detalle.status_code},"
        f" ultima={datos_detalle.get('es_ultima_version')},"
        f" reabrir={reapertura.status_code},"
        f" estado={datos_reapertura.get('estado')!r},"
        f" listado={listado.status_code},"
        f" aparece={estado.get('id_l1_m2') in ids}",
    )


def probar_k(cliente, cabeceras, estado) -> None:
    desactivar = cliente.patch(
        f"/api/docente/brigadas/{estado.get('id_l3')}",
        headers=cabeceras,
        json={"activa": False},
    )
    datos_desactivar = json_nueva(desactivar, estado)
    ingreso = cliente.post(
        "/api/ingreso", headers=estado["cabeceras_l3"]
    )
    datos_ingreso = json_nueva(ingreso, estado)
    ranking = cliente.get("/api/ranking")
    datos_ranking = json_nueva(ranking, estado)
    nombres = {
        fila.get("nombre")
        for fila in datos_ranking.get("brigadas", [])
    }
    fuera_ranking = NOMBRE_L3 not in nombres
    reactivar = cliente.patch(
        f"/api/docente/brigadas/{estado.get('id_l3')}",
        headers=cabeceras,
        json={"activa": True},
    )
    datos_reactivar = json_nueva(reactivar, estado)
    ingreso_reactivada = cliente.post(
        "/api/ingreso", headers=estado["cabeceras_l3"]
    )
    datos_ingreso_reactivada = json_nueva(
        ingreso_reactivada, estado
    )
    ranking_reactivada = cliente.get("/api/ranking")
    datos_ranking_reactivada = json_nueva(
        ranking_reactivada, estado
    )
    nombres_reactivada = {
        fila.get("nombre")
        for fila in datos_ranking_reactivada.get("brigadas", [])
    }
    cuerpo_malo = cliente.patch(
        f"/api/docente/brigadas/{estado.get('id_l3')}",
        headers=cabeceras,
        json={"activa": "quizas"},
    )
    json_nueva(cuerpo_malo, estado)
    aleatorio = cliente.patch(
        f"/api/docente/brigadas/{uuid4()}",
        headers=cabeceras,
        json={"activa": False},
    )
    json_nueva(aleatorio, estado)
    mal_formado = cliente.patch(
        "/api/docente/brigadas/abc",
        headers=cabeceras,
        json={"activa": False},
    )
    json_nueva(mal_formado, estado)
    informar(
        "k",
        desactivar.status_code == 200
        and datos_desactivar.get("activa") is False
        and ingreso.status_code == 403
        and datos_ingreso.get("detail")
        == "La brigada está desactivada"
        and ranking.status_code == 200
        and fuera_ranking
        and reactivar.status_code == 200
        and datos_reactivar.get("activa") is True
        and ingreso_reactivada.status_code == 200
        and NOMBRE_L3 in nombres_reactivada
        and cuerpo_malo.status_code == 422
        and aleatorio.status_code == 404
        and mal_formado.status_code == 422,
        f"desactivar={desactivar.status_code},"
        f" activa={datos_desactivar.get('activa')},"
        f" ingreso={ingreso.status_code},"
        f" fuera_ranking={fuera_ranking},"
        f" reactivar={reactivar.status_code},"
        f" ingreso2={ingreso_reactivada.status_code},"
        f" en_ranking={NOMBRE_L3 in nombres_reactivada},"
        f" cuerpo_malo={cuerpo_malo.status_code},"
        f" aleatorio={aleatorio.status_code},"
        f" mal_formado={mal_formado.status_code}",
    )


def probar_l(cliente, cabeceras, estado) -> None:
    casos = []
    for clave in ("id_l1", "id_l2", "id_l4"):
        respuesta = cliente.delete(
            f"/api/docente/brigadas/{estado.get(clave)}",
            headers=cabeceras,
        )
        json_nueva(respuesta, estado)
        casos.append((clave, respuesta.status_code))
    listado = cliente.get(
        "/api/docente/brigadas", headers=cabeceras
    )
    ids_vigentes = {
        fila.get("id")
        for fila in cuerpo(listado)
    }
    siguen = all(
        estado.get(clave) in ids_vigentes
        for clave in ("id_l1", "id_l2")
    )

    borrado = cliente.delete(
        f"/api/docente/brigadas/{estado.get('id_l3')}",
        headers=cabeceras,
    )
    base = get_db()
    brigada_l3 = (
        base.table("brigadas")
        .select("id")
        .eq("id", estado.get("id_l3"))
        .execute()
        .data
        or []
    )
    integrantes_l3 = (
        base.table("integrantes")
        .select("id")
        .eq("brigada_id", estado.get("id_l3"))
        .execute()
        .data
        or []
    )
    repetido = cliente.delete(
        f"/api/docente/brigadas/{estado.get('id_l3')}",
        headers=cabeceras,
    )
    json_nueva(repetido, estado)
    aleatorio = cliente.delete(
        f"/api/docente/brigadas/{uuid4()}",
        headers=cabeceras,
    )
    json_nueva(aleatorio, estado)
    mal_formado = cliente.delete(
        "/api/docente/brigadas/abc", headers=cabeceras
    )
    json_nueva(mal_formado, estado)
    informar(
        "l",
        casos
        == [("id_l1", 409), ("id_l2", 409), ("id_l4", 409)]
        and siguen
        and borrado.status_code == 204
        and brigada_l3 == []
        and integrantes_l3 == []
        and repetido.status_code == 404
        and aleatorio.status_code == 404
        and mal_formado.status_code == 422,
        f"bloqueos={casos}, siguen={siguen},"
        f" borrar_L3={borrado.status_code},"
        f" L3_existe={bool(brigada_l3)},"
        f" integrantes_L3={len(integrantes_l3)},"
        f" repetido={repetido.status_code},"
        f" aleatorio={aleatorio.status_code},"
        f" mal_formado={mal_formado.status_code}",
    )


def probar_seguridad(estado) -> None:
    """Busca claves privadas en las respuestas de las rutas nuevas."""
    rutas_clave = []
    rutas_contenido = []
    for dato in estado["respuestas_json"]:
        rutas_clave.extend(rutas_de_clave(dato, "clave"))
        rutas_contenido.extend(
            rutas_de_clave(dato, "contenido")
        )
    informar(
        "j",
        not rutas_clave and not rutas_contenido,
        f"respuestas JSON revisadas="
        f"{len(estado['respuestas_json'])},"
        f" 'clave'={rutas_clave},"
        f" 'contenido'={rutas_contenido}",
    )


def limpiar(cabeceras, estado) -> None:
    """Restaura misiones, borra brigadas y verifica la limpieza."""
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
                errores_misiones = [
                    error
                    for error in errores_misiones
                    if not error.startswith(f"mision {numero}:")
                ]
                break
            except Exception as error:
                if intento == 2:
                    errores_misiones.append(
                        f"mision {numero}: {type(error).__name__}"
                    )
                else:
                    time.sleep(0.5)

    errores_borrado = []
    for brigada_id in estado["ids_brigadas"]:
        for intento in range(3):
            try:
                base.table("brigadas").delete().eq(
                    "id", brigada_id
                ).execute()
                break
            except Exception as error:
                if intento == 2:
                    errores_borrado.append(
                        f"{brigada_id}: {type(error).__name__}"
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
        base.table("calificaciones").select("id").execute().data
        or []
    )
    ajustes = (
        base.table("ajustes").select("id").execute().data or []
    )
    juego = (
        base.table("juego")
        .select("estado")
        .limit(1)
        .execute()
        .data
        or []
    )
    actual_juego = juego[0].get("estado") if juego else None

    informar(
        "m.1",
        not errores_misiones
        and actual_misiones == estado["misiones_originales"],
        f"misiones restauradas={actual_misiones}, originales="
        f"{estado['misiones_originales']}, errores={errores_misiones}",
    )
    informar(
        "m.2",
        not errores_borrado and not fuera and not restantes,
        f"fuera_de_PRUEBA_1_4={fuera},"
        f" brigadas_propias_restantes={restantes},"
        f" errores={errores_borrado}",
    )
    informar(
        "m.3",
        len(respuestas) == 0
        and len(calificaciones) == 0
        and len(ajustes) == 0,
        f"respuestas={len(respuestas)},"
        f" calificaciones={len(calificaciones)},"
        f" ajustes={len(ajustes)}",
    )
    informar(
        "m.4",
        actual_juego == estado["juego_original"],
        f"juego={actual_juego}, original={estado['juego_original']}",
    )


def main() -> int:
    print("Pruebas del listado de respuestas y gestion de brigadas")
    print("-" * 60)

    cabeceras = {
        "X-Clave-Docente": get_settings().docente_clave
    }
    cliente = TestClient(app, raise_server_exceptions=False)
    estado = {
        "misiones_originales": {},
        "ids_misiones": {},
        "juego_original": None,
        "ids_brigadas": [],
        "cabeceras": cabeceras,
        "retos": {},
        "criterios_m1": [],
        "respuestas_json": [],
    }

    ejecutar_seguro("u", probar_unitarias)

    try:
        cargar_estado_inicial(estado)
        ejecutar_seguro("prep", preparar, cliente, cabeceras, estado)
        ejecutar_seguro("a", probar_a, cliente, cabeceras, estado)
        ejecutar_seguro("b", probar_b, cliente, cabeceras, estado)
        ejecutar_seguro("c", probar_c, cliente, cabeceras, estado)
        ejecutar_seguro("d", probar_d, cliente, cabeceras, estado)
        ejecutar_seguro("e", probar_e, cliente, cabeceras, estado)
        ejecutar_seguro("f", probar_f, cliente, cabeceras, estado)
        ejecutar_seguro("g", probar_g, cliente, cabeceras, estado)
        ejecutar_seguro("h", probar_h, cliente, cabeceras, estado)
        ejecutar_seguro("i", probar_i, cliente, cabeceras, estado)
        ejecutar_seguro("k", probar_k, cliente, cabeceras, estado)
        ejecutar_seguro("l", probar_l, cliente, cabeceras, estado)
        ejecutar_seguro("j", probar_seguridad, estado)
    except Exception as error:
        informar(
            "pruebas",
            False,
            f"error inesperado durante las pruebas:"
            f" {type(error).__name__}: {error}",
        )
    finally:
        try:
            limpiar(cabeceras, estado)
        except Exception as error:
            informar(
                "m",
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
