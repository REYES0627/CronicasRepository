"""Cliente unico de Supabase para toda la aplicacion."""

from functools import lru_cache

from supabase import Client, create_client

from app.config import get_settings


@lru_cache(maxsize=1)
def get_db() -> Client:
    """Devuelve el cliente de Supabase reutilizado por la aplicacion."""
    ajustes = get_settings()
    return create_client(ajustes.supabase_url, ajustes.supabase_service_key)
