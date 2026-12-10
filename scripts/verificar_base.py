"""Verificación de solo lectura de la base del backend.

Ejecutar con: uv run python scripts/verificar_base.py

Este script únicamente realiza consultas de lectura (select) contra Supabase
y nunca imprime los valores del .env.
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import get_db
from app.seguridad import obtener_brigada, requerir_docente

resultados: list[bool] = []


def informar(nombre: str, correcto: bool, detalle: str) -> None:
    """Imprime el estado de una comprobación y lo registra para el resumen."""
    estado = "OK" if correcto else "FALLO"
    resultados.append(correcto)
    print(f"[{nombre}] {estado} — {detalle}")


def comprobar_configuracion() -> None:
    try:
        ajustes = get_settings()
        url = ajustes.supabase_url
        detalle = (
            "SUPABASE_URL: definida"
            f" (longitud {len(url)}, comienza con https://: {url.startswith('https://')});"
            f" SUPABASE_SERVICE_KEY: definida (longitud {len(ajustes.supabase_service_key)});"
            f" DOCENTE_CLAVE: definida (longitud {len(ajustes.docente_clave)})"
        )
        correcto = bool(ajustes.supabase_url and ajustes.supabase_service_key and ajustes.docente_clave)
        informar("a", correcto, detalle)
    except Exception as error:  # noqa: BLE001 - el script debe seguir tras un fallo
        informar("a", False, f"no se pudo cargar la configuración: {error}")


def comprobar_juego() -> None:
    try:
        filas = get_db().table("juego").select("estado").execute().data or []
        correcto = len(filas) == 1 and filas[0].get("estado") == "en_curso"
        estado = filas[0].get("estado") if filas else "sin datos"
        informar(
            "b",
            correcto,
            f"juego: {len(filas)} fila(s) y estado '{estado}' (se esperaba 1 fila en 'en_curso')",
        )
    except Exception as error:  # noqa: BLE001
        informar("b", False, f"error al consultar juego: {error}")


def comprobar_misiones() -> None:
    try:
        filas = (
            get_db()
            .table("misiones")
            .select("numero, puntaje_max")
            .order("numero")
            .execute()
            .data
            or []
        )
        obtenidos = [(fila.get("numero"), fila.get("puntaje_max")) for fila in filas]
        esperados = [(1, 30), (2, 30), (3, 30), (4, 60)]
        informar(
            "c",
            obtenidos == esperados,
            f"misiones (numero, puntaje_max) = {obtenidos} (se esperaba {esperados})",
        )
    except Exception as error:  # noqa: BLE001
        informar("c", False, f"error al consultar misiones: {error}")


def comprobar_criterios() -> None:
    try:
        filas = get_db().table("criterios").select("puntos_max").execute().data or []
        total = sum(fila.get("puntos_max") or 0 for fila in filas)
        correcto = len(filas) == 27 and total == 150
        informar(
            "d",
            correcto,
            f"criterios: {len(filas)} filas y suma de puntos_max = {total} (se esperaba 27 y 150)",
        )
    except Exception as error:  # noqa: BLE001
        informar("d", False, f"error al consultar criterios: {error}")


def comprobar_fuentes() -> None:
    try:
        filas = get_db().table("fuentes").select("es_ficticia").execute().data or []
        ficticias = sum(
            1 for fila in filas if fila.get("es_ficticia") is True
        )
        verificadas = sum(
            1 for fila in filas if fila.get("es_ficticia") is False
        )
        correcto = len(filas) == 12
        informar(
            "e",
            correcto,
            f"fuentes: {len(filas)} filas (se esperaban 12);"
            f" es_ficticia true={ficticias}, false={verificadas}",
        )
    except Exception as error:  # noqa: BLE001
        informar("e", False, f"error al consultar fuentes: {error}")


def comprobar_retos() -> None:
    try:
        filas = get_db().table("retos").select("id").execute().data or []
        informar(
            "f",
            len(filas) == 10,
            f"retos: {len(filas)} filas (se esperaban 10)",
        )
    except Exception as error:  # noqa: BLE001
        informar("f", False, f"error al consultar retos: {error}")


def comprobar_ranking() -> None:
    try:
        cliente = get_db()
        brigadas = (
            cliente.table("brigadas")
            .select("id, codigo")
            .like("codigo", "PRUEBA-%")
            .execute()
            .data
            or []
        )
        ids = [brigada.get("id") for brigada in brigadas]

        if not ids:
            informar("g", False, "no se encontraron brigadas PRUEBA")
            return

        filas = (
            cliente.table("v_ranking")
            .select("nombre, total, nivel, posicion")
            .in_("brigada_id", ids)
            .order("posicion")
            .execute()
            .data
            or []
        )

        campos_completos = all(
            {"nombre", "total", "nivel", "posicion"} <= set(fila) for fila in filas
        )
        correcto = len(filas) == len(ids) and campos_completos

        print("  Ranking de brigadas de prueba:")
        for fila in filas:
            print(
                f"    {fila.get('posicion')}. {fila.get('nombre')}"
                f" — total={fila.get('total')}, nivel={fila.get('nivel')}"
            )

        informar(
            "g",
            correcto,
            f"v_ranking respondió con {len(filas)} de {len(ids)} brigada(s) PRUEBA"
            f" y campos completos: {campos_completos}",
        )
    except Exception as error:  # noqa: BLE001
        informar("g", False, f"error al consultar v_ranking: {error}")


def comprobar_seguridad() -> None:
    try:
        app_prueba = FastAPI()

        @app_prueba.get("/brigada")
        def ruta_brigada(brigada: dict = Depends(obtener_brigada)):
            return brigada

        @app_prueba.get("/docente")
        def ruta_docente(_: None = Depends(requerir_docente)):
            return {"acceso": "concedido"}

        cliente = TestClient(app_prueba)
        clave_correcta = get_settings().docente_clave
        clave_incorrecta = clave_correcta + "-incorrecta"

        def probar_caso(
            nombre: str,
            ruta: str,
            cabeceras: dict | None,
            comprobar,
            describir,
        ) -> None:
            try:
                respuesta = cliente.get(ruta, headers=cabeceras)
                informar(nombre, comprobar(respuesta), describir(respuesta))
            except Exception as error:  # noqa: BLE001 - cada caso falla por separado
                informar(nombre, False, f"error al hacer la petición: {error}")

        probar_caso(
            "h.1",
            "/brigada",
            None,
            lambda respuesta: respuesta.status_code == 401,
            lambda respuesta: (
                f"brigada sin cabecera -> {respuesta.status_code} (se esperaba 401)"
            ),
        )

        probar_caso(
            "h.2",
            "/brigada",
            {"X-Codigo-Brigada": "PRUEBA-1"},
            lambda respuesta: (
                respuesta.status_code == 200
                and respuesta.json().get("nombre") == "Archivistas"
            ),
            lambda respuesta: (
                f"código PRUEBA-1 -> {respuesta.status_code},"
                f" nombre = '{respuesta.json().get('nombre')}'"
                " (se esperaba 200 y 'Archivistas')"
            ),
        )

        probar_caso(
            "h.3",
            "/brigada",
            {"X-Codigo-Brigada": " prueba-1 "},
            lambda respuesta: respuesta.status_code == 200,
            lambda respuesta: (
                f"código ' prueba-1 ' -> {respuesta.status_code}"
                " (se esperaba 200 tras normalizar)"
            ),
        )

        probar_caso(
            "h.4",
            "/brigada",
            {"X-Codigo-Brigada": "NO-EXISTE-XYZ"},
            lambda respuesta: respuesta.status_code == 401,
            lambda respuesta: (
                f"código inexistente -> {respuesta.status_code} (se esperaba 401)"
            ),
        )

        probar_caso(
            "h.5",
            "/docente",
            {"X-Clave-Docente": clave_incorrecta},
            lambda respuesta: respuesta.status_code == 401,
            lambda respuesta: (
                f"clave de docente incorrecta -> {respuesta.status_code}"
                " (se esperaba 401)"
            ),
        )

        probar_caso(
            "h.6",
            "/docente",
            {"X-Clave-Docente": clave_correcta},
            lambda respuesta: respuesta.status_code == 200,
            lambda respuesta: (
                f"clave de docente correcta -> {respuesta.status_code}"
                " (se esperaba 200)"
            ),
        )
    except Exception as error:  # noqa: BLE001
        informar("h", False, f"error al probar la seguridad: {error}")


def main() -> int:
    print("Verificación de solo lectura de Crónicas de Resistencia")
    print("-" * 60)

    comprobar_configuracion()
    comprobar_juego()
    comprobar_misiones()
    comprobar_criterios()
    comprobar_fuentes()
    comprobar_retos()
    comprobar_ranking()
    comprobar_seguridad()

    correctas = sum(1 for resultado in resultados if resultado)
    total = len(resultados)
    print("-" * 60)
    print(f"Resumen: {correctas} de {total} comprobaciones correctas.")

    return 0 if correctas == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
