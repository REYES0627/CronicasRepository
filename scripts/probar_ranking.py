"""Pruebas del ranking, la pantalla final y los resultados del docente.

Ejecutar con: uv run python scripts/probar_ranking.py

Solo crea las brigadas PRUEBA-TMP-K1 a PRUEBA-TMP-K5 y modifica misiones.activa,
juego.estado y brigadas.activa de K5. Todo se restaura y se borra en un bloque
finally, incluso si alguna comprobacion falla.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import get_db
from app.main import app
from app.services.final import (
    MENSAJE_CIERRE,
    NOTA_NIVEL,
    mision_a_reforzar,
    textos_nivel,
)

CODIGOS_FIJOS = {"PRUEBA-1", "PRUEBA-2", "PRUEBA-3", "PRUEBA-4"}
CODIGO_K1 = "PRUEBA-TMP-K1"
CODIGO_K2 = "PRUEBA-TMP-K2"
CODIGO_K3 = "PRUEBA-TMP-K3"
CODIGO_K4 = "PRUEBA-TMP-K4"
CODIGO_K5 = "PRUEBA-TMP-K5"
CODIGOS_TMP = [
    CODIGO_K1,
    CODIGO_K2,
    CODIGO_K3,
    CODIGO_K4,
    CODIGO_K5,
]
NOMBRES = {
    CODIGO_K1: "Prueba Ranking K1",
    CODIGO_K2: "Prueba Ranking K2",
    CODIGO_K3: "Prueba Ranking K3",
    CODIGO_K4: "Prueba Ranking K4",
    CODIGO_K5: "Prueba Ranking K5",
}
NIVELES = ("solido", "consolidacion", "por_reforzar")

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


def crear_ajuste(cliente, estado, brigada_id, tipo, puntos, motivo):
    """Crea un ajuste manual con la clave del docente."""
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
    return respuesta, datos


def enviar_texto(
    cliente, estado, codigo, reto_id, texto, evidencias=None
):
    """Envia una respuesta de tipo texto con la cabecera de la brigada."""
    contenido = {"texto": texto}
    if evidencias is not None:
        contenido["evidencias"] = evidencias
    respuesta = cliente.post(
        "/api/respuestas",
        headers={"X-Codigo-Brigada": codigo},
        json={"reto_id": reto_id, "contenido": contenido},
    )
    datos = json_de(respuesta, estado)
    return respuesta, datos


def obtener_criterios(cliente, estado, respuesta_id):
    """Lee el detalle de una respuesta y devuelve sus criterios ordenados."""
    respuesta = cliente.get(
        f"/api/docente/respuestas/{respuesta_id}",
        headers=estado["cabeceras_docente"],
    )
    datos = json_de(respuesta, estado)
    criterios = sorted(
        datos.get("criterios", []),
        key=lambda criterio: criterio.get("orden", 0),
    )
    return respuesta, datos, criterios


def calificar_por_valores(
    cliente, estado, respuesta_id, valores=None
):
    """Califica una respuesta con los valores dados o con el maximo."""
    respuesta, datos, criterios = obtener_criterios(
        cliente, estado, respuesta_id
    )
    if respuesta.status_code != 200:
        return respuesta, datos
    if valores is None:
        valores = [
            int(criterio.get("puntos_max") or 0)
            for criterio in criterios
        ]
    if len(criterios) != len(valores):
        return respuesta, datos

    items = [
        {
            "criterio_id": criterio["id"],
            "puntos": int(valores[indice]),
            "retroalimentacion": None,
        }
        for indice, criterio in enumerate(criterios)
    ]
    calificacion = cliente.put(
        f"/api/docente/respuestas/{respuesta_id}/calificacion",
        headers=estado["cabeceras_docente"],
        json={"estado": "calificada", "items": items},
    )
    return calificacion, json_de(calificacion, estado)


def cargar_estado_inicial(estado: dict) -> None:
    """Guarda el estado original de misiones, juego y brigadas fijas."""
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
    brigadas = (
        cliente.table("brigadas")
        .select("codigo, nombre")
        .execute()
        .data
        or []
    )
    estado["nombres_fijos"] = {
        fila["codigo"]: fila["nombre"]
        for fila in brigadas
        if fila["codigo"] in CODIGOS_FIJOS
    }


def preparar(cliente, cabeceras_docente, estado) -> None:
    """Prepara misiones, brigadas y el escenario completo del ranking."""
    pasos: list[tuple[str, bool]] = []

    for numero, activa in ((1, True), (2, False), (3, False), (4, True)):
        respuesta = fijar_mision(
            cliente,
            cabeceras_docente,
            estado["ids_misiones"].get(numero),
            activa,
        )
        pasos.append((f"mision {numero} activa={activa}", respuesta.status_code == 200))

    ids_por_codigo = {}
    for codigo in CODIGOS_TMP:
        ids_por_codigo[codigo] = crear_brigada(
            cliente,
            cabeceras_docente,
            estado,
            codigo,
            NOMBRES[codigo],
        )
    estado["ids_por_codigo"] = ids_por_codigo
    pasos.append(
        (
            "crear K1 a K5",
            all(ids_por_codigo.get(codigo) for codigo in CODIGOS_TMP),
        )
    )

    if ids_por_codigo.get(CODIGO_K5):
        try:
            get_db().table("brigadas").update({"activa": False}).eq(
                "id", ids_por_codigo[CODIGO_K5]
            ).execute()
            pasos.append(("desactivar K5", True))
        except Exception as error:
            pasos.append(
                (
                    "desactivar K5",
                    False,
                )
            )
            print(
                "  aviso: no se pudo desactivar K5:"
                f" {type(error).__name__}"
            )

    cabeceras_k1 = {"X-Codigo-Brigada": CODIGO_K1}
    detalle_uno = json_de(
        cliente.get(
            f"/api/misiones/{estado['ids_misiones'][1]}",
            headers=cabeceras_k1,
        ),
        estado,
    )
    detalle_cuatro = json_de(
        cliente.get(
            f"/api/misiones/{estado['ids_misiones'][4]}",
            headers=cabeceras_k1,
        ),
        estado,
    )
    estado["retos_m1"] = sorted(
        detalle_uno.get("retos", []),
        key=lambda reto: reto.get("orden", 0),
    )
    estado["retos_m4"] = sorted(
        detalle_cuatro.get("retos", []),
        key=lambda reto: reto.get("orden", 0),
    )
    pasos.append(
        (
            "leer retos",
            len(estado["retos_m1"]) == 3
            and len(estado["retos_m4"]) >= 1,
        )
    )

    k1 = ids_por_codigo.get(CODIGO_K1)
    k2 = ids_por_codigo.get(CODIGO_K2)
    k3 = ids_por_codigo.get(CODIGO_K3)
    k4 = ids_por_codigo.get(CODIGO_K4)

    if k1:
        for indice in range(5):
            respuesta, _ = crear_ajuste(
                cliente,
                estado,
                k1,
                "otro",
                30,
                f"ajuste de ranking K1 {indice + 1}",
            )
            pasos.append(
                (f"K1 ajuste {indice + 1}", respuesta.status_code == 201)
            )

    if k2:
        for indice, reto in enumerate(estado["retos_m1"]):
            respuesta, datos = enviar_texto(
                cliente,
                estado,
                CODIGO_K2,
                reto["id"],
                f"Respuesta K2 para la mision uno {indice + 1}",
            )
            correcto = respuesta.status_code == 201
            if correcto:
                calificacion, _ = calificar_por_valores(
                    cliente, estado, datos.get("id")
                )
                correcto = calificacion.status_code == 200
            pasos.append((f"K2 reto {indice + 1}", correcto))

        for indice in range(2):
            respuesta, _ = crear_ajuste(
                cliente,
                estado,
                k2,
                "otro",
                30,
                f"ajuste de ranking K2 {indice + 1}",
            )
            pasos.append(
                (f"K2 ajuste {indice + 1}", respuesta.status_code == 201)
            )

    if k3 and estado["retos_m4"]:
        reto = estado["retos_m4"][0]
        respuesta, datos = enviar_texto(
            cliente,
            estado,
            CODIGO_K3,
            reto["id"],
            "Expediente de K3 sobre la resistencia de La Breña.",
            ["E-01", "T-02"],
        )
        correcto = respuesta.status_code == 201
        if correcto:
            calificacion, _ = calificar_por_valores(
                cliente, estado, datos.get("id"), [10, 0, 0, 0, 0]
            )
            correcto = calificacion.status_code == 200
        pasos.append(("K3 reto mision 4", correcto))

    if k4:
        respuesta, _ = crear_ajuste(
            cliente,
            estado,
            k4,
            "otro",
            10,
            "ajuste de ranking K4",
        )
        pasos.append(("K4 ajuste", respuesta.status_code == 201))

    fallos = [descripcion for descripcion, ok in pasos if not ok]
    informar(
        "prep",
        not fallos,
        f"pasos={len(pasos)}, fallos={fallos}",
    )


def leer_ranking(cliente, estado, codigo=None):
    """Consulta el ranking publico, con cabecera opcional."""
    cabeceras = (
        {"X-Codigo-Brigada": codigo} if codigo is not None else {}
    )
    respuesta = cliente.get("/api/ranking", headers=cabeceras)
    datos = json_de(respuesta, estado)
    return respuesta, datos


def filas_por_nombre(datos: dict) -> dict[str, dict]:
    """Indexa las filas del ranking por nombre de brigada."""
    filas = datos.get("brigadas", []) if isinstance(datos, dict) else []
    return {
        fila.get("nombre"): fila
        for fila in filas
        if isinstance(fila, dict)
    }


def probar_unitarias() -> None:
    """Pruebas unitarias sin red de app/services/final.py."""
    esperados = {
        "solido": {
            "titulo": "¡Archivo restaurado!",
            "mensaje": (
                "Felicitaciones, historiadores: su expediente es sólido "
                "y la historia de La Breña vuelve a estar en orden."
            ),
            "sombra_estado": "desaparece",
            "sombra_texto": (
                "La Sombra desaparece. El sello ERROR 404 se reemplaza "
                "por un sello dorado de archivo restaurado."
            ),
        },
        "consolidacion": {
            "titulo": "Casi lo logras",
            "mensaje": (
                "Han recuperado gran parte del archivo. Revisen lo que "
                "aún falta para completar el expediente."
            ),
            "sombra_estado": "se_debilita",
            "sombra_texto": (
                "La Sombra se debilita, pero todavía quedan documentos "
                "sin recuperar."
            ),
        },
        "por_reforzar": {
            "titulo": "El archivo todavía te necesita",
            "mensaje": (
                "Ya recuperaron parte de la historia. Con una nueva "
                "mirada a las evidencias pueden seguir "
                "reconstruyéndola."
            ),
            "sombra_estado": "sigue",
            "sombra_texto": (
                "La Sombra sigue en el archivo, pero ya le quitaron "
                "parte de sus alteraciones."
            ),
        },
    }
    textos_ok = all(
        textos_nivel(nivel) == esperado
        for nivel, esperado in esperados.items()
    )
    desconocido = error_de(lambda: textos_nivel("otro"))
    todos_los_textos = [MENSAJE_CIERRE, NOTA_NIVEL]
    for nivel in NIVELES:
        textos = textos_nivel(nivel)
        todos_los_textos.extend(
            [
                textos["titulo"],
                textos["mensaje"],
                textos["sombra_texto"],
            ]
        )
    sin_perdiste = all(
        "perdiste" not in texto.lower()
        for texto in todos_los_textos
    )
    informar(
        "u1",
        textos_ok and desconocido is not None and sin_perdiste,
        f"textos exactos={textos_ok}, nivel desconocido={desconocido!r},"
        f" sin 'perdiste'={sin_perdiste}",
    )

    misiones = [
        {"numero": 1, "titulo": "Uno", "porcentaje": 40, "sello": False},
        {"numero": 3, "titulo": "Tres", "porcentaje": 20, "sello": False},
        {"numero": 2, "titulo": "Dos", "porcentaje": 20, "sello": False},
    ]
    menor = mision_a_reforzar(misiones)
    todas_con_sello = mision_a_reforzar(
        [
            {"numero": 1, "titulo": "Uno", "porcentaje": 80, "sello": True},
            {"numero": 2, "titulo": "Dos", "porcentaje": 100, "sello": True},
        ]
    )
    vacia = mision_a_reforzar([])
    u2_ok = (
        menor == {"numero": 2, "titulo": "Dos"}
        and todas_con_sello is None
        and vacia is None
    )
    informar(
        "u2",
        u2_ok,
        f"menor porcentaje y desempate={menor},"
        f" todas_con_sello={todas_con_sello}, vacia={vacia}",
    )


def probar_a(cliente, estado) -> None:
    respuesta, datos = leer_ranking(cliente, estado)
    filas = datos.get("brigadas", []) if isinstance(datos, dict) else []
    nombres = {
        fila.get("nombre") for fila in filas if isinstance(fila, dict)
    }
    tmp_esperadas = [NOMBRES[codigo] for codigo in CODIGOS_TMP[:4]]
    fijos_esperados = list(estado["nombres_fijos"].values())
    presentes = all(nombre in nombres for nombre in tmp_esperadas)
    fijos = all(nombre in nombres for nombre in fijos_esperados)
    ausente_k5 = NOMBRES[CODIGO_K5] not in nombres
    informar(
        "a",
        respuesta.status_code == 200
        and datos.get("juego_cerrado") is False
        and presentes
        and fijos
        and ausente_k5,
        f"ranking publico -> {respuesta.status_code}, juego_cerrado="
        f"{datos.get('juego_cerrado')}, K1_K4={presentes},"
        f" fijas={fijos}, K5_ausente={ausente_k5},"
        f" filas={len(filas)}",
    )


def probar_b(cliente, estado) -> None:
    respuesta, datos = leer_ranking(cliente, estado)
    filas = datos.get("brigadas", []) if isinstance(datos, dict) else []
    por_nombre = filas_por_nombre(datos)

    k1 = por_nombre.get(NOMBRES[CODIGO_K1], {})
    k2 = por_nombre.get(NOMBRES[CODIGO_K2], {})
    k3 = por_nombre.get(NOMBRES[CODIGO_K3], {})
    k4 = por_nombre.get(NOMBRES[CODIGO_K4], {})

    valores_ok = (
        k1.get("total") == 150
        and k1.get("nivel") == "solido"
        and k1.get("posicion") == 1
        and k2.get("total") == 90
        and k2.get("nivel") == "consolidacion"
        and k2.get("posicion") == 2
        and k3.get("total") == 10
        and k4.get("total") == 10
        and k3.get("posicion") == 3
        and k4.get("posicion") == 4
    )

    fijas = [
        por_nombre.get(nombre)
        for nombre in estado["nombres_fijos"].values()
    ]
    fijas_ok = all(
        fila is not None
        and fila.get("total") == 0
        and fila.get("nivel") == "por_reforzar"
        and fila.get("posicion") == 5
        for fila in fijas
    )
    posiciones = [
        fila.get("posicion") for fila in filas if isinstance(fila, dict)
    ]
    orden_ok = posiciones == sorted(posiciones)

    informar(
        "b",
        respuesta.status_code == 200
        and valores_ok
        and fijas_ok
        and orden_ok,
        f"K1=({k1.get('total')},{k1.get('nivel')},{k1.get('posicion')}),"
        f" K2=({k2.get('total')},{k2.get('nivel')},"
        f"{k2.get('posicion')}), K3_pos={k3.get('posicion')},"
        f" K4_pos={k4.get('posicion')}, fijas_ok={fijas_ok},"
        f" orden_por_posicion={orden_ok}, posiciones={posiciones}",
    )


def probar_c(cliente, estado) -> None:
    _, datos = leer_ranking(cliente, estado)
    por_nombre = filas_por_nombre(datos)
    vista = (
        get_db()
        .table("v_ranking")
        .select("brigada_id, nombre, total, nivel, posicion")
        .execute()
        .data
        or []
    )
    fallos = []
    for fila in vista:
        api = por_nombre.get(fila["nombre"])
        if api is None:
            fallos.append(f"{fila['nombre']}: ausente en la API")
            continue
        if (
            api.get("total") != fila.get("total")
            or api.get("nivel") != fila.get("nivel")
            or api.get("posicion") != fila.get("posicion")
        ):
            fallos.append(
                f"{fila['nombre']}: api="
                f"({api.get('total')},{api.get('nivel')},"
                f"{api.get('posicion')}) vista="
                f"({fila.get('total')},{fila.get('nivel')},"
                f"{fila.get('posicion')})"
            )
    informar(
        "c",
        bool(vista) and not fallos,
        f"filas de v_ranking={len(vista)}, diferencias={fallos}",
    )


def probar_d(cliente, estado) -> None:
    _, datos = leer_ranking(cliente, estado)
    por_nombre = filas_por_nombre(datos)
    k2 = por_nombre.get(NOMBRES[CODIGO_K2], {})
    k3 = por_nombre.get(NOMBRES[CODIGO_K3], {})

    avance_k2 = k2.get("avance", [])
    numeros_k2 = [
        avance.get("numero") for avance in avance_k2
    ]
    mision_uno = next(
        (
            avance
            for avance in avance_k2
            if avance.get("numero") == 1
        ),
        {},
    )
    otras = [
        avance
        for avance in avance_k2
        if avance.get("numero") != 1
    ]
    k2_ok = (
        len(avance_k2) == 4
        and numeros_k2 == [1, 2, 3, 4]
        and mision_uno.get("porcentaje") == 100
        and mision_uno.get("sello") is True
        and all(
            avance.get("porcentaje") == 0
            and avance.get("sello") is False
            for avance in otras
        )
    )

    avance_k3 = k3.get("avance", [])
    mision_cuatro = next(
        (
            avance
            for avance in avance_k3
            if avance.get("numero") == 4
        ),
        {},
    )
    k3_ok = (
        len(avance_k3) == 4
        and mision_cuatro.get("porcentaje") == 17
        and mision_cuatro.get("sello") is False
    )

    informar(
        "d",
        k2_ok and k3_ok,
        f"K2 avance={avance_k2}, K3 avance={avance_k3}",
    )


def probar_e(cliente, estado) -> None:
    respuesta, datos = leer_ranking(cliente, estado, CODIGO_K1)
    filas = datos.get("brigadas", []) if isinstance(datos, dict) else []
    mias = [
        fila.get("nombre")
        for fila in filas
        if isinstance(fila, dict) and fila.get("es_mia") is True
    ]
    con_codigo = respuesta.status_code == 200 and mias == [
        NOMBRES[CODIGO_K1]
    ]

    inexistente, datos_inexistente = leer_ranking(
        cliente, estado, "PRUEBA-TMP-NO-EXISTE"
    )
    filas_inexistente = (
        datos_inexistente.get("brigadas", [])
        if isinstance(datos_inexistente, dict)
        else []
    )
    ninguna_inexistente = not any(
        fila.get("es_mia") for fila in filas_inexistente
    )

    sin_cabecera, datos_sin = leer_ranking(cliente, estado)
    filas_sin = (
        datos_sin.get("brigadas", [])
        if isinstance(datos_sin, dict)
        else []
    )
    ninguna_sin = not any(fila.get("es_mia") for fila in filas_sin)

    informar(
        "e",
        con_codigo
        and inexistente.status_code == 200
        and ninguna_inexistente
        and sin_cabecera.status_code == 200
        and ninguna_sin,
        f"K1 es_mia={mias}, inexistente ->"
        f" {inexistente.status_code} ninguna={ninguna_inexistente},"
        f" sin cabecera -> {sin_cabecera.status_code}"
        f" ninguna={ninguna_sin}",
    )


def probar_f(cliente, estado) -> None:
    _, datos = leer_ranking(cliente, estado)
    rutas = []
    for nombre in ("id", "brigada_id", "codigo", "clave"):
        rutas.extend(rutas_de_clave(datos, nombre))
    informar(
        "f",
        not rutas,
        f"claves privadas encontradas en el ranking={rutas}",
    )


def probar_g(cliente, estado) -> None:
    sin_cabecera = cliente.get("/api/final")
    json_de(sin_cabecera, estado)

    con_cabecera = cliente.get(
        "/api/final", headers={"X-Codigo-Brigada": CODIGO_K1}
    )
    datos = json_de(con_cabecera, estado)
    informar(
        "g",
        sin_cabecera.status_code == 401
        and con_cabecera.status_code == 403
        and datos.get("detail") == "El juego aún no ha terminado",
        f"final sin cabecera -> {sin_cabecera.status_code},"
        f" con K1 en curso -> {con_cabecera.status_code},"
        f" {detalle_error(con_cabecera)}",
    )


def final_de(cliente, estado, codigo):
    """Consulta la pantalla final de una brigada."""
    respuesta = cliente.get(
        "/api/final", headers={"X-Codigo-Brigada": codigo}
    )
    datos = json_de(respuesta, estado)
    return respuesta, datos


def probar_h(cliente, estado) -> None:
    cerrar = cliente.post(
        "/api/docente/cierre",
        headers=estado["cabeceras_docente"],
        json={"cerrado": True},
    )
    json_de(cerrar, estado)

    ranking_cerrado, datos_ranking = leer_ranking(cliente, estado)

    k1_respuesta, k1 = final_de(cliente, estado, CODIGO_K1)
    k2_respuesta, k2 = final_de(cliente, estado, CODIGO_K2)
    k3_respuesta, k3 = final_de(cliente, estado, CODIGO_K3)
    k5_respuesta = cliente.get(
        "/api/final", headers={"X-Codigo-Brigada": CODIGO_K5}
    )
    json_de(k5_respuesta, estado)

    misiones_k1 = k1.get("misiones", [])
    numeros_k1 = [
        mision.get("numero") for mision in misiones_k1
    ]
    k1_ok = (
        k1_respuesta.status_code == 200
        and k1.get("nivel") == "solido"
        and k1.get("titulo") == "¡Archivo restaurado!"
        and k1.get("sombra_estado") == "desaparece"
        and len(misiones_k1) == 4
        and numeros_k1 == [1, 2, 3, 4]
        and k1.get("total") == 150
        and k1.get("mensaje_cierre") == MENSAJE_CIERRE
        and k1.get("nota_nivel") == NOTA_NIVEL
    )

    mision_uno_k2 = next(
        (
            mision
            for mision in k2.get("misiones", [])
            if mision.get("numero") == 1
        ),
        {},
    )
    reforzar_k2 = k2.get("mision_a_reforzar") or {}
    k2_ok = (
        k2_respuesta.status_code == 200
        and k2.get("nivel") == "consolidacion"
        and k2.get("titulo") == "Casi lo logras"
        and k2.get("sombra_estado") == "se_debilita"
        and mision_uno_k2.get("porcentaje") == 100
        and mision_uno_k2.get("sello") is True
        and reforzar_k2.get("numero") == 2
    )

    mision_cuatro_k3 = next(
        (
            mision
            for mision in k3.get("misiones", [])
            if mision.get("numero") == 4
        ),
        {},
    )
    reforzar_k3 = k3.get("mision_a_reforzar") or {}
    k3_ok = (
        k3_respuesta.status_code == 200
        and k3.get("nivel") == "por_reforzar"
        and k3.get("titulo") == "El archivo todavía te necesita"
        and k3.get("sombra_estado") == "sigue"
        and mision_cuatro_k3.get("puntos") == 10
        and reforzar_k3.get("numero") == 1
    )

    informar(
        "h",
        cerrar.status_code == 200
        and datos_ranking.get("juego_cerrado") is True
        and k1_ok
        and k2_ok
        and k3_ok
        and k5_respuesta.status_code == 403,
        f"cierre -> {cerrar.status_code}, ranking_cerrado="
        f"{datos_ranking.get('juego_cerrado')}, K1={k1.get('nivel')},"
        f" K2=({k2.get('nivel')},{reforzar_k2.get('numero')}),"
        f" K3=({k3.get('nivel')},{reforzar_k3.get('numero')}),"
        f" K5 -> {k5_respuesta.status_code}, k1_ok={k1_ok},"
        f" k2_ok={k2_ok}, k3_ok={k3_ok}",
    )


def probar_i(cliente, estado) -> None:
    reabrir = cliente.post(
        "/api/docente/cierre",
        headers=estado["cabeceras_docente"],
        json={"cerrado": False},
    )
    json_de(reabrir, estado)

    _, datos_final = final_de(cliente, estado, CODIGO_K1)
    _, datos_ranking = leer_ranking(cliente, estado)

    informar(
        "i",
        reabrir.status_code == 200
        and datos_final.get("detail") == "El juego aún no ha terminado"
        and datos_ranking.get("juego_cerrado") is False,
        f"reabrir -> {reabrir.status_code}, final detail="
        f"{datos_final.get('detail')!r}, ranking_cerrado="
        f"{datos_ranking.get('juego_cerrado')}",
    )


def probar_j(cliente, estado) -> None:
    sin_clave = cliente.get("/api/docente/resultados")
    json_de(sin_clave, estado)

    con_clave = cliente.get(
        "/api/docente/resultados",
        headers=estado["cabeceras_docente"],
    )
    datos = json_de(con_clave, estado)
    brigadas = datos.get("brigadas", []) if isinstance(datos, dict) else []
    conteo = (
        datos.get("conteo_niveles", {})
        if isinstance(datos, dict)
        else {}
    )

    niveles: dict[str, int] = {}
    for brigada in brigadas:
        nivel = brigada.get("nivel")
        niveles[nivel] = niveles.get(nivel, 0) + 1

    suma = sum(int(conteo.get(nivel) or 0) for nivel in NIVELES)
    conteo_ok = suma == len(brigadas) and all(
        int(conteo.get(nivel) or 0) == niveles.get(nivel, 0)
        for nivel in NIVELES
    )

    campos_ok = all(
        brigada.get("brigada_id")
        and brigada.get("codigo")
        and "puntos_base" in brigada
        and "puntos_ajustes" in brigada
        and "puntos_mision4" in brigada
        and len(brigada.get("misiones", [])) == 4
        for brigada in brigadas
    )

    por_codigo = {
        brigada.get("codigo"): brigada for brigada in brigadas
    }
    k2 = por_codigo.get(CODIGO_K2, {})
    k3 = por_codigo.get(CODIGO_K3, {})
    k2_ok = (
        k2.get("puntos_base") == 30
        and k2.get("puntos_ajustes") == 60
    )
    k3_ok = k3.get("puntos_mision4") == 10
    k5_ausente = CODIGO_K5 not in por_codigo
    rutas = rutas_de_clave(datos, "clave")

    informar(
        "j",
        sin_clave.status_code == 401
        and con_clave.status_code == 200
        and conteo_ok
        and campos_ok
        and k2_ok
        and k3_ok
        and k5_ausente
        and not rutas,
        f"sin clave -> {sin_clave.status_code}, con clave ->"
        f" {con_clave.status_code}, conteo={conteo},"
        f" suma={suma}, brigadas={len(brigadas)},"
        f" conteo_ok={conteo_ok}, campos_ok={campos_ok},"
        f" K2=({k2.get('puntos_base')},{k2.get('puntos_ajustes')}),"
        f" K3_m4={k3.get('puntos_mision4')},"
        f" K5_ausente={k5_ausente}, 'clave'={rutas}",
    )


def probar_k(estado) -> None:
    rutas = []
    for indice, datos in enumerate(estado["respuestas_json"]):
        rutas.extend(
            rutas_de_clave(datos, "clave", f"respuesta[{indice}]")
        )
    informar(
        "k",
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
                errores_juego.append(
                    f"{type(error).__name__}: {error}"
                )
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
        "l.1",
        not errores_misiones
        and actual_misiones == estado["misiones_originales"],
        f"misiones restauradas={actual_misiones}, originales="
        f"{estado['misiones_originales']}, errores={errores_misiones}",
    )
    informar(
        "l.2",
        not errores_juego and actual_juego == estado["juego_original"],
        f"juego restaurado={actual_juego}, original="
        f"{estado['juego_original']}, errores={errores_juego}",
    )
    informar(
        "l.3",
        not errores_borrado and not fuera and not restantes,
        f"fuera_de_PRUEBA_1_4={fuera}, brigadas_propias_restantes="
        f"{restantes}, errores={errores_borrado}",
    )
    informar(
        "l.4",
        len(respuestas) == 0
        and len(calificaciones) == 0
        and len(ajustes) == 0,
        f"respuestas={len(respuestas)},"
        f" calificaciones={len(calificaciones)},"
        f" ajustes={len(ajustes)}",
    )


def main() -> int:
    print(
        "Pruebas de ranking, pantalla final y resultados del docente"
    )
    print("-" * 60)

    cabeceras_docente = {
        "X-Clave-Docente": get_settings().docente_clave
    }
    cliente = TestClient(app, raise_server_exceptions=False)
    estado = {
        "misiones_originales": {},
        "ids_misiones": {},
        "juego_original": None,
        "nombres_fijos": {},
        "ids_brigadas": [],
        "ids_por_codigo": {},
        "cabeceras_docente": cabeceras_docente,
        "retos_m1": [],
        "retos_m4": [],
        "respuestas_json": [],
    }

    cargar_estado_inicial(estado)
    ejecutar_seguro("unitarias", probar_unitarias)

    try:
        ejecutar_seguro(
            "preparacion",
            preparar,
            cliente,
            cabeceras_docente,
            estado,
        )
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
        ejecutar_seguro("k", probar_k, estado)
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
                "l",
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
