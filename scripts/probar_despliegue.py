"""Prueba de solo lectura contra un despliegue publico de la aplicacion.

Uso:
    uv run python scripts/probar_despliegue.py https://TU-SERVICIO.onrender.com --sin-docs
    uv run python scripts/probar_despliegue.py http://127.0.0.1:8124 --sin-docs

Nunca lee el .env ni envia claves: solo hace peticiones HTTP publicas.
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

import httpx

PAGINAS = [
    "/",
    "/misiones.html",
    "/mision.html",
    "/ranking.html",
    "/final.html",
    "/docente/login.html",
    "/docente/brigadas.html",
    "/docente/misiones.html",
    "/docente/pendientes.html",
    "/docente/calificar.html",
    "/docente/respuestas.html",
    "/docente/ajustes.html",
    "/docente/resultados.html",
    "/docente/cierre.html",
]

CLAVES_PRIVADAS = {"clave", "id", "brigada_id", "codigo"}

SEGUNDOS_DESPERTAR = 90
INTERVALO_DESPERTAR = 5
PETICIONES_CARGA = 60
HILOS_CARGA = 8


def configurar_salida() -> None:
    """Fuerza UTF-8 en la salida para mostrar tildes en cualquier consola."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except Exception:
            pass


class RecolectorRecursos(HTMLParser):
    """Extrae css, js e imagenes referenciados por una pagina."""

    def __init__(self) -> None:
        super().__init__()
        self.recursos: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        datos = {nombre: valor for nombre, valor in attrs if valor}
        if tag == "link":
            relacion = (datos.get("rel") or "").lower()
            if "stylesheet" in relacion and datos.get("href"):
                self.recursos.append(datos["href"])
        elif tag == "script" and datos.get("src"):
            self.recursos.append(datos["src"])
        elif tag == "img" and datos.get("src"):
            self.recursos.append(datos["src"])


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

    def aviso(self, detalle: str) -> None:
        print(f"[AVISO] {detalle}")

    def informativo(self, detalle: str) -> None:
        print(f"[INFO] {detalle}")


def clave_privada(datos, encontradas: set[str]) -> None:
    """Busca de forma recursiva nombres de clave que no deben publicarse."""
    if isinstance(datos, dict):
        for nombre, valor in datos.items():
            if nombre in CLAVES_PRIVADAS:
                encontradas.add(nombre)
            clave_privada(valor, encontradas)
    elif isinstance(datos, list):
        for elemento in datos:
            clave_privada(elemento, encontradas)


def despertar(cliente: httpx.Client, base: str, reporte: Reporte) -> bool:
    """Reintenta /api/salud hasta 90 segundos mientras el servicio despierta."""
    inicio = time.monotonic()
    limite = inicio + SEGUNDOS_DESPERTAR
    ultimo_error = "sin respuesta"

    while True:
        try:
            respuesta = cliente.get(f"{base}/api/salud", timeout=10)
            if respuesta.status_code == 200:
                datos = respuesta.json()
                if isinstance(datos, dict) and datos.get("estado") == "ok":
                    duracion = time.monotonic() - inicio
                    reporte.marcar(
                        "a",
                        True,
                        f"GET /api/salud -> 200 estado=ok en {duracion:.1f} s",
                    )
                    return True
                ultimo_error = f"respuesta inesperada: {datos!r}"
            else:
                ultimo_error = f"HTTP {respuesta.status_code}"
        except Exception as error:  # noqa: BLE001 - se reporta el tipo
            ultimo_error = f"{type(error).__name__}: {error}"

        if time.monotonic() + INTERVALO_DESPERTAR > limite:
            break
        time.sleep(INTERVALO_DESPERTAR)

    reporte.marcar(
        "a",
        False,
        f"GET /api/salud no respondio 200 en {SEGUNDOS_DESPERTAR} s ({ultimo_error})",
    )
    return False


def revisar_paginas(
    cliente: httpx.Client, base: str, reporte: Reporte
) -> list[tuple[str, str]]:
    """Comprueba las paginas publicas y devuelve (url, html) de las correctas."""
    paginas: list[tuple[str, str]] = []
    for ruta in PAGINAS:
        url = f"{base}{ruta}"
        try:
            respuesta = cliente.get(url, timeout=20)
            tipo = respuesta.headers.get("content-type", "")
            correcta = respuesta.status_code == 200 and "text/html" in tipo
            reporte.marcar(
                f"b:{ruta}",
                correcta,
                f"GET {ruta} -> {respuesta.status_code}, "
                f"content-type={tipo or 'sin'}",
            )
            if correcta:
                paginas.append((url, respuesta.text))
        except Exception as error:  # noqa: BLE001
            reporte.marcar(f"b:{ruta}", False, f"{type(error).__name__}: {error}")
    return paginas


def revisar_recursos(
    cliente: httpx.Client,
    base: str,
    paginas: list[tuple[str, str]],
    reporte: Reporte,
) -> None:
    """Comprueba que todos los css, js e imagenes de las paginas respondan 200."""
    recursos: dict[str, set[str]] = {}
    for url_pagina, html in paginas:
        recolector = RecolectorRecursos()
        recolector.feed(html)
        for referencia in recolector.recursos:
            if referencia.startswith(("data:", "mailto:", "javascript:")):
                continue
            absoluta = urljoin(url_pagina, referencia)
            recursos.setdefault(absoluta, set()).add(url_pagina)

    problemas: list[str] = []
    for recurso in sorted(recursos):
        try:
            respuesta = cliente.get(recurso, timeout=20)
            if respuesta.status_code != 200:
                problemas.append(f"{recurso} -> {respuesta.status_code}")
        except Exception as error:  # noqa: BLE001
            problemas.append(f"{recurso} -> {type(error).__name__}: {error}")

    reporte.marcar(
        "c:recursos",
        not problemas,
        f"recursos revisados={len(recursos)}, problemas={problemas}",
    )

    url_mapa = f"{base}/img/mapa-sierra-central.png"
    try:
        respuesta = cliente.get(url_mapa, timeout=60)
        tipo = respuesta.headers.get("content-type", "")
        correcta = respuesta.status_code == 200 and "image/png" in tipo
        kilobytes = len(respuesta.content) / 1024
        reporte.marcar(
            "c:mapa",
            correcta,
            f"GET /img/mapa-sierra-central.png -> {respuesta.status_code}, "
            f"content-type={tipo or 'sin'}, tamano={kilobytes:.1f} KB",
        )
        if correcta and kilobytes > 1000:
            reporte.aviso(
                f"El mapa pesa {kilobytes:.0f} KB; conviene comprimirlo para "
                "mejorar la carga en el aula."
            )
    except Exception as error:  # noqa: BLE001
        reporte.marcar("c:mapa", False, f"{type(error).__name__}: {error}")


def revisar_ranking(cliente: httpx.Client, base: str, reporte: Reporte) -> None:
    """Comprueba el ranking publico y que no exponga datos privados."""
    try:
        respuesta = cliente.get(f"{base}/api/ranking", timeout=20)
        datos = respuesta.json() if respuesta.status_code == 200 else None
        tiene_claves = isinstance(datos, dict) and {
            "juego_cerrado",
            "brigadas",
        } <= set(datos)
        encontradas: set[str] = set()
        clave_privada(datos, encontradas)
        correcta = (
            respuesta.status_code == 200 and tiene_claves and not encontradas
        )
        reporte.marcar(
            "d",
            correcta,
            f"GET /api/ranking -> {respuesta.status_code}, "
            f"claves={sorted(datos) if isinstance(datos, dict) else 'sin JSON'}, "
            f"privadas={sorted(encontradas)}",
        )
    except Exception as error:  # noqa: BLE001
        reporte.marcar("d", False, f"{type(error).__name__}: {error}")


def revisar_sin_credenciales(
    cliente: httpx.Client, base: str, reporte: Reporte
) -> None:
    """Confirma que las rutas privadas exigen credenciales."""
    casos = [
        ("e:misiones", "GET", "/api/misiones"),
        ("e:final", "GET", "/api/final"),
        ("e:docente-misiones", "GET", "/api/docente/misiones"),
        ("e:docente-respuestas", "GET", "/api/docente/respuestas"),
        ("e:ingreso", "POST", "/api/ingreso"),
    ]
    for etiqueta, metodo, ruta in casos:
        try:
            respuesta = cliente.request(metodo, f"{base}{ruta}", timeout=20)
            reporte.marcar(
                etiqueta,
                respuesta.status_code == 401,
                f"{metodo} {ruta} sin credenciales -> {respuesta.status_code} "
                "(se esperaba 401)",
            )
        except Exception as error:  # noqa: BLE001
            reporte.marcar(etiqueta, False, f"{type(error).__name__}: {error}")


def revisar_cabeceras(
    cliente: httpx.Client,
    base: str,
    reporte: Reporte,
    sin_docs: bool,
) -> None:
    """Comprueba las cabeceras de seguridad de la pagina principal."""
    try:
        respuesta = cliente.get(f"{base}/", timeout=20)
        cabeceras = respuesta.headers
        esperadas = {
            "x-content-type-options": "nosniff",
            "x-frame-options": "DENY",
            "referrer-policy": "no-referrer",
        }
        problemas = [
            f"{nombre}={cabeceras.get(nombre)!r} (se esperaba {valor!r})"
            for nombre, valor in esperadas.items()
            if cabeceras.get(nombre) != valor
        ]
        if sin_docs:
            politica = cabeceras.get("content-security-policy", "")
            if "default-src 'self'" not in politica:
                problemas.append(
                    "falta Content-Security-Policy con default-src 'self'"
                )
        reporte.marcar(
            "f:pagina",
            respuesta.status_code == 200 and not problemas,
            f"GET / -> {respuesta.status_code}, problemas={problemas}",
        )
    except Exception as error:  # noqa: BLE001
        reporte.marcar("f:pagina", False, f"{type(error).__name__}: {error}")

    try:
        respuesta = cliente.get(f"{base}/api/ranking", timeout=20)
        cache = respuesta.headers.get("cache-control", "")
        reporte.marcar(
            "f:api-cache",
            "no-store" in cache.lower(),
            f"GET /api/ranking Cache-Control={cache!r}",
        )
    except Exception as error:  # noqa: BLE001
        reporte.marcar("f:api-cache", False, f"{type(error).__name__}: {error}")


def revisar_docs(
    cliente: httpx.Client, base: str, reporte: Reporte, sin_docs: bool
) -> None:
    """Con --sin-docs confirma que la documentacion este apagada."""
    if not sin_docs:
        reporte.informativo(
            "No se comprueba /docs porque no se paso --sin-docs."
        )
        return

    for ruta in ("/docs", "/redoc", "/openapi.json"):
        try:
            respuesta = cliente.get(f"{base}{ruta}", timeout=20)
            reporte.marcar(
                f"g:{ruta}",
                respuesta.status_code == 404,
                f"GET {ruta} -> {respuesta.status_code} (se esperaba 404)",
            )
        except Exception as error:  # noqa: BLE001
            reporte.marcar(f"g:{ruta}", False, f"{type(error).__name__}: {error}")


def revisar_https(base: str, reporte: Reporte) -> None:
    """Avisa si se prueba por HTTP fuera de localhost."""
    partes = urlparse(base)
    if partes.scheme == "https":
        reporte.marcar("h", True, "La URL usa HTTPS (cubierto por el despertar).")
        return
    if partes.hostname in {"127.0.0.1", "localhost", "::1"}:
        reporte.marcar("h", True, "URL local por HTTP; correcto para pruebas.")
        return
    reporte.aviso(
        "La URL usa HTTP y no es localhost: en internet debe usarse HTTPS."
    )


def revisar_carga(cliente: httpx.Client, base: str, reporte: Reporte) -> None:
    """Hace una carga ligera de solo lectura contra /api/ranking."""
    url = f"{base}/api/ranking"

    def una_peticion(_: int) -> tuple[float, str | None]:
        inicio = time.monotonic()
        try:
            respuesta = cliente.get(url, timeout=20)
            duracion = (time.monotonic() - inicio) * 1000
            if respuesta.status_code != 200:
                return duracion, f"HTTP {respuesta.status_code}"
            return duracion, None
        except Exception as error:  # noqa: BLE001
            duracion = (time.monotonic() - inicio) * 1000
            return duracion, f"{type(error).__name__}: {error}"

    inicio = time.monotonic()
    with ThreadPoolExecutor(max_workers=HILOS_CARGA) as ejecutor:
        resultados = list(ejecutor.map(una_peticion, range(PETICIONES_CARGA)))
    total_segundos = time.monotonic() - inicio

    errores = [error for _, error in resultados if error]
    latencias = sorted(duracion for duracion, _ in resultados)
    reporte.marcar(
        "i",
        not errores,
        f"carga: {PETICIONES_CARGA} GET, {len(errores)} errores"
        + (f" ({errores[:3]})" if errores else ""),
    )

    if not latencias:
        return

    mediana = statistics.median(latencias)
    indice_p95 = min(len(latencias) - 1, int(round(0.95 * (len(latencias) - 1))))
    p95 = latencias[indice_p95]
    maximo = max(latencias)
    por_segundo = PETICIONES_CARGA / total_segundos if total_segundos else 0.0
    print(
        "      total={} peticiones, tiempo={:.2f} s, {:.1f} consultas/s, "
        "mediana={:.0f} ms, p95={:.0f} ms, maximo={:.0f} ms".format(
            PETICIONES_CARGA,
            total_segundos,
            por_segundo,
            mediana,
            p95,
            maximo,
        )
    )
    if p95 > 2000:
        reporte.aviso(
            "El p95 supera 2000 ms: comprueba que Render y Supabase esten en "
            "regiones cercanas."
        )


def main() -> int:
    configurar_salida()

    analizador = argparse.ArgumentParser(
        description="Prueba de solo lectura contra un despliegue publico."
    )
    analizador.add_argument("url", help="URL base, por ejemplo https://mi-app.onrender.com")
    analizador.add_argument(
        "--sin-docs",
        action="store_true",
        help="Comprueba que /docs, /redoc y /openapi.json esten apagados.",
    )
    argumentos = analizador.parse_args()

    base = argumentos.url.rstrip("/")
    partes = urlparse(base)
    if partes.scheme not in {"http", "https"} or not partes.netloc:
        print("La URL debe empezar por http:// o https://")
        return 2

    print(f"Prueba de despliegue en {base}")
    print("-" * 60)

    reporte = Reporte()
    with httpx.Client(follow_redirects=True) as cliente:
        despierto = despertar(cliente, base, reporte)
        if not despierto:
            reporte.aviso(
                "El servicio no desperto; las demas comprobaciones pueden fallar."
            )
        paginas = revisar_paginas(cliente, base, reporte)
        revisar_recursos(cliente, base, paginas, reporte)
        revisar_ranking(cliente, base, reporte)
        revisar_sin_credenciales(cliente, base, reporte)
        revisar_cabeceras(cliente, base, reporte, argumentos.sin_docs)
        revisar_docs(cliente, base, reporte, argumentos.sin_docs)
        revisar_https(base, reporte)
        revisar_carga(cliente, base, reporte)

    print("-" * 60)
    total = reporte.correctas + reporte.fallidas
    print(f"Resumen: {reporte.correctas} de {total} comprobaciones correctas.")
    return 0 if reporte.fallidas == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
