"""Modelos de entrada y salida de la API."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

RolIntegrante = Literal[
    "coordinador",
    "analista",
    "cronista",
    "relator",
    "verificador",
]


class IngresoSalida(BaseModel):
    """Datos publicos que recibe la brigada al ingresar."""

    nombre: str
    codigo: str


class IntegranteEntrada(BaseModel):
    """Datos para registrar un integrante de una brigada."""

    nombre: str = Field(min_length=1, max_length=80)
    rol: RolIntegrante | None = None

    @field_validator("nombre", mode="before")
    @classmethod
    def recortar_nombre(cls, valor):
        if isinstance(valor, str):
            return valor.strip()
        return valor


class IntegranteSalida(BaseModel):
    """Integrante devuelto por la API."""

    id: UUID
    nombre: str
    rol: RolIntegrante | None = None


class BrigadaEntrada(BaseModel):
    """Datos para crear una brigada."""

    nombre: str = Field(min_length=1, max_length=80)
    codigo: str | None = Field(
        default=None,
        min_length=4,
        max_length=20,
        pattern=r"^[A-Z0-9-]+$",
    )
    integrantes: list[IntegranteEntrada] = Field(default_factory=list, max_length=10)

    @field_validator("nombre", mode="before")
    @classmethod
    def recortar_nombre(cls, valor):
        if isinstance(valor, str):
            return valor.strip()
        return valor

    @field_validator("codigo", mode="before")
    @classmethod
    def normalizar_codigo(cls, valor):
        if isinstance(valor, str):
            return valor.strip().upper()
        return valor


class BrigadaSalida(BaseModel):
    """Brigada completa devuelta por la API del docente."""

    id: UUID
    nombre: str
    codigo: str
    activa: bool
    creada_en: datetime
    integrantes: list[IntegranteSalida] = Field(default_factory=list)
