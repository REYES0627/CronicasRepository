"""Prueba de extremo a extremo de misiones.

Ejecutar con: uv run python scripts/probar_misiones.py

Solo modifica misiones.activa mediante el PATCH del docente. Guarda el estado
original al inicio y lo restaura en un bloque finally.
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
from app.services.misiones import calcular_estado_mision, mezclar_estable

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


def ejecutar_seguro(nombre: str, funcion, *argumentos) -> None:
    """Ejecuta una comprobacion y reporta cualquier excepcion inesperada."""
    try:
        funcion(*argumentos)
    except Exception as error:
        informar(
            nombre,
            False,
            f"error inesperado: {type(error).__name__}: {error}",
        )


def id_de_mision(estado: dict, numero: int) -> int:
    """Devuelve el id de una mision por su numero."""
    return estado["ids_por_numero"].get(numero, numero)


def fijar_mision(
    cliente: TestClient, cabeceras: dict, mision_id: int, activa: bool
):
    """Activa o cierra una mision mediante el PATCH del docente."""
    return cliente.patch(
        f"/api/docente/misiones/{mision_id}",
        headers=cabeceras,
        json={"activa": activa},
    )


def cargar_original(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    """Guarda el estado original de activa de las 4 misiones."""
    respuesta = cliente.get("/api/docente/misiones", headers=cabeceras)
    datos = cuerpo(respuesta)
    if respuesta.status_code == 200 and isinstance(datos, list):
        estado["estado_original"] = {
            fila["numero"]: bool(fila["activa"]) for fila in datos
        }
        estado["ids_por_numero"] = {
            fila["numero"]: fila["id"] for fila in datos
        }
        return

    filas = (
        get_db()
        .table("misiones")
        .select("id, numero, activa")
        .order("numero")
        .execute()
        .data
        or []
    )
    estado["estado_original"] = {
        fila["numero"]: bool(fila["activa"]) for fila in filas
    }
    estado["ids_por_numero"] = {
        fila["numero"]: fila["id"] for fila in filas
    }


def probar_a(cliente: TestClient, cabeceras: dict) -> None:
    respuesta = cliente.get("/api/misiones")
    informar(
        "a.1",
        respuesta.status_code == 401,
        f"sin cabecera -> {respuesta.status_code} (se esperaba 401)",
    )

    respuesta = cliente.get("/api/misiones", headers=cabeceras)
    datos = cuerpo(respuesta)
    misiones = datos.get("misiones", []) if isinstance(datos, dict) else []
    numeros = [mision.get("numero") for mision in misiones]
    cerradas_ok = all(
        mision.get("estado") == "cerrada"
        for mision in misiones
        if not mision.get("activa")
    )
    informar(
        "a.2",
        respuesta.status_code == 200
        and isinstance(datos, dict)
        and datos.get("juego_cerrado") is False
        and numeros == [1, 2, 3, 4]
        and cerradas_ok,
        f"con PRUEBA-1 -> {respuesta.status_code}, misiones={len(misiones)},"
        f" numeros={numeros}, juego_cerrado={datos.get('juego_cerrado')},"
        f" inactivas_cerradas={cerradas_ok}",
    )


def probar_b(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    respuesta = cliente.get("/api/docente/misiones")
    informar(
        "b.1",
        respuesta.status_code == 401,
        f"sin clave -> {respuesta.status_code} (se esperaba 401)",
    )

    respuesta = cliente.get(
        "/api/docente/misiones", headers=cabeceras
    )
    datos = cuerpo(respuesta)
    numeros = (
        [fila.get("numero") for fila in datos]
        if isinstance(datos, list)
        else []
    )
    if respuesta.status_code == 200 and isinstance(datos, list):
        estado["estado_original"] = {
            fila["numero"]: bool(fila["activa"]) for fila in datos
        }
        estado["ids_por_numero"] = {
            fila["numero"]: fila["id"] for fila in datos
        }
    informar(
        "b.2",
        respuesta.status_code == 200
        and isinstance(datos, list)
        and numeros == [1, 2, 3, 4],
        f"con clave -> {respuesta.status_code}, misiones={len(datos) if isinstance(datos, list) else '?'},"
        f" numeros={numeros} (se esperaban 4 ordenadas)",
    )


def probar_c(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    id_uno = id_de_mision(estado, 1)

    respuesta = cliente.patch(
        f"/api/docente/misiones/{id_uno}",
        json={"activa": True},
    )
    informar(
        "c.1",
        respuesta.status_code == 401,
        f"PATCH sin clave -> {respuesta.status_code} (se esperaba 401)",
    )

    respuesta = cliente.patch(
        "/api/docente/misiones/999999",
        headers=cabeceras,
        json={"activa": True},
    )
    informar(
        "c.2",
        respuesta.status_code == 404
        and cuerpo(respuesta).get("detail") == "La misión no existe",
        f"PATCH id inexistente -> {respuesta.status_code},"
        f" {detalle_error(respuesta)} (se esperaba 404)",
    )

    respuesta = cliente.patch(
        f"/api/docente/misiones/{id_uno}",
        headers=cabeceras,
        json={"activa": "talvez"},
    )
    informar(
        "c.3",
        respuesta.status_code == 422,
        f"PATCH activa='talvez' -> {respuesta.status_code} (se esperaba 422)",
    )

    respuesta = cliente.patch(
        f"/api/docente/misiones/{id_uno}",
        headers=cabeceras,
        json={"activa": True},
    )
    datos = cuerpo(respuesta)
    informar(
        "c.4",
        respuesta.status_code == 200 and datos.get("activa") is True,
        f"PATCH activa=true -> {respuesta.status_code}, activa={datos.get('activa')}"
        " (se esperaba 200 y true)",
    )


def probar_d(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    id_uno = id_de_mision(estado, 1)

    respuesta = cliente.get("/api/misiones", headers=cabeceras)
    datos = cuerpo(respuesta)
    misiones = datos.get("misiones", []) if isinstance(datos, dict) else []
    mision_uno = next(
        (mision for mision in misiones if mision.get("numero") == 1),
        {},
    )
    informar(
        "d.1",
        respuesta.status_code == 200
        and mision_uno.get("estado") == "abierta"
        and mision_uno.get("retos_total") == 3
        and mision_uno.get("retos_enviados") == 0
        and mision_uno.get("puntos") == 0,
        f"mision 1 -> estado={mision_uno.get('estado')},"
        f" retos_total={mision_uno.get('retos_total')},"
        f" retos_enviados={mision_uno.get('retos_enviados')},"
        f" puntos={mision_uno.get('puntos')}",
    )

    respuesta = cliente.get(
        f"/api/misiones/{id_uno}", headers=cabeceras
    )
    detalle = cuerpo(respuesta)
    estado["detalles"].append(detalle)

    fuentes = detalle.get("fuentes", [])
    codigos = [fuente.get("codigo") for fuente in fuentes]
    retos = detalle.get("retos", [])
    criterios_ok = all(
        len(reto.get("criterios", [])) == 3
        and sorted(
            criterio.get("puntos_max")
            for criterio in reto.get("criterios", [])
        )
        == [3, 3, 4]
        for reto in retos
    )
    informar(
        "d.2",
        respuesta.status_code == 200
        and codigos == ["E-01", "E-02", "E-03"]
        and len(retos) == 3
        and criterios_ok,
        f"detalle mision 1 -> {respuesta.status_code}, fuentes={codigos},"
        f" retos={len(retos)}, criterios_3_por_reto={criterios_ok}",
    )


def probar_e(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    id_dos = id_de_mision(estado, 2)

    listado = cliente.get(
        "/api/docente/misiones", headers=cabeceras
    )
    filas = cuerpo(listado)
    mision_dos = next(
        (
            fila
            for fila in filas
            if isinstance(filas, list) and fila.get("numero") == 2
        ),
        {},
    )
    if mision_dos.get("activa"):
        fijar_mision(cliente, cabeceras, id_dos, False)

    respuesta = cliente.get(
        f"/api/misiones/{id_dos}", headers=cabeceras
    )
    informar(
        "e.1",
        respuesta.status_code == 403
        and cuerpo(respuesta).get("detail")
        == "Esta misión aún no está activa",
        f"detalle mision 2 inactiva -> {respuesta.status_code},"
        f" {detalle_error(respuesta)} (se esperaba 403)",
    )

    respuesta = cliente.get(
        "/api/misiones/999999", headers=cabeceras
    )
    informar(
        "e.2",
        respuesta.status_code == 404
        and cuerpo(respuesta).get("detail") == "La misión no existe",
        f"detalle inexistente -> {respuesta.status_code},"
        f" {detalle_error(respuesta)} (se esperaba 404)",
    )


def probar_g(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    id_dos = id_de_mision(estado, 2)
    respuesta_patch = fijar_mision(
        cliente, cabeceras, id_dos, True
    )
    if respuesta_patch.status_code != 200:
        informar(
            "g",
            False,
            f"no se pudo activar la mision 2: {respuesta_patch.status_code}"
            f" {detalle_error(respuesta_patch)}",
        )
        return

    primera = cliente.get(
        f"/api/misiones/{id_dos}", headers=cabeceras
    )
    segunda = cliente.get(
        f"/api/misiones/{id_dos}", headers=cabeceras
    )
    detalle = cuerpo(primera)
    detalle_segundo = cuerpo(segunda)
    estado["detalles"].append(detalle)

    if primera.status_code != 200:
        informar(
            "g",
            False,
            f"detalle mision 2 -> {primera.status_code}"
            f" {detalle_error(primera)}",
        )
        return

    fuentes = detalle.get("fuentes", [])
    codigos_fuentes = [fuente.get("codigo") for fuente in fuentes]
    retos = detalle.get("retos", [])
    retos_segundo = {
        reto.get("id"): reto for reto in detalle_segundo.get("retos", [])
    }

    reto_orden = next(
        (reto for reto in retos if reto.get("tipo_respuesta") == "orden"),
        {},
    )
    reto_lugar = next(
        (reto for reto in retos if reto.get("tipo_respuesta") == "lugar"),
        {},
    )
    opciones_orden = reto_orden.get("opciones") or []
    opciones_lugar = reto_lugar.get("opciones") or []
    ids_lugar = [
        opcion.get("id")
        for opcion in opciones_lugar
        if isinstance(opcion, dict)
    ]

    base_orden = ["T-01", "T-02", "T-03"]
    base_lugar = ["sierra_central", "valle_mantaro", "huamachuco"]
    orden_ok = (
        sorted(opciones_orden) == sorted(base_orden)
        and opciones_orden != base_orden
    )
    lugar_ok = (
        sorted(ids_lugar) == sorted(base_lugar)
        and ids_lugar != base_lugar
    )

    def opciones_de(reto_id):
        return next(
            (
                reto.get("opciones")
                for reto in retos_segundo.values()
                if reto.get("id") == reto_id
            ),
            None,
        )

    estables = (
        segunda.status_code == 200
        and opciones_de(reto_orden.get("id")) == opciones_orden
        and opciones_de(reto_lugar.get("id")) == opciones_lugar
    )

    criterios_auto = [
        criterio
        for reto in (reto_orden, reto_lugar)
        for criterio in reto.get("criterios", [])
    ]
    autos_ok = (
        len(criterios_auto) == 6
        and all(
            criterio.get("califica") == "auto"
            for criterio in criterios_auto
        )
        and all("clave" not in criterio for criterio in criterios_auto)
    )
    fuentes_mezcladas = (
        sorted(codigos_fuentes) == sorted(base_orden)
        and codigos_fuentes != sorted(codigos_fuentes)
    )

    informar(
        "g.1",
        orden_ok,
        f"opciones orden={opciones_orden} (se esperaba permutacion distinta"
        f" de {base_orden})",
    )
    informar(
        "g.2",
        lugar_ok,
        f"ids lugar={ids_lugar} (se esperaba permutacion distinta de"
        f" {base_lugar})",
    )
    informar(
        "g.3",
        estables,
        f"opciones identicas en dos consultas={estables}",
    )
    informar(
        "g.4",
        autos_ok,
        f"criterios auto={len(criterios_auto)}, todos auto y sin clave={autos_ok}",
    )
    informar(
        "g.5",
        fuentes_mezcladas,
        f"fuentes={codigos_fuentes} (se esperaba orden distinto de"
        f" {sorted(codigos_fuentes)})",
    )


def probar_h(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    id_uno = id_de_mision(estado, 1)
    id_dos = id_de_mision(estado, 2)
    id_tres = id_de_mision(estado, 3)
    id_cuatro = id_de_mision(estado, 4)

    fijar_mision(cliente, cabeceras, id_uno, True)
    fijar_mision(cliente, cabeceras, id_dos, True)
    fijar_mision(cliente, cabeceras, id_tres, False)
    fijar_mision(cliente, cabeceras, id_cuatro, True)

    respuesta = cliente.get(
        f"/api/misiones/{id_cuatro}", headers=cabeceras
    )
    detalle = cuerpo(respuesta)
    estado["detalles"].append(detalle)
    codigos = [
        evidencia.get("codigo")
        for evidencia in detalle.get("evidencias_disponibles", [])
    ]
    esperados = {
        "E-01",
        "E-02",
        "E-03",
        "T-01",
        "T-02",
        "T-03",
    }
    incluye_ok = esperados <= set(codigos)
    sin_a = not any(
        codigo.startswith("A-") for codigo in codigos if codigo
    )
    informar(
        "h.1",
        respuesta.status_code == 200
        and incluye_ok
        and sin_a,
        f"mision 4 con 1 y 2 activas -> {respuesta.status_code},"
        f" evidencias={codigos}, incluye_E_T={incluye_ok}, sin_A={sin_a}",
    )

    fijar_mision(cliente, cabeceras, id_uno, False)
    fijar_mision(cliente, cabeceras, id_dos, False)
    fijar_mision(cliente, cabeceras, id_tres, False)
    fijar_mision(cliente, cabeceras, id_cuatro, True)

    respuesta = cliente.get(
        f"/api/misiones/{id_cuatro}", headers=cabeceras
    )
    detalle = cuerpo(respuesta)
    estado["detalles"].append(detalle)
    evidencias = detalle.get("evidencias_disponibles")
    informar(
        "h.2",
        respuesta.status_code == 200 and evidencias == [],
        f"mision 4 sola -> {respuesta.status_code},"
        f" evidencias={evidencias} (se esperaba lista vacia)",
    )


def probar_f(estado: dict) -> None:
    detalles = estado["detalles"]
    rutas_clave = []
    rutas_ficticia = []
    for indice, detalle in enumerate(detalles):
        rutas_clave.extend(
            rutas_de_clave(detalle, "clave", f"detalle[{indice}]")
        )
        rutas_ficticia.extend(
            rutas_de_clave(
                detalle, "es_ficticia", f"detalle[{indice}]"
            )
        )
    informar(
        "f",
        bool(detalles) and not rutas_clave and not rutas_ficticia,
        f"detalles revisados={len(detalles)}, 'clave'={rutas_clave},"
        f" 'es_ficticia'={rutas_ficticia}",
    )


def probar_i() -> None:
    base = ["uno", "dos", "tres"]
    semillas = [f"semilla-{indice}" for indice in range(20)]
    resultados_mezcla = [
        mezclar_estable(base, semilla) for semilla in semillas
    ]
    determinista = all(
        resultados_mezcla[indice] == mezclar_estable(base, semilla)
        for indice, semilla in enumerate(semillas)
    )
    distintas = all(resultado != base for resultado in resultados_mezcla)
    preserva = all(
        sorted(resultado) == sorted(base)
        and len(resultado) == len(base)
        and len(set(resultado)) == len(set(base))
        for resultado in resultados_mezcla
    ) and base == ["uno", "dos", "tres"]

    informar(
        "i.1",
        determinista,
        f"misma semilla -> mismo resultado en {len(semillas)} semillas:"
        f" {determinista}",
    )
    informar(
        "i.2",
        distintas,
        f"resultado distinto de la lista original en {len(semillas)}"
        f" semillas: {distintas}",
    )
    informar(
        "i.3",
        preserva,
        f"no pierde ni duplica elementos: {preserva}",
    )

    casos = [
        (False, 3, [], "cerrada"),
        (True, 3, [], "abierta"),
        (True, 3, ["calificada"] * 3, "calificada"),
        (
            True,
            3,
            ["calificada", "pendiente", "calificada"],
            "enviada",
        ),
        (True, 3, ["calificada", "calificada"], "enviada"),
        (
            True,
            3,
            ["por_corregir", "calificada", "calificada"],
            "enviada",
        ),
    ]
    estados_ok = all(
        calcular_estado_mision(activa, total, ultimas) == esperado
        for activa, total, ultimas, esperado in casos
    )
    informar(
        "i.4",
        estados_ok,
        f"calcular_estado_mision en {len(casos)} casos: {estados_ok}",
    )


def restaurar(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    original = estado["estado_original"]
    if not original:
        informar(
            "j",
            False,
            "no se pudo guardar el estado original de las misiones",
        )
        return

    errores = []
    for numero, activa in original.items():
        mision_id = estado["ids_por_numero"].get(numero)
        if mision_id is None:
            errores.append(f"mision {numero}: sin id")
            continue

        ultimo = None
        for intento in range(3):
            try:
                respuesta = fijar_mision(
                    cliente, cabeceras, mision_id, activa
                )
                if respuesta.status_code == 200:
                    ultimo = None
                    break
                ultimo = f"status {respuesta.status_code}"
            except Exception as error:
                ultimo = f"{type(error).__name__}: {error}"
            time.sleep(0.5)
        if ultimo is not None:
            errores.append(f"mision {numero}: {ultimo}")

    respuesta = cliente.get(
        "/api/docente/misiones", headers=cabeceras
    )
    datos = cuerpo(respuesta)
    if respuesta.status_code == 200 and isinstance(datos, list):
        actual = {
            fila["numero"]: bool(fila["activa"]) for fila in datos
        }
        correcto = actual == original and not errores
        informar(
            "j",
            correcto,
            f"restauracion: actual={actual}, original={original},"
            f" errores={errores}",
        )
    else:
        informar(
            "j",
            False,
            f"no se pudo verificar la restauracion:"
            f" {respuesta.status_code} {detalle_error(respuesta)},"
            f" errores={errores}",
        )


def main() -> int:
    print("Prueba de extremo a extremo: misiones")
    print("-" * 60)

    cabeceras_docente = {
        "X-Clave-Docente": get_settings().docente_clave
    }
    cabeceras_brigada = {"X-Codigo-Brigada": "PRUEBA-1"}
    cabeceras_mixtas = {
        **cabeceras_docente,
        **cabeceras_brigada,
    }
    cliente = TestClient(app, raise_server_exceptions=False)
    estado = {
        "estado_original": {},
        "ids_por_numero": {},
        "detalles": [],
    }

    try:
        cargar_original(cliente, cabeceras_docente, estado)
        ejecutar_seguro(
            "a", probar_a, cliente, cabeceras_brigada
        )
        ejecutar_seguro(
            "b", probar_b, cliente, cabeceras_docente, estado
        )
        ejecutar_seguro(
            "c", probar_c, cliente, cabeceras_docente, estado
        )
        ejecutar_seguro(
            "d", probar_d, cliente, cabeceras_brigada, estado
        )
        ejecutar_seguro(
            "e", probar_e, cliente, cabeceras_mixtas, estado
        )
        ejecutar_seguro(
            "g", probar_g, cliente, cabeceras_mixtas, estado
        )
        ejecutar_seguro(
            "h", probar_h, cliente, cabeceras_mixtas, estado
        )
        ejecutar_seguro("f", probar_f, estado)
        ejecutar_seguro("i", probar_i)
    except Exception as error:
        informar(
            "pruebas",
            False,
            f"error inesperado durante las pruebas:"
            f" {type(error).__name__}: {error}",
        )
    finally:
        try:
            restaurar(
                cliente, cabeceras_docente, estado
            )
        except Exception as error:
            informar(
                "j",
                False,
                f"error inesperado durante la restauracion:"
                f" {type(error).__name__}: {error}",
            )

    correctas = sum(1 for resultado in resultados if resultado)
    total = len(resultados)
    print("-" * 60)
    print(f"Resumen: {correctas} de {total} comprobaciones correctas.")

    return 0 if correctas == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
