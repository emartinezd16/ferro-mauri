"""Reglas de Revisión: fuente editable en config/reglas.json y archivo generado prompts/prohibidas.md."""

from __future__ import annotations

import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

CABECERA = (
    "# ARCHIVO GENERADO por el panel desde config/reglas.json: no editar a mano.\n"
    "# Formato, una línea por regla: etiqueta | patrón\n"
    "# El patrón es una expresión regular, sin distinguir mayúsculas, y debe coincidir con la palabra completa.\n"
    "# Un patrón que empiece con ~ no exige límites de palabra (para símbolos como €).\n"
)
VOCALES = {"a": "aá", "á": "aá", "e": "eé", "é": "eé", "i": "ií", "í": "ií", "o": "oó", "ó": "oó", "u": "uúü", "ú": "uúü", "ü": "uúü"}


class ReglaInvalida(ValueError):
    pass


def ruta_json() -> Path:
    return Path(os.environ.get("CONFIG_DIR", "config")) / "reglas.json"


def ruta_prohibidas() -> Path:
    return Path(os.environ.get("PROMPTS_DIR", "prompts")) / "prohibidas.md"


def ruta_backups() -> Path:
    return Path(os.environ.get("DATA_DIR", "data")) / "backups"


def leer(ruta: Path | None = None) -> list[dict]:
    datos = json.loads((ruta or ruta_json()).read_text(encoding="utf-8"))
    return [
        {
            "nombre": t["nombre"],
            "explicacion": t.get("explicacion", ""),
            "palabras": list(t.get("palabras", [])),
            "avanzado": list(t.get("avanzado", [])),
        }
        for t in datos["temas"]
    ]


def _escapar(ch: str) -> str:
    return "\\" + ch if ch in "\\^$.*+?()[]{}|/" else ch


def palabra_a_regex(palabra: str) -> str:
    """Convierte una palabra o frase en regex: tolera tildes y mayúsculas; '*' final cubre variantes."""
    p = palabra.strip()
    comodin = p.endswith("*")
    p = p.rstrip("*")
    partes: list[str] = []
    for ch in p.lower():
        if ch.isspace():
            if not partes or partes[-1] != r"\s+":
                partes.append(r"\s+")
        elif ch in VOCALES:
            partes.append(f"[{VOCALES[ch]}]")
        else:
            partes.append(_escapar(ch))
    return "".join(partes) + (r"\w*" if comodin else "")


def validar(temas: list[dict]) -> None:
    if not temas:
        raise ReglaInvalida("Tiene que haber al menos un tema.")
    vistos: set[str] = set()
    for t in temas:
        nombre = t["nombre"].strip()
        if not nombre:
            raise ReglaInvalida("Todos los temas necesitan un nombre.")
        if "|" in nombre or "\n" in nombre:
            raise ReglaInvalida(f"El nombre «{nombre}» no puede tener '|' ni saltos de línea.")
        if nombre.lower() in vistos:
            raise ReglaInvalida(f"Hay dos temas con el nombre «{nombre}».")
        vistos.add(nombre.lower())
        for p in t["palabras"]:
            if not p.strip().rstrip("*").strip():
                raise ReglaInvalida(f"«{nombre}»: hay una palabra vacía.")
            if "\n" in p or len(p) > 80:
                raise ReglaInvalida(f"«{nombre}»: «{p[:30]}» es demasiado larga o tiene saltos de línea.")
        for a in t["avanzado"]:
            if not a.strip().lstrip("~").strip() or "\n" in a:
                raise ReglaInvalida(f"«{nombre}»: hay una regla avanzada vacía o con saltos de línea.")
        if not t["palabras"] and not t["avanzado"]:
            raise ReglaInvalida(f"«{nombre}» no tiene palabras ni reglas avanzadas.")


def compilar(temas: list[dict]) -> list[dict[str, str]]:
    """Lista plana de reglas {tema, patron} en el formato que lee Revisión."""
    reglas = []
    for t in temas:
        nombre = t["nombre"].strip()
        simbolos = [p for p in t["palabras"] if not any(c.isalnum() for c in p)]
        letras = [p for p in t["palabras"] if p not in simbolos]
        if letras:
            reglas.append({"tema": nombre, "patron": "|".join(palabra_a_regex(p) for p in letras)})
        if simbolos:
            reglas.append({"tema": nombre, "patron": "~" + "|".join(palabra_a_regex(p) for p in simbolos)})
        reglas.extend({"tema": nombre, "patron": a.strip()} for a in t["avanzado"])
    return reglas


def _escribir(ruta: Path, texto: str) -> None:
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_text(texto, encoding="utf-8")
    tmp.replace(ruta)


def guardar(temas: list[dict]) -> str:
    """Valida, respalda lo actual y escribe reglas.json y prohibidas.md. Devuelve la marca del backup."""
    validar(temas)
    temas = [
        {
            "nombre": t["nombre"].strip(),
            "explicacion": t.get("explicacion", "").strip(),
            "palabras": [p.strip() for p in t["palabras"]],
            "avanzado": [a.strip() for a in t["avanzado"]],
        }
        for t in temas
    ]
    marca = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backups = ruta_backups()
    backups.mkdir(parents=True, exist_ok=True)
    for ruta, prefijo in ((ruta_json(), "reglas"), (ruta_prohibidas(), "prohibidas")):
        if ruta.exists():
            shutil.copy2(ruta, backups / f"{prefijo}-{marca}{ruta.suffix}")
    _escribir(ruta_json(), json.dumps({"temas": temas}, ensure_ascii=False, indent=2) + "\n")
    lineas = "".join(f"{r['tema']} | {r['patron']}\n" for r in compilar(temas))
    _escribir(ruta_prohibidas(), CABECERA + lineas)
    return marca
