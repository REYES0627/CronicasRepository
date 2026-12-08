"""Punto de entrada de la aplicacion Crónicas de Resistencia."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routers import brigadas, docente, misiones, ranking, respuestas

app = FastAPI(title="Crónicas de Resistencia")


@app.get("/api/salud")
def salud():
    return {"estado": "ok"}


app.include_router(brigadas.router)
app.include_router(misiones.router)
app.include_router(respuestas.router)
app.include_router(docente.router)
app.include_router(ranking.router)


DIRECTORIO_ESTATICO = Path(__file__).resolve().parent.parent / "static"

# El montaje va al final para no tapar las rutas /api.
app.mount(
    "/",
    StaticFiles(directory=str(DIRECTORIO_ESTATICO), html=True),
    name="static",
)
