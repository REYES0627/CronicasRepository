"""Verificacion de solo lectura del frontend de brigada.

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
]

JS_ETAPA = [
    "js/api.js",
    "js/sesion.js",
    "js/ingreso.js",
    "js/misiones.js",
    "js/mision-logica.js",
    "js/mision.js",
]

CSS_ETAPA = ["css/base.css", "css/archivo.css"]

ARCHIVOS_ETAPA = [
    "static/css/base.css",
    "static/css/archivo.css",
    "static/css/mision.css",
    "static/img/sombra.svg",
    "static/img/sello-404.svg",
    "static/js/api.js",
    "static/js/sesion.js",
    "static/js/ingreso.js",
    "static/js/misiones.js",
    "static/js/mision-logica.js",
    "static/js/mision.js",
    "static/index.html",
    "static/misiones.html",
    "static/mision.html",
    "scripts/probar_frontend.py",
    "scripts/probar_logica_mision.js",
    "AGENTS.md",
]

ARCHIVOS_VACIOS = [
    "static/ranking.html",
    "static/final.html",
    "static/js/ranking.js",
    "static/js/final.js",
    "static/js/docente.js",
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
        partes = urlsplit(valor)
        if partes.scheme or partes.netloc:
            problemas.append(
                f"{etiqueta}[{atributo}] no local: {valor}"
            )
            continue
        ruta = urljoin(url, valor)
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
        "css/base.css",
        "css/archivo.css",
        "css/mision.css",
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

    problemas = []
    for nombre, datos in (("sombra.svg", sombra), ("sello-404.svg", sello)):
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

    informar(
        "e",
        not problemas,
        f"problemas={problemas}, texto_sello={texto_sello!r}",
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
    """Comprueba que los archivos de etapas futuras sigan vacios."""
    problemas = []
    for rel in ARCHIVOS_VACIOS:
        ruta = RAIZ_PROYECTO / rel
        if not ruta.exists():
            problemas.append(f"{rel}: no existe")
        elif ruta.stat().st_size != 0:
            problemas.append(f"{rel}: {ruta.stat().st_size} bytes")

    directorio = STATIC / "docente"
    if not directorio.exists():
        problemas.append("static/docente: no existe")
    else:
        for ruta in sorted(directorio.iterdir()):
            if ruta.is_file() and ruta.stat().st_size != 0:
                relativa = ruta.relative_to(RAIZ_PROYECTO)
                problemas.append(
                    f"{relativa}: {ruta.stat().st_size} bytes"
                )

    informar("i", not problemas, f"problemas={problemas}")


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
    ]
    scripts_esperados = [
        "js/sesion.js",
        "js/api.js",
        "js/mision-logica.js",
        "js/mision.js",
    ]
    hojas = [hoja.strip() for hoja in analizador.hojas]
    scripts = [
        script["src"].strip() for script in analizador.scripts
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


def probar_paginas(cliente) -> None:
    """Ejecuta las comprobaciones propias de cada pagina."""
    for nombre, url in PAGINAS:
        contenido = comprobar_pagina(cliente, nombre, url)
        comprobar_recursos(cliente, nombre, url, contenido)


def main() -> int:
    print(
        "Pruebas del frontend de brigada: ingreso, misiones y misión"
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

    correctas = sum(1 for resultado in resultados if resultado)
    total = len(resultados)
    print("-" * 60)
    print(f"Resumen: {correctas} de {total} comprobaciones correctas.")

    return 0 if correctas == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
