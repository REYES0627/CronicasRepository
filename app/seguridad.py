"""Dependencias de seguridad para brigadas y docente."""

import secrets
import threading
import time
from collections import deque

from fastapi import Header, HTTPException, Request

from app.config import get_settings
from app.database import get_db

VENTANA_INTENTOS_SEGUNDOS = 300.0

_intentos_docente: dict[str, deque[float]] = {}
_candado_intentos = threading.Lock()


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


def _ip_cliente(request: Request) -> str:
    """Obtiene la IP del cliente sin fallar si no esta disponible."""
    if request.client is None or not request.client.host:
        return "desconocida"
    return request.client.host


def _descartar_antiguos(instantes: deque[float], ahora: float) -> None:
    """Quita de la ventana los fallos con mas de 300 segundos."""
    while instantes and ahora - instantes[0] > VENTANA_INTENTOS_SEGUNDOS:
        instantes.popleft()


def requerir_docente(
    request: Request,
    x_clave_docente: str | None = Header(default=None, alias="X-Clave-Docente"),
) -> None:
    """Valida la clave del docente sin exponer su valor."""
    limite = get_settings().limite_intentos_docente
    ip = _ip_cliente(request)
    ahora = time.monotonic()

    with _candado_intentos:
        instantes = _intentos_docente.setdefault(ip, deque())
        _descartar_antiguos(instantes, ahora)
        bloqueada = len(instantes) >= limite

    if bloqueada:
        raise HTTPException(
            status_code=429,
            detail="Demasiados intentos. Espera unos minutos e inténtalo de nuevo.",
        )

    if x_clave_docente is None or not x_clave_docente.strip():
        raise HTTPException(status_code=401, detail="Clave de docente no válida")

    esperada = get_settings().docente_clave.encode("utf-8")
    recibida = x_clave_docente.encode("utf-8")

    if not secrets.compare_digest(recibida, esperada):
        with _candado_intentos:
            _intentos_docente.setdefault(ip, deque()).append(ahora)
        raise HTTPException(status_code=401, detail="Clave de docente no válida")
