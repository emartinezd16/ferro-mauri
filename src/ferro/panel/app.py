"""Panel local de Ferro Mauri. Uso: uvicorn ferro.panel.app:app"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ferro.panel import reglas

app = FastAPI(title="Panel Ferro Mauri")
ESTATICOS = Path(__file__).parent / "static"


class Palabra(BaseModel):
    texto: str
    variantes: bool = False
    motivo: str = ""


class Avanzada(BaseModel):
    motivo: str
    patron: str


class ListaPalabras(BaseModel):
    palabras: list[Palabra]
    avanzado: list[Avanzada] | None = None


def _como_dicts(cuerpo: ListaPalabras) -> tuple[list[dict], list[dict] | None]:
    avanzado = None if cuerpo.avanzado is None else [a.model_dump() for a in cuerpo.avanzado]
    return [p.model_dump() for p in cuerpo.palabras], avanzado


@app.get("/")
def inicio() -> FileResponse:
    return FileResponse(ESTATICOS / "index.html")


@app.get("/api/palabras")
def obtener_palabras() -> dict:
    return reglas.leer()


@app.post("/api/compilar")
def compilar_palabras(cuerpo: ListaPalabras) -> dict:
    palabras, avanzado = _como_dicts(cuerpo)
    if avanzado is None:
        avanzado = reglas.leer()["avanzado"]
    return {"reglas": reglas.compilar(palabras, avanzado)}


@app.put("/api/palabras")
def guardar_palabras(cuerpo: ListaPalabras) -> dict:
    palabras, avanzado = _como_dicts(cuerpo)
    try:
        marca = reglas.guardar(palabras, avanzado)
    except reglas.ReglaInvalida as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return {"guardadas": len(palabras), "backup": marca}
