"""Rutas publicas del ranking y pantalla final de las brigadas."""

from fastapi import APIRouter, Depends, Header, HTTPException

from app.database import get_db, traducir_error_base
from app.schemas import (
    AvanceMision,
    FinalSalida,
    MisionFinal,
    MisionReforzar,
    RankingFila,
    RankingSalida,
)
from app.seguridad import obtener_brigada
from app.services.final import (
    MENSAJE_CIERRE,
    NOTA_NIVEL,
    mision_a_reforzar,
    textos_nivel,
)

router = APIRouter(tags=["Ranking"])


def _juego_cerrado(cliente) -> bool:
    """Indica si el juego esta cerrado leyendo su unica fila."""
    filas = (
        cliente.table("juego")
        .select("estado")
        .limit(1)
        .execute()
        .data
        or []
    )
    return bool(filas and filas[0].get("estado") == "cerrado")


@router.get("/api/ranking", response_model=RankingSalida)
def obtener_ranking(
    x_codigo_brigada: str | None = Header(
        default=None, alias="X-Codigo-Brigada"
    ),
):
    """Devuelve el ranking publico y marca la fila de la brigada propia."""
    try:
        cliente = get_db()
        juego_cerrado = _juego_cerrado(cliente)

        filas = (
            cliente.table("v_ranking")
            .select("brigada_id, nombre, total, nivel, posicion")
            .order("posicion")
            .order("nombre")
            .execute()
            .data
            or []
        )

        ids = [fila["brigada_id"] for fila in filas]
        avances = []
        if ids:
            avances = (
                cliente.table("v_puntaje_mision")
                .select("brigada_id, numero, porcentaje, sello")
                .in_("brigada_id", ids)
                .order("numero")
                .execute()
                .data
                or []
            )

        id_propia = None
        codigo = (x_codigo_brigada or "").strip().upper()
        if codigo:
            propias = (
                cliente.table("brigadas")
                .select("id")
                .eq("codigo", codigo)
                .eq("activa", True)
                .limit(1)
                .execute()
                .data
                or []
            )
            if propias:
                id_propia = propias[0]["id"]
    except Exception as error:
        raise traducir_error_base(error) from error

    avances_por_brigada: dict[str, list[AvanceMision]] = {}
    for avance in avances:
        avances_por_brigada.setdefault(
            avance["brigada_id"], []
        ).append(
            AvanceMision(
                numero=int(avance["numero"]),
                porcentaje=int(avance.get("porcentaje") or 0),
                sello=bool(avance.get("sello")),
            )
        )

    brigadas = []
    for fila in filas:
        avance = sorted(
            avances_por_brigada.get(fila["brigada_id"], []),
            key=lambda item: item.numero,
        )
        brigadas.append(
            RankingFila(
                posicion=int(fila["posicion"]),
                nombre=fila["nombre"],
                total=int(fila.get("total") or 0),
                nivel=fila["nivel"],
                es_mia=bool(
                    id_propia and fila["brigada_id"] == id_propia
                ),
                avance=avance,
            )
        )

    return RankingSalida(
        juego_cerrado=juego_cerrado,
        brigadas=brigadas,
    )


@router.get("/api/final", response_model=FinalSalida)
def obtener_final(brigada: dict = Depends(obtener_brigada)):
    """Devuelve la pantalla final de la brigada con el juego cerrado."""
    try:
        cliente = get_db()
        if not _juego_cerrado(cliente):
            raise HTTPException(
                status_code=403,
                detail="El juego aún no ha terminado",
            )

        ranking = (
            cliente.table("v_ranking")
            .select("nombre, total, nivel")
            .eq("brigada_id", brigada["id"])
            .limit(1)
            .execute()
            .data
            or []
        )
        if not ranking:
            raise HTTPException(
                status_code=404,
                detail="No hay resultados para esta brigada",
            )

        filas_misiones = (
            cliente.table("v_puntaje_mision")
            .select(
                "numero, titulo, puntos, puntaje_max, "
                "porcentaje, sello"
            )
            .eq("brigada_id", brigada["id"])
            .order("numero")
            .execute()
            .data
            or []
        )
    except HTTPException:
        raise
    except Exception as error:
        raise traducir_error_base(error) from error

    fila = ranking[0]
    misiones = [
        MisionFinal(
            numero=int(mision["numero"]),
            titulo=mision["titulo"],
            puntos=int(mision.get("puntos") or 0),
            puntaje_max=int(mision["puntaje_max"]),
            porcentaje=int(mision.get("porcentaje") or 0),
            sello=bool(mision.get("sello")),
        )
        for mision in filas_misiones
    ]
    textos = textos_nivel(fila["nivel"])
    reforzar = mision_a_reforzar(
        [mision.model_dump() for mision in misiones]
    )

    return FinalSalida(
        nombre=fila["nombre"],
        total=int(fila.get("total") or 0),
        nivel=fila["nivel"],
        titulo=textos["titulo"],
        mensaje=textos["mensaje"],
        sombra_estado=textos["sombra_estado"],
        sombra_texto=textos["sombra_texto"],
        misiones=misiones,
        mision_a_reforzar=(
            MisionReforzar(**reforzar) if reforzar else None
        ),
        mensaje_cierre=MENSAJE_CIERRE,
        nota_nivel=NOTA_NIVEL,
    )
