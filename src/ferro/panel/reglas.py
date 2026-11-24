"""Reglas de Revisión: fuente editable en config/reglas.json y archivo generado prompts/prohibidas.md.

reglas.json: {"palabras": [{texto, variantes, motivo}], "avanzado": [{motivo, patron}]}.
El motivo no se muestra en el panel: es la etiqueta que aparece en los rechazos."""

from __future__ import annotations

import json
import os
import re
import shutil
import unicodedata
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


MOTIVO_NUEVO = "Palabra prohibida"


def leer(ruta: Path | None = None) -> dict:
    datos = json.loads((ruta or ruta_json()).read_text(encoding="utf-8"))
    return {
        "palabras": [
            {"texto": p["texto"], "variantes": bool(p.get("variantes")), "motivo": p.get("motivo") or MOTIVO_NUEVO}
            for p in datos["palabras"]
        ],
        "avanzado": [{"motivo": a["motivo"], "patron": a["patron"]} for a in datos.get("avanzado", [])],
    }


def _escapar(ch: str) -> str:
    return "\\" + ch if ch in "\\^$.*+?()[]{}|/" else ch


def palabra_a_regex(palabra: str, variantes: bool = False) -> str:
    """Convierte una palabra o frase en regex: tolera tildes y mayúsculas; con variantes cubre sus terminaciones."""
    p = palabra.strip()
    comodin = variantes or p.endswith("*")
    p = p.rstrip("*")
    if comodin and len(p) > 4 and p.lower().endswith("s") and " " not in p:
        p = p[:-1]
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


def raiz(texto: str, variantes: bool) -> str:
    """Parte fija que se muestra en pantalla: sin la «s» final cuando cubre variantes."""
    p = texto.strip().rstrip("*").strip()
    return p[:-1] if variantes and len(p) > 4 and p.lower().endswith("s") and " " not in p else p


def clave(texto: str) -> str:
    """Forma comparable de una palabra: minúsculas, sin tildes ni espacios repetidos."""
    base = unicodedata.normalize("NFD", texto.strip().rstrip("*").lower())
    return " ".join("".join(c for c in base if unicodedata.category(c) != "Mn").split())


def validar(palabras: list[dict], avanzado: list[dict]) -> None:
    if not palabras and not avanzado:
        raise ReglaInvalida("Tiene que haber al menos una palabra.")
    vistas: set[str] = set()
    for p in palabras:
        texto = p["texto"].strip()
        if not texto.rstrip("*").strip():
            raise ReglaInvalida("Hay una palabra vacía.")
        if "\n" in texto or len(texto) > 80:
            raise ReglaInvalida(f"«{texto[:30]}» es demasiado larga o tiene saltos de línea.")
        k = clave(texto)
        if k in vistas:
            raise ReglaInvalida(f"«{texto}» está repetida.")
        vistas.add(k)
        motivo = p.get("motivo", "")
        if "|" in motivo or "\n" in motivo:
            raise ReglaInvalida(f"El motivo «{motivo[:30]}» no puede tener '|' ni saltos de línea.")
    for a in avanzado:
        if not a["patron"].strip().lstrip("~").strip() or "\n" in a["patron"]:
            raise ReglaInvalida("Hay una regla avanzada vacía o con saltos de línea.")
        if not a["motivo"].strip() or "|" in a["motivo"] or "\n" in a["motivo"]:
            raise ReglaInvalida("Hay una regla avanzada con motivo inválido.")


def compilar(palabras: list[dict], avanzado: list[dict]) -> list[dict[str, str]]:
    """Lista plana de reglas {tema, patron} en el formato que lee Revisión, agrupadas por motivo."""
    orden: list[str] = []
    for m in [(p.get("motivo") or MOTIVO_NUEVO).strip() for p in palabras] + [a["motivo"].strip() for a in avanzado]:
        if m not in orden:
            orden.append(m)
    reglas = []
    for motivo in orden:
        propias = [p for p in palabras if (p.get("motivo") or MOTIVO_NUEVO).strip() == motivo]
        letras = [p for p in propias if any(c.isalnum() for c in p["texto"])]
        simbolos = [p for p in propias if p not in letras]
        if letras:
            reglas.append({"tema": motivo, "patron": "|".join(palabra_a_regex(p["texto"], p["variantes"]) for p in letras)})
        if simbolos:
            reglas.append({"tema": motivo, "patron": "~" + "|".join(palabra_a_regex(p["texto"], p["variantes"]) for p in simbolos)})
        reglas.extend({"tema": motivo, "patron": a["patron"].strip()} for a in avanzado if a["motivo"].strip() == motivo)
    return reglas


def _escribir(ruta: Path, texto: str) -> None:
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_text(texto, encoding="utf-8")
    tmp.replace(ruta)


def guardar(palabras: list[dict], avanzado: list[dict] | None = None) -> str:
    """Valida, respalda lo actual y escribe reglas.json y prohibidas.md. Sin `avanzado` conserva las reglas avanzadas actuales."""
    if avanzado is None:
        avanzado = leer()["avanzado"] if ruta_json().exists() else []
    validar(palabras, avanzado)
    palabras = [
        {
            "texto": p["texto"].strip().rstrip("*").strip(),
            "variantes": bool(p.get("variantes")) or p["texto"].strip().endswith("*"),
            "motivo": (p.get("motivo") or MOTIVO_NUEVO).strip(),
        }
        for p in palabras
    ]
    avanzado = [{"motivo": a["motivo"].strip(), "patron": a["patron"].strip()} for a in avanzado]
    marca = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backups = ruta_backups()
    backups.mkdir(parents=True, exist_ok=True)
    for ruta, prefijo in ((ruta_json(), "reglas"), (ruta_prohibidas(), "prohibidas")):
        if ruta.exists():
            shutil.copy2(ruta, backups / f"{prefijo}-{marca}{ruta.suffix}")
    _escribir(ruta_json(), json.dumps({"palabras": palabras, "avanzado": avanzado}, ensure_ascii=False, indent=2) + "\n")
    lineas = "".join(f"{r['tema']} | {r['patron']}\n" for r in compilar(palabras, avanzado))
    _escribir(ruta_prohibidas(), CABECERA + lineas)
    return marca
