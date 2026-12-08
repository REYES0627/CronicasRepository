"""Rutas publicas de brigadas."""

from fastapi import APIRouter, Depends

from app.schemas import IngresoSalida
from app.seguridad import obtener_brigada

router = APIRouter(tags=["Brigadas"])


@router.post("/api/ingreso", response_model=IngresoSalida)
def ingreso(brigada: dict = Depends(obtener_brigada)) -> IngresoSalida:
    """Devuelve el nombre y el codigo de la brigada autenticada."""
    return IngresoSalida(nombre=brigada["nombre"], codigo=brigada["codigo"])
