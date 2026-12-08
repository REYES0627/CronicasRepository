"""Prueba de extremo a extremo de brigadas e ingreso.

Ejecutar con: uv run python scripts/probar_brigadas.py

Solo crea brigadas con codigos PRUEBA-TMP y una brigada con codigo
autogenerado; todas se eliminan al final, incluso si alguna comprobacion falla.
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

ALFABETO_CODIGO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODIGOS_FIJOS = {
    "PRUEBA-1": "Archivistas",
    "PRUEBA-2": "Cronistas",
    "PRUEBA-3": "Intérpretes",
    "PRUEBA-4": "Reconstruccionistas",
}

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


def probar_ingreso(cliente: TestClient) -> None:
    respuesta = cliente.post("/api/ingreso")
    informar(
        "a.1",
        respuesta.status_code == 401,
        f"sin cabecera -> {respuesta.status_code} (se esperaba 401)",
    )

    respuesta = cliente.post(
        "/api/ingreso", headers={"X-Codigo-Brigada": "PRUEBA-1"}
    )
    datos = cuerpo(respuesta)
    informar(
        "a.2",
        respuesta.status_code == 200
        and datos.get("nombre") == "Archivistas"
        and datos.get("codigo") == "PRUEBA-1"
        and "id" not in datos,
        f"PRUEBA-1 -> {respuesta.status_code}, datos={datos}"
        " (se esperaba 200, 'Archivistas' y sin id)",
    )

    respuesta = cliente.post(
        "/api/ingreso", headers={"X-Codigo-Brigada": " prueba-1 "}
    )
    datos = cuerpo(respuesta)
    informar(
        "a.3",
        respuesta.status_code == 200 and datos.get("nombre") == "Archivistas",
        f"' prueba-1 ' -> {respuesta.status_code}, nombre={datos.get('nombre')!r}"
        " (se esperaba 200 y normalizacion)",
    )

    respuesta = cliente.post(
        "/api/ingreso", headers={"X-Codigo-Brigada": "NO-EXISTE-XYZ"}
    )
    informar(
        "a.4",
        respuesta.status_code == 401,
        f"codigo inexistente -> {respuesta.status_code} (se esperaba 401)",
    )


def probar_listado(cliente: TestClient, cabeceras: dict) -> None:
    respuesta = cliente.get("/api/docente/brigadas")
    informar(
        "b.1",
        respuesta.status_code == 401,
        f"sin clave -> {respuesta.status_code} (se esperaba 401)",
    )

    respuesta = cliente.get("/api/docente/brigadas", headers=cabeceras)
    datos = cuerpo(respuesta)
    codigos = {fila.get("codigo") for fila in datos} if isinstance(datos, list) else set()
    faltantes = sorted(set(CODIGOS_FIJOS) - codigos)
    integrantes_ok = isinstance(datos, list) and all(
        isinstance(fila.get("integrantes"), list) for fila in datos
    )
    informar(
        "b.2",
        respuesta.status_code == 200
        and isinstance(datos, list)
        and not faltantes
        and integrantes_ok,
        f"con clave -> {respuesta.status_code}, brigadas={len(datos) if isinstance(datos, list) else '?'},"
        f" faltantes={faltantes}, integrantes_ok={integrantes_ok}",
    )


def probar_creacion(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    respuesta = cliente.post(
        "/api/docente/brigadas",
        headers=cabeceras,
        json={"nombre": "Prueba Temporal", "codigo": "prueba-tmp1"},
    )
    datos = cuerpo(respuesta)
    creada = respuesta.status_code == 201

    if creada and datos.get("id"):
        estado["ids_creadas"].append(datos["id"])
        estado["id_temporal"] = datos["id"]
        estado["codigo_temporal"] = datos.get("codigo")

    informar(
        "c",
        creada
        and datos.get("codigo") == "PRUEBA-TMP1"
        and isinstance(datos.get("integrantes"), list),
        f"crear prueba-tmp1 -> {respuesta.status_code}, codigo={datos.get('codigo')!r},"
        f" integrantes={len(datos.get('integrantes', [])) if isinstance(datos.get('integrantes'), list) else '?'}"
        " (se esperaba 201 y PRUEBA-TMP1)",
    )

    if not estado["codigo_temporal"]:
        informar(
            "d",
            False,
            "no se creo la brigada temporal de la comprobacion c",
        )
        return

    respuesta = cliente.post(
        "/api/docente/brigadas",
        headers=cabeceras,
        json={"nombre": "Prueba Temporal", "codigo": "prueba-tmp1"},
    )
    datos = cuerpo(respuesta)
    informar(
        "d",
        respuesta.status_code == 409
        and datos.get("detail") == "Ya existe una brigada con ese código",
        f"repetir prueba-tmp1 -> {respuesta.status_code}, {detalle_error(respuesta)}"
        " (se esperaba 409)",
    )


def probar_codigo_automatico(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    respuesta = cliente.post(
        "/api/docente/brigadas",
        headers=cabeceras,
        json={"nombre": "Prueba Temporal Auto"},
    )
    datos = cuerpo(respuesta)
    codigo = datos.get("codigo") or ""
    creada = respuesta.status_code == 201

    if creada and datos.get("id"):
        estado["ids_creadas"].append(datos["id"])
        estado["id_auto"] = datos["id"]
        estado["codigo_auto"] = codigo

    informar(
        "e",
        creada
        and len(codigo) == 6
        and all(caracter in ALFABETO_CODIGO for caracter in codigo),
        f"crear sin codigo -> {respuesta.status_code}, codigo generado="
        f"{codigo!r}, longitud={len(codigo)}"
        " (se esperaba 201 y 6 caracteres permitidos)",
    )


def probar_integrantes(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    id_temporal = estado["id_temporal"]
    if not id_temporal:
        for nombre in ("f.1", "f.2", "f.3", "f.4"):
            informar(nombre, False, "no existe la brigada temporal de la comprobacion c")
        return

    ruta = f"/api/docente/brigadas/{id_temporal}/integrantes"

    respuesta = cliente.post(
        ruta,
        headers=cabeceras,
        json={"nombre": "Integrante Uno", "rol": "cronista"},
    )
    datos = cuerpo(respuesta)
    informar(
        "f.1",
        respuesta.status_code == 201
        and datos.get("rol") == "cronista"
        and bool(datos.get("id")),
        f"rol cronista -> {respuesta.status_code}, datos={datos}"
        " (se esperaba 201)",
    )

    respuesta = cliente.post(
        ruta,
        headers=cabeceras,
        json={"nombre": "Integrante Rey", "rol": "rey"},
    )
    informar(
        "f.2",
        respuesta.status_code == 422,
        f"rol rey -> {respuesta.status_code} (se esperaba 422)",
    )

    respuesta = cliente.post(
        f"/api/docente/brigadas/{uuid4()}/integrantes",
        headers=cabeceras,
        json={"nombre": "Integrante Fantasma", "rol": "analista"},
    )
    datos = cuerpo(respuesta)
    informar(
        "f.3",
        respuesta.status_code == 404
        and datos.get("detail") == "La brigada no existe",
        f"uuid inexistente -> {respuesta.status_code}, {detalle_error(respuesta)}"
        " (se esperaba 404)",
    )

    respuesta = cliente.post(
        "/api/docente/brigadas/abc/integrantes",
        headers=cabeceras,
        json={"nombre": "Integrante Malo", "rol": "analista"},
    )
    informar(
        "f.4",
        respuesta.status_code == 422,
        f"id mal formado 'abc' -> {respuesta.status_code} (se esperaba 422)",
    )


def probar_limite(
    cliente: TestClient, cabeceras: dict, estado: dict
) -> None:
    integrantes = [
        {"nombre": f"Integrante {numero}", "rol": "analista"}
        for numero in range(1, 11)
    ]
    respuesta = cliente.post(
        "/api/docente/brigadas",
        headers=cabeceras,
        json={
            "nombre": "Prueba Temporal Diez",
            "codigo": "prueba-tmp10",
            "integrantes": integrantes,
        },
    )
    datos = cuerpo(respuesta)
    creada = respuesta.status_code == 201
    if creada and datos.get("id"):
        estado["ids_creadas"].append(datos["id"])
        estado["id_diez"] = datos["id"]

    cantidad = datos.get("integrantes")
    informar(
        "g.1",
        creada and isinstance(cantidad, list) and len(cantidad) == 10,
        f"crear con 10 integrantes -> {respuesta.status_code},"
        f" integrantes={len(cantidad) if isinstance(cantidad, list) else '?'}"
        " (se esperaba 201 con 10)",
    )

    if not estado["id_diez"]:
        informar("g.2", False, "no se creo la brigada de la comprobacion g")
        return

    respuesta = cliente.post(
        f"/api/docente/brigadas/{estado['id_diez']}/integrantes",
        headers=cabeceras,
        json={"nombre": "Integrante 11", "rol": "relator"},
    )
    datos = cuerpo(respuesta)
    informar(
        "g.2",
        respuesta.status_code == 409
        and datos.get("detail") == "La brigada ya tiene 10 integrantes",
        f"agregar el 11 -> {respuesta.status_code}, {detalle_error(respuesta)}"
        " (se esperaba 409)",
    )


def probar_ingreso_creado(estado: dict, cliente: TestClient) -> None:
    if not estado["codigo_temporal"]:
        informar(
            "h",
            False,
            "no se creo la brigada temporal de la comprobacion c",
        )
        return

    respuesta = cliente.post(
        "/api/ingreso",
        headers={"X-Codigo-Brigada": estado["codigo_temporal"]},
    )
    datos = cuerpo(respuesta)
    informar(
        "h",
        respuesta.status_code == 200 and datos.get("nombre") == "Prueba Temporal",
        f"ingreso con {estado['codigo_temporal']} -> {respuesta.status_code},"
        f" nombre={datos.get('nombre')!r} (se esperaba 200)",
    )


def limpiar(estado: dict) -> None:
    """Borra por id las brigadas creadas y comprueba el estado final."""
    ids = [identificador for identificador in estado["ids_creadas"] if identificador]
    errores = []

    try:
        cliente = get_db()
    except Exception as error:
        informar(
            "i",
            False,
            f"no se pudo obtener el cliente de Supabase: {error}",
        )
        return

    for identificador in ids:
        for intento in range(3):
            try:
                cliente.table("brigadas").delete().eq(
                    "id", identificador
                ).execute()
                break
            except Exception as error:
                if intento == 2:
                    errores.append(f"{identificador}: {type(error).__name__}")
                else:
                    time.sleep(0.5)

    try:
        restantes = (
            cliente.table("brigadas")
            .select("id, codigo, nombre")
            .execute()
            .data
            or []
        )
    except Exception as error:
        informar(
            "i",
            False,
            f"no se pudo verificar la limpieza: {type(error).__name__}",
        )
        return

    ids_restantes = {fila["id"] for fila in restantes}
    quedan = [identificador for identificador in ids if identificador in ids_restantes]
    por_codigo = {fila["codigo"]: fila["nombre"] for fila in restantes}
    intactas = all(
        por_codigo.get(codigo) == nombre
        for codigo, nombre in CODIGOS_FIJOS.items()
    )
    sobrantes = sorted(
        fila["codigo"]
        for fila in restantes
        if fila["codigo"].startswith("PRUEBA-TMP")
    )

    correcto = not quedan and intactas and not sobrantes and not errores
    informar(
        "i",
        correcto,
        f"creadas={len(ids)}, aun_existen={len(quedan)},"
        f" PRUEBA-1..4 intactas={intactas}, sobrantes_PRUEBA-TMP={sobrantes},"
        f" errores={errores}",
    )


def main() -> int:
    print("Prueba de extremo a extremo: brigadas e ingreso")
    print("-" * 60)

    cabeceras = {"X-Clave-Docente": get_settings().docente_clave}
    cliente = TestClient(app, raise_server_exceptions=False)
    estado = {
        "ids_creadas": [],
        "id_temporal": None,
        "codigo_temporal": None,
        "id_auto": None,
        "codigo_auto": None,
        "id_diez": None,
    }

    try:
        probar_ingreso(cliente)
        probar_listado(cliente, cabeceras)
        probar_creacion(cliente, cabeceras, estado)
        probar_codigo_automatico(cliente, cabeceras, estado)
        probar_integrantes(cliente, cabeceras, estado)
        probar_limite(cliente, cabeceras, estado)
        probar_ingreso_creado(estado, cliente)
    except Exception as error:
        informar(
            "pruebas",
            False,
            f"error inesperado durante las pruebas: {type(error).__name__}: {error}",
        )
    finally:
        try:
            limpiar(estado)
        except Exception as error:
            informar(
                "i",
                False,
                f"error inesperado durante la limpieza: {type(error).__name__}: {error}",
            )

    correctas = sum(1 for resultado in resultados if resultado)
    total = len(resultados)
    print("-" * 60)
    print(f"Resumen: {correctas} de {total} comprobaciones correctas.")

    return 0 if correctas == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
