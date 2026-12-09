"""Rutas del docente para gestionar brigadas e integrantes."""

import secrets
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.database import (
    get_db,
    mensaje_regla_base,
    traducir_error_base,
)
from app.schemas import (
    AjusteEntrada,
    AjusteSalida,
    BrigadaActivaEntrada,
    BrigadaDetalleDocente,
    BrigadaEntrada,
    BrigadaSalida,
    CalificacionEntrada,
    CierreEntrada,
    CierreSalida,
    ConteoNiveles,
    CriterioDocente,
    EvidenciaDetalle,
    FuenteDetalleDocente,
    IntegranteEntrada,
    IntegranteSalida,
    MisionActivaEntrada,
    MisionDetalleDocente,
    MisionDocente,
    MisionResultado,
    PendienteSalida,
    PendientesSalida,
    RespuestaDocenteDetalle,
    RespuestaListadoItem,
    RespuestasListadoSalida,
    ResultadoBrigada,
    ResultadosSalida,
    RetoDetalleDocente,
    VersionResumen,
)
from app.seguridad import requerir_docente
from app.services.calificacion import validar_calificacion
from app.services.listado import (
    marcar_y_filtrar,
    ordenar_listado,
    paginar,
    ultimas_versiones,
)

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


def construir_detalle_docente(
    cliente, respuesta_id: str
) -> RespuestaDocenteDetalle:
    """Construye el detalle completo de una respuesta para el docente."""
    respuestas = (
        cliente.table("respuestas")
        .select(
            "id, brigada_id, reto_id, version, estado, contenido, "
            "creada_en"
        )
        .eq("id", respuesta_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    if not respuestas:
        raise HTTPException(
            status_code=404, detail="La respuesta no existe"
        )
    respuesta = respuestas[0]

    brigadas = (
        cliente.table("brigadas")
        .select("id, nombre, codigo")
        .eq("id", respuesta["brigada_id"])
        .limit(1)
        .execute()
        .data
        or []
    )
    if not brigadas:
        raise HTTPException(
            status_code=404, detail="La respuesta no existe"
        )

    retos = (
        cliente.table("retos")
        .select(
            "id, mision_id, orden, enunciado, tipo_respuesta, "
            "opciones, fuente_id"
        )
        .eq("id", respuesta["reto_id"])
        .limit(1)
        .execute()
        .data
        or []
    )
    if not retos:
        raise HTTPException(
            status_code=404, detail="La respuesta no existe"
        )
    reto = retos[0]

    misiones = (
        cliente.table("misiones")
        .select("numero, titulo")
        .eq("id", reto["mision_id"])
        .limit(1)
        .execute()
        .data
        or []
    )
    if not misiones:
        raise HTTPException(
            status_code=404, detail="La respuesta no existe"
        )

    criterios = (
        cliente.table("criterios")
        .select("id, orden, descripcion, puntos_max, califica")
        .eq("reto_id", respuesta["reto_id"])
        .order("orden")
        .execute()
        .data
        or []
    )

    versiones = (
        cliente.table("respuestas")
        .select("id, version, estado, creada_en")
        .eq("brigada_id", respuesta["brigada_id"])
        .eq("reto_id", respuesta["reto_id"])
        .order("version")
        .execute()
        .data
        or []
    )
    ids_versiones = [fila["id"] for fila in versiones]

    calificaciones = []
    if ids_versiones:
        calificaciones = (
            cliente.table("calificaciones")
            .select(
                "respuesta_id, criterio_id, puntos, retroalimentacion"
            )
            .in_("respuesta_id", ids_versiones)
            .execute()
            .data
            or []
        )

    fuente = None
    if reto.get("fuente_id"):
        fuentes = (
            cliente.table("fuentes")
            .select(
                "codigo, tipo, titulo, autor, fecha, lugar, "
                "contenido, referencia, licencia, es_ficticia"
            )
            .eq("id", reto["fuente_id"])
            .limit(1)
            .execute()
            .data
            or []
        )
        if fuentes:
            fuente = FuenteDetalleDocente(**fuentes[0])

    contenido = respuesta.get("contenido") or {}
    codigos_evidencias = (
        contenido.get("evidencias")
        if isinstance(contenido, dict)
        else None
    )
    evidencias_detalle = []
    if isinstance(codigos_evidencias, list) and codigos_evidencias:
        filas_evidencias = (
            cliente.table("fuentes")
            .select("codigo, titulo")
            .in_("codigo", codigos_evidencias)
            .execute()
            .data
            or []
        )
        por_codigo = {
            fila["codigo"]: fila for fila in filas_evidencias
        }
        evidencias_detalle = [
            EvidenciaDetalle(
                codigo=codigo,
                titulo=por_codigo[codigo]["titulo"],
            )
            for codigo in codigos_evidencias
            if codigo in por_codigo
        ]

    calificaciones_por_respuesta: dict[str, list[dict]] = {}
    for calificacion in calificaciones:
        calificaciones_por_respuesta.setdefault(
            str(calificacion["respuesta_id"]), []
        ).append(calificacion)

    calificaciones_actuales = {
        str(calificacion["criterio_id"]): calificacion
        for calificacion in calificaciones_por_respuesta.get(
            str(respuesta["id"]), []
        )
    }

    criterios_salida = []
    for criterio in criterios:
        calificacion = calificaciones_actuales.get(
            str(criterio["id"])
        )
        criterios_salida.append(
            CriterioDocente(
                id=criterio["id"],
                orden=criterio["orden"],
                descripcion=criterio["descripcion"],
                puntos_max=criterio["puntos_max"],
                califica=criterio["califica"],
                puntos=(
                    calificacion.get("puntos")
                    if calificacion
                    else None
                ),
                retroalimentacion=(
                    calificacion.get("retroalimentacion")
                    if calificacion
                    else None
                ),
            )
        )

    version_maxima = max(
        (fila["version"] for fila in versiones),
        default=respuesta["version"],
    )
    historial = []
    for version in versiones:
        if str(version["id"]) == str(respuesta["id"]):
            continue
        puntos = sum(
            int(calificacion.get("puntos") or 0)
            for calificacion in calificaciones_por_respuesta.get(
                str(version["id"]), []
            )
        )
        historial.append(
            VersionResumen(
                id=version["id"],
                version=version["version"],
                estado=version["estado"],
                creada_en=version["creada_en"],
                puntos=puntos,
            )
        )

    return RespuestaDocenteDetalle(
        id=respuesta["id"],
        version=respuesta["version"],
        estado=respuesta["estado"],
        creada_en=respuesta["creada_en"],
        es_ultima_version=respuesta["version"] == version_maxima,
        contenido=contenido,
        brigada=BrigadaDetalleDocente(**brigadas[0]),
        mision=MisionDetalleDocente(**misiones[0]),
        reto=RetoDetalleDocente(
            id=reto["id"],
            orden=reto["orden"],
            enunciado=reto["enunciado"],
            tipo_respuesta=reto["tipo_respuesta"],
            opciones=reto.get("opciones"),
        ),
        fuente=fuente,
        evidencias_detalle=evidencias_detalle,
        criterios=criterios_salida,
        historial=historial,
    )


@router.get(
    "/api/docente/pendientes", response_model=PendientesSalida
)
def listar_pendientes(
    mision: int | None = Query(default=None),
    brigada_id: UUID | None = Query(default=None),
    _: None = Depends(requerir_docente),
):
    """Lista la bandeja de respuestas pendientes del docente."""
    try:
        consulta = get_db().table("v_pendientes").select(
            "respuesta_id, brigada_id, brigada, mision, reto_id, "
            "reto_orden, enunciado, version, creada_en"
        )
        if mision is not None:
            consulta = consulta.eq("mision", mision)
        if brigada_id is not None:
            consulta = consulta.eq("brigada_id", str(brigada_id))
        filas = consulta.order("creada_en").execute().data or []
    except Exception as error:
        raise traducir_error_base(error) from error

    pendientes = [
        PendienteSalida(
            respuesta_id=fila["respuesta_id"],
            brigada_id=fila["brigada_id"],
            brigada=fila["brigada"],
            mision=fila["mision"],
            reto_id=fila["reto_id"],
            reto_orden=fila["reto_orden"],
            enunciado=fila["enunciado"],
            version=fila["version"],
            creada_en=fila["creada_en"],
        )
        for fila in filas
    ]
    return PendientesSalida(
        total=len(pendientes), pendientes=pendientes
    )


@router.get(
    "/api/docente/respuestas/{respuesta_id}",
    response_model=RespuestaDocenteDetalle,
)
def detalle_respuesta_docente(
    respuesta_id: UUID,
    _: None = Depends(requerir_docente),
):
    """Devuelve el detalle completo de una respuesta."""
    try:
        return construir_detalle_docente(
            get_db(), str(respuesta_id)
        )
    except HTTPException:
        raise
    except Exception as error:
        raise traducir_error_base(error) from error


@router.put(
    "/api/docente/respuestas/{respuesta_id}/calificacion",
    response_model=RespuestaDocenteDetalle,
)
def calificar_respuesta_docente(
    respuesta_id: UUID,
    datos: CalificacionEntrada,
    _: None = Depends(requerir_docente),
):
    """Califica o reabre la ultima version de una respuesta."""
    try:
        cliente = get_db()
        respuestas = (
            cliente.table("respuestas")
            .select(
                "id, brigada_id, reto_id, version, estado"
            )
            .eq("id", str(respuesta_id))
            .limit(1)
            .execute()
            .data
            or []
        )
        if not respuestas:
            raise HTTPException(
                status_code=404, detail="La respuesta no existe"
            )
        respuesta = respuestas[0]

        ultimas = (
            cliente.table("respuestas")
            .select("version")
            .eq("brigada_id", respuesta["brigada_id"])
            .eq("reto_id", respuesta["reto_id"])
            .order("version", desc=True)
            .limit(1)
            .execute()
            .data
            or []
        )
        if (
            not ultimas
            or ultimas[0].get("version") != respuesta["version"]
        ):
            raise HTTPException(
                status_code=409,
                detail=(
                    "Esta versión ya fue reemplazada por una más "
                    "reciente"
                ),
            )

        criterios = (
            cliente.table("criterios")
            .select("id, orden, descripcion, puntos_max, califica")
            .eq("reto_id", respuesta["reto_id"])
            .order("orden")
            .execute()
            .data
            or []
        )

        try:
            items = validar_calificacion(
                criterios,
                [item.model_dump() for item in datos.items],
                datos.estado,
            )
        except ValueError as error:
            raise HTTPException(
                status_code=422, detail=str(error)
            ) from error

        try:
            cliente.rpc(
                "calificar_respuesta",
                {
                    "p_respuesta": str(respuesta_id),
                    "p_items": items,
                    "p_estado": datos.estado,
                },
            ).execute()
        except Exception as error:
            mensaje = mensaje_regla_base(error)
            if mensaje:
                raise HTTPException(
                    status_code=409, detail=mensaje
                ) from error
            raise traducir_error_base(error) from error

        return construir_detalle_docente(
            cliente, str(respuesta_id)
        )
    except HTTPException:
        raise
    except Exception as error:
        raise traducir_error_base(error) from error


@router.post(
    "/api/docente/ajustes",
    response_model=AjusteSalida,
    status_code=201,
)
def crear_ajuste(
    datos: AjusteEntrada,
    _: None = Depends(requerir_docente),
):
    """Crea un ajuste manual para una brigada."""
    try:
        cliente = get_db()
        brigadas = (
            cliente.table("brigadas")
            .select("id, nombre")
            .eq("id", str(datos.brigada_id))
            .limit(1)
            .execute()
            .data
            or []
        )
        if not brigadas:
            raise HTTPException(
                status_code=404, detail="La brigada no existe"
            )
        brigada = brigadas[0]

        try:
            insertadas = (
                cliente.table("ajustes")
                .insert(
                    {
                        "brigada_id": str(datos.brigada_id),
                        "tipo": datos.tipo,
                        "puntos": datos.puntos,
                        "motivo": datos.motivo,
                    }
                )
                .execute()
                .data
                or []
            )
        except Exception as error:
            mensaje = mensaje_regla_base(error)
            if mensaje:
                raise HTTPException(
                    status_code=409, detail=mensaje
                ) from error
            raise traducir_error_base(error) from error

        if not insertadas:
            insertadas = (
                cliente.table("ajustes")
                .select(
                    "id, brigada_id, tipo, puntos, motivo, creado_en"
                )
                .eq("brigada_id", str(datos.brigada_id))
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

    if not insertadas:
        raise HTTPException(
            status_code=500, detail="No se pudo crear el ajuste"
        )

    fila = insertadas[0]
    return AjusteSalida(
        id=fila["id"],
        brigada_id=fila["brigada_id"],
        brigada=brigada["nombre"],
        tipo=fila["tipo"],
        puntos=fila["puntos"],
        motivo=fila["motivo"],
        creado_en=fila["creado_en"],
    )


@router.get(
    "/api/docente/ajustes", response_model=list[AjusteSalida]
)
def listar_ajustes(
    brigada_id: UUID | None = Query(default=None),
    _: None = Depends(requerir_docente),
):
    """Lista los ajustes manuales, opcionalmente por brigada."""
    try:
        cliente = get_db()

        consulta_brigadas = cliente.table("brigadas").select(
            "id, nombre"
        )
        consulta_ajustes = cliente.table("ajustes").select(
            "id, brigada_id, tipo, puntos, motivo, creado_en"
        )
        if brigada_id is not None:
            consulta_brigadas = consulta_brigadas.eq(
                "id", str(brigada_id)
            )
            consulta_ajustes = consulta_ajustes.eq(
                "brigada_id", str(brigada_id)
            )

        brigadas = consulta_brigadas.execute().data or []
        ajustes = (
            consulta_ajustes.order("creado_en", desc=True)
            .execute()
            .data
            or []
        )
    except Exception as error:
        raise traducir_error_base(error) from error

    nombres = {
        fila["id"]: fila["nombre"] for fila in brigadas
    }
    return [
        AjusteSalida(
            id=fila["id"],
            brigada_id=fila["brigada_id"],
            brigada=nombres.get(fila["brigada_id"], ""),
            tipo=fila["tipo"],
            puntos=fila["puntos"],
            motivo=fila["motivo"],
            creado_en=fila["creado_en"],
        )
        for fila in ajustes
    ]


@router.delete(
    "/api/docente/ajustes/{ajuste_id}", status_code=204
)
def eliminar_ajuste(
    ajuste_id: UUID,
    _: None = Depends(requerir_docente),
):
    """Elimina un ajuste manual existente."""
    try:
        eliminadas = (
            get_db()
            .table("ajustes")
            .delete()
            .eq("id", str(ajuste_id))
            .execute()
            .data
            or []
        )
    except Exception as error:
        raise traducir_error_base(error) from error

    if not eliminadas:
        raise HTTPException(
            status_code=404, detail="El ajuste no existe"
        )

    return Response(status_code=204)


@router.post(
    "/api/docente/cierre", response_model=CierreSalida
)
def cerrar_juego(
    datos: CierreEntrada,
    _: None = Depends(requerir_docente),
):
    """Cierra o reabre el juego de forma idempotente."""
    try:
        cliente = get_db()
        cliente.rpc(
            "cerrar_juego", {"p_cerrado": datos.cerrado}
        ).execute()
        filas = (
            cliente.table("juego")
            .select("estado, cerrado_en")
            .limit(1)
            .execute()
            .data
            or []
        )
    except Exception as error:
        raise traducir_error_base(error) from error

    if not filas:
        raise HTTPException(
            status_code=500, detail="No se pudo leer el estado del juego"
        )

    fila = filas[0]
    return CierreSalida(
        estado=fila["estado"],
        cerrado_en=fila.get("cerrado_en"),
    )


@router.get(
    "/api/docente/resultados", response_model=ResultadosSalida
)
def resultados_docente(_: None = Depends(requerir_docente)):
    """Devuelve el ranking completo con desglose y conteo por nivel."""
    try:
        cliente = get_db()
        juego = (
            cliente.table("juego")
            .select("estado")
            .limit(1)
            .execute()
            .data
            or []
        )
        ranking = (
            cliente.table("v_ranking")
            .select(
                "brigada_id, nombre, puntos_base, puntos_ajustes, "
                "puntos_mision4, total, nivel, posicion"
            )
            .order("posicion")
            .order("nombre")
            .execute()
            .data
            or []
        )

        ids = [fila["brigada_id"] for fila in ranking]
        puntajes = []
        brigadas = []
        if ids:
            puntajes = (
                cliente.table("v_puntaje_mision")
                .select(
                    "brigada_id, numero, puntos, puntaje_max, "
                    "porcentaje, sello"
                )
                .in_("brigada_id", ids)
                .order("numero")
                .execute()
                .data
                or []
            )
            brigadas = (
                cliente.table("brigadas")
                .select("id, codigo")
                .in_("id", ids)
                .execute()
                .data
                or []
            )
    except Exception as error:
        raise traducir_error_base(error) from error

    codigos = {fila["id"]: fila["codigo"] for fila in brigadas}
    puntajes_por_brigada: dict[str, list[dict]] = {}
    for puntaje in puntajes:
        puntajes_por_brigada.setdefault(
            puntaje["brigada_id"], []
        ).append(puntaje)

    conteo = {"solido": 0, "consolidacion": 0, "por_reforzar": 0}
    resultados = []
    for fila in ranking:
        nivel = fila["nivel"]
        if nivel in conteo:
            conteo[nivel] += 1

        misiones = [
            MisionResultado(
                numero=int(puntaje["numero"]),
                puntos=int(puntaje.get("puntos") or 0),
                puntaje_max=int(puntaje["puntaje_max"]),
                porcentaje=int(puntaje.get("porcentaje") or 0),
                sello=bool(puntaje.get("sello")),
            )
            for puntaje in sorted(
                puntajes_por_brigada.get(fila["brigada_id"], []),
                key=lambda item: item["numero"],
            )
        ]

        resultados.append(
            ResultadoBrigada(
                posicion=int(fila["posicion"]),
                brigada_id=fila["brigada_id"],
                nombre=fila["nombre"],
                codigo=codigos.get(fila["brigada_id"], ""),
                puntos_base=int(fila.get("puntos_base") or 0),
                puntos_ajustes=int(
                    fila.get("puntos_ajustes") or 0
                ),
                puntos_mision4=int(
                    fila.get("puntos_mision4") or 0
                ),
                total=int(fila.get("total") or 0),
                nivel=nivel,
                misiones=misiones,
            )
        )

    return ResultadosSalida(
        juego_cerrado=bool(
            juego and juego[0].get("estado") == "cerrado"
        ),
        conteo_niveles=ConteoNiveles(**conteo),
        brigadas=resultados,
    )


@router.get(
    "/api/docente/respuestas",
    response_model=RespuestasListadoSalida,
)
def listar_respuestas_docente(
    mision: int | None = Query(default=None, ge=1, le=4),
    brigada_id: UUID | None = Query(default=None),
    estado: Literal[
        "pendiente", "calificada", "por_corregir"
    ]
    | None = Query(default=None),
    solo_ultimas: bool = Query(default=True),
    limite: int = Query(default=50, ge=1, le=100),
    desplazamiento: int = Query(default=0, ge=0),
    _: None = Depends(requerir_docente),
):
    """Lista todas las respuestas con filtros y paginacion."""
    try:
        cliente = get_db()

        retos = []
        if mision is not None:
            misiones_filtro = (
                cliente.table("misiones")
                .select("id")
                .eq("numero", mision)
                .limit(1)
                .execute()
                .data
                or []
            )
            if misiones_filtro:
                retos = (
                    cliente.table("retos")
                    .select(
                        "id, mision_id, orden, enunciado, "
                        "tipo_respuesta"
                    )
                    .eq("mision_id", misiones_filtro[0]["id"])
                    .execute()
                    .data
                    or []
                )
        else:
            retos = (
                cliente.table("retos")
                .select(
                    "id, mision_id, orden, enunciado, "
                    "tipo_respuesta"
                )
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
            .select("reto_id, puntos_max")
            .execute()
            .data
            or []
        )

        ids_retos = [reto["id"] for reto in retos]
        respuestas: list[dict] = []
        if mision is None or ids_retos:
            inicio = 0
            tamano = 1000
            while True:
                consulta = (
                    cliente.table("respuestas")
                    .select(
                        "id, brigada_id, reto_id, version, "
                        "estado, creada_en"
                    )
                    .order("id")
                )
                if brigada_id is not None:
                    consulta = consulta.eq(
                        "brigada_id", str(brigada_id)
                    )
                if mision is not None:
                    consulta = consulta.in_(
                        "reto_id", ids_retos
                    )
                bloque = (
                    consulta.range(inicio, inicio + tamano - 1)
                    .execute()
                    .data
                    or []
                )
                respuestas.extend(bloque)
                if len(bloque) < tamano:
                    break
                inicio += tamano

        ultimas = ultimas_versiones(respuestas)
        filtradas = marcar_y_filtrar(
            respuestas, ultimas, estado, solo_ultimas
        )
        ordenadas = ordenar_listado(filtradas)
        pagina, total = paginar(
            ordenadas, limite, desplazamiento
        )

        brigadas: list[dict] = []
        calificaciones: list[dict] = []
        if pagina:
            ids_pagina = [fila["id"] for fila in pagina]
            ids_brigadas = list(
                {fila["brigada_id"] for fila in pagina}
            )
            brigadas = (
                cliente.table("brigadas")
                .select("id, nombre")
                .in_("id", ids_brigadas)
                .execute()
                .data
                or []
            )
            calificaciones = (
                cliente.table("calificaciones")
                .select("respuesta_id, puntos")
                .in_("respuesta_id", ids_pagina)
                .execute()
                .data
                or []
            )
    except Exception as error:
        raise traducir_error_base(error) from error

    retos_por_id = {
        str(reto["id"]): reto for reto in retos
    }
    misiones_por_id = {
        str(mision_fila["id"]): int(mision_fila["numero"])
        for mision_fila in misiones
    }
    brigadas_por_id = {
        str(brigada["id"]): brigada["nombre"]
        for brigada in brigadas
    }

    puntos_max_por_reto: dict[str, int] = {}
    for criterio in criterios:
        identificador_reto = str(criterio["reto_id"])
        puntos_max_por_reto[identificador_reto] = (
            puntos_max_por_reto.get(identificador_reto, 0)
            + int(criterio.get("puntos_max") or 0)
        )

    puntos_por_respuesta: dict[str, int] = {}
    for calificacion in calificaciones:
        identificador_respuesta = str(
            calificacion["respuesta_id"]
        )
        puntos_por_respuesta[identificador_respuesta] = (
            puntos_por_respuesta.get(identificador_respuesta, 0)
            + int(calificacion.get("puntos") or 0)
        )

    items = []
    for fila in pagina:
        reto = retos_por_id.get(str(fila["reto_id"]))
        if reto is None:
            continue
        identificador = str(fila["id"])
        items.append(
            RespuestaListadoItem(
                respuesta_id=fila["id"],
                brigada_id=fila["brigada_id"],
                brigada=brigadas_por_id.get(
                    str(fila["brigada_id"]), ""
                ),
                mision=misiones_por_id.get(
                    str(reto["mision_id"]), 0
                ),
                reto_id=fila["reto_id"],
                reto_orden=int(reto["orden"]),
                enunciado=reto["enunciado"],
                tipo_respuesta=reto["tipo_respuesta"],
                version=int(fila["version"]),
                estado=fila["estado"],
                creada_en=fila["creada_en"],
                es_ultima_version=bool(
                    fila["es_ultima_version"]
                ),
                puntos=puntos_por_respuesta.get(identificador),
                puntos_max=puntos_max_por_reto.get(
                    str(fila["reto_id"]), 0
                ),
            )
        )

    return RespuestasListadoSalida(
        total=total,
        limite=limite,
        desplazamiento=desplazamiento,
        respuestas=items,
    )


@router.patch(
    "/api/docente/brigadas/{brigada_id}",
    response_model=BrigadaSalida,
)
def actualizar_brigada_activa(
    brigada_id: UUID,
    datos: BrigadaActivaEntrada,
    _: None = Depends(requerir_docente),
):
    """Desactiva o reactiva una brigada existente."""
    identificador = str(brigada_id)
    try:
        cliente = get_db()
        existentes = (
            cliente.table("brigadas")
            .select("id")
            .eq("id", identificador)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not existentes:
            raise HTTPException(
                status_code=404, detail="La brigada no existe"
            )

        cliente.table("brigadas").update(
            {"activa": datos.activa}
        ).eq("id", identificador).execute()

        filas = (
            cliente.table("brigadas")
            .select(
                "id, nombre, codigo, activa, creada_en"
            )
            .eq("id", identificador)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not filas:
            raise HTTPException(
                status_code=404, detail="La brigada no existe"
            )

        integrantes = (
            cliente.table("integrantes")
            .select("id, brigada_id, nombre, rol")
            .eq("brigada_id", identificador)
            .order("creado_en")
            .execute()
            .data
            or []
        )
    except HTTPException:
        raise
    except Exception as error:
        raise traducir_error_base(error) from error

    return construir_brigada(filas[0], integrantes)


@router.delete(
    "/api/docente/brigadas/{brigada_id}", status_code=204
)
def eliminar_brigada(
    brigada_id: UUID,
    _: None = Depends(requerir_docente),
):
    """Borra una brigada solo si no tiene respuestas ni ajustes."""
    identificador = str(brigada_id)
    try:
        cliente = get_db()
        existentes = (
            cliente.table("brigadas")
            .select("id")
            .eq("id", identificador)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not existentes:
            raise HTTPException(
                status_code=404, detail="La brigada no existe"
            )

        respuestas = (
            cliente.table("respuestas")
            .select("id")
            .eq("brigada_id", identificador)
            .limit(1)
            .execute()
            .data
            or []
        )
        ajustes = (
            cliente.table("ajustes")
            .select("id")
            .eq("brigada_id", identificador)
            .limit(1)
            .execute()
            .data
            or []
        )
        if respuestas or ajustes:
            raise HTTPException(
                status_code=409,
                detail=(
                    "No se puede borrar una brigada que ya tiene "
                    "respuestas o ajustes. Desactívala para sacarla "
                    "del juego."
                ),
            )

        eliminadas = (
            cliente.table("brigadas")
            .delete()
            .eq("id", identificador)
            .execute()
            .data
            or []
        )
        if not eliminadas:
            raise HTTPException(
                status_code=404, detail="La brigada no existe"
            )
    except HTTPException:
        raise
    except Exception as error:
        raise traducir_error_base(error) from error

    return Response(status_code=204)
