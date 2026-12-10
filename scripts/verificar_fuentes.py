"""Verificacion de la carga de las fuentes verificadas.

Ejecutar con:
  uv run python scripts/verificar_fuentes.py --archivo   (solo analisis del SQL)
  uv run python scripts/verificar_fuentes.py             (solo lectura en Supabase)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROYECTO))

from app.database import get_db

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, OSError, ValueError):
    pass

SQL = RAIZ_PROYECTO / "sql" / "fuentes_verificadas.sql"
STATIC = RAIZ_PROYECTO / "static"
LICENCIA = (
    "Uso educativo en aula / síntesis basada en fuente académica"
)
CODIGOS = [
    "E-01",
    "E-02",
    "E-03",
    "T-01",
    "T-02",
    "T-03",
    "A-01",
    "A-02",
    "A-03",
    "A-04",
    "A-05",
    "A-06",
]
TEXTOS_PROHIBIDOS = [
    "[[P]]",
    "<NULO>",
    "PRUEBA",
    "Reemplazar",
    "ORDEN CRONOLÓGICO",
    "UBICACIÓN MAPA",
    "SIERRA_CENTRAL",
    "VALLE_MANTARO",
    "Mapa.png",
]
PALABRAS_SQL = (
    "delete",
    "drop",
    "truncate",
    "alter",
    "insert",
    "create",
    "grant",
    "revoke",
)
CAMPOS_TEXTO = [
    "titulo",
    "autor",
    "fecha",
    "lugar",
    "contenido",
    "referencia",
    "licencia",
    "imagen_url",
]

resultados: list[bool] = []


def informar(nombre: str, correcto: bool, detalle: str) -> None:
    """Imprime el estado de una comprobacion y lo registra."""
    estado = "OK" if correcto else "FALLO"
    resultados.append(bool(correcto))
    print(f"[{nombre}] {estado} — {detalle}")


def bloques_update(sql: str) -> list[str]:
    """Divide el SQL en bloques que comienzan con update fuentes."""
    partes = re.split(
        r"(?i)(?=\bupdate\s+fuentes\b)", sql
    )
    return [
        parte
        for parte in partes
        if re.match(
            r"(?is)^\s*update\s+fuentes\b", parte
        )
    ]


def sin_comentarios_ni_textos(sql: str) -> str:
    """Quita comentarios y el contenido de las cadenas $f$."""
    texto = re.sub(r"\$f\$.*?\$f\$", " ", sql, flags=re.S)
    texto = re.sub(r"/\*.*?\*/", " ", texto, flags=re.S)
    texto = re.sub(r"--[^\n]*", " ", texto)
    return texto


def contenido_de(bloque: str) -> str:
    """Extrae el contenido de un bloque de update."""
    encontrado = re.search(
        r"contenido\s*=\s*\$f\$(.*?)\$f\$",
        bloque,
        re.DOTALL,
    )
    return encontrado.group(1) if encontrado else ""


def modo_archivo() -> None:
    """Analiza estaticamente sql/fuentes_verificadas.sql."""
    existe = SQL.is_file()
    datos = SQL.read_bytes() if existe else b""
    bom = datos.startswith(b"\xef\xbb\xbf")
    cr = b"\r" in datos
    try:
        sql = datos.decode("utf-8") if existe else ""
        utf8 = True
    except UnicodeDecodeError:
        sql = ""
        utf8 = False
    informar(
        "a1",
        existe and not bom and not cr and utf8,
        f"existe={existe}, BOM={bom}, CR={cr}, utf8={utf8}",
    )

    bloques = bloques_update(sql)
    a2_problemas = []
    if len(bloques) != 12:
        a2_problemas.append(f"bloques={len(bloques)}")
    for codigo in CODIGOS:
        coincidencias = [
            bloque
            for bloque in bloques
            if re.search(
                r"where\s+codigo\s*=\s*'"
                + re.escape(codigo)
                + r"'",
                bloque,
                re.IGNORECASE,
            )
        ]
        if len(coincidencias) != 1:
            a2_problemas.append(f"{codigo}: bloques={len(coincidencias)}")
        elif not re.search(
            r"es_ficticia\s*=\s*false",
            coincidencias[0],
            re.IGNORECASE,
        ):
            a2_problemas.append(f"{codigo}: sin es_ficticia=false")
    informar(
        "a2",
        not a2_problemas,
        f"bloques={len(bloques)}, problemas={a2_problemas}",
    )

    limpio = sin_comentarios_ni_textos(sql)
    encontradas = sorted(
        {
            palabra.lower()
            for palabra in re.findall(
                r"\b(" + "|".join(PALABRAS_SQL) + r")\b",
                limpio,
                re.IGNORECASE,
            )
        }
    )
    a3_ok = (
        not encontradas
        and re.search(r"\bbegin\s*;", sql, re.IGNORECASE)
        is not None
        and re.search(r"\bcommit\s*;", sql, re.IGNORECASE)
        is not None
    )
    informar(
        "a3",
        a3_ok,
        f"palabras_sql={encontradas},"
        f" begin={'begin;' in sql.lower()},"
        f" commit={'commit;' in sql.lower()}",
    )

    minusculas = sql.lower()
    prohibidas = [
        token
        for token in TEXTOS_PROHIBIDOS
        if token.lower() in minusculas
    ]
    informar(
        "a4",
        not prohibidas,
        f"prohibidas={prohibidas}",
    )

    pares = sql.count("$f$")
    licencias = sql.count(LICENCIA)
    a5_ok = (
        pares > 0
        and pares % 2 == 0
        and licencias >= 12
        and all(
            LICENCIA in bloque for bloque in bloques
        )
    )
    informar(
        "a5",
        a5_ok,
        f"$f$={pares}, licencias={licencias},"
        f" licencia_en_cada_bloque="
        f"{all(LICENCIA in b for b in bloques)}",
    )

    a6_problemas = []
    imagen = re.search(
        r"imagen_url\s*=\s*'([^']+)'",
        sql,
        re.IGNORECASE,
    )
    if imagen:
        ruta_imagen = STATIC / imagen.group(1)
        if not ruta_imagen.is_file():
            a6_problemas.append(
                f"no existe static/{imagen.group(1)}"
            )
        caso = f"imagen_url={imagen.group(1)}"
    else:
        caso = "sin imagen_url"
        comentario = re.search(
            r"--\s*update\s+fuentes\s+set\s+imagen_url"
            r"\s*=\s*'img/[^']+'",
            sql,
            re.IGNORECASE,
        )
        if comentario is None:
            a6_problemas.append(
                "falta el comentario con la linea de imagen_url"
            )
        for bloque in bloques:
            if (
                re.search(
                    r"where\s+codigo\s*=\s*'E-03'",
                    bloque,
                    re.IGNORECASE,
                )
                and "imagen_url" in bloque
            ):
                a6_problemas.append(
                    "E-03 tiene imagen_url sin archivo"
                )
    informar(
        "a6",
        not a6_problemas,
        f"caso={caso}, problemas={a6_problemas}",
    )

    a7_problemas = []
    for bloque in bloques:
        codigo_encontrado = re.search(
            r"where\s+codigo\s*=\s*'([^']+)'",
            bloque,
            re.IGNORECASE,
        )
        codigo = (
            codigo_encontrado.group(1)
            if codigo_encontrado
            else ""
        )
        contenido = contenido_de(bloque)
        if codigo.startswith("E-"):
            if "Pista crítica:" not in contenido:
                a7_problemas.append(
                    f"{codigo}: falta Pista crítica"
                )
        elif codigo.startswith("A-"):
            if "Papel histórico:" not in contenido:
                a7_problemas.append(
                    f"{codigo}: falta Papel histórico"
                )
            if "no se puede afirmar" not in contenido:
                a7_problemas.append(
                    f"{codigo}: falta 'no se puede afirmar'"
                )
    informar(
        "a7",
        not a7_problemas,
        f"problemas={a7_problemas}",
    )


def campos_vacios(fuente: dict) -> list[str]:
    """Devuelve los campos de texto obligatorios vacios."""
    vacios = []
    for campo in (
        "titulo",
        "contenido",
        "referencia",
        "licencia",
        "fecha",
        "lugar",
    ):
        valor = fuente.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            vacios.append(campo)
    return vacios


def modo_base() -> None:
    """Verifica el contenido de las fuentes en Supabase, solo leyendo."""
    try:
        cliente = get_db()
        fuentes = (
            cliente.table("fuentes")
            .select(
                "codigo, titulo, autor, fecha, lugar, contenido, "
                "imagen_url, referencia, licencia, es_ficticia"
            )
            .order("codigo")
            .execute()
            .data
            or []
        )
        retos = (
            cliente.table("retos")
            .select("id, mision_id, fuente_id")
            .execute()
            .data
            or []
        )
        misiones = (
            cliente.table("misiones")
            .select("id, numero")
            .execute()
            .data
            or []
        )
        criterios = (
            cliente.table("criterios")
            .select("id, reto_id, clave, califica")
            .eq("califica", "auto")
            .execute()
            .data
            or []
        )
        codigos_fuentes = (
            cliente.table("fuentes")
            .select("id, codigo")
            .execute()
            .data
            or []
        )
    except Exception as error:  # noqa: BLE001
        informar(
            "b",
            False,
            f"error de solo lectura en Supabase:"
            f" {type(error).__name__}",
        )
        return

    por_codigo = {
        fila["codigo"]: fila for fila in fuentes
    }
    codigos = sorted(por_codigo)
    todos_esperados = codigos == sorted(CODIGOS)
    todas_falsas = all(
        fila.get("es_ficticia") is False
        for fila in fuentes
    )
    informar(
        "b1",
        len(fuentes) == 12 and todos_esperados and todas_falsas,
        f"fuentes={len(fuentes)}, codigos={codigos},"
        f" todas_falsas={todas_falsas}",
    )

    prohibidos = [
        "prueba",
        "reemplazar",
        "orden cronológico",
        "ubicación mapa",
        "sierra_central",
        "valle_mantaro",
    ]
    b2_problemas = []
    for fila in fuentes:
        for campo in CAMPOS_TEXTO:
            valor = fila.get(campo)
            if not isinstance(valor, str):
                continue
            minusculas = valor.lower()
            for token in prohibidos:
                if token in minusculas:
                    b2_problemas.append(
                        f"{fila['codigo']}.{campo}: {token}"
                    )
    informar(
        "b2",
        not b2_problemas,
        f"problemas={b2_problemas}",
    )

    b3_problemas = []
    for codigo in CODIGOS:
        fuente = por_codigo.get(codigo)
        if fuente is None:
            b3_problemas.append(f"{codigo}: no existe")
            continue
        vacios = campos_vacios(fuente)
        if vacios:
            b3_problemas.append(
                f"{codigo}: vacios={vacios}"
            )
        autor = fuente.get("autor")
        if codigo in ("E-01", "E-02", "E-03"):
            if not isinstance(autor, str) or not autor.strip():
                b3_problemas.append(f"{codigo}: autor vacio")
        elif autor is not None:
            b3_problemas.append(f"{codigo}: autor no nulo")
    informar(
        "b3",
        not b3_problemas,
        f"problemas={b3_problemas}",
    )

    b4_problemas = [
        codigo
        for codigo in CODIGOS
        if (por_codigo.get(codigo) or {}).get("licencia")
        != LICENCIA
    ]
    informar(
        "b4",
        not b4_problemas,
        f"codigos_con_licencia_distinta={b4_problemas}",
    )

    anclas = {
        "E-01": "Memoria de 1883",
        "E-02": "Ñahuimpuquio",
        "E-03": "412 soldados",
        "T-01": "17 de enero de 1881",
        "T-02": "Manifiesto de Montán",
        "T-03": "Tratado de Ancón",
    }
    finales = {
        "T-01": "(1881)",
        "T-02": "(1882)",
        "T-03": "(1883)",
    }
    b5_problemas = []
    for codigo, ancla in anclas.items():
        contenido = (por_codigo.get(codigo) or {}).get(
            "contenido"
        ) or ""
        if ancla not in contenido:
            b5_problemas.append(f"{codigo}: falta {ancla}")
    for codigo, final in finales.items():
        titulo = (por_codigo.get(codigo) or {}).get(
            "titulo"
        ) or ""
        if not titulo.endswith(final):
            b5_problemas.append(
                f"{codigo}: titulo no termina en {final}"
            )
    informar(
        "b5",
        not b5_problemas,
        f"problemas={b5_problemas}",
    )

    b6_problemas = []
    for codigo in CODIGOS:
        fuente = por_codigo.get(codigo) or {}
        imagen = fuente.get("imagen_url")
        if codigo == "E-03":
            if imagen is not None:
                if not isinstance(imagen, str) or not imagen.startswith(
                    "img/"
                ):
                    b6_problemas.append("E-03: imagen_url invalida")
                elif not (STATIC / imagen).is_file():
                    b6_problemas.append(
                        "E-03: no existe static/" + imagen
                    )
        elif imagen is not None:
            b6_problemas.append(
                f"{codigo}: imagen_url no nula"
            )
    valor_e03 = (por_codigo.get("E-03") or {}).get(
        "imagen_url"
    )
    informar(
        "b6",
        not b6_problemas,
        f"E-03 imagen_url={valor_e03!r},"
        f" problemas={b6_problemas}",
    )

    numero_mision = {
        fila["id"]: fila["numero"] for fila in misiones
    }
    codigo_fuente = {
        fila["id"]: fila["codigo"] for fila in codigos_fuentes
    }
    fuentes_m1 = {
        codigo_fuente.get(reto["fuente_id"])
        for reto in retos
        if numero_mision.get(reto["mision_id"]) == 1
    }
    fuentes_m3 = {
        codigo_fuente.get(reto["fuente_id"])
        for reto in retos
        if numero_mision.get(reto["mision_id"]) == 3
    }
    fuentes_m1.discard(None)
    fuentes_m3.discard(None)

    claves_orden = set()
    claves_lugar = set()
    for criterio in criterios:
        clave = criterio.get("clave")
        if not isinstance(clave, dict):
            continue
        if "fuente" in clave and "posicion" in clave:
            claves_orden.add(
                (
                    clave["fuente"],
                    int(clave["posicion"]),
                )
            )
        if "fuente" in clave and "lugar" in clave:
            claves_lugar.add(
                (clave["fuente"], clave["lugar"])
            )
    orden_ok = claves_orden == {
        ("T-01", 1),
        ("T-02", 2),
        ("T-03", 3),
    }
    lugar_ok = claves_lugar == {
        ("T-01", "sierra_central"),
        ("T-02", "valle_mantaro"),
        ("T-03", "huamachuco"),
    }
    m1_ok = fuentes_m1 == {"E-01", "E-02", "E-03"}
    m3_opcion_a = fuentes_m3 == {"A-01", "A-02", "A-03"}
    informar(
        "b7",
        len(retos) == 10
        and len(criterios) == 6
        and orden_ok
        and lugar_ok
        and m1_ok,
        f"retos={len(retos)}, auto={len(criterios)},"
        f" orden_ok={orden_ok}, lugar_ok={lugar_ok},"
        f" m1={sorted(fuentes_m1)}, m3={sorted(fuentes_m3)},"
        f" m3_opcion_a={m3_opcion_a}",
    )

    print("Palabras por contenido:")
    for codigo in CODIGOS:
        contenido = (por_codigo.get(codigo) or {}).get(
            "contenido"
        ) or ""
        print(f"  {codigo}: {len(contenido.split())}")


def main() -> int:
    if "--archivo" in sys.argv:
        print("Verificacion del SQL de fuentes verificadas")
        print("-" * 60)
        modo_archivo()
    else:
        print("Verificacion de las fuentes en Supabase (solo lectura)")
        print("-" * 60)
        modo_base()

    correctas = sum(1 for resultado in resultados if resultado)
    total = len(resultados)
    print("-" * 60)
    print(
        f"Resumen: {correctas} de {total} comprobaciones correctas."
    )
    return 0 if correctas == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
