"""Búsquedas frecuentes que tocan términos sensibles y todavía no están prohibidos."""

from __future__ import annotations

import csv
import json
import os
import re
import unicodedata
from pathlib import Path

from ferro.panel import reglas


def _plano(texto: str) -> str:
    base = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in base if unicodedata.category(c) != "Mn")


def ruta_csv() -> Path:
    return Path(os.environ.get("DATA_DIR", "data")) / "search_console_consultas_28d.csv"


def _terminos() -> list[str]:
    ruta = Path(os.environ.get("CONFIG_DIR", "config")) / "terminos_sensibles.json"
    return json.loads(ruta.read_text(encoding="utf-8"))["terminos"] if ruta.exists() else []


def _cubierto(raiz: str, palabras: list[dict]) -> bool:
    prueba = f"{raiz}os"
    for r in reglas.compilar(palabras, []):
        patron = r["patron"]
        exacto = patron[1:] if patron.startswith("~") else rf"(?<!\w)(?:{patron})(?!\w)"
        if re.search(exacto, prueba, re.I):
            return True
    return False


def sugerir(palabras: list[dict], limite: int = 6) -> dict:
    ruta = ruta_csv()
    if not ruta.exists():
        return {"hay_datos": False, "items": []}
    filas = []
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        for fila in csv.DictReader(f):
            try:
                filas.append((fila["Query"], int(float(fila["Impressions"]))))
            except (KeyError, ValueError):
                continue
    items = []
    for raiz in _terminos():
        coinciden = [(q, n) for q, n in filas if _plano(raiz) in _plano(q)]
        if not coinciden:
            continue
        mejor = max(coinciden, key=lambda x: x[1])
        items.append({"raiz": raiz, "consulta": mejor[0], "impresiones": mejor[1], "total": sum(n for _, n in coinciden), "cubierta": _cubierto(raiz, palabras)})
    items.sort(key=lambda i: (i["cubierta"], -i["impresiones"]))
    return {"hay_datos": True, "items": items[:limite]}
