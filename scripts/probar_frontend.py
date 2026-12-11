"""Verificacion de solo lectura del frontend de brigada y del docente.

Ejecutar con: uv run python scripts/probar_frontend.py

No escribe en la base de datos ni modifica archivos: solo consulta la API con
TestClient y analiza los archivos de static/ y scripts/.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, OSError, ValueError):
    pass

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from fastapi.testclient import TestClient

from app.main import app

STATIC = RAIZ_PROYECTO / "static"

PAGINAS = [
    ("index.html", "/"),
    ("misiones.html", "/misiones.html"),
    ("mision.html", "/mision.html"),
    ("ranking.html", "/ranking.html"),
    ("final.html", "/final.html"),
    ("docente/login.html", "/docente/login.html"),
    ("docente/brigadas.html", "/docente/brigadas.html"),
    ("docente/misiones.html", "/docente/misiones.html"),
    ("docente/pendientes.html", "/docente/pendientes.html"),
    ("docente/calificar.html", "/docente/calificar.html"),
    ("docente/ajustes.html", "/docente/ajustes.html"),
    ("docente/resultados.html", "/docente/resultados.html"),
    ("docente/cierre.html", "/docente/cierre.html"),
    ("docente/respuestas.html", "/docente/respuestas.html"),
]

JS_ETAPA = [
    "js/api.js",
    "js/sesion.js",
    "js/ingreso.js",
    "js/misiones.js",
    "js/mision-logica.js",
    "js/mision.js",
    "js/pantallas-logica.js",
    "js/ranking.js",
    "js/final.js",
    "js/docente.js",
    "js/docente-logica.js",
    "js/docente-login.js",
    "js/docente-brigadas.js",
    "js/docente-misiones.js",
    "js/calificacion-logica.js",
    "js/docente-pendientes.js",
    "js/docente-calificar.js",
    "js/gestion-logica.js",
    "js/docente-ajustes.js",
    "js/docente-resultados.js",
    "js/docente-cierre.js",
    "js/listado-logica.js",
    "js/docente-respuestas.js",
    "js/portada.js",
    "js/audio.js",
    "js/efectos.js",
    "js/voz-sombra.js",
]

CSS_ETAPA = ["css/base.css", "css/archivo.css"]

ARCHIVOS_ETAPA = [
    "static/css/base.css",
    "static/css/archivo.css",
    "static/css/mision.css",
    "static/css/pantallas.css",
    "static/css/docente.css",
    "static/css/calificar.css",
    "static/css/gestion.css",
    "static/css/listado.css",
    "static/css/misiones.css",
    "static/css/portada.css",
    "static/css/audio.css",
    "static/css/efectos.css",
    "static/img/sombra.svg",
    "static/img/sello-404.svg",
    "static/img/sello-restaurado.svg",
    "static/js/api.js",
    "static/js/sesion.js",
    "static/js/ingreso.js",
    "static/js/misiones.js",
    "static/js/mision-logica.js",
    "static/js/mision.js",
    "static/js/pantallas-logica.js",
    "static/js/ranking.js",
    "static/js/final.js",
    "static/js/docente.js",
    "static/js/docente-logica.js",
    "static/js/docente-login.js",
    "static/js/docente-brigadas.js",
    "static/js/docente-misiones.js",
    "static/js/calificacion-logica.js",
    "static/js/docente-pendientes.js",
    "static/js/docente-calificar.js",
    "static/js/gestion-logica.js",
    "static/js/docente-ajustes.js",
    "static/js/docente-resultados.js",
    "static/js/docente-cierre.js",
    "static/js/listado-logica.js",
    "static/js/docente-respuestas.js",
    "static/js/portada.js",
    "static/js/audio.js",
    "static/js/efectos.js",
    "static/js/voz-sombra.js",
    "static/index.html",
    "static/misiones.html",
    "static/mision.html",
    "static/ranking.html",
    "static/final.html",
    "static/docente/login.html",
    "static/docente/brigadas.html",
    "static/docente/misiones.html",
    "static/docente/pendientes.html",
    "static/docente/calificar.html",
    "static/docente/ajustes.html",
    "static/docente/resultados.html",
    "static/docente/cierre.html",
    "static/docente/respuestas.html",
    "scripts/probar_frontend.py",
    "scripts/probar_logica_mision.js",
    "scripts/probar_logica_pantallas.js",
    "scripts/probar_logica_docente.js",
    "scripts/probar_logica_calificacion.js",
    "scripts/probar_logica_gestion.js",
    "scripts/probar_logica_listado.js",
    "scripts/probar_ranking_vista.js",
    "static/sonidos/LEEME.txt",
    "AGENTS.md",
]

COLORES_PALETA = [
    "#202124",
    "#76543b",
    "#e8d9b5",
    "#8c3030",
    "#b99a56",
]

TOKENS_PROHIBIDOS = [
    "innerHTML",
    "outerHTML",
    "insertAdjacentHTML",
    "document.write",
    "eval(",
    "new Function",
]

resultados: list[bool] = []


def sin_version(valor: str) -> str:
    """Devuelve la ruta de un recurso sin el parametro de version."""
    return valor.split("?", 1)[0].strip()


def archivo_static_relativo(valor: str) -> str:
    """Devuelve la ruta relativa a static/ (css/... o js/...)."""
    ruta = sin_version(valor)
    while ruta.startswith("../"):
        ruta = ruta[3:]
    return ruta


def informar(nombre: str, correcto: bool, detalle: str) -> None:
    """Imprime el estado de una comprobacion y lo registra para el resumen."""
    estado = "OK" if correcto else "FALLO"
    resultados.append(bool(correcto))
    print(f"[{nombre}] {estado} — {detalle}")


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


class AnalizadorHtml(HTMLParser):
    """Recoge recursos, scripts con codigo y atributos on*."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.recursos: list[tuple[str, str, str]] = []
        self.hojas: list[str] = []
        self.scripts: list[dict] = []
        self.scripts_con_codigo: list[str] = []
        self.atributos_on: list[tuple[str, str]] = []
        self._en_script = False
        self._script_tiene_src = False
        self._datos_script: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        atributos = {nombre: valor for nombre, valor in attrs}
        for nombre, _valor in attrs:
            if nombre.lower().startswith("on"):
                self.atributos_on.append((tag, nombre))

        if tag == "link" and atributos.get("href"):
            if "stylesheet" in (atributos.get("rel") or "").lower():
                self.hojas.append(atributos["href"])
            self.recursos.append(("link", "href", atributos["href"]))
        elif tag == "img" and atributos.get("src"):
            self.recursos.append(("img", "src", atributos["src"]))
        elif tag == "script":
            self._en_script = True
            self._script_tiene_src = bool(atributos.get("src"))
            self._datos_script = []
            if atributos.get("src"):
                self.recursos.append(
                    ("script", "src", atributos["src"])
                )
                self.scripts.append(
                    {
                        "src": atributos["src"],
                        "defer": "defer" in atributos,
                    }
                )

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._en_script:
            codigo = "".join(self._datos_script).strip()
            if not self._script_tiene_src and codigo:
                self.scripts_con_codigo.append(codigo[:60])
            self._en_script = False
            self._datos_script = []

    def handle_data(self, data: str) -> None:
        if self._en_script:
            self._datos_script.append(data)


def comprobar_pagina(cliente, nombre: str, url: str) -> str:
    """Comprueba el HTML servido y devuelve su contenido."""
    respuesta = cliente.get(url)
    tipo = respuesta.headers.get("content-type", "").lower()
    try:
        contenido = respuesta.content.decode("utf-8")
        utf8 = True
    except UnicodeDecodeError:
        contenido = ""
        utf8 = False

    minusculas = contenido.lower()
    titulo = re.search(
        r"<title[^>]*>(.*?)</title>",
        contenido,
        re.IGNORECASE | re.DOTALL,
    )
    texto_titulo = titulo.group(1).strip() if titulo else ""

    correcto = (
        respuesta.status_code == 200
        and tipo.split(";")[0].strip() == "text/html"
        and "charset=utf-8" in tipo
        and utf8
        and '<html lang="es">' in minusculas
        and '<meta charset="utf-8">' in minusculas
        and '<meta name="viewport"' in minusculas
        and bool(texto_titulo)
    )
    informar(
        f"a:{nombre}",
        correcto,
        f"GET {url} -> {respuesta.status_code},"
        f" content-type={tipo!r}, utf8={utf8},"
        f" lang_es={'<html lang=\"es\">' in minusculas},"
        f" charset={'<meta charset=\"utf-8\">' in minusculas},"
        f" viewport={'<meta name=\"viewport\"' in minusculas},"
        f" titulo={texto_titulo!r}",
    )
    return contenido


def comprobar_recursos(
    cliente, nombre: str, url: str, contenido: str
) -> None:
    """Comprueba que los recursos del HTML sean locales y existan."""
    if not contenido:
        informar(
            f"b:{nombre}",
            False,
            "sin contenido HTML para analizar",
        )
        return

    analizador = AnalizadorHtml()
    analizador.feed(contenido)
    analizador.close()

    problemas = []
    revisados = 0
    for etiqueta, atributo, valor in analizador.recursos:
        revisados += 1
        minusculas = valor.strip().lower()
        if minusculas.startswith(("http://", "https://", "//")):
            problemas.append(
                f"{etiqueta}[{atributo}] externo: {valor}"
            )
            continue
        if minusculas.startswith(
            ("data:", "javascript:", "mailto:")
        ):
            problemas.append(
                f"{etiqueta}[{atributo}] no permitido: {valor}"
            )
            continue
        partes = urlsplit(valor.split("?", 1)[0])
        if partes.scheme or partes.netloc:
            problemas.append(
                f"{etiqueta}[{atributo}] no local: {valor}"
            )
            continue
        ruta = urljoin(url, valor.split("?", 1)[0])
        respuesta = cliente.get(ruta)
        if respuesta.status_code != 200:
            problemas.append(
                f"{etiqueta}[{atributo}] {valor} -> "
                f"{respuesta.status_code}"
            )

    if analizador.scripts_con_codigo:
        problemas.append(
            "scripts con codigo: "
            f"{analizador.scripts_con_codigo}"
        )
    if analizador.atributos_on:
        problemas.append(
            f"atributos on*: {analizador.atributos_on}"
        )

    informar(
        f"b:{nombre}",
        not problemas,
        f"recursos revisados={revisados}, problemas={problemas}",
    )


def comprobar_contenido() -> None:
    """Busca tokens prohibidos y la palabra 'perdiste'."""
    problemas = []
    for rel in JS_ETAPA:
        texto = (STATIC / rel).read_text(encoding="utf-8")
        for token in TOKENS_PROHIBIDOS:
            if token in texto:
                problemas.append(f"{rel}: contiene {token}")
        for numero, linea in enumerate(
            texto.splitlines(), start=1
        ):
            if re.match(r"^\s*(import|export)\b", linea):
                problemas.append(
                    f"{rel}:{numero}: import/export"
                )
        if "perdiste" in texto.lower():
            problemas.append(f"{rel}: contiene perdiste")

    for rel in [
        "index.html",
        "misiones.html",
        "mision.html",
        "ranking.html",
        "final.html",
        "docente/login.html",
        "docente/brigadas.html",
        "docente/misiones.html",
        "docente/pendientes.html",
        "docente/calificar.html",
        "docente/ajustes.html",
        "docente/resultados.html",
        "docente/cierre.html",
        "docente/respuestas.html",
        "css/base.css",
        "css/archivo.css",
        "css/mision.css",
        "css/pantallas.css",
        "css/docente.css",
        "css/calificar.css",
        "css/gestion.css",
        "css/listado.css",
        "css/misiones.css",
        "css/portada.css",
        "css/audio.css",
        "css/efectos.css",
    ]:
        texto = (STATIC / rel).read_text(encoding="utf-8")
        if "perdiste" in texto.lower():
            problemas.append(f"{rel}: contiene perdiste")

    informar("c", not problemas, f"problemas={problemas}")


def comprobar_css() -> None:
    """Comprueba la paleta y la regla de movimiento reducido."""
    problemas = []
    for rel in CSS_ETAPA:
        texto = (STATIC / rel).read_text(encoding="utf-8").lower()
        for color in COLORES_PALETA:
            if color not in texto:
                problemas.append(f"{rel}: falta {color}")
        if "@media (prefers-reduced-motion" not in texto:
            problemas.append(
                f"{rel}: falta @media (prefers-reduced-motion"
            )
    informar("d", not problemas, f"problemas={problemas}")


def analizar_svg(ruta: Path) -> dict:
    """Devuelve datos de seguridad y texto de un SVG."""
    arbol = ET.parse(ruta)
    raiz = arbol.getroot()
    tiene_script = False
    tiene_imagen = False
    href_externo = []
    textos = []

    for elemento in raiz.iter():
        etiqueta = elemento.tag.rsplit("}", 1)[-1].lower()
        if etiqueta == "script":
            tiene_script = True
        if etiqueta == "image":
            tiene_imagen = True
        if etiqueta == "text":
            textos.append("".join(elemento.itertext()).strip())
        for nombre, valor in elemento.attrib.items():
            nombre_local = nombre.rsplit("}", 1)[-1].lower()
            if nombre_local == "href":
                minusculas = (valor or "").strip().lower()
                if minusculas.startswith(
                    ("http://", "https://", "//")
                ):
                    href_externo.append(valor)

    return {
        "script": tiene_script,
        "imagen": tiene_imagen,
        "href_externo": href_externo,
        "textos": textos,
    }


def comprobar_svg() -> None:
    """Comprueba que los SVG sean seguros y tengan el contenido pedido."""
    sombra = analizar_svg(STATIC / "img/sombra.svg")
    sello = analizar_svg(STATIC / "img/sello-404.svg")
    restaurado = analizar_svg(
        STATIC / "img" / "sello-restaurado.svg"
    )

    problemas = []
    for nombre, datos in (
        ("sombra.svg", sombra),
        ("sello-404.svg", sello),
        ("sello-restaurado.svg", restaurado),
    ):
        if datos["script"]:
            problemas.append(f"{nombre}: contiene script")
        if datos["imagen"]:
            problemas.append(f"{nombre}: contiene image")
        if datos["href_externo"]:
            problemas.append(
                f"{nombre}: href externo {datos['href_externo']}"
            )

    if sombra["textos"]:
        problemas.append(
            f"sombra.svg: contiene texto {sombra['textos']}"
        )

    texto_sello = " ".join(sello["textos"])
    if "ERROR 404" not in texto_sello:
        problemas.append(
            f"sello-404.svg: no contiene ERROR 404 ({texto_sello!r})"
        )

    texto_restaurado = " ".join(restaurado["textos"])
    if (
        "ARCHIVO" not in texto_restaurado
        or "RESTAURADO" not in texto_restaurado
    ):
        problemas.append(
            "sello-restaurado.svg: falta ARCHIVO o RESTAURADO"
            f" ({texto_restaurado!r})"
        )

    crudo_restaurado = (
        STATIC / "img" / "sello-restaurado.svg"
    ).read_text(encoding="utf-8")
    if "#B99A56" not in crudo_restaurado.upper():
        problemas.append(
            "sello-restaurado.svg: no contiene el color #B99A56"
        )

    informar(
        "e",
        not problemas,
        f"problemas={problemas}, texto_sello={texto_sello!r},"
        f" texto_restaurado={texto_restaurado!r}",
    )


def comprobar_node() -> None:
    """Ejecuta node --check sobre los JS de esta etapa si existe."""
    node = shutil.which("node")
    if not node:
        informar("f", True, "OMITIDO: node no está instalado")
        return

    resultados_node = []
    for rel in JS_ETAPA:
        proceso = subprocess.run(
            [node, "--check", str(STATIC / rel)],
            capture_output=True,
            text=True,
        )
        salida = (proceso.stderr or proceso.stdout).strip()
        resultados_node.append(
            (rel, proceso.returncode, salida[:200])
        )

    correcto = all(returncode == 0 for _, returncode, _ in resultados_node)
    informar(
        "f",
        correcto,
        f"node --check -> {resultados_node}",
    )


def comprobar_codificacion() -> None:
    """Comprueba UTF-8 sin BOM y sin CR en los archivos de la etapa."""
    problemas = []
    for rel in ARCHIVOS_ETAPA:
        ruta = RAIZ_PROYECTO / rel
        if not ruta.exists():
            problemas.append(f"{rel}: no existe")
            continue
        datos = ruta.read_bytes()
        if datos.startswith(b"\xef\xbb\xbf"):
            problemas.append(f"{rel}: tiene BOM")
        if b"\r" in datos:
            problemas.append(f"{rel}: tiene CR")
        try:
            datos.decode("utf-8")
        except UnicodeDecodeError:
            problemas.append(f"{rel}: no es UTF-8")

    informar(
        "g",
        not problemas,
        f"archivos={len(ARCHIVOS_ETAPA)}, problemas={problemas}",
    )


def comprobar_api(cliente) -> None:
    """Comprueba que la API siga accesible junto al montaje estatico."""
    salud = cliente.get("/api/salud")
    ranking = cliente.get("/api/ranking")
    informar(
        "h",
        salud.status_code == 200 and ranking.status_code == 200,
        f"GET /api/salud -> {salud.status_code},"
        f" GET /api/ranking -> {ranking.status_code}",
    )


def comprobar_vacios() -> None:
    """Comprueba que ningun archivo de static/ tenga 0 bytes."""
    problemas = []
    for ruta in sorted(STATIC.rglob("*")):
        if ruta.is_file() and ruta.stat().st_size == 0:
            problemas.append(str(ruta.relative_to(RAIZ_PROYECTO)))

    informar("i", not problemas, f"archivos_vacios={problemas}")


def comprobar_carga_mision(cliente) -> None:
    """Comprueba el orden de CSS y scripts de la pantalla de mision."""
    respuesta = cliente.get("/mision.html")
    contenido = respuesta.text
    analizador = AnalizadorHtml()
    analizador.feed(contenido)
    analizador.close()

    hojas_esperadas = [
        "css/base.css",
        "css/archivo.css",
        "css/mision.css",
        "css/audio.css",
        "css/efectos.css",
    ]
    scripts_esperados = [
        "js/sesion.js",
        "js/api.js",
        "js/mision-logica.js",
        "js/mision.js",
        "js/efectos.js",
        "js/audio.js",
        "js/voz-sombra.js",
    ]
    hojas = [sin_version(hoja.strip()) for hoja in analizador.hojas]
    scripts = [
        sin_version(script["src"].strip())
        for script in analizador.scripts
    ]
    todos_defer = all(
        script["defer"] for script in analizador.scripts
    )
    css = cliente.get("/css/mision.css")

    informar(
        "j",
        respuesta.status_code == 200
        and hojas == hojas_esperadas
        and scripts == scripts_esperados
        and bool(analizador.scripts)
        and todos_defer
        and css.status_code == 200,
        f"hojas={hojas}, scripts={scripts},"
        f" defer={todos_defer}, GET /css/mision.css ->"
        f" {css.status_code}",
    )


def comprobar_node_logica() -> None:
    """Ejecuta la prueba de logica pura con node si esta disponible."""
    node = shutil.which("node")
    if not node:
        informar("k", True, "OMITIDO: node no está instalado")
        return

    proceso = subprocess.run(
        [
            node,
            str(RAIZ_PROYECTO / "scripts" / "probar_logica_mision.js"),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(RAIZ_PROYECTO),
    )
    salida = (proceso.stdout or "").strip()
    errores = (proceso.stderr or "").strip()
    if salida:
        print(salida)
    if errores:
        print(errores)
    informar(
        "k",
        proceso.returncode == 0,
        "node scripts/probar_logica_mision.js -> código "
        f"{proceso.returncode}",
    )


def comprobar_borradores() -> None:
    """Comprueba las claves de borrador y las rutas de mision.js."""
    texto = (STATIC / "js" / "mision.js").read_text(
        encoding="utf-8"
    )
    llamadas = re.findall(
        r"localStorage\.setItem\(\s*([^,]+),", texto
    )
    problemas = []
    for argumento in llamadas:
        argumento = argumento.strip()
        if argumento.startswith(("'", '"')):
            literal = argumento.strip("'\"")
            if not literal.startswith("cronicas_"):
                problemas.append(
                    f"clave no permitida: {argumento}"
                )
        elif "claveBorrador" not in argumento:
            problemas.append(
                f"clave no verificable: {argumento}"
            )
    if not llamadas:
        problemas.append(
            "no hay llamadas a localStorage.setItem"
        )
    if "/api/respuestas" not in texto:
        problemas.append("falta la ruta /api/respuestas")
    if "iniciarSondeo" not in texto:
        problemas.append("falta iniciarSondeo")

    informar(
        "l",
        not problemas,
        f"llamadas_setItem={llamadas}, problemas={problemas}",
    )


def comprobar_carga_pantallas(cliente) -> None:
    """Comprueba CSS, scripts y tabla de ranking y final."""

    def analizar(url: str):
        respuesta = cliente.get(url)
        analizador = AnalizadorHtml()
        analizador.feed(respuesta.text)
        analizador.close()
        return respuesta, analizador

    ranking_respuesta, ranking_html = analizar("/ranking.html")
    final_respuesta, final_html = analizar("/final.html")

    hojas_esperadas = [
        "css/base.css",
        "css/archivo.css",
        "css/pantallas.css",
        "css/audio.css",
    ]
    scripts_ranking_esperados = [
        "js/sesion.js",
        "js/api.js",
        "js/pantallas-logica.js",
        "js/ranking.js",
        "js/audio.js",
    ]
    scripts_final_esperados = [
        "js/sesion.js",
        "js/api.js",
        "js/pantallas-logica.js",
        "js/final.js",
        "js/audio.js",
    ]

    hojas_ranking = [
        sin_version(hoja.strip()) for hoja in ranking_html.hojas
    ]
    hojas_final = [
        sin_version(hoja.strip()) for hoja in final_html.hojas
    ]
    scripts_ranking = [
        sin_version(script["src"].strip())
        for script in ranking_html.scripts
    ]
    scripts_final = [
        sin_version(script["src"].strip())
        for script in final_html.scripts
    ]
    defer_ranking = all(
        script["defer"] for script in ranking_html.scripts
    )
    defer_final = all(
        script["defer"] for script in final_html.scripts
    )

    contenido_ranking = ranking_respuesta.text
    tabla_ok = (
        re.search(
            r"<table\b", contenido_ranking, re.IGNORECASE
        )
        is not None
        and re.search(
            r"<caption\b", contenido_ranking, re.IGNORECASE
        )
        is not None
        and re.search(
            r'<th\b[^>]*scope="col"',
            contenido_ranking,
            re.IGNORECASE,
        )
        is not None
        and re.search(
            r'<tbody\b[^>]*id="cuerpo-ranking"',
            contenido_ranking,
            re.IGNORECASE,
        )
        is not None
    )
    css = cliente.get("/css/pantallas.css")

    correcto = (
        ranking_respuesta.status_code == 200
        and final_respuesta.status_code == 200
        and hojas_ranking == hojas_esperadas
        and hojas_final == hojas_esperadas
        and scripts_ranking == scripts_ranking_esperados
        and scripts_final == scripts_final_esperados
        and bool(ranking_html.scripts)
        and bool(final_html.scripts)
        and defer_ranking
        and defer_final
        and css.status_code == 200
        and tabla_ok
    )
    informar(
        "m",
        correcto,
        f"hojas_ranking={hojas_ranking},"
        f" scripts_ranking={scripts_ranking},"
        f" hojas_final={hojas_final},"
        f" scripts_final={scripts_final},"
        f" defer=({defer_ranking},{defer_final}),"
        f" tabla={tabla_ok}, GET /css/pantallas.css ->"
        f" {css.status_code}",
    )


def comprobar_node_pantallas() -> None:
    """Ejecuta la prueba de logica de pantallas con node."""
    node = shutil.which("node")
    if not node:
        informar("n", True, "OMITIDO: node no está instalado")
        return

    proceso = subprocess.run(
        [
            node,
            str(
                RAIZ_PROYECTO
                / "scripts"
                / "probar_logica_pantallas.js"
            ),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(RAIZ_PROYECTO),
    )
    salida = (proceso.stdout or "").strip()
    errores = (proceso.stderr or "").strip()
    if salida:
        print(salida)
    if errores:
        print(errores)
    informar(
        "n",
        proceso.returncode == 0,
        "node scripts/probar_logica_pantallas.js -> código "
        f"{proceso.returncode}",
    )


def comprobar_rutas_pantallas() -> None:
    """Comprueba rutas y datos privados en ranking.js y final.js."""
    ranking = (STATIC / "js" / "ranking.js").read_text(
        encoding="utf-8"
    )
    final = (STATIC / "js" / "final.js").read_text(
        encoding="utf-8"
    )
    problemas = []

    for token in ("/api/ranking", "conCodigo", "iniciarSondeo"):
        if token not in ranking:
            problemas.append(f"ranking.js: falta {token}")
    for token in ("brigada_id", "codigo_brigada"):
        if token in ranking:
            problemas.append(f"ranking.js: contiene {token}")
    if re.search(
        r"location(?:\.href)?\s*=\s*[^;]*final\.html",
        ranking,
    ):
        problemas.append(
            "ranking.js: redirige a final.html con location"
        )

    for token in (
        "/api/final",
        "iniciarSondeo",
        "misiones.html",
        "El juego aún no ha terminado",
    ):
        if token not in final:
            problemas.append(f"final.js: falta {token}")

    informar("o", not problemas, f"problemas={problemas}")


def comprobar_sin_almacenamiento() -> None:
    """Comprueba que ranking.js y final.js no escriban en storage."""
    problemas = []
    for rel in ("js/ranking.js", "js/final.js"):
        texto = (STATIC / rel).read_text(encoding="utf-8")
        for token in ("setItem", "removeItem"):
            if token in texto:
                problemas.append(f"{rel}: contiene {token}")
    informar("p", not problemas, f"problemas={problemas}")


def analizar_pagina(cliente, url: str):
    """Devuelve la respuesta y el analizador HTML de una pagina."""
    respuesta = cliente.get(url)
    analizador = AnalizadorHtml()
    analizador.feed(respuesta.text)
    analizador.close()
    return respuesta, analizador


def comprobar_carga_docente(cliente) -> None:
    """Comprueba hojas, scripts, noindex y orden de paginas docente."""
    login_respuesta, login_html = analizar_pagina(
        cliente, "/docente/login.html"
    )
    brigadas_respuesta, brigadas_html = analizar_pagina(
        cliente, "/docente/brigadas.html"
    )
    misiones_respuesta, misiones_html = analizar_pagina(
        cliente, "/docente/misiones.html"
    )

    hojas_login = [
        "../css/base.css",
        "../css/archivo.css",
        "../css/docente.css",
    ]
    hojas_brigadas = [
        "../css/base.css",
        "../css/archivo.css",
        "../css/mision.css",
        "../css/docente.css",
        "../css/listado.css",
    ]
    hojas_misiones = [
        "../css/base.css",
        "../css/archivo.css",
        "../css/mision.css",
        "../css/docente.css",
    ]
    scripts_base = [
        "../js/sesion.js",
        "../js/api.js",
        "../js/docente-logica.js",
    ]
    scripts_login = scripts_base + [
        "../js/docente.js",
        "../js/docente-login.js",
    ]
    scripts_brigadas = scripts_base + [
        "../js/listado-logica.js",
        "../js/docente.js",
        "../js/docente-brigadas.js",
    ]
    scripts_misiones = scripts_base + [
        "../js/docente.js",
        "../js/docente-misiones.js",
    ]

    def hojas(analizador):
        return [
            sin_version(hoja.strip()) for hoja in analizador.hojas
        ]

    def scripts(analizador):
        return [
            sin_version(script["src"].strip())
            for script in analizador.scripts
        ]

    def defer(analizador):
        return all(
            script["defer"] for script in analizador.scripts
        )

    def noindex(contenido: str) -> bool:
        return (
            re.search(
                r'<meta\b[^>]*name="robots"[^>]*content="noindex"',
                contenido,
                re.IGNORECASE,
            )
            is not None
            or re.search(
                r'<meta\b[^>]*content="noindex"[^>]*name="robots"',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    css = cliente.get("/css/docente.css")
    correcto = (
        login_respuesta.status_code == 200
        and brigadas_respuesta.status_code == 200
        and misiones_respuesta.status_code == 200
        and hojas(login_html) == hojas_login
        and hojas(brigadas_html) == hojas_brigadas
        and hojas(misiones_html) == hojas_misiones
        and scripts(login_html) == scripts_login
        and scripts(brigadas_html) == scripts_brigadas
        and scripts(misiones_html) == scripts_misiones
        and bool(login_html.scripts)
        and bool(brigadas_html.scripts)
        and bool(misiones_html.scripts)
        and defer(login_html)
        and defer(brigadas_html)
        and defer(misiones_html)
        and noindex(login_respuesta.text)
        and noindex(brigadas_respuesta.text)
        and noindex(misiones_respuesta.text)
        and css.status_code == 200
    )
    informar(
        "q",
        correcto,
        f"hojas_login={hojas(login_html)},"
        f" hojas_brigadas={hojas(brigadas_html)},"
        f" hojas_misiones={hojas(misiones_html)},"
        f" scripts_login={scripts(login_html)},"
        f" scripts_brigadas={scripts(brigadas_html)},"
        f" scripts_misiones={scripts(misiones_html)},"
        f" defer=({defer(login_html)},{defer(brigadas_html)},"
        f"{defer(misiones_html)}),"
        f" GET /css/docente.css -> {css.status_code}",
    )


def comprobar_estructura_docente(cliente) -> None:
    """Comprueba input de clave, navegacion y anuncios."""
    login = cliente.get("/docente/login.html").text
    brigadas = cliente.get("/docente/brigadas.html").text
    misiones = cliente.get("/docente/misiones.html").text

    password_ok = (
        re.search(
            r'<input\b(?=[^>]*type="password")'
            r'(?=[^>]*autocomplete="off")[^>]*>',
            login,
            re.IGNORECASE,
        )
        is not None
    )

    def nav_ok(contenido: str) -> bool:
        return (
            re.search(
                r'<nav\b(?=[^>]*id="navegacion-docente")'
                r'(?=[^>]*aria-label="Panel del docente")[^>]*>',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    def anuncios_ok(contenido: str) -> bool:
        return (
            re.search(
                r'<[a-z]+\b(?=[^>]*id="anuncios")'
                r'(?=[^>]*aria-live="polite")[^>]*>',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    informar(
        "r",
        password_ok
        and nav_ok(brigadas)
        and nav_ok(misiones)
        and anuncios_ok(brigadas)
        and anuncios_ok(misiones),
        f"password={password_ok},"
        f" nav_brigadas={nav_ok(brigadas)},"
        f" nav_misiones={nav_ok(misiones)},"
        f" anuncios_brigadas={anuncios_ok(brigadas)},"
        f" anuncios_misiones={anuncios_ok(misiones)}",
    )


def comprobar_seguridad_clave() -> None:
    """Comprueba que la clave no se exponga en archivos docente."""
    archivos_js = [
        "js/docente.js",
        "js/docente-logica.js",
        "js/docente-login.js",
        "js/docente-brigadas.js",
        "js/docente-misiones.js",
    ]
    problemas = []
    textos = {}
    for rel in archivos_js:
        texto = (STATIC / rel).read_text(encoding="utf-8")
        textos[rel] = texto
        if "localStorage" in texto:
            problemas.append(f"{rel}: contiene localStorage")
        if "console.log" in texto:
            problemas.append(f"{rel}: contiene console.log")
        if "?clave=" in texto or "&clave=" in texto:
            problemas.append(f"{rel}: clave en la URL")
        if (
            "location.search" in texto
            and "cronicas_clave_docente" in texto
        ):
            problemas.append(
                f"{rel}: clave leida de location.search"
            )

    docente = textos["js/docente.js"]
    if "sessionStorage" not in docente:
        problemas.append("docente.js: falta sessionStorage")
    if "cronicas_clave_docente" not in docente:
        problemas.append(
            "docente.js: falta cronicas_clave_docente"
        )

    for rel in (
        "docente/login.html",
        "docente/brigadas.html",
        "docente/misiones.html",
    ):
        contenido = (STATIC / rel).read_text(encoding="utf-8")
        if "DOCENTE_CLAVE" in contenido:
            problemas.append(f"{rel}: contiene DOCENTE_CLAVE")

    informar("s", not problemas, f"problemas={problemas}")


def comprobar_rutas_docente() -> None:
    """Comprueba rutas y ausencia de sondeo en los JS docente."""
    docente = (STATIC / "js" / "docente.js").read_text(
        encoding="utf-8"
    )
    brigadas = (STATIC / "js" / "docente-brigadas.js").read_text(
        encoding="utf-8"
    )
    misiones = (STATIC / "js" / "docente-misiones.js").read_text(
        encoding="utf-8"
    )
    archivos = [
        "js/docente.js",
        "js/docente-logica.js",
        "js/docente-login.js",
        "js/docente-brigadas.js",
        "js/docente-misiones.js",
    ]
    problemas = []

    for token in ("login.html", "motivo=clave"):
        if token not in docente:
            problemas.append(f"docente.js: falta {token}")
    for token in ("/api/docente/brigadas", "/integrantes"):
        if token not in brigadas:
            problemas.append(
                f"docente-brigadas.js: falta {token}"
            )
    for token in ("/api/docente/misiones", "PATCH"):
        if token not in misiones:
            problemas.append(
                f"docente-misiones.js: falta {token}"
            )
    for rel in archivos:
        texto = (STATIC / rel).read_text(encoding="utf-8")
        for token in ("setInterval", "iniciarSondeo"):
            if token in texto:
                problemas.append(f"{rel}: contiene {token}")

    informar("t", not problemas, f"problemas={problemas}")


def comprobar_node_docente() -> None:
    """Ejecuta la prueba de logica docente con node."""
    node = shutil.which("node")
    if not node:
        informar("u", True, "OMITIDO: node no está instalado")
        return

    proceso = subprocess.run(
        [
            node,
            str(
                RAIZ_PROYECTO
                / "scripts"
                / "probar_logica_docente.js"
            ),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(RAIZ_PROYECTO),
    )
    salida = (proceso.stdout or "").strip()
    errores = (proceso.stderr or "").strip()
    if salida:
        print(salida)
    if errores:
        print(errores)
    informar(
        "u",
        proceso.returncode == 0,
        "node scripts/probar_logica_docente.js -> código "
        f"{proceso.returncode}",
    )


def comprobar_carga_calificacion(cliente) -> None:
    """Comprueba hojas, scripts y noindex de pendientes y calificar."""
    pendientes_respuesta, pendientes_html = analizar_pagina(
        cliente, "/docente/pendientes.html"
    )
    calificar_respuesta, calificar_html = analizar_pagina(
        cliente, "/docente/calificar.html"
    )

    hojas_pendientes = [
        "../css/base.css",
        "../css/archivo.css",
        "../css/docente.css",
        "../css/calificar.css",
    ]
    hojas_calificar = [
        "../css/base.css",
        "../css/archivo.css",
        "../css/mision.css",
        "../css/docente.css",
        "../css/calificar.css",
    ]
    scripts_base = [
        "../js/sesion.js",
        "../js/api.js",
        "../js/docente-logica.js",
        "../js/calificacion-logica.js",
        "../js/docente.js",
    ]
    scripts_pendientes = scripts_base + [
        "../js/docente-pendientes.js"
    ]
    scripts_calificar = scripts_base + [
        "../js/docente-calificar.js"
    ]

    def hojas(analizador):
        return [
            sin_version(hoja.strip()) for hoja in analizador.hojas
        ]

    def scripts(analizador):
        return [
            sin_version(script["src"].strip())
            for script in analizador.scripts
        ]

    def defer(analizador):
        return all(
            script["defer"] for script in analizador.scripts
        )

    def noindex(contenido: str) -> bool:
        return (
            re.search(
                r'<meta\b[^>]*name="robots"[^>]*content="noindex"',
                contenido,
                re.IGNORECASE,
            )
            is not None
            or re.search(
                r'<meta\b[^>]*content="noindex"[^>]*name="robots"',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    css = cliente.get("/css/calificar.css")
    correcto = (
        pendientes_respuesta.status_code == 200
        and calificar_respuesta.status_code == 200
        and hojas(pendientes_html) == hojas_pendientes
        and hojas(calificar_html) == hojas_calificar
        and scripts(pendientes_html) == scripts_pendientes
        and scripts(calificar_html) == scripts_calificar
        and bool(pendientes_html.scripts)
        and bool(calificar_html.scripts)
        and defer(pendientes_html)
        and defer(calificar_html)
        and noindex(pendientes_respuesta.text)
        and noindex(calificar_respuesta.text)
        and css.status_code == 200
    )
    informar(
        "v",
        correcto,
        f"hojas_pendientes={hojas(pendientes_html)},"
        f" hojas_calificar={hojas(calificar_html)},"
        f" scripts_pendientes={scripts(pendientes_html)},"
        f" scripts_calificar={scripts(calificar_html)},"
        f" defer=({defer(pendientes_html)},"
        f"{defer(calificar_html)}),"
        f" GET /css/calificar.css -> {css.status_code}",
    )


def comprobar_estructura_calificacion(cliente) -> None:
    """Comprueba navegacion, anuncios, filtros y main de calificar."""
    pendientes = cliente.get("/docente/pendientes.html").text
    calificar = cliente.get("/docente/calificar.html").text

    def nav_ok(contenido: str) -> bool:
        return (
            re.search(
                r'<nav\b(?=[^>]*id="navegacion-docente")'
                r'(?=[^>]*aria-label="Panel del docente")[^>]*>',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    def anuncios_ok(contenido: str) -> bool:
        return (
            re.search(
                r'<[a-z]+\b(?=[^>]*id="anuncios")'
                r'(?=[^>]*aria-live="polite")[^>]*>',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    def tiene_id(contenido: str, id_elemento: str) -> bool:
        return (
            re.search(
                r'\bid="' + re.escape(id_elemento) + r'"',
                contenido,
            )
            is not None
        )

    opciones_mision = (
        '<option value="">Todas</option>' in pendientes
        and all(
            f'<option value="{numero}">Misión {numero}</option>'
            in pendientes
            for numero in range(1, 5)
        )
    )
    main_ok = (
        re.search(
            r'<main\b(?=[^>]*id="contenido")'
            r'(?=[^>]*tabindex="-1")[^>]*>',
            calificar,
            re.IGNORECASE,
        )
        is not None
    )

    correcto = (
        nav_ok(pendientes)
        and nav_ok(calificar)
        and anuncios_ok(pendientes)
        and anuncios_ok(calificar)
        and tiene_id(pendientes, "avisos")
        and tiene_id(pendientes, "filtro-mision")
        and tiene_id(pendientes, "filtro-brigada")
        and tiene_id(pendientes, "lista-pendientes")
        and tiene_id(pendientes, "resumen-pendientes")
        and opciones_mision
        and tiene_id(calificar, "avisos")
        and main_ok
    )
    informar(
        "w",
        correcto,
        f"nav=({nav_ok(pendientes)},{nav_ok(calificar)}),"
        f" anuncios=({anuncios_ok(pendientes)},"
        f"{anuncios_ok(calificar)}),"
        f" opciones_mision={opciones_mision},"
        f" main={main_ok}",
    )


def comprobar_seguridad_calificacion() -> None:
    """Comprueba el contrato y la seguridad de los tres JS nuevos."""
    archivos = [
        "js/calificacion-logica.js",
        "js/docente-pendientes.js",
        "js/docente-calificar.js",
    ]
    textos = {}
    problemas = []
    for rel in archivos:
        texto = (STATIC / rel).read_text(encoding="utf-8")
        textos[rel] = texto
        for token in (
            "localStorage",
            "sessionStorage",
            "console.log",
            "innerHTML",
            "setInterval",
        ):
            if token in texto:
                problemas.append(f"{rel}: contiene {token}")
        if "Cronicas.api.llamar" in texto:
            problemas.append(f"{rel}: usa Cronicas.api.llamar")

    pendientes = textos["js/docente-pendientes.js"]
    for token in (
        "/api/docente/pendientes",
        "iniciarSondeo",
        "calificar.html?id=",
        "construirConsulta",
        "Cronicas.docente.llamar",
    ):
        if token not in pendientes:
            problemas.append(
                f"docente-pendientes.js: falta {token}"
            )

    calificar = textos["js/docente-calificar.js"]
    for token in (
        "/api/docente/respuestas/",
        "/calificacion",
        "PUT",
        "por_corregir",
        "pendientes.html",
        "Cronicas.docente.llamar",
    ):
        if token not in calificar:
            problemas.append(
                f"docente-calificar.js: falta {token}"
            )
    if "iniciarSondeo" in calificar:
        problemas.append(
            "docente-calificar.js: contiene iniciarSondeo"
        )

    informar("x", not problemas, f"problemas={problemas}")


def comprobar_textos_prohibidos() -> None:
    """Comprueba textos prohibidos en HTML, CSS y JS nuevos."""
    archivos = [
        "docente/pendientes.html",
        "docente/calificar.html",
        "css/calificar.css",
        "js/calificacion-logica.js",
        "js/docente-pendientes.js",
        "js/docente-calificar.js",
    ]
    problemas = []
    for rel in archivos:
        texto = (STATIC / rel).read_text(encoding="utf-8")
        if "perdiste" in texto.lower():
            problemas.append(f"{rel}: contiene perdiste")
        if "DOCENTE_CLAVE" in texto:
            problemas.append(f"{rel}: contiene DOCENTE_CLAVE")
    informar("y", not problemas, f"problemas={problemas}")


def comprobar_node_calificacion() -> None:
    """Ejecuta la prueba de logica de calificacion con node."""
    node = shutil.which("node")
    if not node:
        informar("z", True, "OMITIDO: node no está instalado")
        return

    proceso = subprocess.run(
        [
            node,
            str(
                RAIZ_PROYECTO
                / "scripts"
                / "probar_logica_calificacion.js"
            ),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(RAIZ_PROYECTO),
    )
    salida = (proceso.stdout or "").strip()
    errores = (proceso.stderr or "").strip()
    if salida:
        print(salida)
    if errores:
        print(errores)
    informar(
        "z",
        proceso.returncode == 0,
        "node scripts/probar_logica_calificacion.js -> código "
        f"{proceso.returncode}",
    )


def comprobar_carga_gestion(cliente) -> None:
    """Comprueba hojas, scripts y noindex de ajustes, resultados y cierre."""
    hojas_esperadas = [
        "../css/base.css",
        "../css/archivo.css",
        "../css/mision.css",
        "../css/pantallas.css",
        "../css/docente.css",
        "../css/gestion.css",
    ]
    scripts_base = [
        "../js/sesion.js",
        "../js/api.js",
        "../js/docente-logica.js",
        "../js/calificacion-logica.js",
        "../js/pantallas-logica.js",
        "../js/gestion-logica.js",
        "../js/docente.js",
    ]
    propios = {
        "/docente/ajustes.html": "../js/docente-ajustes.js",
        "/docente/resultados.html": "../js/docente-resultados.js",
        "/docente/cierre.html": "../js/docente-cierre.js",
    }

    def noindex(contenido: str) -> bool:
        return (
            re.search(
                r'<meta\b[^>]*name="robots"[^>]*content="noindex"',
                contenido,
                re.IGNORECASE,
            )
            is not None
            or re.search(
                r'<meta\b[^>]*content="noindex"[^>]*name="robots"',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    problemas = []
    detalle = []
    for url, propio in propios.items():
        respuesta, analizador = analizar_pagina(cliente, url)
        hojas = [
            sin_version(hoja.strip()) for hoja in analizador.hojas
        ]
        scripts = [
            sin_version(script["src"].strip())
            for script in analizador.scripts
        ]
        esperados = scripts_base + [propio]
        defer = all(
            script["defer"] for script in analizador.scripts
        )
        if respuesta.status_code != 200:
            problemas.append(f"{url}: GET {respuesta.status_code}")
        if hojas != hojas_esperadas:
            problemas.append(f"{url}: hojas={hojas}")
        if scripts != esperados:
            problemas.append(f"{url}: scripts={scripts}")
        if not defer:
            problemas.append(f"{url}: falta defer")
        if not noindex(respuesta.text):
            problemas.append(f"{url}: sin noindex")
        detalle.append((url, hojas, scripts, defer))

    css = cliente.get("/css/gestion.css")
    if css.status_code != 200:
        problemas.append(
            f"GET /css/gestion.css -> {css.status_code}"
        )

    informar(
        "aa",
        not problemas,
        f"paginas={detalle}, GET /css/gestion.css ->"
        f" {css.status_code}, problemas={problemas}",
    )


def comprobar_estructura_gestion(cliente) -> None:
    """Comprueba navegacion, avisos, anuncios y estructura de la etapa."""
    ajustes = cliente.get("/docente/ajustes.html").text
    resultados = cliente.get("/docente/resultados.html").text
    cierre = cliente.get("/docente/cierre.html").text

    def nav_ok(contenido: str) -> bool:
        return (
            re.search(
                r'<nav\b(?=[^>]*id="navegacion-docente")'
                r'(?=[^>]*aria-label="Panel del docente")[^>]*>',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    def anuncios_ok(contenido: str) -> bool:
        return (
            re.search(
                r'<[a-z]+\b(?=[^>]*id="anuncios")'
                r'(?=[^>]*aria-live="polite")[^>]*>',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    def avisos_ok(contenido: str) -> bool:
        return (
            re.search(
                r'<[a-z]+\b(?=[^>]*id="avisos")'
                r'(?=[^>]*aria-live="polite")[^>]*>',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    def tiene_id(contenido: str, id_elemento: str) -> bool:
        return (
            re.search(
                r'\bid="' + re.escape(id_elemento) + r'"',
                contenido,
            )
            is not None
        )

    ids_ajustes = [
        "formulario-ajuste",
        "ajuste-brigada",
        "ajuste-tipo",
        "ajuste-puntos",
        "ajuste-motivo",
        "ayuda-tipo",
        "cupos-bonos",
        "filtro-ajustes",
        "lista-ajustes",
    ]
    ajustes_ids = all(
        tiene_id(ajustes, id_elemento)
        for id_elemento in ids_ajustes
    )
    opciones_tipo = (
        '<option value="">' in ajustes
        and all(
            f'<option value="{tipo}">' in ajustes
            for tipo in ("desafio", "archivo", "otro")
        )
    )

    body_resultados = (
        re.search(
            r'<body\b[^>]*class="[^"]*\bpagina-resultados\b',
            resultados,
            re.IGNORECASE,
        )
        is not None
    )
    tabla_resultados = (
        re.search(r"<table\b", resultados, re.IGNORECASE)
        is not None
        and re.search(
            r"<caption\b", resultados, re.IGNORECASE
        )
        is not None
        and re.search(
            r'<th\b[^>]*scope="col"',
            resultados,
            re.IGNORECASE,
        )
        is not None
        and re.search(
            r'<tbody\b[^>]*id="cuerpo-resultados"',
            resultados,
            re.IGNORECASE,
        )
        is not None
    )

    ids_cierre = ["estado-juego", "boton-juego", "confirmacion-cierre"]
    cierre_ids = all(
        tiene_id(cierre, id_elemento)
        for id_elemento in ids_cierre
    ) and tiene_id(cierre, "advertencia-pendientes")

    paginas = (ajustes, resultados, cierre)
    correcto = (
        all(nav_ok(pagina) for pagina in paginas)
        and all(avisos_ok(pagina) for pagina in paginas)
        and all(anuncios_ok(pagina) for pagina in paginas)
        and ajustes_ids
        and opciones_tipo
        and body_resultados
        and tabla_resultados
        and cierre_ids
    )
    informar(
        "ab",
        correcto,
        f"nav={[nav_ok(p) for p in paginas]},"
        f" avisos={[avisos_ok(p) for p in paginas]},"
        f" anuncios={[anuncios_ok(p) for p in paginas]},"
        f" ajustes_ids={ajustes_ids},"
        f" opciones_tipo={opciones_tipo},"
        f" body_resultados={body_resultados},"
        f" tabla_resultados={tabla_resultados},"
        f" cierre_ids={cierre_ids}",
    )


def comprobar_seguridad_gestion() -> None:
    """Comprueba el contrato y la seguridad de los JS de la etapa."""
    archivos_pagina = [
        "js/docente-ajustes.js",
        "js/docente-resultados.js",
        "js/docente-cierre.js",
    ]
    prohibidos = [
        "localStorage",
        "sessionStorage",
        "console.log",
        "innerHTML",
        "setInterval",
        "iniciarSondeo",
        "window.confirm",
        "confirm(",
        "Cronicas.api.llamar",
    ]
    textos = {}
    problemas = []
    for rel in archivos_pagina:
        texto = (STATIC / rel).read_text(encoding="utf-8")
        textos[rel] = texto
        for token in prohibidos:
            if token in texto:
                problemas.append(f"{rel}: contiene {token}")
        for token in (
            "Cronicas.docente.llamar",
            "pintarNavegacion",
        ):
            if token not in texto:
                problemas.append(f"{rel}: falta {token}")

    ajustes = textos["js/docente-ajustes.js"]
    for token in (
        "/api/docente/ajustes",
        "/api/docente/brigadas",
        "DELETE",
        "POST",
    ):
        if token not in ajustes:
            problemas.append(f"docente-ajustes.js: falta {token}")

    resultados = textos["js/docente-resultados.js"]
    for token in ("/api/docente/resultados", "print"):
        if token not in resultados:
            problemas.append(
                f"docente-resultados.js: falta {token}"
            )

    cierre = textos["js/docente-cierre.js"]
    for token in (
        "/api/docente/cierre",
        "/api/docente/resultados",
        "/api/docente/pendientes",
        "POST",
    ):
        if token not in cierre:
            problemas.append(f"docente-cierre.js: falta {token}")

    logica = (STATIC / "js" / "gestion-logica.js").read_text(
        encoding="utf-8"
    )
    for token in (
        "localStorage",
        "sessionStorage",
        "fetch",
        "document",
        "window.location",
    ):
        if token in logica:
            problemas.append(f"gestion-logica.js: contiene {token}")

    informar("ac", not problemas, f"problemas={problemas}")


def comprobar_textos_gestion() -> None:
    """Comprueba textos prohibidos y la paleta de gestion.css."""
    archivos = [
        "docente/ajustes.html",
        "docente/resultados.html",
        "docente/cierre.html",
        "css/gestion.css",
        "js/gestion-logica.js",
        "js/docente-ajustes.js",
        "js/docente-resultados.js",
        "js/docente-cierre.js",
    ]
    problemas = []
    for rel in archivos:
        texto = (STATIC / rel).read_text(encoding="utf-8")
        if "perdiste" in texto.lower():
            problemas.append(f"{rel}: contiene perdiste")
        if "DOCENTE_CLAVE" in texto:
            problemas.append(f"{rel}: contiene DOCENTE_CLAVE")

    css = (STATIC / "css" / "gestion.css").read_text(
        encoding="utf-8"
    ).lower()
    for color in COLORES_PALETA:
        if color not in css:
            problemas.append(f"gestion.css: falta {color}")
    if "@media (prefers-reduced-motion" not in css:
        problemas.append(
            "gestion.css: falta @media (prefers-reduced-motion"
        )
    if "@media print" not in css:
        problemas.append("gestion.css: falta @media print")

    informar("ad", not problemas, f"problemas={problemas}")


def comprobar_node_gestion() -> None:
    """Ejecuta la prueba de logica de gestion con node."""
    node = shutil.which("node")
    if not node:
        informar("ae", True, "OMITIDO: node no está instalado")
        return

    proceso = subprocess.run(
        [
            node,
            str(
                RAIZ_PROYECTO
                / "scripts"
                / "probar_logica_gestion.js"
            ),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(RAIZ_PROYECTO),
    )
    salida = (proceso.stdout or "").strip()
    errores = (proceso.stderr or "").strip()
    if salida:
        print(salida)
    if errores:
        print(errores)
    informar(
        "ae",
        proceso.returncode == 0,
        "node scripts/probar_logica_gestion.js -> código "
        f"{proceso.returncode}",
    )


def comprobar_navegacion_gestion(cliente) -> None:
    """Comprueba que los destinos de docente.js existan y respondan."""
    texto = (STATIC / "js" / "docente.js").read_text(
        encoding="utf-8"
    )
    destinos = re.findall(r'destino:\s*"([^"]+)"', texto)
    esperados = {
        "brigadas.html",
        "misiones.html",
        "pendientes.html",
        "respuestas.html",
        "ajustes.html",
        "resultados.html",
        "cierre.html",
    }
    problemas = []
    if set(destinos) != esperados:
        problemas.append(f"destinos inesperados: {destinos}")
    for destino in destinos:
        ruta = STATIC / "docente" / destino
        if not ruta.is_file():
            problemas.append(f"{destino}: no existe")
            continue
        respuesta = cliente.get("/docente/" + destino)
        if respuesta.status_code != 200:
            problemas.append(
                f"/docente/{destino} -> {respuesta.status_code}"
            )

    informar(
        "af",
        not problemas,
        f"destinos={destinos}, problemas={problemas}",
    )


def comprobar_carga_listado(cliente) -> None:
    """Comprueba hojas, scripts y noindex de todas las respuestas."""
    respuesta, analizador = analizar_pagina(
        cliente, "/docente/respuestas.html"
    )
    hojas_esperadas = [
        "../css/base.css",
        "../css/archivo.css",
        "../css/mision.css",
        "../css/docente.css",
        "../css/calificar.css",
        "../css/listado.css",
    ]
    scripts_esperados = [
        "../js/sesion.js",
        "../js/api.js",
        "../js/docente-logica.js",
        "../js/calificacion-logica.js",
        "../js/listado-logica.js",
        "../js/docente.js",
        "../js/docente-respuestas.js",
    ]
    hojas = [
        sin_version(hoja.strip()) for hoja in analizador.hojas
    ]
    scripts = [
        sin_version(script["src"].strip())
        for script in analizador.scripts
    ]
    defer = all(
        script["defer"] for script in analizador.scripts
    )
    noindex = (
        re.search(
            r'<meta\b[^>]*name="robots"[^>]*content="noindex"',
            respuesta.text,
            re.IGNORECASE,
        )
        is not None
        or re.search(
            r'<meta\b[^>]*content="noindex"[^>]*name="robots"',
            respuesta.text,
            re.IGNORECASE,
        )
        is not None
    )
    css = cliente.get("/css/listado.css")

    informar(
        "ag",
        respuesta.status_code == 200
        and hojas == hojas_esperadas
        and scripts == scripts_esperados
        and bool(analizador.scripts)
        and defer
        and noindex
        and css.status_code == 200,
        f"hojas={hojas}, scripts={scripts}, defer={defer},"
        f" noindex={noindex}, GET /css/listado.css ->"
        f" {css.status_code}",
    )


def comprobar_estructura_listado(cliente) -> None:
    """Comprueba navegacion, avisos, filtros y paginacion."""
    contenido = cliente.get("/docente/respuestas.html").text

    def nav_ok() -> bool:
        return (
            re.search(
                r'<nav\b(?=[^>]*id="navegacion-docente")'
                r'(?=[^>]*aria-label="Panel del docente")[^>]*>',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    def live_ok(id_elemento: str) -> bool:
        return (
            re.search(
                r'<[a-z]+\b(?=[^>]*id="' + id_elemento + r'")'
                r'(?=[^>]*aria-live="polite")[^>]*>',
                contenido,
                re.IGNORECASE,
            )
            is not None
        )

    def tiene_id(id_elemento: str) -> bool:
        return (
            re.search(
                r'\bid="' + re.escape(id_elemento) + r'"',
                contenido,
            )
            is not None
        )

    def opciones(id_select: str) -> int:
        encontrado = re.search(
            r'<select\b[^>]*id="' + id_select + r'"[^>]*>'
            r"(.*?)</select>",
            contenido,
            re.IGNORECASE | re.DOTALL,
        )
        if not encontrado:
            return 0
        return len(
            re.findall(
                r"<option\b", encontrado.group(1), re.IGNORECASE
            )
        )

    casilla = re.search(
        r'<input\b(?=[^>]*type="checkbox")'
        r'(?=[^>]*id="filtro-ultimas")[^>]*>',
        contenido,
        re.IGNORECASE,
    )
    sin_checked = (
        casilla is not None
        and re.search(
            r"\bchecked\b", casilla.group(0), re.IGNORECASE
        )
        is None
    )
    ids = [
        "ayuda-respuestas",
        "filtro-mision",
        "filtro-brigada",
        "filtro-estado",
        "filtro-ultimas",
        "resumen-respuestas",
        "lista-respuestas",
        "estado-respuestas",
        "boton-anterior",
        "boton-siguiente",
    ]
    ids_ok = all(tiene_id(id_elemento) for id_elemento in ids)
    opciones_mision = opciones("filtro-mision")
    opciones_estado = opciones("filtro-estado")

    informar(
        "ah",
        nav_ok()
        and live_ok("avisos")
        and live_ok("anuncios")
        and ids_ok
        and sin_checked
        and opciones_mision == 5
        and opciones_estado == 4,
        f"nav={nav_ok()}, avisos={live_ok('avisos')},"
        f" anuncios={live_ok('anuncios')}, ids={ids_ok},"
        f" checkbox_sin_checked={sin_checked},"
        f" opciones_mision={opciones_mision},"
        f" opciones_estado={opciones_estado}",
    )


def comprobar_seguridad_listado() -> None:
    """Comprueba el contrato y la seguridad de los JS del listado."""
    respuestas = (
        STATIC / "js" / "docente-respuestas.js"
    ).read_text(encoding="utf-8")
    brigadas = (
        STATIC / "js" / "docente-brigadas.js"
    ).read_text(encoding="utf-8")
    logica = (STATIC / "js" / "listado-logica.js").read_text(
        encoding="utf-8"
    )
    docente = (STATIC / "js" / "docente.js").read_text(
        encoding="utf-8"
    )
    problemas = []

    for token in (
        "localStorage",
        "sessionStorage",
        "console.log",
        "innerHTML",
        "setInterval",
        "iniciarSondeo",
        "window.confirm",
        "confirm(",
        "Cronicas.api.llamar",
    ):
        if token in respuestas:
            problemas.append(
                f"docente-respuestas.js: contiene {token}"
            )
    for token in (
        "Cronicas.docente.llamar",
        "construirConsultaRespuestas",
        "calificar.html?id=",
        "pintarNavegacion",
    ):
        if token not in respuestas:
            problemas.append(
                f"docente-respuestas.js: falta {token}"
            )

    for token in (
        "PATCH",
        "DELETE",
        "/api/docente/brigadas/",
        "Reactivar",
        "Borrar",
    ):
        if token not in brigadas:
            problemas.append(
                f"docente-brigadas.js: falta {token}"
            )
    for token in ("confirm(", "innerHTML"):
        if token in brigadas:
            problemas.append(
                f"docente-brigadas.js: contiene {token}"
            )

    for token in (
        "localStorage",
        "sessionStorage",
        "fetch",
        "document",
        "window.location",
    ):
        if token in logica:
            problemas.append(
                f"listado-logica.js: contiene {token}"
            )

    if "respuestas.html" not in docente:
        problemas.append("docente.js: falta respuestas.html")

    informar("ai", not problemas, f"problemas={problemas}")


def comprobar_textos_listado() -> None:
    """Comprueba textos prohibidos y la paleta de listado.css."""
    archivos = [
        "docente/respuestas.html",
        "css/listado.css",
        "js/listado-logica.js",
        "js/docente-respuestas.js",
    ]
    problemas = []
    for rel in archivos:
        texto = (STATIC / rel).read_text(encoding="utf-8")
        if "perdiste" in texto.lower():
            problemas.append(f"{rel}: contiene perdiste")
        if "DOCENTE_CLAVE" in texto:
            problemas.append(f"{rel}: contiene DOCENTE_CLAVE")

    css = (STATIC / "css" / "listado.css").read_text(
        encoding="utf-8"
    ).lower()
    if "@media print" not in css:
        problemas.append("listado.css: falta @media print")
    if "@media (prefers-reduced-motion" not in css:
        problemas.append(
            "listado.css: falta @media (prefers-reduced-motion"
        )
    if "#8c3030" not in css:
        problemas.append("listado.css: falta #8C3030")

    informar("aj", not problemas, f"problemas={problemas}")


def comprobar_node_listado() -> None:
    """Ejecuta la prueba de logica del listado con node."""
    node = shutil.which("node")
    if not node:
        informar("ak", True, "OMITIDO: node no está instalado")
        return

    proceso = subprocess.run(
        [
            node,
            str(
                RAIZ_PROYECTO
                / "scripts"
                / "probar_logica_listado.js"
            ),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(RAIZ_PROYECTO),
    )
    salida = (proceso.stdout or "").strip()
    errores = (proceso.stderr or "").strip()
    if salida:
        print(salida)
    if errores:
        print(errores)
    informar(
        "ak",
        proceso.returncode == 0,
        "node scripts/probar_logica_listado.js -> código "
        f"{proceso.returncode}",
    )


def comprobar_acciones_brigadas() -> None:
    """Comprueba que las acciones de brigada esten conectadas."""
    texto = (
        STATIC / "js" / "docente-brigadas.js"
    ).read_text(encoding="utf-8")
    usa_accion = (
        "Desactivar brigada" in texto
        or "accionActivaBrigada" in texto
    )
    borrar_asociado = (
        re.search(
            r'"boton-peligro"[\s\S]{0,200}"Borrar brigada"',
            texto,
        )
        is not None
    )
    informar(
        "al",
        usa_accion and borrar_asociado,
        f"usa_accion={usa_accion},"
        f" borrar_asociado={borrar_asociado}",
    )


def comprobar_versiones(cliente) -> None:
    """Comprueba el ?v=m1 de los CSS y JS cambiados en la rama."""
    proceso = subprocess.run(
        ["git", "diff", "--name-only", "main..HEAD"],
        cwd=str(RAIZ_PROYECTO),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proceso.returncode != 0:
        informar(
            "am",
            False,
            "git diff main..HEAD -> "
            f"código {proceso.returncode}: "
            f"{(proceso.stderr or '').strip()[:200]}",
        )
        return

    cambiados = []
    for linea in proceso.stdout.splitlines():
        linea = linea.strip()
        if not linea.startswith("static/"):
            continue
        relativa = linea[len("static/"):]
        if relativa.startswith(("css/", "js/")):
            cambiados.append(relativa)

    problemas = []
    revisados = 0
    for nombre, url in PAGINAS:
        respuesta, analizador = analizar_pagina(cliente, url)
        if respuesta.status_code != 200:
            problemas.append(
                f"{nombre}: GET {respuesta.status_code}"
            )
        referencias = list(analizador.hojas)
        referencias += [
            script["src"] for script in analizador.scripts
        ]
        for referencia in referencias:
            bruto = referencia.strip()
            relativa = archivo_static_relativo(bruto)
            if not relativa.startswith(("css/", "js/")):
                continue
            revisados += 1
            partes = bruto.split("?", 1)
            parametro = partes[1] if len(partes) == 2 else ""
            if relativa in cambiados and parametro != "v=m1":
                problemas.append(
                    f"{nombre}: {bruto} deberia llevar ?v=m1"
                )
            if relativa not in cambiados and parametro != "":
                problemas.append(
                    f"{nombre}: {bruto} versionado sin cambio"
                )

    informar(
        "am",
        not problemas,
        f"cambiados={sorted(set(cambiados))},"
        f" referencias={revisados}, problemas={problemas}",
    )


def comprobar_estructura_ranking(cliente) -> None:
    """Comprueba los ids y el estado inicial de ranking.html."""
    contenido = cliente.get("/ranking.html").text
    js = (STATIC / "js" / "ranking.js").read_text(
        encoding="utf-8"
    )

    estaticos = [
        "boton-proyector",
        "boton-pantalla-completa",
        "podio-ranking",
        "tabla-general",
        "cuerpo-ranking",
        "estado-ranking",
        "avisos",
    ]
    dinamicos = ["menciones-podio", "propia-podio"]

    problemas = []
    for id_elemento in estaticos:
        if f'id="{id_elemento}"' not in contenido:
            problemas.append(f"falta id {id_elemento}")
    for id_elemento in dinamicos:
        if (
            f'id="{id_elemento}"' not in contenido
            and f'"{id_elemento}"' not in js
        ):
            problemas.append(f"falta id {id_elemento}")

    body_ok = (
        re.search(
            r'<body\b[^>]*class="modo-proyector\b',
            contenido,
            re.IGNORECASE,
        )
        is not None
    )
    hidden_ok = (
        re.search(
            r"<button\b(?=[^>]*id=\"boton-pantalla-completa\")"
            r"(?=[^>]*\bhidden\b)[^>]*>",
            contenido,
            re.IGNORECASE,
        )
        is not None
    )

    informar(
        "an",
        body_ok and hidden_ok and not problemas,
        f"body={body_ok}, hidden={hidden_ok},"
        f" problemas={problemas}",
    )


def comprobar_ids_js_nuevos(cliente) -> None:
    """Comprueba los ids y la clase que usan los JS nuevos."""
    index = cliente.get("/index.html").text
    misiones = cliente.get("/misiones.html").text
    problemas = []
    for id_elemento in (
        "formulario-ingreso",
        "codigo-brigada",
        "avisos-ingreso",
        "boton-entrar",
    ):
        if f'id="{id_elemento}"' not in index:
            problemas.append(
                f"index.html: falta id {id_elemento}"
            )
    if 'class="mensaje-sombra' not in index:
        problemas.append("index.html: falta .mensaje-sombra")
    for id_elemento in ("frase-sombra", "boton-voz-sombra-hueco"):
        if f'id="{id_elemento}"' not in misiones:
            problemas.append(
                f"misiones.html: falta id {id_elemento}"
            )
    informar("ao", not problemas, f"problemas={problemas}")


def comprobar_urls_externas() -> None:
    """Busca URLs externas en JS y CSS salvo el namespace SVG."""
    permitidas = {"http://www.w3.org/2000/svg"}
    problemas = []
    patron = re.compile(r"https?://[^\s\"'<>)]+")
    archivos_css = [
        "css/base.css",
        "css/archivo.css",
        "css/mision.css",
        "css/pantallas.css",
        "css/misiones.css",
        "css/portada.css",
        "css/audio.css",
        "css/efectos.css",
        "css/docente.css",
        "css/calificar.css",
        "css/gestion.css",
        "css/listado.css",
    ]
    for rel in list(JS_ETAPA) + archivos_css:
        texto = (STATIC / rel).read_text(encoding="utf-8")
        for hallado in patron.findall(texto):
            if rel.startswith("js/") and hallado in permitidas:
                continue
            problemas.append(f"{rel}: {hallado}")
    informar("ap", not problemas, f"problemas={problemas}")


def comprobar_node_ranking_vista() -> None:
    """Ejecuta la prueba de las dos vistas del ranking con node."""
    node = shutil.which("node")
    if not node:
        informar("aq", True, "OMITIDO: node no está instalado")
        return

    proceso = subprocess.run(
        [
            node,
            str(
                RAIZ_PROYECTO
                / "scripts"
                / "probar_ranking_vista.js"
            ),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(RAIZ_PROYECTO),
    )
    salida = (proceso.stdout or "").strip()
    errores = (proceso.stderr or "").strip()
    if salida:
        print(salida)
    if errores:
        print(errores)
    informar(
        "aq",
        proceso.returncode == 0,
        "node scripts/probar_ranking_vista.js -> código "
        f"{proceso.returncode}",
    )


def comprobar_reduced_motion() -> None:
    """Comprueba prefers-reduced-motion en los CSS con movimiento."""
    obligatorios = [
        "css/misiones.css",
        "css/portada.css",
        "css/audio.css",
        "css/efectos.css",
    ]
    problemas = []
    for rel in obligatorios:
        texto = (STATIC / rel).read_text(encoding="utf-8")
        if "prefers-reduced-motion" not in texto:
            problemas.append(
                f"{rel}: falta prefers-reduced-motion"
            )
    for rel in ("css/mision.css", "css/pantallas.css"):
        texto = (STATIC / rel).read_text(encoding="utf-8")
        tiene_animacion = (
            re.search(r"\b(animation|transition)\s*:", texto)
            is not None
        )
        if (
            tiene_animacion
            and "prefers-reduced-motion" not in texto
        ):
            problemas.append(
                f"{rel}: animaciones sin prefers-reduced-motion"
            )
    informar("ar", not problemas, f"problemas={problemas}")


def probar_paginas(cliente) -> None:
    """Ejecuta las comprobaciones propias de cada pagina."""
    for nombre, url in PAGINAS:
        contenido = comprobar_pagina(cliente, nombre, url)
        comprobar_recursos(cliente, nombre, url, contenido)


def main() -> int:
    print(
        "Pruebas del frontend de brigada y panel del docente"
    )
    print("-" * 60)

    cliente = TestClient(app, raise_server_exceptions=False)

    ejecutar_seguro("a-b", probar_paginas, cliente)
    ejecutar_seguro("c", comprobar_contenido)
    ejecutar_seguro("d", comprobar_css)
    ejecutar_seguro("e", comprobar_svg)
    ejecutar_seguro("f", comprobar_node)
    ejecutar_seguro("g", comprobar_codificacion)
    ejecutar_seguro("h", comprobar_api, cliente)
    ejecutar_seguro("i", comprobar_vacios)
    ejecutar_seguro("j", comprobar_carga_mision, cliente)
    ejecutar_seguro("k", comprobar_node_logica)
    ejecutar_seguro("l", comprobar_borradores)
    ejecutar_seguro("m", comprobar_carga_pantallas, cliente)
    ejecutar_seguro("n", comprobar_node_pantallas)
    ejecutar_seguro("o", comprobar_rutas_pantallas)
    ejecutar_seguro("p", comprobar_sin_almacenamiento)
    ejecutar_seguro("q", comprobar_carga_docente, cliente)
    ejecutar_seguro("r", comprobar_estructura_docente, cliente)
    ejecutar_seguro("s", comprobar_seguridad_clave)
    ejecutar_seguro("t", comprobar_rutas_docente)
    ejecutar_seguro("u", comprobar_node_docente)
    ejecutar_seguro("v", comprobar_carga_calificacion, cliente)
    ejecutar_seguro("w", comprobar_estructura_calificacion, cliente)
    ejecutar_seguro("x", comprobar_seguridad_calificacion)
    ejecutar_seguro("y", comprobar_textos_prohibidos)
    ejecutar_seguro("z", comprobar_node_calificacion)
    ejecutar_seguro("aa", comprobar_carga_gestion, cliente)
    ejecutar_seguro("ab", comprobar_estructura_gestion, cliente)
    ejecutar_seguro("ac", comprobar_seguridad_gestion)
    ejecutar_seguro("ad", comprobar_textos_gestion)
    ejecutar_seguro("ae", comprobar_node_gestion)
    ejecutar_seguro("af", comprobar_navegacion_gestion, cliente)
    ejecutar_seguro("ag", comprobar_carga_listado, cliente)
    ejecutar_seguro("ah", comprobar_estructura_listado, cliente)
    ejecutar_seguro("ai", comprobar_seguridad_listado)
    ejecutar_seguro("aj", comprobar_textos_listado)
    ejecutar_seguro("ak", comprobar_node_listado)
    ejecutar_seguro("al", comprobar_acciones_brigadas)
    ejecutar_seguro("am", comprobar_versiones, cliente)
    ejecutar_seguro("an", comprobar_estructura_ranking, cliente)
    ejecutar_seguro("ao", comprobar_ids_js_nuevos, cliente)
    ejecutar_seguro("ap", comprobar_urls_externas)
    ejecutar_seguro("aq", comprobar_node_ranking_vista)
    ejecutar_seguro("ar", comprobar_reduced_motion)

    correctas = sum(1 for resultado in resultados if resultado)
    total = len(resultados)
    print("-" * 60)
    print(f"Resumen: {correctas} de {total} comprobaciones correctas.")

    return 0 if correctas == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
