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


class PendienteSalida(BaseModel):
    """Fila de la bandeja de pendientes del docente."""

    respuesta_id: UUID
    brigada_id: UUID
    brigada: str
    mision: int
    reto_id: UUID
    reto_orden: int
    enunciado: str
    version: int
    creada_en: datetime


class PendientesSalida(BaseModel):
    """Bandeja completa de pendientes."""

    total: int
    pendientes: list[PendienteSalida] = Field(default_factory=list)


class CriterioDocente(BaseModel):
    """Criterio visto por el docente, con su calificacion actual."""

    id: UUID
    orden: int
    descripcion: str
    puntos_max: int
    califica: Literal["docente", "auto"]
    puntos: int | None = None
    retroalimentacion: str | None = None


class VersionResumen(BaseModel):
    """Resumen de otra version de la misma respuesta."""

    id: UUID
    version: int
    estado: Literal["pendiente", "calificada", "por_corregir"]
    creada_en: datetime
    puntos: int


class EvidenciaDetalle(BaseModel):
    """Evidencia citada en una respuesta de la Mision 4."""

    codigo: str
    titulo: str


class BrigadaDetalleDocente(BaseModel):
    """Datos basicos de la brigada en el detalle del docente."""

    id: UUID
    nombre: str
    codigo: str


class MisionDetalleDocente(BaseModel):
    """Datos basicos de la mision en el detalle del docente."""

    numero: int
    titulo: str


class RetoDetalleDocente(BaseModel):
    """Reto mostrado en el detalle del docente."""

    id: UUID
    orden: int
    enunciado: str
    tipo_respuesta: Literal["texto", "orden", "lugar"]
    opciones: list | None = None


class FuenteDetalleDocente(BaseModel):
    """Fuente asociada al reto en el detalle del docente."""

    codigo: str
    tipo: str
    titulo: str
    autor: str | None = None
    fecha: str | None = None
    lugar: str | None = None
    contenido: str | None = None
    referencia: str | None = None
    licencia: str | None = None
    es_ficticia: bool


class RespuestaDocenteDetalle(BaseModel):
    """Detalle completo de una respuesta para el docente."""

    id: UUID
    version: int
    estado: Literal["pendiente", "calificada", "por_corregir"]
    creada_en: datetime
    es_ultima_version: bool
    contenido: dict
    brigada: BrigadaDetalleDocente
    mision: MisionDetalleDocente
    reto: RetoDetalleDocente
    fuente: FuenteDetalleDocente | None = None
    evidencias_detalle: list[EvidenciaDetalle] = Field(
        default_factory=list
    )
    criterios: list[CriterioDocente] = Field(default_factory=list)
    historial: list[VersionResumen] = Field(default_factory=list)


class CalificacionItemEntrada(BaseModel):
    """Item de calificacion de un criterio."""

    criterio_id: UUID
    puntos: int = Field(ge=0)
    retroalimentacion: str | None = Field(default=None, max_length=1000)

    @field_validator("retroalimentacion", mode="before")
    @classmethod
    def normalizar_retroalimentacion(cls, valor):
        if isinstance(valor, str):
            valor = valor.strip()
            return valor or None
        return valor


class CalificacionEntrada(BaseModel):
    """Cuerpo para calificar o reabrir una respuesta."""

    estado: Literal["calificada", "por_corregir"]
    items: list[CalificacionItemEntrada] = Field(
        default_factory=list, max_length=20
    )


class AjusteEntrada(BaseModel):
    """Cuerpo para crear un ajuste manual."""

    brigada_id: UUID
    tipo: Literal["desafio", "archivo", "otro"]
    puntos: int = Field(ge=-30, le=30)
    motivo: str = Field(min_length=1, max_length=300)

    @field_validator("puntos")
    @classmethod
    def puntos_distintos_de_cero(cls, valor):
        if valor == 0:
            raise ValueError("Los puntos deben ser distintos de 0")
        return valor

    @field_validator("motivo", mode="before")
    @classmethod
    def recortar_motivo(cls, valor):
        if isinstance(valor, str):
            return valor.strip()
        return valor


class AjusteSalida(BaseModel):
    """Ajuste manual devuelto por la API."""

    id: UUID
    brigada_id: UUID
    brigada: str
    tipo: Literal["desafio", "archivo", "otro"]
    puntos: int
    motivo: str
    creado_en: datetime


class CierreEntrada(BaseModel):
    """Cuerpo para cerrar o reabrir el juego."""

    cerrado: bool


class CierreSalida(BaseModel):
    """Estado del juego tras cerrarlo o reabrirlo."""

    estado: Literal["en_curso", "cerrado"]
    cerrado_en: datetime | None = None


class AvanceMision(BaseModel):
    """Avance de una brigada en una mision dentro del ranking."""

    numero: int
    porcentaje: int
    sello: bool


class RankingFila(BaseModel):
    """Fila publica del ranking de una brigada."""

    posicion: int
    nombre: str
    total: int
    nivel: Literal["solido", "consolidacion", "por_reforzar"]
    es_mia: bool
    avance: list[AvanceMision] = Field(default_factory=list)


class RankingSalida(BaseModel):
    """Ranking publico con el estado del juego."""

    juego_cerrado: bool
    brigadas: list[RankingFila] = Field(default_factory=list)


class MisionFinal(BaseModel):
    """Resultado de una mision en la pantalla final."""

    numero: int
    titulo: str
    puntos: int
    puntaje_max: int
    porcentaje: int
    sello: bool


class MisionReforzar(BaseModel):
    """Mision que la brigada puede reforzar."""

    numero: int
    titulo: str


class FinalSalida(BaseModel):
    """Pantalla final de una brigada."""

    nombre: str
    total: int
    nivel: Literal["solido", "consolidacion", "por_reforzar"]
    titulo: str
    mensaje: str
    sombra_estado: Literal["desaparece", "se_debilita", "sigue"]
    sombra_texto: str
    misiones: list[MisionFinal] = Field(default_factory=list)
    mision_a_reforzar: MisionReforzar | None = None
    mensaje_cierre: str
    nota_nivel: str


class MisionResultado(BaseModel):
    """Resultado de una mision en los resultados del docente."""

    numero: int
    puntos: int
    puntaje_max: int
    porcentaje: int
    sello: bool


class ResultadoBrigada(BaseModel):
    """Ranking completo de una brigada para el docente."""

    posicion: int
    brigada_id: UUID
    nombre: str
    codigo: str
    puntos_base: int
    puntos_ajustes: int
    puntos_mision4: int
    total: int
    nivel: Literal["solido", "consolidacion", "por_reforzar"]
    misiones: list[MisionResultado] = Field(default_factory=list)


class ConteoNiveles(BaseModel):
    """Cantidad de brigadas en cada nivel."""

    solido: int
    consolidacion: int
    por_reforzar: int


class ResultadosSalida(BaseModel):
    """Resultados completos que consulta el docente."""

    juego_cerrado: bool
    conteo_niveles: ConteoNiveles
    brigadas: list[ResultadoBrigada] = Field(default_factory=list)


class RespuestaListadoItem(BaseModel):
    """Fila del listado completo de respuestas para el docente."""

    respuesta_id: UUID
    brigada_id: UUID
    brigada: str
    mision: int
    reto_id: UUID
    reto_orden: int
    enunciado: str
    tipo_respuesta: Literal["texto", "orden", "lugar"]
    version: int
    estado: Literal["pendiente", "calificada", "por_corregir"]
    creada_en: datetime
    es_ultima_version: bool
    puntos: int | None = None
    puntos_max: int


class RespuestasListadoSalida(BaseModel):
    """Listado paginado de respuestas para el docente."""

    total: int
    limite: int
    desplazamiento: int
    respuestas: list[RespuestaListadoItem] = Field(
        default_factory=list
    )


class BrigadaActivaEntrada(BaseModel):
    """Cuerpo para desactivar o reactivar una brigada."""

    activa: bool

