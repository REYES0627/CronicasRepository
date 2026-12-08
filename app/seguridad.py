"""Dependencias de seguridad para brigadas y docente."""

import secrets

from fastapi import Header, HTTPException

from app.config import get_settings
from app.database import get_db


def obtener_brigada(
    x_codigo_brigada: str | None = Header(
        default=None, alias="X-Codigo-Brigada"
    ),
) -> dict:
    """Valida la cabecera de la brigada y devuelve sus datos publicos."""
    if x_codigo_brigada is None or not x_codigo_brigada.strip():
        raise HTTPException(status_code=401, detail="Falta el código de brigada")

    codigo = x_codigo_brigada.strip().upper()

    respuesta = (
        get_db()
        .table("brigadas")
        .select("id, nombre, codigo, activa")
        .eq("codigo", codigo)
        .limit(1)
        .execute()
    )
    filas = respuesta.data or []

    if not filas:
        raise HTTPException(status_code=401, detail="Código de brigada no válido")

    brigada = filas[0]
    if not brigada.get("activa", False):
        raise HTTPException(status_code=403, detail="La brigada está desactivada")

    return {
        "id": brigada["id"],
        "nombre": brigada["nombre"],
        "codigo": brigada["codigo"],
    }


def requerir_docente(
    x_clave_docente: str | None = Header(default=None, alias="X-Clave-Docente"),
) -> None:
    """Valida la clave del docente sin exponer su valor."""
    esperada = get_settings().docente_clave.encode("utf-8")
    recibida = (x_clave_docente or "").encode("utf-8")

    if not secrets.compare_digest(recibida, esperada):
        raise HTTPException(status_code=401, detail="Clave de docente no válida")
