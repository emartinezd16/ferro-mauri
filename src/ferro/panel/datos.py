"""Datos del panel: lee y ejecuta contra la API de n8n y los prepara para las pantallas."""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
RESULTADOS = {
    "ok": "Aprobado",
    "revision_humana": "Revisión humana",
    "error": "Error",
    "descartado": "Descartado",
    "sin_tema": "Sin tema",
}
ACCIONES = {"ciclo", "research", "redaccion", "revision"}


class N8nNoDisponible(RuntimeError):
    pass


def _base() -> str:
    return os.environ.get("N8N_URL", "http://n8n:5678").rstrip("/")


def _pedir(metodo: str, ruta: str, cuerpo: dict | None = None, espera: int = 60) -> dict:
    datos = None if cuerpo is None else json.dumps(cuerpo).encode()
    cabeceras = {"Content-Type": "application/json"}
    if os.environ.get("PANEL_TOKEN"):
        cabeceras["X-Panel-Token"] = os.environ["PANEL_TOKEN"]
    req = urllib.request.Request(f"{_base()}{ruta}", data=datos, method=metodo, headers=cabeceras)
    try:
        with urllib.request.urlopen(req, timeout=espera) as r:
            return json.loads(r.read() or b"{}")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
        raise N8nNoDisponible(f"No se pudo hablar con n8n: {e}") from e


_cache: dict = {"hasta": 0.0, "datos": None}
VIGENCIA_S = 15


def traer_datos() -> dict:
    """Lee las hojas vía n8n; reutiliza el resultado unos segundos porque cada lectura tarda ~2 s."""
    if _cache["datos"] is None or time.monotonic() > _cache["hasta"]:
        crudos = _pedir("GET", "/webhook/panel-datos")
        if not isinstance(crudos.get("feedback"), list):
            crudos["feedback"] = []
        _cache["datos"] = crudos
        _cache["hasta"] = time.monotonic() + VIGENCIA_S
    return _cache["datos"]


def enviar_feedback(borrador_id: str, veredicto: str, motivo: str, quien: str) -> dict:
    _cache["datos"] = None
    return _pedir("POST", "/webhook/panel-feedback", {"borrador_id": borrador_id, "veredicto": veredicto, "motivo": motivo, "quien": quien})


def _feedback_de(datos: dict, borrador_id: str) -> list[dict]:
    """Feedback previo del borrador, del más reciente al más antiguo."""
    propios = [f for f in (datos.get("feedback") or []) if str(f.get("borrador_id")) == borrador_id]
    salida = [
        {"veredicto": str(f.get("veredicto") or ""), "motivo": str(f.get("motivo") or ""), "quien": str(f.get("quien") or ""), "fecha": str(f.get("fecha") or ""), "fecha_texto": fecha_texto(f.get("fecha"))}
        for f in propios
    ]
    return sorted(salida, key=lambda f: f["fecha"], reverse=True)


def ejecutar(accion: str, categoria: str = "", tema_id: str = "", intento: int = 1) -> dict:
    if accion not in ACCIONES:
        raise ValueError(f"Acción desconocida: {accion}")
    _cache["datos"] = None
    return _pedir("POST", "/webhook/panel-ejecutar", {"accion": accion, "categoria": categoria, "tema_id": tema_id, "intento": intento})


def _fecha(valor: object) -> datetime | None:
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "")[:19].replace(" ", "T"))
    except ValueError:
        return None


def fecha_texto(valor: object) -> str:
    f = _fecha(valor)
    return f"{f.day} {MESES[f.month - 1]}, {f:%H:%M}" if f else ""


def fecha_corta(valor: object) -> str:
    f = _fecha(valor)
    return f"{f.day} {MESES[f.month - 1]}" if f else ""


def _numero(valor: object) -> float | None:
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def _extracto(texto: str, largo: int = 190) -> str:
    plano = re.sub(r"[#*_>`]", "", texto or "").strip()
    plano = " ".join(plano.split())
    return plano if len(plano) <= largo else plano[:largo].rsplit(" ", 1)[0] + "…"


def _hijos(datos: dict, ciclo: dict) -> list[dict]:
    pid = str(ciclo.get("ejecucion_id"))
    hijos = [e for e in datos["eventos"] if str(e.get("ejecucion_padre_id")) == pid and e.get("agente") != "ciclo"]
    return sorted(hijos, key=lambda e: str(e.get("inicio")))


def _revisiones(datos: dict, ciclo: dict) -> list[dict]:
    return [e for e in _hijos(datos, ciclo) if e.get("agente") == "revision" and e.get("resultado") != "sin_datos"]


def listar_ciclos(datos: dict) -> list[dict]:
    salida = []
    for c in datos["eventos"]:
        if c.get("agente") != "ciclo":
            continue
        rev = _revisiones(datos, c)
        resultado = str(c.get("resultado"))
        salida.append(
            {
                "id": str(c["ejecucion_id"]),
                "fecha": fecha_texto(c.get("inicio")),
                "inicio": str(c.get("inicio")),
                "categoria": str(c.get("categoria") or ""),
                "resultado": resultado,
                "resultado_texto": RESULTADOS.get(resultado, resultado),
                "intentos": len(rev) or (int(_numero(c.get("intento")) or 1)),
                "duracion_s": _numero(c.get("duracion_s")),
                "entidad_id": str(c.get("entidad_id") or ""),
            }
        )
    return sorted(salida, key=lambda c: c["inicio"], reverse=True)


def _borradores_de(datos: dict, tema_id: str, entidad_id: str = "") -> list[dict]:
    """Borradores de un tema ordenados por intento; los antiguos sin sufijo cuentan como intento 1."""
    if not tema_id and not entidad_id:
        return []
    propios = []
    for b in datos["borradores"]:
        if (tema_id and b.get("tema_id") == tema_id) or (entidad_id and b.get("id") == entidad_id):
            n = _numero(b.get("intento"))
            if n is None:
                m = re.search(r"-(\d+)$", str(b.get("id")))
                n = float(m.group(1)) if m else 1.0
            propios.append((int(n), b))
    return [b for _, b in sorted(propios, key=lambda x: x[0])]


def _tema_de(ciclo: dict) -> str:
    entidad = str(ciclo.get("entidad_id") or "")
    return re.sub(r"-\d+$", "", entidad.removeprefix("borrador-")) if entidad.startswith("borrador-") else ""


def _cambios(b: dict) -> list[str]:
    crudo = str(b.get("cambios_pedidos") or "")
    if not crudo:
        m = re.search(r"Cambios pedidos:\s*(.*)$", str(b.get("comentario_revision") or ""), re.S)
        crudo = m.group(1).replace(" | ", "\n") if m else ""
    return [x.strip() for x in crudo.split("\n") if x.strip()]


def _seg(valor: float | None) -> str:
    if valor is None:
        return ""
    return f"{int(round(valor))} s" if valor < 60 else f"{int(valor // 60)} min {int(valor % 60)} s"


def detalle_ciclo(datos: dict, ciclo_id: str) -> dict | None:
    ciclo = next((c for c in datos["eventos"] if c.get("agente") == "ciclo" and str(c.get("ejecucion_id")) == ciclo_id), None)
    if not ciclo:
        return None
    pasos, revisiones = [], 0
    anterior_fin = _fecha(ciclo.get("inicio"))
    for e in _hijos(datos, ciclo):
        if e["agente"] == "revision" and e.get("resultado") == "sin_datos":
            continue
        inicio, fin = _fecha(e.get("inicio")), _fecha(e.get("fin"))
        if e["agente"] == "revision":
            if inicio and anterior_fin and inicio > anterior_fin:
                pasos.append(
                    {"nombre": "Escribir de nuevo" if revisiones else "Escribir borrador", "detalle": "Reescrito con los cambios pedidos" if revisiones else "Borrador generado", "ok": True, "tiempo": _seg((inicio - anterior_fin).total_seconds())}
                )
            revisiones += 1
            ok = e.get("resultado") == "ok"
            pasos.append({"nombre": "Revisar", "detalle": "Aprobado" if ok else f"Rechazado: {_motivo_corto(e.get('motivo'))}", "ok": ok, "tiempo": _seg(_numero(e.get("duracion_s")))})
        else:
            ok = e.get("resultado") == "ok"
            pasos.append({"nombre": "Buscar tema", "detalle": "Tema propuesto" if ok else str(e.get("motivo") or e.get("resultado")), "ok": ok, "tiempo": _seg(_numero(e.get("duracion_s")))})
        anterior_fin = fin or anterior_fin
    resumen = listar_ciclos({"eventos": datos["eventos"]})
    base = next(c for c in resumen if c["id"] == ciclo_id)
    b = (_borradores_de(datos, _tema_de(ciclo), str(ciclo.get("entidad_id"))) or [None])[-1]
    return {
        **base,
        "pasos": pasos,
        "motivo": str(ciclo.get("motivo") or ""),
        "titulo": str(b.get("titulo")) if b else "",
        "extracto": _extracto(str(b.get("texto"))) if b else "",
        "tiene_borrador": bool(b),
    }


def _motivo_corto(motivo: object) -> str:
    m = re.search(r"\(([^:)]+):", str(motivo or ""))
    return m.group(1).strip() if m else str(motivo or "sin detalle")[:80]


def borrador_de_ciclo(datos: dict, ciclo_id: str) -> dict | None:
    ciclo = next((c for c in datos["eventos"] if c.get("agente") == "ciclo" and str(c.get("ejecucion_id")) == ciclo_id), None)
    if not ciclo:
        return None
    tema_id = _tema_de(ciclo)
    borradores = _borradores_de(datos, tema_id, str(ciclo.get("entidad_id")))
    if not borradores:
        return None
    revisiones = _revisiones(datos, ciclo)
    intentos = []
    for i, b in enumerate(borradores):
        k = i + max(len(revisiones) - len(borradores), 0)
        rev = revisiones[k] if k < len(revisiones) else None
        intentos.append(
            {
                "n": i + 1,
                "texto": str(b.get("texto") or ""),
                "titulo": str(b.get("titulo") or ""),
                "meta": str(b.get("meta_descripcion") or ""),
                "aprobado": bool(rev and rev.get("resultado") == "ok") if rev else str(b.get("estado")) == "revisado_auto",
                "motivo": str(rev.get("motivo") or "") if rev else (str(b.get("motivo_descarte")) if str(b.get("motivo_descarte")) != "-" else ""),
                "comentario": str(b.get("comentario_revision") or ""),
                "cambios": _cambios(b),
                "revisor": "Reglas fijas" if rev and rev.get("modelo") == "reglas_fijas" else str(rev.get("modelo") or "") if rev else "",
                "version_prompt": str(b.get("version_prompt") or ""),
            }
        )
    base = next(c for c in listar_ciclos({"eventos": datos["eventos"]}) if c["id"] == ciclo_id)
    borrador_id = str(borradores[-1].get("id") or "")
    return {
        **base,
        "tema_id": tema_id,
        "titulo": intentos[-1]["titulo"],
        "meta": intentos[-1]["meta"],
        "intentos": intentos,
        "borrador_id": borrador_id,
        "feedback": _feedback_de(datos, borrador_id),
    }


def opciones(datos: dict) -> dict:
    """Listas para los selectores de Ejecutar y la última ejecución."""
    temas = [t for t in datos["temas"] if t.get("estado") in ("propuesto", "redactado")]
    escribir = [
        {"id": t["id"], "categoria": t["categoria"], "texto": f"{t['tema']} · {fecha_corta(t.get('fecha'))}", "estado": t["estado"]}
        for t in sorted(temas, key=lambda t: str(t.get("fecha")), reverse=True)
    ]
    revisar = []
    for b in sorted(datos["borradores"], key=lambda b: str(b.get("fecha")), reverse=True):
        n = _numero(b.get("intento"))
        revisar.append(
            {"id": b["id"], "tema_id": b["tema_id"], "categoria": b["categoria"], "intento": int(n) if n else 1, "texto": f"{b['titulo']} · {fecha_corta(b.get('fecha'))}", "estado": b["estado"]}
        )
    ciclos = listar_ciclos(datos)
    ultimo = detalle_ciclo(datos, ciclos[0]["id"]) if ciclos else None
    return {"escribir": escribir, "revisar": revisar, "ultimo": ultimo}
