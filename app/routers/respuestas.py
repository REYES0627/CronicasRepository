"""Rutas de envio y consulta de respuestas de las brigadas."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_db, traducir_error_base
from app.schemas import (
    CalificacionSalida,
    RespuestaEntrada,
    RespuestaSalida,
    RespuestasMisionSalida,
)
from app.seguridad import obtener_brigada
from app.services.puntaje import (
    autocorregir,
    es_autocorregible,
    validar_contenido,
)

router = APIRouter(tags=["Respuestas"])

COLUMNAS_RESPUESTA = "id, reto_id, version, estado, contenido, creada_en"


def _calificaciones_salida(
    filas: list[dict], criterios_por_id: dict[str, dict]
) -> list[CalificacionSalida]:
    """Construye las calificaciones visibles con los datos del criterio."""
    resultado = []
    for fila in filas:
        criterio = criterios_por_id.get(str(fila.get("criterio_id")))
        if criterio is None:
            continue
        resultado.append(
            CalificacionSalida(
                criterio_id=fila["criterio_id"],
                descripcion=criterio["descripcion"],
                puntos=int(fila.get("puntos") or 0),
                puntos_max=int(criterio["puntos_max"]),
                retroalimentacion=fila.get("retroalimentacion"),
                califica=criterio["califica"],
            )
        )
    return resultado


def _respuesta_salida(
    respuesta: dict,
    reto: dict,
    criterios: list[dict],
    calificaciones: list[CalificacionSalida],
    es_vigente: bool,
) -> RespuestaSalida:
    """Construye la respuesta publica de una version."""
    return RespuestaSalida(
        id=respuesta["id"],
        reto_id=respuesta["reto_id"],
        reto_orden=reto["orden"],
        version=respuesta["version"],
        estado=respuesta["estado"],
        contenido=respuesta.get("contenido") or {},
        creada_en=respuesta["creada_en"],
        es_vigente=es_vigente,
        puntos=sum(calificacion.puntos for calificacion in calificaciones),
        puntos_max=sum(
            int(criterio.get("puntos_max") or 0)
            for criterio in criterios
        ),
        calificaciones=calificaciones,
    )


@router.post("/api/respuestas", response_model=RespuestaSalida, status_code=201)
def crear_respuesta(
    datos: RespuestaEntrada,
    brigada: dict = Depends(obtener_brigada),
):
    """Registra una version nueva de una respuesta y la autocorrige si aplica."""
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
        if juego and juego[0].get("estado") == "cerrado":
            raise HTTPException(
                status_code=403, detail="El juego está cerrado"
            )

        retos = (
            cliente.table("retos")
            .select(
                "id, mision_id, orden, tipo_respuesta, opciones"
            )
            .eq("id", str(datos.reto_id))
            .limit(1)
            .execute()
            .data
            or []
        )
        if not retos:
            raise HTTPException(
                status_code=404, detail="El reto no existe"
            )
        reto = retos[0]

        misiones = (
            cliente.table("misiones")
            .select("id, numero, activa")
            .eq("id", reto["mision_id"])
            .limit(1)
            .execute()
            .data
            or []
        )
        if not misiones:
            raise HTTPException(
                status_code=404, detail="El reto no existe"
            )
        mision = misiones[0]

        if not mision.get("activa", False):
            raise HTTPException(
                status_code=403,
                detail="Esta misión aún no está activa",
            )

        ultimas = (
            cliente.table("respuestas")
            .select("id, version, estado")
            .eq("brigada_id", brigada["id"])
            .eq("reto_id", str(datos.reto_id))
            .order("version", desc=True)
            .limit(1)
            .execute()
            .data
            or []
        )
        if ultimas:
            estado_ultimo = ultimas[0].get("estado")
            if estado_ultimo == "pendiente":
                raise HTTPException(
                    status_code=409,
                    detail="Tu respuesta está en revisión",
                )
            if estado_ultimo == "calificada":
                raise HTTPException(
                    status_code=409,
                    detail="Esta respuesta ya fue calificada",
                )

        fuentes_mision = (
            cliente.table("fuentes")
            .select("codigo")
            .eq("mision_id", mision["id"])
            .eq("tipo", "evento")
            .execute()
            .data
            or []
        )
        fuentes_existentes = (
            cliente.table("fuentes")
            .select("codigo")
            .execute()
            .data
            or []
        )

        try:
            contenido = validar_contenido(
                reto["tipo_respuesta"],
                datos.contenido,
                reto.get("opciones"),
                [fila["codigo"] for fila in fuentes_mision],
                [fila["codigo"] for fila in fuentes_existentes],
                mision["numero"] == 4,
            )
        except ValueError as error:
            raise HTTPException(
                status_code=422, detail=str(error)
            ) from error

        criterios = (
            cliente.table("criterios")
            .select(
                "id, reto_id, orden, descripcion, puntos_max, "
                "califica, clave"
            )
            .eq("reto_id", str(datos.reto_id))
            .order("orden")
            .execute()
            .data
            or []
        )
    except HTTPException:
        raise
    except Exception as error:
        raise traducir_error_base(error) from error

    try:
        insertadas = (
            cliente.table("respuestas")
            .insert(
                {
                    "brigada_id": brigada["id"],
                    "reto_id": str(datos.reto_id),
                    "contenido": contenido,
                    "estado": "pendiente",
                }
            )
            .execute()
            .data
            or []
        )
        if not insertadas:
            insertadas = (
                cliente.table("respuestas")
                .select(COLUMNAS_RESPUESTA)
                .eq("brigada_id", brigada["id"])
                .eq("reto_id", str(datos.reto_id))
                .order("version", desc=True)
                .limit(1)
                .execute()
                .data
                or []
            )
    except HTTPException:
        raise
    except Exception as error:
        raise traducir_error_base(
            error, "Ya hay un envío en proceso, intenta de nuevo"
        ) from error

    if not insertadas:
        raise HTTPException(
            status_code=500, detail="No se pudo guardar la respuesta"
        )

    respuesta = insertadas[0]
    criterios_por_id = {
        str(criterio["id"]): criterio for criterio in criterios
    }
    calificaciones: list[CalificacionSalida] = []
    estado_final = respuesta.get("estado") or "pendiente"
    es_vigente = False

    if es_autocorregible(criterios):
        try:
            items = autocorregir(
                reto["tipo_respuesta"], contenido, criterios
            )
            cliente.rpc(
                "calificar_respuesta",
                {
                    "p_respuesta": respuesta["id"],
                    "p_items": items,
                    "p_estado": "calificada",
                },
            ).execute()

            actualizadas = (
                cliente.table("respuestas")
                .select(COLUMNAS_RESPUESTA)
                .eq("id", respuesta["id"])
                .limit(1)
                .execute()
                .data
                or []
            )
            if actualizadas:
                respuesta = actualizadas[0]
            estado_final = respuesta.get("estado") or "calificada"
            es_vigente = estado_final == "calificada"

            filas_calificaciones = (
                cliente.table("calificaciones")
                .select(
                    "respuesta_id, criterio_id, puntos, "
                    "retroalimentacion"
                )
                .eq("respuesta_id", respuesta["id"])
                .execute()
                .data
                or []
            )
            calificaciones = _calificaciones_salida(
                filas_calificaciones, criterios_por_id
            )
        except Exception as error:
            try:
                cliente.table("respuestas").delete().eq(
                    "id", respuesta["id"]
                ).execute()
            except Exception:
                pass

            if isinstance(error, ValueError):
                raise HTTPException(
                    status_code=500,
                    detail=(
                        "No se pudo corregir automáticamente tu respuesta"
                    ),
                ) from error

            error_traducido = traducir_error_base(error)
            if error_traducido.status_code == 503:
                raise HTTPException(
                    status_code=503,
                    detail=(
                        "La base de datos no está disponible, "
                        "intenta de nuevo"
                    ),
                ) from error
            raise HTTPException(
                status_code=500,
                detail=(
                    "No se pudo corregir automáticamente tu respuesta"
                ),
            ) from error

    return _respuesta_salida(
        respuesta,
        reto,
        criterios,
        calificaciones,
        es_vigente,
    )


@router.get("/api/respuestas", response_model=RespuestasMisionSalida)
def listar_respuestas(
    mision: int = Query(...),
    brigada: dict = Depends(obtener_brigada),
):
    """Lista todas las versiones de la brigada para una mision."""
    try:
        cliente = get_db()

        misiones = (
            cliente.table("misiones")
            .select("id")
            .eq("id", mision)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not misiones:
            raise HTTPException(
                status_code=404, detail="La misión no existe"
            )

        retos = (
            cliente.table("retos")
            .select("id, orden")
            .eq("mision_id", mision)
            .order("orden")
            .execute()
            .data
            or []
        )
        ids_retos = [reto["id"] for reto in retos]

        respuestas = []
        calificaciones = []
        criterios = []
        vigentes = []

        if ids_retos:
            respuestas = (
                cliente.table("respuestas")
                .select(COLUMNAS_RESPUESTA)
                .eq("brigada_id", brigada["id"])
                .in_("reto_id", ids_retos)
                .order("version")
                .execute()
                .data
                or []
            )
            ids_respuestas = [
                respuesta["id"] for respuesta in respuestas
            ]

            if ids_respuestas:
                calificaciones = (
                    cliente.table("calificaciones")
                    .select(
                        "respuesta_id, criterio_id, puntos, "
                        "retroalimentacion"
                    )
                    .in_("respuesta_id", ids_respuestas)
                    .execute()
                    .data
                    or []
                )

            criterios = (
                cliente.table("criterios")
                .select(
                    "id, reto_id, descripcion, puntos_max, califica"
                )
                .in_("reto_id", ids_retos)
                .order("orden")
                .execute()
                .data
                or []
            )

            vigentes = (
                cliente.table("v_respuestas_vigentes")
                .select("id")
                .eq("brigada_id", brigada["id"])
                .in_("reto_id", ids_retos)
                .execute()
                .data
                or []
            )
    except HTTPException:
        raise
    except Exception as error:
        raise traducir_error_base(error) from error

    retos_por_id = {
        str(reto["id"]): reto for reto in retos
    }
    criterios_por_id = {
        str(criterio["id"]): criterio for criterio in criterios
    }
    criterios_por_reto: dict[str, list[dict]] = {}
    for criterio in criterios:
        criterios_por_reto.setdefault(
            str(criterio["reto_id"]), []
        ).append(criterio)

    calificaciones_por_respuesta: dict[str, list[dict]] = {}
    for calificacion in calificaciones:
        calificaciones_por_respuesta.setdefault(
            str(calificacion["respuesta_id"]), []
        ).append(calificacion)

    ids_vigentes = {str(fila["id"]) for fila in vigentes}

    salidas = []
    for respuesta in respuestas:
        reto = retos_por_id.get(str(respuesta["reto_id"]))
        if reto is None:
            continue
        criterios_reto = criterios_por_reto.get(
            str(respuesta["reto_id"]), []
        )
        calificaciones_respuesta = _calificaciones_salida(
            calificaciones_por_respuesta.get(
                str(respuesta["id"]), []
            ),
            criterios_por_id,
        )
        salidas.append(
            _respuesta_salida(
                respuesta,
                reto,
                criterios_reto,
                calificaciones_respuesta,
                str(respuesta["id"]) in ids_vigentes,
            )
        )

    salidas.sort(key=lambda salida: (salida.reto_orden, salida.version))

    return RespuestasMisionSalida(
        mision_id=mision, respuestas=salidas
    )
