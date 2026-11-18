"""Panel local de Ferro Mauri. Uso: uvicorn ferro.panel.app:app"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ferro.panel import reglas

app = FastAPI(title="Panel Ferro Mauri")
ESTATICOS = Path(__file__).parent / "static"


class Tema(BaseModel):
    nombre: str
    explicacion: str = ""
    palabras: list[str] = []
    avanzado: list[str] = []


class ListaTemas(BaseModel):
    temas: list[Tema]


def _como_dicts(cuerpo: ListaTemas) -> list[dict]:
    return [t.model_dump() for t in cuerpo.temas]


@app.get("/")
def inicio() -> FileResponse:
    return FileResponse(ESTATICOS / "index.html")


@app.get("/api/temas")
def obtener_temas() -> dict:
    return {"temas": reglas.leer()}


@app.post("/api/compilar")
def compilar_temas(cuerpo: ListaTemas) -> dict:
    return {"reglas": reglas.compilar(_como_dicts(cuerpo))}


@app.put("/api/temas")
def guardar_temas(cuerpo: ListaTemas) -> dict:
    temas = _como_dicts(cuerpo)
    try:
        marca = reglas.guardar(temas)
    except reglas.ReglaInvalida as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return {"guardados": len(temas), "backup": marca}
