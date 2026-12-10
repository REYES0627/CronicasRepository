"""Comprueba el endurecimiento: docs, cabeceras y limite de intentos.

Cada escenario se ejecuta en un subproceso propio porque la configuracion se
lee una sola vez al arrancar. Los subprocesos usan TestClient y no escriben en
la base de datos. Nunca se imprimen claves ni la URL de Supabase.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

CODIGO_HIJO = r"""
import json
import os
import sys

for flujo in (sys.stdout, sys.stderr):
    try:
        flujo.reconfigure(encoding="utf-8")
    except Exception:
        pass

caso = json.loads(os.environ["CASO"])
modo = caso["modo"]

from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app

cliente = TestClient(app)
resultado = {"modo": modo}


def detalle(respuesta):
    try:
        return respuesta.json().get("detail", "")
    except Exception:
        return ""


if modo == "docs":
    r_docs = cliente.get("/docs")
    r_redoc = cliente.get("/redoc")
    r_openapi = cliente.get("/openapi.json")
    r_salud = cliente.get("/api/salud")
    r_ranking = cliente.get("/api/ranking")
    r_raiz = cliente.get("/")
    resultado.update(
        {
            "docs": r_docs.status_code,
            "redoc": r_redoc.status_code,
            "openapi": r_openapi.status_code,
            "salud": r_salud.status_code,
            "salud_ok": r_salud.status_code == 200
            and r_salud.json().get("estado") == "ok",
            "csp_salud": r_salud.headers.get("content-security-policy", ""),
            "xframe_salud": r_salud.headers.get("x-frame-options", ""),
            "cache_ranking": r_ranking.headers.get("cache-control", ""),
            "raiz": r_raiz.status_code,
            "csp_docs": r_docs.headers.get("content-security-policy", ""),
            "xcontent_docs": r_docs.headers.get("x-content-type-options", ""),
        }
    )

elif modo == "docs_valor":
    resultado["docs"] = cliente.get("/docs").status_code

elif modo == "limite":
    cabecera = {"X-Clave-Docente": "x-incorrecta"}
    resultado["codigos"] = [
        cliente.get("/api/docente/misiones", headers=cabecera).status_code
        for _ in range(caso["fallos"])
    ]
    r_cuarta = cliente.get("/api/docente/misiones", headers=cabecera)
    resultado["cuarta"] = r_cuarta.status_code
    resultado["mensaje"] = detalle(r_cuarta)
    correcta = get_settings().docente_clave
    resultado["correcta"] = cliente.get(
        "/api/docente/misiones", headers={"X-Clave-Docente": correcta}
    ).status_code

elif modo == "sin_cabecera":
    resultado["codigos"] = [
        cliente.get("/api/docente/misiones").status_code
        for _ in range(caso["peticiones"])
    ]
    correcta = get_settings().docente_clave
    resultado["correcta"] = cliente.get(
        "/api/docente/misiones", headers={"X-Clave-Docente": correcta}
    ).status_code

elif modo == "brigadas":
    cabecera = {"X-Codigo-Brigada": "NO-EXISTE-XYZ"}
    resultado["codigos"] = [
        cliente.post("/api/ingreso", headers=cabecera).status_code
        for _ in range(caso["peticiones"])
    ]

elif modo == "correcta_tras_fallos":
    cabecera = {"X-Clave-Docente": "x-incorrecta"}
    resultado["codigos"] = [
        cliente.get("/api/docente/misiones", headers=cabecera).status_code
        for _ in range(caso["fallos"])
    ]
    correcta = get_settings().docente_clave
    resultado["correcta"] = cliente.get(
        "/api/docente/misiones", headers={"X-Clave-Docente": correcta}
    ).status_code

elif modo == "valor_limite":
    resultado["limite"] = get_settings().limite_intentos_docente

print(json.dumps(resultado, ensure_ascii=False))
"""


def configurar_salida() -> None:
    """Fuerza UTF-8 en la salida para mostrar tildes en cualquier consola."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except Exception:
            pass


class Reporte:
    """Cuenta y presenta las comprobaciones."""

    def __init__(self) -> None:
        self.correctas = 0
        self.fallidas = 0

    def marcar(self, etiqueta: str, exito: bool, detalle: str) -> None:
        if exito:
            self.correctas += 1
            print(f"[{etiqueta}] OK - {detalle}")
        else:
            self.fallidas += 1
            print(f"[{etiqueta}] FALLO - {detalle}")


def ejecutar_caso(
    variables: dict[str, str], caso: dict
) -> tuple[dict | None, str]:
    """Ejecuta un escenario en un subproceso y devuelve su JSON."""
    entorno = os.environ.copy()
    entorno.pop("DOCS_ACTIVAS", None)
    entorno.pop("LIMITE_INTENTOS_DOCENTE", None)
    entorno.update(variables)
    entorno["CASO"] = json.dumps(caso, ensure_ascii=False)
    entorno["PYTHONIOENCODING"] = "utf-8"

    try:
        proceso = subprocess.run(
            [sys.executable, "-c", CODIGO_HIJO],
            cwd=str(RAIZ),
            env=entorno,
            capture_output=True,
            timeout=180,
        )
    except subprocess.TimeoutExpired:
        return None, "el subproceso supero 180 segundos"

    salida = proceso.stdout.decode("utf-8", errors="replace").strip()
    if proceso.returncode != 0:
        error = proceso.stderr.decode("utf-8", errors="replace").strip()
        return None, f"codigo {proceso.returncode}: {error[-500:]}"

    for linea in reversed(salida.splitlines()):
        linea = linea.strip()
        if not linea:
            continue
        try:
            return json.loads(linea), ""
        except json.JSONDecodeError:
            continue

    return None, f"salida no es JSON: {salida[-300:]}"


def main() -> int:
    configurar_salida()
    reporte = Reporte()

    print("Pruebas de endurecimiento (subprocesos con TestClient)")
    print("-" * 60)

    # (a) DOCS_ACTIVAS=false: docs apagados y cabeceras completas.
    datos, error = ejecutar_caso(
        {"DOCS_ACTIVAS": "false"}, {"modo": "docs"}
    )
    if datos is None:
        reporte.marcar("a", False, error)
    else:
        problemas = []
        if datos["docs"] != 404:
            problemas.append(f"/docs={datos['docs']}")
        if datos["redoc"] != 404:
            problemas.append(f"/redoc={datos['redoc']}")
        if datos["openapi"] != 404:
            problemas.append(f"/openapi.json={datos['openapi']}")
        if not datos["salud_ok"]:
            problemas.append("GET /api/salud no respondio 200 estado=ok")
        if "default-src 'self'" not in datos["csp_salud"]:
            problemas.append("falta CSP con default-src 'self'")
        if datos["xframe_salud"] != "DENY":
            problemas.append(f"X-Frame-Options={datos['xframe_salud']!r}")
        if "no-store" not in datos["cache_ranking"].lower():
            problemas.append(
                f"Cache-Control de /api/ranking={datos['cache_ranking']!r}"
            )
        if datos["raiz"] != 200:
            problemas.append(f"GET /={datos['raiz']}")
        reporte.marcar(
            "a",
            not problemas,
            "DOCS_ACTIVAS=false correcto" if not problemas else str(problemas),
        )

    # (b) DOCS_ACTIVAS sin definir: docs activos y sin CSP en /docs.
    datos, error = ejecutar_caso({}, {"modo": "docs"})
    if datos is None:
        reporte.marcar("b", False, error)
    else:
        problemas = []
        if datos["docs"] != 200:
            problemas.append(f"/docs={datos['docs']}")
        if datos["openapi"] != 200:
            problemas.append(f"/openapi.json={datos['openapi']}")
        if datos["csp_docs"]:
            problemas.append("/docs trae Content-Security-Policy")
        if datos["xcontent_docs"] != "nosniff":
            problemas.append(
                f"X-Content-Type-Options de /docs={datos['xcontent_docs']!r}"
            )
        reporte.marcar(
            "b",
            not problemas,
            "valor por defecto correcto" if not problemas else str(problemas),
        )

    # (c) Valores equivalentes de DOCS_ACTIVAS.
    apagados = [" FALSE ", "0", "no", "off"]
    activos = ["true", "1"]
    for valor in apagados + activos:
        datos, error = ejecutar_caso(
            {"DOCS_ACTIVAS": valor}, {"modo": "docs_valor"}
        )
        if datos is None:
            reporte.marcar(f"c:{valor!r}", False, error)
            continue
        esperado = 404 if valor in apagados else 200
        reporte.marcar(
            f"c:{valor!r}",
            datos["docs"] == esperado,
            f"/docs -> {datos['docs']} (se esperaba {esperado})",
        )

    # (d.1) Limite con LIMITE_INTENTOS_DOCENTE=3.
    datos, error = ejecutar_caso(
        {"LIMITE_INTENTOS_DOCENTE": "3"},
        {"modo": "limite", "fallos": 3},
    )
    if datos is None:
        reporte.marcar("d:limite", False, error)
    else:
        problemas = []
        if datos["codigos"] != [401, 401, 401]:
            problemas.append(f"primeros fallos={datos['codigos']}")
        if datos["cuarta"] != 429:
            problemas.append(f"cuarta peticion={datos['cuarta']}")
        if "Demasiados intentos" not in datos["mensaje"]:
            problemas.append(f"mensaje={datos['mensaje']!r}")
        if datos["correcta"] != 429:
            problemas.append(
                f"clave correcta tras bloquear={datos['correcta']}"
            )
        reporte.marcar(
            "d:limite",
            not problemas,
            "401 x3, 429 y clave correcta bloqueada"
            if not problemas
            else str(problemas),
        )

    # (d.2) Sin cabecera no cuenta como fallo.
    datos, error = ejecutar_caso(
        {"LIMITE_INTENTOS_DOCENTE": "3"},
        {"modo": "sin_cabecera", "peticiones": 10},
    )
    if datos is None:
        reporte.marcar("d:sin-cabecera", False, error)
    else:
        problemas = []
        if datos["codigos"] != [401] * 10:
            problemas.append(f"codigos={datos['codigos']}")
        if datos["correcta"] != 200:
            problemas.append(f"clave correcta despues={datos['correcta']}")
        reporte.marcar(
            "d:sin-cabecera",
            not problemas,
            "diez 401 y luego 200" if not problemas else str(problemas),
        )

    # (e) El limite no afecta a los codigos de brigada.
    datos, error = ejecutar_caso(
        {"LIMITE_INTENTOS_DOCENTE": "1"},
        {"modo": "brigadas", "peticiones": 10},
    )
    if datos is None:
        reporte.marcar("e:brigadas", False, error)
    else:
        problemas = []
        if datos["codigos"] != [401] * 10:
            problemas.append(f"codigos={datos['codigos']}")
        reporte.marcar(
            "e:brigadas",
            not problemas,
            "diez POST /api/ingreso -> 401, sin 429"
            if not problemas
            else str(problemas),
        )

    # (f) Valores invalidos del limite usan 10.
    for valor in ("abc", "0"):
        datos, error = ejecutar_caso(
            {"LIMITE_INTENTOS_DOCENTE": valor}, {"modo": "valor_limite"}
        )
        if datos is None:
            reporte.marcar(f"f:{valor!r}", False, error)
        else:
            reporte.marcar(
                f"f:{valor!r}",
                datos["limite"] == 10,
                f"limite efectivo={datos['limite']} (se esperaba 10)",
            )

    # (g) La clave correcta pasa tras pocos fallos.
    datos, error = ejecutar_caso(
        {"LIMITE_INTENTOS_DOCENTE": "5"},
        {"modo": "correcta_tras_fallos", "fallos": 2},
    )
    if datos is None:
        reporte.marcar("g:clave-correcta", False, error)
    else:
        problemas = []
        if datos["codigos"] != [401, 401]:
            problemas.append(f"fallos previos={datos['codigos']}")
        if datos["correcta"] != 200:
            problemas.append(f"clave correcta={datos['correcta']}")
        reporte.marcar(
            "g:clave-correcta",
            not problemas,
            "dos 401 y luego 200" if not problemas else str(problemas),
        )

    print("-" * 60)
    total = reporte.correctas + reporte.fallidas
    print(f"Resumen: {reporte.correctas} de {total} comprobaciones correctas.")
    return 0 if reporte.fallidas == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
