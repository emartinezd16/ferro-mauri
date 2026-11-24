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
    "sin_datos": "Sin datos",
    "en_curso": "En curso",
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


def listar_ciclos(datos: dict, todos: bool = False) -> list[dict]:
    """Ciclos del más nuevo al más viejo; sin los que no dejaron datos salvo que se pidan todos."""
    salida = []
    for c in datos["eventos"]:
        if c.get("agente") != "ciclo" or (not todos and c.get("resultado") == "sin_datos"):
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
    resumen = listar_ciclos({"eventos": datos["eventos"]}, todos=True)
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
    base = next(c for c in listar_ciclos({"eventos": datos["eventos"]}, todos=True) if c["id"] == ciclo_id)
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


def _marca(datos: dict) -> str:
    return max((str(e.get("inicio") or "") for e in datos["eventos"]), default="")


def progreso(datos: dict, desde: str = "") -> dict:
    """Estado de las 4 etapas de un ciclo lanzado después de la marca `desde`."""
    nuevos = [e for e in datos["eventos"] if desde and str(e.get("inicio") or "") > desde and e.get("resultado") != "sin_datos"]
    ciclo = next((e for e in nuevos if e.get("agente") == "ciclo" and e.get("resultado") != "en_curso"), None)
    research = next((e for e in nuevos if e.get("agente") == "research"), None)
    revisiones = sorted((e for e in nuevos if e.get("agente") == "revision"), key=lambda e: str(e.get("inicio")))
    categoria = str((ciclo or research or {}).get("categoria") or "")
    ultima = revisiones[-1] if revisiones else None
    termino = ciclo is not None
    sin_tema = termino and research is not None and research.get("resultado") != "ok"
    pasos = [{"nombre": "Buscar tema", "estado": "listo" if research or termino else "en_curso", "tiempo": _seg(_numero(research.get("duracion_s"))) if research else ""}]
    redacta = bool(research) and not termino and not revisiones
    reescribe = bool(ultima) and ultima.get("resultado") != "ok" and not termino
    pasos.append({"nombre": "Escribir borrador", "estado": "omitido" if sin_tema else "en_curso" if (redacta or reescribe) else "listo" if (revisiones or termino) else "espera", "tiempo": ""})
    revisando = bool(revisiones) and not termino and not reescribe and ultima.get("resultado") == "ok"
    pasos.append({"nombre": "Revisar", "estado": "omitido" if sin_tema else "listo" if (revisiones or termino) and not reescribe else "espera", "tiempo": _seg(_numero(ultima.get("duracion_s"))) if ultima else ""})
    pasos.append({"nombre": "Avisar", "estado": "listo" if termino else "en_curso" if revisando else "espera", "tiempo": ""})
    texto = {"redacta": "Escribiendo el borrador…", "reescribe": f"Corrigiendo el borrador ({len(revisiones)} {'revisión' if len(revisiones) == 1 else 'revisiones'})…"}
    log = []
    if research:
        log.append({"hora": str(research.get("fin") or research.get("inicio"))[11:19], "texto": "Tema propuesto." if research.get("resultado") == "ok" else f"Sin tema nuevo: {str(research.get('motivo') or '')[:120]}"})
    for i, r in enumerate(revisiones, 1):
        log.append({"hora": str(r.get("fin") or r.get("inicio"))[11:19], "texto": f"Revisión {i}: " + ("aprobado." if r.get("resultado") == "ok" else f"rechazado ({_motivo_corto(r.get('motivo'))}).")})
    if redacta or reescribe:
        log.append({"hora": "", "texto": texto["redacta" if redacta else "reescribe"]})
    return {
        "marca": _marca(datos),
        "terminado": termino,
        "categoria": categoria,
        "ciclo_id": str(ciclo.get("ejecucion_id")) if ciclo else "",
        "resultado": str(ciclo.get("resultado")) if ciclo else "",
        "resultado_texto": RESULTADOS.get(str(ciclo.get("resultado")), str(ciclo.get("resultado"))) if ciclo else "",
        "pasos": pasos,
        "log": log,
    }


def uso(datos: dict, tope_dia: float | None, tope_mes: float | None, hoy: str | None = None) -> dict:
    """Gasto del día y del mes desde costo_usd del registro (vacío si no hay costos cargados)."""
    hoy = hoy or datetime.now().strftime("%Y-%m-%d")
    dia = mes = 0.0
    hay = False
    for e in datos["eventos"]:
        c = _numero(e.get("costo_usd"))
        inicio = str(e.get("inicio") or "")
        if c is None:
            continue
        hay = True
        if inicio[:7] == hoy[:7]:
            mes += c
            if inicio[:10] == hoy:
                dia += c
    return {"hay_datos": hay, "dia": round(dia, 4), "mes": round(mes, 4), "tope_dia": tope_dia, "tope_mes": tope_mes}


def probar_avisos() -> dict:
    return _pedir("POST", "/webhook/panel-probar-avisos", {}, espera=40)


def pendientes(datos: dict) -> dict:
    """Borradores listos o en revisión humana que todavía no tienen feedback."""
    con_feedback = {str(f.get("borrador_id")) for f in (datos.get("feedback") or [])}
    items = []
    for c in listar_ciclos(datos):
        if c["resultado"] not in ("ok", "revision_humana"):
            continue
        ciclo = next((e for e in datos["eventos"] if e.get("agente") == "ciclo" and str(e.get("ejecucion_id")) == c["id"]), None)
        borradores = _borradores_de(datos, _tema_de(ciclo), c["entidad_id"]) if ciclo else []
        if not borradores or str(borradores[-1].get("id")) in con_feedback:
            continue
        items.append({"ciclo_id": c["id"], "categoria": c["categoria"], "fecha": c["fecha"], "resultado": c["resultado"], "resultado_texto": c["resultado_texto"], "titulo": str(borradores[-1].get("titulo") or "")})
    return {"total": len(items), "items": items}
