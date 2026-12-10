"""Punto de entrada de la aplicacion Crónicas de Resistencia."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.routers import brigadas, docente, misiones, ranking, respuestas

_POLITICA_CONTENIDO = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; "
    "base-uri 'self'; form-action 'self'"
)

_configuracion = get_settings()

if _configuracion.docs_activas:
    app = FastAPI(title="Crónicas de Resistencia")
else:
    app = FastAPI(
        title="Crónicas de Resistencia",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )


@app.middleware("http")
async def cabeceras_seguridad(request: Request, call_next):
    """Agrega cabeceras de seguridad a todas las respuestas."""
    respuesta = await call_next(request)

    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["X-Frame-Options"] = "DENY"
    respuesta.headers["Referrer-Policy"] = "no-referrer"

    # La pagina /docs carga recursos de un CDN, incompatible con esta politica.
    if not _configuracion.docs_activas:
        respuesta.headers["Content-Security-Policy"] = _POLITICA_CONTENIDO

    if request.url.path.startswith("/api"):
        respuesta.headers["Cache-Control"] = "no-store"

    return respuesta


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
