"""Panel local de Ferro Mauri. Uso: uvicorn ferro.panel.app:app"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

from ferro.panel import datos, reglas

app = FastAPI(title="Panel Ferro Mauri")
ESTATICOS = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")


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


PAGINAS = {"/": "index.html", "/ejecutar": "ejecutar.html", "/historial": "historial.html", "/borrador": "borrador.html"}


def _pagina(nombre: str):
    def vista() -> FileResponse:
        return FileResponse(ESTATICOS / nombre)

    return vista


for _ruta, _archivo in PAGINAS.items():
    app.add_api_route(_ruta, _pagina(_archivo), methods=["GET"], include_in_schema=False)


class Ejecucion(BaseModel):
    accion: str
    categoria: str = ""
    tema_id: str = ""
    intento: int = 1


def _traer() -> dict:
    try:
        return datos.traer_datos()
    except datos.N8nNoDisponible as e:
        raise HTTPException(status_code=502, detail=str(e)) from e


@app.get("/api/ciclos")
def obtener_ciclos() -> dict:
    return {"ciclos": datos.listar_ciclos(_traer())}


@app.get("/api/ciclos/{ciclo_id}")
def obtener_ciclo(ciclo_id: str) -> dict:
    detalle = datos.detalle_ciclo(_traer(), ciclo_id)
    if not detalle:
        raise HTTPException(status_code=404, detail="No existe ese ciclo.")
    return detalle


@app.get("/api/ciclos/{ciclo_id}/borrador")
def obtener_borrador(ciclo_id: str) -> dict:
    borrador = datos.borrador_de_ciclo(_traer(), ciclo_id)
    if not borrador:
        raise HTTPException(status_code=404, detail="Ese ciclo no dejó un borrador.")
    return borrador


@app.get("/api/opciones")
def obtener_opciones() -> dict:
    return datos.opciones(_traer())


@app.post("/api/ejecutar", status_code=202)
def ejecutar(cuerpo: Ejecucion) -> dict:
    try:
        return datos.ejecutar(cuerpo.accion, cuerpo.categoria, cuerpo.tema_id, cuerpo.intento)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    except datos.N8nNoDisponible as e:
        raise HTTPException(status_code=502, detail=str(e)) from e


class Feedback(BaseModel):
    borrador_id: str = Field(min_length=1)
    veredicto: Literal["aprobado", "cambios_menores", "cambios_mayores", "rechazado"]
    motivo: str = Field(default="", max_length=1000)
    quien: str = Field(default="dueño", max_length=60)

    @model_validator(mode="after")
    def _motivo_requerido(self) -> "Feedback":
        if self.veredicto != "aprobado" and not self.motivo.strip():
            raise ValueError("El motivo es obligatorio si el veredicto no es aprobado.")
        return self


@app.post("/api/feedback", status_code=201)
def guardar_feedback(cuerpo: Feedback) -> dict:
    try:
        datos.enviar_feedback(cuerpo.borrador_id.strip(), cuerpo.veredicto, cuerpo.motivo.strip(), cuerpo.quien.strip() or "dueño")
    except datos.N8nNoDisponible as e:
        raise HTTPException(status_code=502, detail=str(e)) from e
    return {"ok": True}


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
