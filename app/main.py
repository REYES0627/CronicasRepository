
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Crónicas de Resistencia")


@app.get("/api/salud")
def salud():
    return {"estado": "ok"}


app.mount("/", StaticFiles(directory="static", html=True), name="static")
