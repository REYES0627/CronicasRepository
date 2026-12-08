"""Configuracion de la aplicacion a partir del archivo .env."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import os

from dotenv import load_dotenv

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_ENV = RAIZ_PROYECTO / ".env"


@dataclass(frozen=True)
class Settings:
    """Valores de configuracion inmutables de la aplicacion."""

    supabase_url: str
    supabase_service_key: str
    docente_clave: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Carga y valida las variables del .env una sola vez."""
    load_dotenv(dotenv_path=RUTA_ENV, encoding="utf-8-sig")

    valores = {
        "SUPABASE_URL": (os.getenv("SUPABASE_URL") or "").strip(),
        "SUPABASE_SERVICE_KEY": (os.getenv("SUPABASE_SERVICE_KEY") or "").strip(),
        "DOCENTE_CLAVE": (os.getenv("DOCENTE_CLAVE") or "").strip(),
    }

    faltantes = [nombre for nombre, valor in valores.items() if not valor]
    if faltantes:
        raise RuntimeError(
            "Faltan variables de entorno obligatorias en .env: "
            + ", ".join(faltantes)
        )

    return Settings(
        supabase_url=valores["SUPABASE_URL"],
        supabase_service_key=valores["SUPABASE_SERVICE_KEY"],
        docente_clave=valores["DOCENTE_CLAVE"],
    )
