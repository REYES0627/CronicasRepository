"""Rutas del docente para gestionar brigadas e integrantes."""

import secrets
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db, traducir_error_base
from app.schemas import (
    BrigadaEntrada,
    BrigadaSalida,
    IntegranteEntrada,
    IntegranteSalida,
    MisionActivaEntrada,
    MisionDocente,
)
from app.seguridad import requerir_docente

router = APIRouter(tags=["Docente"])

MAX_INTEGRANTES = 10
ALFABETO_CODIGO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
LONGITUD_CODIGO = 6
INTENTOS_CODIGO = 5


def generar_codigo() -> str:
    """Genera un codigo aleatorio de 6 caracteres permitidos."""
    return "".join(
        secrets.choice(ALFABETO_CODIGO) for _ in range(LONGITUD_CODIGO)
    )


def codigo_existe(codigo: str) -> bool:
    """Indica si ya existe una brigada con ese codigo."""
    filas = (
        get_db()
        .table("brigadas")
        .select("id")
        .eq("codigo", codigo)
        .limit(1)
        .execute()
        .data
        or []
    )
    return bool(filas)


def generar_codigo_unico() -> str:
    """Genera un codigo que no exista, con un maximo de intentos."""
    for _ in range(INTENTOS_CODIGO):
        codigo = generar_codigo()
        if not codigo_existe(codigo):
            return codigo
    raise HTTPException(
        status_code=409,
        detail="No se pudo generar un código de brigada único",
    )


def construir_brigada(fila: dict, integrantes: list[dict]) -> BrigadaSalida:
    """Construye el modelo de salida de una brigada."""
    return BrigadaSalida(
        id=fila["id"],
        nombre=fila["nombre"],
        codigo=fila["codigo"],
        activa=fila["activa"],
        creada_en=fila["creada_en"],
        integrantes=integrantes,
    )


@router.get("/api/docente/brigadas", response_model=list[BrigadaSalida])
def listar_brigadas(_: None = Depends(requerir_docente)):
    """Lista todas las brigadas con sus integrantes usando dos consultas."""
    try:
        cliente = get_db()
        brigadas = (
            cliente.table("brigadas")
            .select("id, nombre, codigo, activa, creada_en")
            .order("creada_en")
            .execute()
            .data
            or []
        )

        ids = [brigada["id"] for brigada in brigadas]
        integrantes = []
        if ids:
            integrantes = (
                cliente.table("integrantes")
                .select("id, brigada_id, nombre, rol")
                .in_("brigada_id", ids)
                .order("creado_en")
                .execute()
                .data
                or []
            )
    except Exception as error:
        raise traducir_error_base(error) from error

    por_brigada: dict[str, list[dict]] = {}
    for integrante in integrantes:
        por_brigada.setdefault(integrante["brigada_id"], []).append(integrante)

    return [
        construir_brigada(brigada, por_brigada.get(brigada["id"], []))
        for brigada in brigadas
    ]


@router.post(
    "/api/docente/brigadas",
    response_model=BrigadaSalida,
    status_code=201,
)
def crear_brigada(
    datos: BrigadaEntrada,
    _: None = Depends(requerir_docente),
):
    """Crea una brigada y, si se envían, sus integrantes."""
    codigo = datos.codigo
    if codigo is None:
        try:
            codigo = generar_codigo_unico()
        except HTTPException:
            raise
        except Exception as error:
            raise traducir_error_base(error) from error

    cliente = get_db()
    try:
        respuesta = (
            cliente.table("brigadas")
            .insert({"nombre": datos.nombre, "codigo": codigo})
            .execute()
        )
        filas = respuesta.data or []
        if not filas:
            filas = (
                cliente.table("brigadas")
                .select("id, nombre, codigo, activa, creada_en")
                .eq("codigo", codigo)
                .limit(1)
                .execute()
                .data
                or []
            )
    except HTTPException:
        raise
    except Exception as error:
        raise traducir_error_base(
            error, "Ya existe una brigada con ese código"
        ) from error

    if not filas:
        raise HTTPException(
            status_code=500, detail="No se pudo crear la brigada"
        )

    brigada = filas[0]
    integrantes_creados: list[dict] = []

    if datos.integrantes:
        nuevos = [
            {
                "brigada_id": brigada["id"],
                "nombre": integrante.nombre,
                "rol": integrante.rol,
            }
            for integrante in datos.integrantes
        ]
        try:
            respuesta = cliente.table("integrantes").insert(nuevos).execute()
            integrantes_creados = respuesta.data or []
            if not integrantes_creados:
                integrantes_creados = (
                    cliente.table("integrantes")
                    .select("id, brigada_id, nombre, rol")
                    .eq("brigada_id", brigada["id"])
                    .order("creado_en")
                    .execute()
                    .data
                    or []
                )
        except Exception as error:
            try:
                cliente.table("brigadas").delete().eq(
                    "id", brigada["id"]
                ).execute()
            except Exception:
                pass
            raise HTTPException(
                status_code=500,
                detail=(
                    "No se pudieron registrar los integrantes; "
                    "la brigada no fue creada"
                ),
            ) from error

    return construir_brigada(brigada, integrantes_creados)


@router.post(
    "/api/docente/brigadas/{brigada_id}/integrantes",
    response_model=IntegranteSalida,
    status_code=201,
)
def agregar_integrante(
    brigada_id: UUID,
    datos: IntegranteEntrada,
    _: None = Depends(requerir_docente),
):
    """Agrega un integrante a una brigada existente."""
    identificador = str(brigada_id)

    try:
        cliente = get_db()
        brigadas = (
            cliente.table("brigadas")
            .select("id")
            .eq("id", identificador)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not brigadas:
            raise HTTPException(
                status_code=404, detail="La brigada no existe"
            )

        actuales = (
            cliente.table("integrantes")
            .select("id")
            .eq("brigada_id", identificador)
            .execute()
            .data
            or []
        )
        if len(actuales) >= MAX_INTEGRANTES:
            raise HTTPException(
                status_code=409,
                detail="La brigada ya tiene 10 integrantes",
            )

        respuesta = (
            cliente.table("integrantes")
            .insert(
                {
                    "brigada_id": identificador,
                    "nombre": datos.nombre,
                    "rol": datos.rol,
                }
            )
            .execute()
        )
        filas = respuesta.data or []
        if not filas:
            filas = (
                cliente.table("integrantes")
                .select("id, nombre, rol")
                .eq("brigada_id", identificador)
                .eq("nombre", datos.nombre)
                .order("creado_en", desc=True)
                .limit(1)
                .execute()
                .data
                or []
            )
    except HTTPException:
        raise
    except Exception as error:
        raise traducir_error_base(error) from error

    if not filas:
        raise HTTPException(
            status_code=500, detail="No se pudo agregar el integrante"
        )

    fila = filas[0]
    return IntegranteSalida(
        id=fila["id"],
        nombre=fila["nombre"],
        rol=fila["rol"],
    )


@router.get("/api/docente/misiones", response_model=list[MisionDocente])
def listar_misiones_docente(_: None = Depends(requerir_docente)):
    """Lista las 4 misiones ordenadas por numero."""
    try:
        filas = (
            get_db()
            .table("misiones")
            .select("id, numero, titulo, capacidad, puntaje_max, activa")
            .order("numero")
            .execute()
            .data
            or []
        )
    except Exception as error:
        raise traducir_error_base(error) from error

    return filas


@router.patch(
    "/api/docente/misiones/{mision_id}",
    response_model=MisionDocente,
)
def actualizar_mision(
    mision_id: int,
    datos: MisionActivaEntrada,
    _: None = Depends(requerir_docente),
):
    """Activa o cierra una mision existente."""
    try:
        filas = (
            get_db()
            .table("misiones")
            .update({"activa": datos.activa})
            .eq("id", mision_id)
            .execute()
            .data
            or []
        )
    except Exception as error:
        raise traducir_error_base(error) from error

    if not filas:
        raise HTTPException(
            status_code=404, detail="La misión no existe"
        )

    return filas[0]
