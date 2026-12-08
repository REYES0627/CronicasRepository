"""Rutas de misiones para las brigadas."""

import json

from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db, traducir_error_base
from app.schemas import (
    CriterioPublico,
    EvidenciaDisponible,
    FuentePublica,
    MisionDetalle,
    MisionResumen,
    MisionesSalida,
    RetoPublico,
)
from app.seguridad import obtener_brigada
from app.services.misiones import calcular_estado_mision, mezclar_estable

router = APIRouter(tags=["Misiones"])

COLUMNAS_FUENTE = (
    "id,codigo,tipo,titulo,autor,fecha,lugar,contenido,"
    "imagen_url,referencia,licencia"
)


def _ultimas_por_reto(respuestas: list[dict]) -> dict[str, str]:
    """Devuelve el estado de la ultima version de cada reto."""
    ultimas: dict[str, tuple[int, str]] = {}
    for respuesta in respuestas:
        reto_id = respuesta["reto_id"]
        version = respuesta.get("version") or 0
        anterior = ultimas.get(reto_id)
        if anterior is None or version > anterior[0]:
            ultimas[reto_id] = (version, respuesta.get("estado"))
    return {reto_id: estado for reto_id, (_, estado) in ultimas.items()}


def _opciones_publicas(tipo: str, opciones, semilla: str):
    """Mezcla las opciones de los retos orden y lugar."""
    if tipo not in ("orden", "lugar"):
        return None
    if isinstance(opciones, str):
        try:
            opciones = json.loads(opciones)
        except ValueError:
            return None
    if not isinstance(opciones, list):
        return None
    return mezclar_estable(opciones, semilla)


@router.get("/api/misiones", response_model=MisionesSalida)
def listar_misiones(brigada: dict = Depends(obtener_brigada)):
    """Lista las 4 misiones con el avance de la brigada."""
    try:
        cliente = get_db()
        misiones = (
            cliente.table("misiones")
            .select("id, numero, titulo, capacidad, puntaje_max, activa")
            .order("numero")
            .execute()
            .data
            or []
        )
        retos = (
            cliente.table("retos")
            .select("id, mision_id")
            .execute()
            .data
            or []
        )
        respuestas = (
            cliente.table("respuestas")
            .select("reto_id, version, estado")
            .eq("brigada_id", brigada["id"])
            .execute()
            .data
            or []
        )
        puntajes = (
            cliente.table("v_puntaje_mision")
            .select("mision_id, puntos, porcentaje, sello")
            .eq("brigada_id", brigada["id"])
            .execute()
            .data
            or []
        )
        juego = (
            cliente.table("juego")
            .select("estado")
            .limit(1)
            .execute()
            .data
            or []
        )
    except Exception as error:
        raise traducir_error_base(error) from error

    retos_por_mision: dict[int, list[str]] = {}
    for reto in retos:
        retos_por_mision.setdefault(reto["mision_id"], []).append(reto["id"])

    ultimas = _ultimas_por_reto(respuestas)
    puntajes_por_mision = {
        fila["mision_id"]: fila for fila in puntajes
    }

    resumenes = []
    for mision in misiones:
        ids_retos = retos_por_mision.get(mision["id"], [])
        estados = [
            ultimas[reto_id]
            for reto_id in ids_retos
            if reto_id in ultimas
        ]
        puntaje = puntajes_por_mision.get(mision["id"], {})

        resumenes.append(
            MisionResumen(
                id=mision["id"],
                numero=mision["numero"],
                titulo=mision["titulo"],
                capacidad=mision["capacidad"],
                puntaje_max=mision["puntaje_max"],
                activa=mision["activa"],
                estado=calcular_estado_mision(
                    mision["activa"], len(ids_retos), estados
                ),
                retos_total=len(ids_retos),
                retos_enviados=len(estados),
                retos_calificados=sum(
                    1 for estado in estados if estado == "calificada"
                ),
                retos_por_corregir=sum(
                    1 for estado in estados if estado == "por_corregir"
                ),
                puntos=int(puntaje.get("puntos") or 0),
                porcentaje=int(puntaje.get("porcentaje") or 0),
                sello=bool(puntaje.get("sello", False)),
            )
        )

    return MisionesSalida(
        juego_cerrado=bool(
            juego and juego[0].get("estado") == "cerrado"
        ),
        misiones=resumenes,
    )


@router.get("/api/misiones/{mision_id}", response_model=MisionDetalle)
def detalle_mision(
    mision_id: int,
    brigada: dict = Depends(obtener_brigada),
):
    """Devuelve una mision activa sin datos internos de correccion."""
    try:
        cliente = get_db()
        misiones = (
            cliente.table("misiones")
            .select(
                "id, numero, titulo, capacidad, puntaje_max, "
                "mensaje_sombra, activa"
            )
            .eq("id", mision_id)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not misiones:
            raise HTTPException(
                status_code=404, detail="La misión no existe"
            )

        mision = misiones[0]
        if not mision.get("activa", False):
            raise HTTPException(
                status_code=403,
                detail="Esta misión aún no está activa",
            )

        fuentes = (
            cliente.table("fuentes")
            .select(COLUMNAS_FUENTE)
            .eq("mision_id", mision_id)
            .order("codigo")
            .execute()
            .data
            or []
        )
        if mision["numero"] == 2:
            fuentes = mezclar_estable(
                fuentes,
                f"{brigada['id']}:fuentes:{mision_id}",
            )

        retos = (
            cliente.table("retos")
            .select(
                "id, orden, enunciado, tipo_respuesta, opciones, fuente_id"
            )
            .eq("mision_id", mision_id)
            .order("orden")
            .execute()
            .data
            or []
        )

        ids_retos = [reto["id"] for reto in retos]
        criterios = []
        if ids_retos:
            criterios = (
                cliente.table("criterios")
                .select(
                    "id, reto_id, orden, descripcion, puntos_max, califica"
                )
                .in_("reto_id", ids_retos)
                .order("reto_id")
                .order("orden")
                .execute()
                .data
                or []
            )

        evidencias = []
        if mision["numero"] == 4:
            misiones_activas = (
                cliente.table("misiones")
                .select("id")
                .eq("activa", True)
                .neq("id", mision_id)
                .execute()
                .data
                or []
            )
            ids_activas = [fila["id"] for fila in misiones_activas]
            if ids_activas:
                filas_evidencias = (
                    cliente.table("fuentes")
                    .select("codigo, titulo")
                    .in_("mision_id", ids_activas)
                    .order("codigo")
                    .execute()
                    .data
                    or []
                )
                evidencias = [
                    EvidenciaDisponible(
                        codigo=fila["codigo"],
                        titulo=fila["titulo"],
                    )
                    for fila in filas_evidencias
                ]
    except HTTPException:
        raise
    except Exception as error:
        raise traducir_error_base(error) from error

    fuentes_por_id = {fuente["id"]: fuente for fuente in fuentes}
    fuentes_publicas = [
        FuentePublica(
            codigo=fuente["codigo"],
            tipo=fuente["tipo"],
            titulo=fuente["titulo"],
            autor=fuente.get("autor"),
            fecha=fuente.get("fecha"),
            lugar=fuente.get("lugar"),
            contenido=fuente.get("contenido"),
            imagen_url=fuente.get("imagen_url"),
            referencia=fuente.get("referencia"),
            licencia=fuente.get("licencia"),
        )
        for fuente in fuentes
    ]

    criterios_por_reto: dict[str, list[CriterioPublico]] = {}
    for criterio in criterios:
        criterios_por_reto.setdefault(criterio["reto_id"], []).append(
            CriterioPublico(
                id=criterio["id"],
                descripcion=criterio["descripcion"],
                puntos_max=criterio["puntos_max"],
                califica=criterio["califica"],
            )
        )

    retos_publicos = []
    for reto in retos:
        fuente = fuentes_por_id.get(reto.get("fuente_id"))
        retos_publicos.append(
            RetoPublico(
                id=reto["id"],
                orden=reto["orden"],
                enunciado=reto["enunciado"],
                tipo_respuesta=reto["tipo_respuesta"],
                fuente_codigo=fuente["codigo"] if fuente else None,
                opciones=_opciones_publicas(
                    reto["tipo_respuesta"],
                    reto.get("opciones"),
                    f"{brigada['id']}:{reto['id']}",
                ),
                criterios=criterios_por_reto.get(reto["id"], []),
            )
        )

    return MisionDetalle(
        id=mision["id"],
        numero=mision["numero"],
        titulo=mision["titulo"],
        capacidad=mision["capacidad"],
        puntaje_max=mision["puntaje_max"],
        mensaje_sombra=mision.get("mensaje_sombra"),
        fuentes=fuentes_publicas,
        retos=retos_publicos,
        evidencias_disponibles=evidencias,
    )
