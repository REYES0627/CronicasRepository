"""Pruebas del docente: bandeja, detalle, calificacion, ajustes y cierre.

Ejecutar con: uv run python scripts/probar_docente.py

Solo crea las brigadas PRUEBA-TMP-D1 y PRUEBA-TMP-D2, y modifica misiones y
juego temporalmente. Todo se restaura y se borra en un bloque finally.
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
from app.services.calificacion import validar_calificacion

CODIGOS_FIJOS = {"PRUEBA-1", "PRUEBA-2", "PRUEBA-3", "PRUEBA-4"}
CODIGO_D1 = "PRUEBA-TMP-D1"
CODIGO_D2 = "PRUEBA-TMP-D2"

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

    estado["id_d1"] = crear_brigada(
        cliente,
        cabeceras_docente,
        estado,
        CODIGO_D1,
        "Prueba Docente D1",
    )
    estado["id_d2"] = crear_brigada(
        cliente,
        cabeceras_docente,
        estado,
        CODIGO_D2,
        "Prueba Docente D2",
    )
    estado["cabeceras_d1"] = {"X-Codigo-Brigada": CODIGO_D1}
    estado["cabeceras_d2"] = {"X-Codigo-Brigada": CODIGO_D2}

    detalle_uno = cuerpo(
        cliente.get(
            f"/api/misiones/{estado['ids_misiones'][1]}",
            headers=estado["cabeceras_d1"],
        )
    )
    retos_uno = sorted(
        detalle_uno.get("retos", []),
        key=lambda reto: reto.get("orden", 0),
    )
    if retos_uno:
        estado["retos"]["m1"] = retos_uno[0]
        estado["criterios_m1"] = retos_uno[0].get("criterios", [])
        if len(retos_uno) > 1 and retos_uno[1].get("criterios"):
            estado["criterio_otro_reto"] = retos_uno[1]["criterios"][0][
                "id"
            ]

    detalle_dos = cuerpo(
        cliente.get(
            f"/api/misiones/{estado['ids_misiones'][2]}",
            headers=estado["cabeceras_d1"],
        )
    )
    for reto in detalle_dos.get("retos", []):
        if reto.get("tipo_respuesta") == "orden":
            estado["retos"]["m2_orden"] = reto
            if reto.get("criterios"):
                estado["criterio_auto"] = reto["criterios"][0]["id"]
            break


def probar_unitarias() -> None:
    """Pruebas unitarias sin red de app/services/calificacion.py."""
    criterios = [
        {
            "id": "c1",
            "descripcion": "Procedencia",
            "puntos_max": 4,
            "califica": "docente",
        },
        {
            "id": "c2",
            "descripcion": "Informacion",
            "puntos_max": 3,
            "califica": "docente",
        },
        {
            "id": "c3",
            "descripcion": "Limitaciones",
            "puntos_max": 3,
            "califica": "docente",
        },
    ]
    items = [
        {
            "criterio_id": "c3",
            "puntos": 1,
            "retroalimentacion": "   ",
        },
        {
            "criterio_id": "c1",
            "puntos": 3,
            "retroalimentacion": "",
        },
        {
            "criterio_id": "c2",
            "puntos": 3,
            "retroalimentacion": None,
        },
    ]
    normalizados = validar_calificacion(
        criterios, items, "calificada"
    )
    u1_ok = (
        [item["criterio_id"] for item in normalizados]
        == ["c1", "c2", "c3"]
        and [item["puntos"] for item in normalizados] == [3, 3, 1]
        and all(
            item["retroalimentacion"] is None
            for item in normalizados
        )
    )
    informar(
        "u1",
        u1_ok,
        f"orden y normalizacion correctos={u1_ok}",
    )

    duplicado = error_de(
        lambda: validar_calificacion(
            criterios,
            [
                {"criterio_id": "c1", "puntos": 4},
                {"criterio_id": "c1", "puntos": 3},
            ],
            "calificada",
        )
    )
    ajeno = error_de(
        lambda: validar_calificacion(
            criterios,
            [
                {"criterio_id": "c1", "puntos": 4},
                {"criterio_id": "c2", "puntos": 3},
                {"criterio_id": "otro", "puntos": 3},
            ],
            "calificada",
        )
    )
    criterios_con_auto = criterios + [
        {
            "id": "a1",
            "descripcion": "Auto",
            "puntos_max": 5,
            "califica": "auto",
        }
    ]
    auto = error_de(
        lambda: validar_calificacion(
            criterios_con_auto,
            [
                {"criterio_id": "c1", "puntos": 4},
                {"criterio_id": "c2", "puntos": 3},
                {"criterio_id": "c3", "puntos": 3},
                {"criterio_id": "a1", "puntos": 5},
            ],
            "calificada",
        )
    )
    faltante = error_de(
        lambda: validar_calificacion(
            criterios,
            [
                {"criterio_id": "c1", "puntos": 4},
                {"criterio_id": "c2", "puntos": 3},
            ],
            "calificada",
        )
    )
    excedido = error_de(
        lambda: validar_calificacion(
            criterios,
            [
                {"criterio_id": "c1", "puntos": 5},
                {"criterio_id": "c2", "puntos": 3},
                {"criterio_id": "c3", "puntos": 3},
            ],
            "calificada",
        )
    )
    sin_retro = error_de(
        lambda: validar_calificacion(
            criterios,
            [
                {"criterio_id": "c1", "puntos": 4},
                {"criterio_id": "c2", "puntos": 3},
                {"criterio_id": "c3", "puntos": 3},
            ],
            "por_corregir",
        )
    )
    u2_ok = (
        duplicado is not None
        and ajeno is not None
        and auto == "Los criterios automáticos no se pueden calificar a mano"
        and faltante is not None
        and "1" in faltante
        and excedido is not None
        and "Procedencia" in excedido
        and "4" in excedido
        and sin_retro
        == "Para pedir una corrección escribe al menos una retroalimentación"
    )
    informar(
        "u2",
        u2_ok,
        f"duplicado={duplicado is not None}, ajeno={ajeno is not None},"
        f" auto={auto!r}, faltante={faltante!r},"
        f" excedido={excedido!r}, sin_retro={sin_retro!r}",
    )

    criterios_auto = [
        {
            "id": "a1",
            "descripcion": "Auto 1",
            "puntos_max": 5,
            "califica": "auto",
        },
        {
            "id": "a2",
            "descripcion": "Auto 2",
            "puntos_max": 5,
            "califica": "auto",
        },
    ]
    u3_ok = (
        validar_calificacion(criterios_auto, [], "calificada") == []
        and validar_calificacion(
            criterios_auto, [], "por_corregir"
        )
        == []
    )
    informar(
        "u3",
        u3_ok,
        f"reto sin criterios de docente con items vacio={u3_ok}",
    )


def items_para(criterios, puntos, retros=None):
    """Construye items usando los criterios en orden."""
    retros = retros or [None] * len(criterios)
    return [
        {
            "criterio_id": criterios[indice]["id"],
            "puntos": puntos[indice],
            "retroalimentacion": retros[indice],
        }
        for indice in range(len(criterios))
    ]


def probar_a(cliente, estado) -> None:
    falso = str(uuid4())
    casos = [
        (
            "a.1",
            cliente.get("/api/docente/pendientes"),
        ),
        (
            "a.2",
            cliente.get(f"/api/docente/respuestas/{falso}"),
        ),
        (
            "a.3",
            cliente.put(
                f"/api/docente/respuestas/{falso}/calificacion",
                json={"estado": "calificada", "items": []},
            ),
        ),
        (
            "a.4",
            cliente.post(
                "/api/docente/ajustes",
                json={
                    "brigada_id": falso,
                    "tipo": "otro",
                    "puntos": 1,
                    "motivo": "prueba",
                },
            ),
        ),
        (
            "a.5",
            cliente.get("/api/docente/ajustes"),
        ),
        (
            "a.6",
            cliente.delete(f"/api/docente/ajustes/{falso}"),
        ),
        (
            "a.7",
            cliente.post(
                "/api/docente/cierre", json={"cerrado": True}
            ),
        ),
    ]
    for nombre, respuesta in casos:
        json_de(respuesta, estado)
        informar(
            nombre,
            respuesta.status_code == 401,
            f"sin clave -> {respuesta.status_code} (se esperaba 401)",
        )


def probar_b(cliente, estado) -> None:
    reto = estado["retos"]["m1"]
    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_d1"],
        json={
            "reto_id": reto["id"],
            "contenido": {"texto": "Respuesta inicial de D1"},
        },
    )
    datos = json_de(respuesta, estado)
    if respuesta.status_code == 201:
        estado["id_resp_v1"] = datos.get("id")
    informar(
        "b.1",
        respuesta.status_code == 201,
        f"envio D1 -> {respuesta.status_code}, estado="
        f"{datos.get('estado')}, version={datos.get('version')}",
    )

    respuesta = cliente.get(
        "/api/docente/pendientes",
        headers=estado["cabeceras_docente"],
    )
    datos = json_de(respuesta, estado)
    pendientes = (
        datos.get("pendientes", [])
        if isinstance(datos, dict)
        else []
    )
    encontrada = next(
        (
            fila
            for fila in pendientes
            if fila.get("respuesta_id") == estado["id_resp_v1"]
        ),
        None,
    )
    informar(
        "b.2",
        respuesta.status_code == 200
        and encontrada is not None
        and encontrada.get("brigada") == "Prueba Docente D1"
        and encontrada.get("mision") == 1
        and encontrada.get("version") == 1,
        f"pendientes -> {respuesta.status_code}, total="
        f"{datos.get('total')}, encontrada={encontrada is not None}",
    )

    filtro_uno = cliente.get(
        "/api/docente/pendientes?mision=1",
        headers=estado["cabeceras_docente"],
    )
    datos_uno = json_de(filtro_uno, estado)
    filtro_dos = cliente.get(
        "/api/docente/pendientes?mision=2",
        headers=estado["cabeceras_docente"],
    )
    datos_dos = json_de(filtro_dos, estado)
    ids_uno = {
        fila.get("respuesta_id")
        for fila in datos_uno.get("pendientes", [])
    }
    ids_dos = {
        fila.get("respuesta_id")
        for fila in datos_dos.get("pendientes", [])
    }
    informar(
        "b.3",
        filtro_uno.status_code == 200
        and estado["id_resp_v1"] in ids_uno
        and estado["id_resp_v1"] not in ids_dos,
        f"filtro mision -> incluye_en_1="
        f"{estado['id_resp_v1'] in ids_uno}, incluye_en_2="
        f"{estado['id_resp_v1'] in ids_dos}",
    )

    filtro_brigada = cliente.get(
        "/api/docente/pendientes?brigada_id=" + estado["id_d2"],
        headers=estado["cabeceras_docente"],
    )
    datos_brigada = json_de(filtro_brigada, estado)
    informar(
        "b.4",
        filtro_brigada.status_code == 200
        and datos_brigada.get("pendientes") == [],
        f"filtro brigada D2 -> {filtro_brigada.status_code},"
        f" pendientes={len(datos_brigada.get('pendientes', []))}",
    )

    malo = cliente.get(
        "/api/docente/pendientes?mision=abc",
        headers=estado["cabeceras_docente"],
    )
    json_de(malo, estado)
    informar(
        "b.5",
        malo.status_code == 422,
        f"filtro mision=abc -> {malo.status_code} (se esperaba 422)",
    )


def probar_c(cliente, estado) -> None:
    respuesta = cliente.get(
        f"/api/docente/respuestas/{estado['id_resp_v1']}",
        headers=estado["cabeceras_docente"],
    )
    datos = json_de(respuesta, estado)
    criterios = datos.get("criterios", [])
    fuente = datos.get("fuente") or {}
    rutas = rutas_de_clave(datos, "clave")
    informar(
        "c.1",
        respuesta.status_code == 200
        and datos.get("es_ultima_version") is True
        and [c.get("puntos_max") for c in criterios] == [4, 3, 3]
        and all(c.get("puntos") is None for c in criterios)
        and fuente.get("codigo") == "E-01"
        and datos.get("historial") == []
        and not rutas,
        f"detalle -> {respuesta.status_code}, ultima="
        f"{datos.get('es_ultima_version')}, criterios="
        f"{[c.get('puntos_max') for c in criterios]}, fuente="
        f"{fuente.get('codigo')}, historial={datos.get('historial')},"
        f" 'clave'={rutas}",
    )

    aleatorio = cliente.get(
        f"/api/docente/respuestas/{uuid4()}",
        headers=estado["cabeceras_docente"],
    )
    json_de(aleatorio, estado)
    informar(
        "c.2",
        aleatorio.status_code == 404
        and cuerpo(aleatorio).get("detail") == "La respuesta no existe",
        f"uuid aleatorio -> {aleatorio.status_code},"
        f" {detalle_error(aleatorio)} (se esperaba 404)",
    )

    malo = cliente.get(
        "/api/docente/respuestas/abc",
        headers=estado["cabeceras_docente"],
    )
    json_de(malo, estado)
    informar(
        "c.3",
        malo.status_code == 422,
        f"id mal formado -> {malo.status_code} (se esperaba 422)",
    )


def probar_d(cliente, estado) -> None:
    criterios = estado["criterios_m1"]
    ruta = (
        f"/api/docente/respuestas/{estado['id_resp_v1']}/calificacion"
    )
    cabeceras = estado["cabeceras_docente"]

    casos = [
        (
            "puntos excedidos",
            {
                "estado": "calificada",
                "items": items_para(criterios, [5, 3, 3]),
            },
        ),
        (
            "criterio faltante",
            {
                "estado": "calificada",
                "items": items_para(criterios[:2], [4, 3]),
            },
        ),
        (
            "criterio duplicado",
            {
                "estado": "calificada",
                "items": items_para(criterios, [4, 3, 3])
                + [items_para(criterios, [4, 3, 3])[0]],
            },
        ),
        (
            "criterio ajeno",
            {
                "estado": "calificada",
                "items": [
                    items_para(criterios, [4, 3, 3])[0],
                    items_para(criterios, [4, 3, 3])[1],
                    {
                        "criterio_id": estado["criterio_otro_reto"],
                        "puntos": 3,
                    },
                ],
            },
        ),
        (
            "por_corregir sin retroalimentacion",
            {
                "estado": "por_corregir",
                "items": items_para(criterios, [4, 3, 3]),
            },
        ),
        (
            "estado revisar",
            {
                "estado": "revisar",
                "items": items_para(criterios, [4, 3, 3]),
            },
        ),
    ]
    resultados_casos = []
    for descripcion, cuerpo_peticion in casos:
        respuesta = cliente.put(
            ruta, headers=cabeceras, json=cuerpo_peticion
        )
        json_de(respuesta, estado)
        resultados_casos.append(
            (descripcion, respuesta.status_code)
        )
    informar(
        "d.1",
        all(
            codigo == 422 for _, codigo in resultados_casos
        ),
        f"errores de calificacion -> {resultados_casos}",
    )

    respuesta = cliente.get(
        f"/api/docente/respuestas/{estado['id_resp_v1']}",
        headers=cabeceras,
    )
    datos = json_de(respuesta, estado)
    criterios_actuales = datos.get("criterios", [])
    informar(
        "d.2",
        respuesta.status_code == 200
        and datos.get("estado") == "pendiente"
        and all(
            criterio.get("puntos") is None
            for criterio in criterios_actuales
        ),
        f"sin cambios tras errores -> estado={datos.get('estado')},"
        f" puntos={[c.get('puntos') for c in criterios_actuales]}",
    )


def probar_e(cliente, estado) -> None:
    criterios = estado["criterios_m1"]
    ruta = (
        f"/api/docente/respuestas/{estado['id_resp_v1']}/calificacion"
    )
    items = items_para(
        criterios,
        [3, 3, 1],
        [None, None, "Corrige la justificación"],
    )
    respuesta = cliente.put(
        ruta,
        headers=estado["cabeceras_docente"],
        json={"estado": "por_corregir", "items": items},
    )
    datos = json_de(respuesta, estado)
    criterios_actuales = datos.get("criterios", [])
    informar(
        "e.1",
        respuesta.status_code == 200
        and datos.get("estado") == "por_corregir"
        and [c.get("puntos") for c in criterios_actuales] == [3, 3, 1],
        f"por_corregir valido -> {respuesta.status_code}, estado="
        f"{datos.get('estado')}, puntos="
        f"{[c.get('puntos') for c in criterios_actuales]}",
    )

    pendientes = cliente.get(
        "/api/docente/pendientes",
        headers=estado["cabeceras_docente"],
    )
    datos_pendientes = json_de(pendientes, estado)
    ids = {
        fila.get("respuesta_id")
        for fila in datos_pendientes.get("pendientes", [])
    }
    informar(
        "e.2",
        pendientes.status_code == 200
        and estado["id_resp_v1"] not in ids,
        f"ya no aparece en pendientes={estado['id_resp_v1'] not in ids}",
    )

    respuesta = cliente.get(
        "/api/respuestas?mision=1",
        headers=estado["cabeceras_d1"],
    )
    datos = json_de(respuesta, estado)
    respuestas = datos.get("respuestas", [])
    version = next(
        (item for item in respuestas if item.get("version") == 1),
        {},
    )
    calificaciones = version.get("calificaciones", [])
    retros = [
        calificacion.get("retroalimentacion")
        for calificacion in calificaciones
    ]
    informar(
        "e.3",
        respuesta.status_code == 200
        and version.get("estado") == "por_corregir"
        and version.get("es_vigente") is True
        and version.get("puntos") == 7
        and any(retro for retro in retros),
        f"vista de brigada -> estado={version.get('estado')},"
        f" vigente={version.get('es_vigente')}, puntos="
        f"{version.get('puntos')}, retros={retros}",
    )


def probar_f(cliente, estado) -> None:
    reto = estado["retos"]["m1"]
    respuesta = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_d1"],
        json={
            "reto_id": reto["id"],
            "contenido": {"texto": "Segunda version de D1"},
        },
    )
    datos = json_de(respuesta, estado)
    if respuesta.status_code == 201:
        estado["id_resp_v2"] = datos.get("id")
    informar(
        "f.1",
        respuesta.status_code == 201
        and datos.get("version") == 2
        and datos.get("estado") == "pendiente",
        f"reenvio -> {respuesta.status_code}, version="
        f"{datos.get('version')}, estado={datos.get('estado')}",
    )

    pendientes = cliente.get(
        "/api/docente/pendientes",
        headers=estado["cabeceras_docente"],
    )
    datos_pendientes = json_de(pendientes, estado)
    ids = {
        fila.get("respuesta_id")
        for fila in datos_pendientes.get("pendientes", [])
    }
    informar(
        "f.2",
        pendientes.status_code == 200
        and estado["id_resp_v2"] in ids
        and estado["id_resp_v1"] not in ids,
        f"pendientes solo v2 -> v2={estado['id_resp_v2'] in ids},"
        f" v1={estado['id_resp_v1'] in ids}",
    )

    detalle = cliente.get(
        f"/api/docente/respuestas/{estado['id_resp_v2']}",
        headers=estado["cabeceras_docente"],
    )
    datos_detalle = json_de(detalle, estado)
    historial = datos_detalle.get("historial", [])
    informar(
        "f.3",
        detalle.status_code == 200
        and datos_detalle.get("es_ultima_version") is True
        and len(historial) == 1
        and historial[0].get("version") == 1
        and historial[0].get("puntos") == 7,
        f"historial v2 -> {historial}",
    )

    anterior = cliente.put(
        f"/api/docente/respuestas/{estado['id_resp_v1']}/calificacion",
        headers=estado["cabeceras_docente"],
        json={
            "estado": "calificada",
            "items": items_para(
                estado["criterios_m1"], [4, 3, 3]
            ),
        },
    )
    json_de(anterior, estado)
    informar(
        "f.4",
        anterior.status_code == 409
        and cuerpo(anterior).get("detail")
        == "Esta versión ya fue reemplazada por una más reciente",
        f"calificar v1 -> {anterior.status_code},"
        f" {detalle_error(anterior)} (se esperaba 409)",
    )


def probar_g(cliente, estado) -> None:
    criterios = estado["criterios_m1"]
    ruta = (
        f"/api/docente/respuestas/{estado['id_resp_v2']}/calificacion"
    )
    respuesta = cliente.put(
        ruta,
        headers=estado["cabeceras_docente"],
        json={
            "estado": "calificada",
            "items": items_para(criterios, [4, 3, 3]),
        },
    )
    datos = json_de(respuesta, estado)
    puntos = sum(
        criterio.get("puntos") or 0
        for criterio in datos.get("criterios", [])
    )
    informar(
        "g.1",
        respuesta.status_code == 200
        and datos.get("estado") == "calificada"
        and puntos == 10,
        f"calificada v2 -> {respuesta.status_code}, estado="
        f"{datos.get('estado')}, puntos={puntos}",
    )

    misiones = cliente.get(
        "/api/misiones", headers=estado["cabeceras_d1"]
    )
    datos_misiones = json_de(misiones, estado)
    mision_uno = next(
        (
            m
            for m in datos_misiones.get("misiones", [])
            if m.get("numero") == 1
        ),
        {},
    )
    informar(
        "g.2",
        misiones.status_code == 200
        and mision_uno.get("puntos") == 10
        and mision_uno.get("retos_calificados") == 1,
        f"mision 1 -> puntos={mision_uno.get('puntos')},"
        f" retos_calificados={mision_uno.get('retos_calificados')}",
    )

    recalc = cliente.put(
        ruta,
        headers=estado["cabeceras_docente"],
        json={
            "estado": "calificada",
            "items": items_para(criterios, [4, 3, 2]),
        },
    )
    datos_recalc = json_de(recalc, estado)
    puntos_recalc = sum(
        criterio.get("puntos") or 0
        for criterio in datos_recalc.get("criterios", [])
    )
    informar(
        "g.3",
        recalc.status_code == 200 and puntos_recalc == 9,
        f"recalificacion -> {recalc.status_code}, puntos="
        f"{puntos_recalc}",
    )


def probar_h(cliente, estado) -> None:
    reto = estado["retos"]["m2_orden"]
    criterios = reto.get("criterios", [])
    cabeceras = estado["cabeceras_d1"]

    envio = cliente.post(
        "/api/respuestas",
        headers=cabeceras,
        json={
            "reto_id": reto["id"],
            "contenido": {"orden": ["T-01", "T-02", "T-03"]},
        },
    )
    datos_envio = json_de(envio, estado)
    if envio.status_code == 201:
        estado["id_orden_v1"] = datos_envio.get("id")
    informar(
        "h.1",
        envio.status_code == 201
        and datos_envio.get("estado") == "calificada"
        and datos_envio.get("puntos") == 15,
        f"orden correcto -> {envio.status_code}, estado="
        f"{datos_envio.get('estado')}, puntos="
        f"{datos_envio.get('puntos')}",
    )

    auto = cliente.put(
        f"/api/docente/respuestas/{estado.get('id_orden_v1')}/calificacion",
        headers=estado["cabeceras_docente"],
        json={
            "estado": "calificada",
            "items": [
                {
                    "criterio_id": estado["criterio_auto"],
                    "puntos": 5,
                }
            ],
        },
    )
    json_de(auto, estado)
    informar(
        "h.2",
        auto.status_code == 422,
        f"calificar criterio auto -> {auto.status_code},"
        f" {detalle_error(auto)} (se esperaba 422)",
    )

    reabrir = cliente.put(
        f"/api/docente/respuestas/{estado.get('id_orden_v1')}/calificacion",
        headers=estado["cabeceras_docente"],
        json={"estado": "por_corregir", "items": []},
    )
    datos_reabrir = json_de(reabrir, estado)
    informar(
        "h.3",
        reabrir.status_code == 200
        and datos_reabrir.get("estado") == "por_corregir",
        f"reabrir auto -> {reabrir.status_code}, estado="
        f"{datos_reabrir.get('estado')}",
    )

    reenvio = cliente.post(
        "/api/respuestas",
        headers=cabeceras,
        json={
            "reto_id": reto["id"],
            "contenido": {"orden": ["T-02", "T-01", "T-03"]},
        },
    )
    datos_reenvio = json_de(reenvio, estado)
    if reenvio.status_code == 201:
        estado["id_orden_v2"] = datos_reenvio.get("id")
    informar(
        "h.4",
        reenvio.status_code == 201
        and datos_reenvio.get("version") == 2
        and datos_reenvio.get("estado") == "calificada"
        and datos_reenvio.get("puntos") == 5,
        f"reenvio auto -> {reenvio.status_code}, version="
        f"{datos_reenvio.get('version')}, estado="
        f"{datos_reenvio.get('estado')}, puntos="
        f"{datos_reenvio.get('puntos')}",
    )

    consulta = cliente.get(
        "/api/respuestas?mision=2", headers=cabeceras
    )
    datos = json_de(consulta, estado)
    respuestas = datos.get("respuestas", [])
    version_uno = next(
        (item for item in respuestas if item.get("version") == 1), {}
    )
    version_dos = next(
        (item for item in respuestas if item.get("version") == 2), {}
    )
    informar(
        "h.5",
        consulta.status_code == 200
        and version_uno.get("es_vigente") is False
        and version_dos.get("es_vigente") is True
        and version_dos.get("puntos") == 5,
        f"vigencia -> v1={version_uno.get('es_vigente')},"
        f" v2={version_dos.get('es_vigente')}, v2_puntos="
        f"{version_dos.get('puntos')}",
    )


def crear_ajuste(cliente, estado, brigada_id, tipo, puntos, motivo):
    respuesta = cliente.post(
        "/api/docente/ajustes",
        headers=estado["cabeceras_docente"],
        json={
            "brigada_id": brigada_id,
            "tipo": tipo,
            "puntos": puntos,
            "motivo": motivo,
        },
    )
    datos = json_de(respuesta, estado)
    if respuesta.status_code == 201:
        return respuesta, datos, datos.get("id")
    return respuesta, datos, None


def probar_i(cliente, estado) -> None:
    d2 = estado["id_d2"]
    respuestas = []

    r1, d1, id1 = crear_ajuste(
        cliente, estado, d2, "desafio", 5, "desafio uno"
    )
    respuestas.append(("primer desafio", r1.status_code))
    if id1:
        estado["ajuste_ids"]["desafio1"] = id1

    r2, d2_data, id2 = crear_ajuste(
        cliente, estado, d2, "desafio", 5, "desafio dos"
    )
    respuestas.append(("segundo desafio", r2.status_code))
    if id2:
        estado["ajuste_ids"]["desafio2"] = id2

    r3, _, _ = crear_ajuste(
        cliente, estado, d2, "desafio", 5, "desafio tres"
    )
    respuestas.append(("tercer desafio", r3.status_code))

    r4, _, id_archivo = crear_ajuste(
        cliente, estado, d2, "archivo", 5, "aporte al archivo"
    )
    respuestas.append(("primer archivo", r4.status_code))
    if id_archivo:
        estado["ajuste_ids"]["archivo"] = id_archivo

    r5, _, _ = crear_ajuste(
        cliente, estado, d2, "archivo", 5, "segundo archivo"
    )
    respuestas.append(("segundo archivo", r5.status_code))

    r6, _, _ = crear_ajuste(
        cliente, estado, d2, "desafio", 3, "desafio invalido"
    )
    respuestas.append(("desafio puntos 3", r6.status_code))

    r7, _, id_otro = crear_ajuste(
        cliente, estado, d2, "otro", -2, "descuento de prueba"
    )
    respuestas.append(("otro -2", r7.status_code))
    if id_otro:
        estado["ajuste_ids"]["otro"] = id_otro

    r8, _, _ = crear_ajuste(
        cliente, estado, d2, "otro", 0, "cero"
    )
    r9, _, _ = crear_ajuste(
        cliente, estado, d2, "otro", 1, "   "
    )
    r10 = cliente.post(
        "/api/docente/ajustes",
        headers=estado["cabeceras_docente"],
        json={
            "brigada_id": d2,
            "tipo": "bono",
            "puntos": 5,
            "motivo": "tipo invalido",
        },
    )
    json_de(r10, estado)
    r11 = cliente.post(
        "/api/docente/ajustes",
        headers=estado["cabeceras_docente"],
        json={
            "brigada_id": str(uuid4()),
            "tipo": "otro",
            "puntos": 1,
            "motivo": "brigada inexistente",
        },
    )
    json_de(r11, estado)
    respuestas.extend(
        [
            ("otro 0", r8.status_code),
            ("motivo vacio", r9.status_code),
            ("tipo bono", r10.status_code),
            ("brigada inexistente", r11.status_code),
        ]
    )

    esperados = [201, 201, 409, 201, 409, 409, 201, 422, 422, 422, 404]
    informar(
        "i.1",
        [codigo for _, codigo in respuestas] == esperados,
        f"codigos de ajustes -> {respuestas}",
    )

    listado = cliente.get(
        "/api/docente/ajustes?brigada_id=" + d2,
        headers=estado["cabeceras_docente"],
    )
    datos = json_de(listado, estado)
    ajustes = datos if isinstance(datos, list) else []
    fechas = [ajuste.get("creado_en") for ajuste in ajustes]
    ordenadas = fechas == sorted(fechas, reverse=True)
    informar(
        "i.2",
        listado.status_code == 200
        and len(ajustes) == 4
        and ordenadas
        and all(
            ajuste.get("brigada") == "Prueba Docente D2"
            for ajuste in ajustes
        ),
        f"GET ajustes -> {listado.status_code}, total={len(ajustes)},"
        f" orden_desc={ordenadas}, brigada_correcta="
        f"{all(a.get('brigada') == 'Prueba Docente D2' for a in ajustes)}"
        " (éxitos reales: 4)",
    )


def leer_ranking(brigada_id: str) -> dict:
    filas = (
        get_db()
        .table("v_ranking")
        .select("puntos_base, puntos_ajustes, total, nivel")
        .eq("brigada_id", brigada_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    return filas[0] if filas else {}


def probar_j(cliente, estado) -> None:
    d2 = estado["id_d2"]
    ranking = leer_ranking(d2)
    informar(
        "j.1",
        ranking.get("puntos_ajustes") == 13
        and ranking.get("puntos_base") == 0
        and ranking.get("total") == 13,
        f"ranking con ajustes -> {ranking}",
    )

    borrar = cliente.delete(
        f"/api/docente/ajustes/{estado['ajuste_ids']['otro']}",
        headers=estado["cabeceras_docente"],
    )
    json_de(borrar, estado)
    repetido = cliente.delete(
        f"/api/docente/ajustes/{estado['ajuste_ids']['otro']}",
        headers=estado["cabeceras_docente"],
    )
    json_de(repetido, estado)
    ranking = leer_ranking(d2)
    informar(
        "j.2",
        borrar.status_code == 204
        and repetido.status_code == 404
        and ranking.get("puntos_ajustes") == 15,
        f"DELETE -2 -> {borrar.status_code}, repetido ->"
        f" {repetido.status_code}, ajustes={ranking.get('puntos_ajustes')}",
    )

    borrar_desafio = cliente.delete(
        f"/api/docente/ajustes/{estado['ajuste_ids']['desafio1']}",
        headers=estado["cabeceras_docente"],
    )
    json_de(borrar_desafio, estado)
    nuevo, datos_nuevo, id_nuevo = crear_ajuste(
        cliente, estado, d2, "desafio", 5, "desafio de reemplazo"
    )
    if id_nuevo:
        estado["ajuste_ids"]["desafio_nuevo"] = id_nuevo
    ranking = leer_ranking(d2)
    informar(
        "j.3",
        borrar_desafio.status_code == 204
        and nuevo.status_code == 201
        and ranking.get("puntos_ajustes") == 15,
        f"liberar tope -> delete={borrar_desafio.status_code},"
        f" nuevo={nuevo.status_code}, ajustes="
        f"{ranking.get('puntos_ajustes')}",
    )


def probar_k(cliente, estado) -> None:
    d2 = estado["id_d2"]
    ids = []
    codigos = []
    for indice in range(5):
        respuesta, datos, identificador = crear_ajuste(
            cliente,
            estado,
            d2,
            "otro",
            30,
            f"ajuste treinta {indice + 1}",
        )
        codigos.append(respuesta.status_code)
        if identificador:
            ids.append(identificador)
    ranking = leer_ranking(d2)
    informar(
        "k.1",
        codigos == [201] * 5
        and ranking.get("total") == 165
        and ranking.get("nivel") == "solido",
        f"tope 165 -> codigos={codigos}, ranking={ranking}",
    )

    borrados = []
    for identificador in ids:
        respuesta = cliente.delete(
            f"/api/docente/ajustes/{identificador}",
            headers=estado["cabeceras_docente"],
        )
        json_de(respuesta, estado)
        borrados.append(respuesta.status_code)
    informar(
        "k.2",
        borrados == [204] * 5,
        f"borrar cinco ajustes -> {borrados}",
    )


def probar_l(cliente, estado) -> None:
    cabeceras = estado["cabeceras_docente"]

    cerrar = cliente.post(
        "/api/docente/cierre",
        headers=cabeceras,
        json={"cerrado": True},
    )
    datos_cerrar = json_de(cerrar, estado)
    repetir = cliente.post(
        "/api/docente/cierre",
        headers=cabeceras,
        json={"cerrado": True},
    )
    json_de(repetir, estado)
    informar(
        "l.1",
        cerrar.status_code == 200
        and datos_cerrar.get("estado") == "cerrado"
        and datos_cerrar.get("cerrado_en") is not None
        and repetir.status_code == 200,
        f"cierre -> {cerrar.status_code}, estado="
        f"{datos_cerrar.get('estado')}, repetido="
        f"{repetir.status_code}",
    )

    bloqueado = cliente.post(
        "/api/respuestas",
        headers=estado["cabeceras_d2"],
        json={
            "reto_id": estado["retos"]["m1"]["id"],
            "contenido": {"texto": "Intento con juego cerrado"},
        },
    )
    json_de(bloqueado, estado)
    informar(
        "l.2",
        bloqueado.status_code == 403
        and cuerpo(bloqueado).get("detail") == "El juego está cerrado",
        f"envio con juego cerrado -> {bloqueado.status_code},"
        f" {detalle_error(bloqueado)}",
    )

    recalificar = cliente.put(
        f"/api/docente/respuestas/{estado['id_resp_v2']}/calificacion",
        headers=cabeceras,
        json={
            "estado": "calificada",
            "items": items_para(
                estado["criterios_m1"], [4, 3, 3]
            ),
        },
    )
    json_de(recalificar, estado)
    informar(
        "l.3",
        recalificar.status_code == 200,
        f"calificar con juego cerrado -> {recalificar.status_code}",
    )

    reabrir = cliente.post(
        "/api/docente/cierre",
        headers=cabeceras,
        json={"cerrado": False},
    )
    datos_reabrir = json_de(reabrir, estado)
    informar(
        "l.4",
        reabrir.status_code == 200
        and datos_reabrir.get("estado") == "en_curso"
        and datos_reabrir.get("cerrado_en") is None,
        f"reabrir -> {reabrir.status_code}, estado="
        f"{datos_reabrir.get('estado')}, cerrado_en="
        f"{datos_reabrir.get('cerrado_en')}",
    )

    invalido = cliente.post(
        "/api/docente/cierre",
        headers=cabeceras,
        json={"cerrado": "quizas"},
    )
    json_de(invalido, estado)
    informar(
        "l.5",
        invalido.status_code == 422,
        f"cierre invalido -> {invalido.status_code} (se esperaba 422)",
    )


def probar_m(estado) -> None:
    rutas = []
    for indice, datos in enumerate(estado["respuestas_json"]):
        rutas.extend(
            rutas_de_clave(datos, "clave", f"respuesta[{indice}]")
        )
    informar(
        "m",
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
    ajustes = base.table("ajustes").select("id").execute().data or []

    informar(
        "n.1",
        not errores_misiones
        and actual_misiones == estado["misiones_originales"],
        f"misiones restauradas={actual_misiones}, originales="
        f"{estado['misiones_originales']}, errores={errores_misiones}",
    )
    informar(
        "n.2",
        not errores_juego and actual_juego == estado["juego_original"],
        f"juego restaurado={actual_juego}, original="
        f"{estado['juego_original']}, errores={errores_juego}",
    )
    informar(
        "n.3",
        not errores_borrado and not fuera and not restantes,
        f"fuera_de_PRUEBA_1_4={fuera}, brigadas_propias_restantes="
        f"{restantes}, errores={errores_borrado}",
    )
    informar(
        "n.4",
        len(respuestas) == 0
        and len(calificaciones) == 0
        and len(ajustes) == 0,
        f"respuestas={len(respuestas)},"
        f" calificaciones={len(calificaciones)},"
        f" ajustes={len(ajustes)}",
    )


def main() -> int:
    print("Pruebas del docente: pendientes, calificacion y ajustes")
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
        "cabeceras_docente": cabeceras_docente,
        "retos": {},
        "criterios_m1": [],
        "criterio_otro_reto": None,
        "criterio_auto": None,
        "id_resp_v1": None,
        "id_resp_v2": None,
        "id_orden_v1": None,
        "id_orden_v2": None,
        "ajuste_ids": {},
        "respuestas_json": [],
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
        ejecutar_seguro("m", probar_m, estado)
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
                "n",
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
