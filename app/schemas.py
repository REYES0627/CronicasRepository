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


class MisionResumen(BaseModel):
    """Resumen de una mision con el avance de la brigada."""

    id: int
    numero: int
    titulo: str
    capacidad: str
    puntaje_max: int
    activa: bool
    estado: Literal["cerrada", "abierta", "enviada", "calificada"]
    retos_total: int
    retos_enviados: int
    retos_calificados: int
    retos_por_corregir: int
    puntos: int
    porcentaje: int
    sello: bool


class MisionesSalida(BaseModel):
    """Listado de misiones con el estado global del juego."""

    juego_cerrado: bool
    misiones: list[MisionResumen]


class CriterioPublico(BaseModel):
    """Criterio visible para la brigada, sin la clave de correccion."""

    id: UUID
    descripcion: str
    puntos_max: int
    califica: Literal["docente", "auto"]


class RetoPublico(BaseModel):
    """Reto visible para la brigada."""

    id: UUID
    orden: int
    enunciado: str
    tipo_respuesta: Literal["texto", "orden", "lugar"]
    fuente_codigo: str | None = None
    opciones: list | None = None
    criterios: list[CriterioPublico] = Field(default_factory=list)


class FuentePublica(BaseModel):
    """Fuente visible para la brigada."""

    codigo: str
    tipo: str
    titulo: str
    autor: str | None = None
    fecha: str | None = None
    lugar: str | None = None
    contenido: str | None = None
    imagen_url: str | None = None
    referencia: str | None = None
    licencia: str | None = None


class EvidenciaDisponible(BaseModel):
    """Fuente que puede citarse como evidencia en la Mision 4."""

    codigo: str
    titulo: str


class MisionDetalle(BaseModel):
    """Detalle completo de una mision activa."""

    id: int
    numero: int
    titulo: str
    capacidad: str
    puntaje_max: int
    mensaje_sombra: str | None = None
    fuentes: list[FuentePublica] = Field(default_factory=list)
    retos: list[RetoPublico] = Field(default_factory=list)
    evidencias_disponibles: list[EvidenciaDisponible] = Field(
        default_factory=list
    )


class MisionDocente(BaseModel):
    """Mision tal como la ve el docente."""

    id: int
    numero: int
    titulo: str
    capacidad: str
    puntaje_max: int
    activa: bool


class MisionActivaEntrada(BaseModel):
    """Cuerpo para activar o cerrar una mision."""

    activa: bool


class RespuestaEntrada(BaseModel):
    """Cuerpo para enviar una respuesta."""

    reto_id: UUID
    contenido: dict


class CalificacionSalida(BaseModel):
    """Calificacion de un criterio dentro de una respuesta."""

    criterio_id: UUID
    descripcion: str
    puntos: int
    puntos_max: int
    retroalimentacion: str | None = None
    califica: Literal["docente", "auto"]


class RespuestaSalida(BaseModel):
    """Respuesta con su version, vigencia y calificaciones."""

    id: UUID
    reto_id: UUID
    reto_orden: int
    version: int
    estado: Literal["pendiente", "calificada", "por_corregir"]
    contenido: dict
    creada_en: datetime
    es_vigente: bool
    puntos: int
    puntos_max: int
    calificaciones: list[CalificacionSalida] = Field(
        default_factory=list
    )


class RespuestasMisionSalida(BaseModel):
    """Todas las versiones de la brigada para una mision."""

    mision_id: int
    respuestas: list[RespuestaSalida] = Field(default_factory=list)
