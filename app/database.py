"""Cliente unico de Supabase para toda la aplicacion."""

from functools import lru_cache

import httpx
from fastapi import HTTPException
from postgrest.exceptions import APIError
from supabase import Client, create_client

from app.config import get_settings

CODIGOS_ERROR_CONEXION = {"PGRST000", "PGRST001", "PGRST002", "PGRST003"}


@lru_cache(maxsize=1)
def get_db() -> Client:
    """Devuelve el cliente de Supabase reutilizado por la aplicacion."""
    ajustes = get_settings()
    return create_client(ajustes.supabase_url, ajustes.supabase_service_key)


def traducir_error_base(
    error: Exception, mensaje_conflicto: str | None = None
) -> HTTPException:
    """Traduce un error de Supabase a una HTTPException sin exponer detalles."""
    codigo = getattr(error, "code", None)

    if codigo == "23505":
        return HTTPException(
            status_code=409,
            detail=mensaje_conflicto or "Ya existe un registro con ese valor",
        )

    if codigo in CODIGOS_ERROR_CONEXION or isinstance(
        error, (httpx.TransportError, ConnectionError, TimeoutError, OSError)
    ):
        return HTTPException(
            status_code=503,
            detail="La base de datos no está disponible, intenta de nuevo",
        )

    return HTTPException(
        status_code=500,
        detail="Error interno al acceder a la base de datos",
    )


def mensaje_regla_base(error: Exception) -> str | None:
    """Devuelve el mensaje de una regla de la base lanzada con P0001."""
    if isinstance(error, APIError) and getattr(error, "code", None) == "P0001":
        return getattr(error, "message", None)
    return None
