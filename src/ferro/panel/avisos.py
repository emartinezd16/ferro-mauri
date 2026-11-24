"""Avisos: a quién se notifica por correo y Telegram. Fuente: config/avisos.json."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

CORREO = re.compile(r"^[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+$")
CHAT = re.compile(r"^-?\d{5,20}$")
TELEGRAM_HABILITADO = False
VACIO = {"correo": {"activo": False, "destinatarios": []}, "telegram": {"activo": False, "chats": []}}


class AvisosInvalidos(ValueError):
    pass


def ruta() -> Path:
    return Path(os.environ.get("CONFIG_DIR", "config")) / "avisos.json"


def leer() -> dict:
    if not ruta().exists():
        return json.loads(json.dumps(VACIO))
    crudo = json.loads(ruta().read_text(encoding="utf-8"))
    return {
        "telegram_disponible": TELEGRAM_HABILITADO,
        "correo": {"activo": bool(crudo.get("correo", {}).get("activo")), "destinatarios": [str(x) for x in crudo.get("correo", {}).get("destinatarios", [])]},
        "telegram": {
            "activo": bool(crudo.get("telegram", {}).get("activo")),
            "chats": [{"id": str(c.get("id", "")), "nombre": str(c.get("nombre", ""))} for c in crudo.get("telegram", {}).get("chats", [])],
        },
    }


def validar(cuerpo: dict) -> dict:
    correos, vistos = [], set()
    for c in cuerpo["correo"]["destinatarios"]:
        c = c.strip()
        if not c:
            continue
        if not CORREO.match(c):
            raise AvisosInvalidos(f"«{c}» no parece un correo válido.")
        if c.lower() in vistos:
            raise AvisosInvalidos(f"«{c}» está repetido.")
        vistos.add(c.lower())
        correos.append(c)
    chats, ids = [], set()
    for ch in cuerpo["telegram"]["chats"]:
        i, nombre = ch["id"].strip(), ch.get("nombre", "").strip()[:60]
        if not i:
            continue
        if not CHAT.match(i):
            raise AvisosInvalidos(f"«{i}» no es un ID de chat válido: son solo números (los grupos empiezan con -).")
        if i in ids:
            raise AvisosInvalidos(f"El chat {i} está repetido.")
        ids.add(i)
        chats.append({"id": i, "nombre": nombre})
    if cuerpo["correo"]["activo"] and not correos:
        raise AvisosInvalidos("Activaste el correo pero no cargaste ningún destinatario.")
    if TELEGRAM_HABILITADO and cuerpo["telegram"]["activo"] and not chats:
        raise AvisosInvalidos("Activaste Telegram pero no cargaste ningún chat.")
    return {"correo": {"activo": bool(cuerpo["correo"]["activo"]), "destinatarios": correos}, "telegram": {"activo": bool(cuerpo["telegram"]["activo"]) and TELEGRAM_HABILITADO, "chats": chats}}


def guardar(cuerpo: dict) -> dict:
    limpio = validar(cuerpo)
    destino = ruta()
    tmp = destino.with_name(destino.name + ".tmp")
    tmp.write_text(json.dumps(limpio, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(destino)
    return limpio
