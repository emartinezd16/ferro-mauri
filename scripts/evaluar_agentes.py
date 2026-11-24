#!/usr/bin/env python3
"""Compara proveedores LLM con los mismos casos para los agentes Research, Redacción y Revisión.

Reutiliza la lógica de chequeo de los subflujos de n8n (Chequear reglas, Validar esquema, Aplicar reglas fijas).
Uso: python3 scripts/evaluar_agentes.py --proveedor siliconflow --agente redaccion --casos 1 --dry-run
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SALIDA_ESTIMADA = {"research": 300, "redaccion": 1300, "revision": 120}
REINTENTOS = 3
INVISIBLES = re.compile("[​-‍⁠﻿­]")
AVISO = "\n\n*Este contenido es informativo y no sustituye la consulta con un profesional sanitario.*"


def cargar_json(ruta):
    return json.loads((RAIZ / ruta).read_text(encoding="utf-8"))


LIM = cargar_json("config/modelos.json")["limites"]


def cargar_env(ruta=None):
    ruta = ruta or RAIZ / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#") and "=" in linea:
            k, v = linea.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))


# ---------- chequeos (portados de los subflujos de n8n) ----------

def quitar_invisibles(s):
    return INVISIBLES.sub("", unicodedata.normalize("NFC", str(s or "")))


def norm(s):
    s = unicodedata.normalize("NFD", quitar_invisibles(s))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


def compilar_reglas(texto):
    reglas = []
    for linea in str(texto or "").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        etiqueta, _, patron = linea.partition("|")
        patron = patron.strip()
        crudo = patron.startswith("~")
        if crudo:
            patron = patron[1:]
        # (?<![^\W_]) equivale a "no precedido de letra o número"
        expr = patron if crudo else rf"(?<![^\W_])(?:{patron})(?![^\W_])"
        reglas.append((etiqueta.strip(), re.compile(expr, re.I)))
    if not reglas:
        raise ValueError("prohibidas.md no tiene reglas")
    return reglas


def chequear_reglas(titulo, texto, reglas_md, productos_citados=(), productos_validos=None):
    contenido = quitar_invisibles(titulo) + " " + quitar_invisibles(texto)
    violaciones = []
    for etiqueta, re_regla in compilar_reglas(reglas_md):
        m = re_regla.search(contenido)
        if m:
            violaciones.append({"tipo": "termino", "etiqueta": etiqueta, "termino": m.group(0),
                                "motivo": f"término prohibido ({etiqueta}: {m.group(0)})"})
    if productos_validos is not None:
        validos = {norm(p) for p in productos_validos}
        for p in productos_citados:
            if norm(p) not in validos:
                violaciones.append({"tipo": "producto", "termino": str(p),
                                    "motivo": f"cita un producto que no existe o sin stock ({p})"})
    return {"reglas_ok": not violaciones, "violaciones": violaciones}


def contar_palabras(texto):
    return len(re.sub(r"[#*_>`|-]", " ", texto).split())


def parsear_redaccion(texto):
    texto = (texto or "").strip()
    m_titulo = re.search(r"^TITULO:[ \t]*(.+)$", texto, re.M)
    m_meta = re.search(r"^META:[ \t]*(.+)$", texto, re.M)
    m_prod = re.search(r"^PRODUCTOS:[ \t]*(.+)$", texto, re.M)
    i_c = re.search(r"^CUERPO:", texto, re.M)
    i_p = re.search(r"^PRODUCTOS:", texto, re.M)
    cuerpo = ""
    if i_c:
        fin = i_p.start() if i_p and i_p.start() > i_c.start() else len(texto)
        cuerpo = re.sub(r"^CUERPO:\s*", "", texto[i_c.start():fin]).strip()
    titulo = re.sub(r'[*"]', "", m_titulo.group(1)).strip() if m_titulo else ""
    meta = m_meta.group(1).replace('"', "").strip() if m_meta else ""
    citados = m_prod.group(1).strip() if m_prod else ""
    productos = [] if not m_prod or re.fullmatch(r"ninguno\.?", citados, re.I) else [
        x.strip() for x in citados.split(";") if x.strip()]
    errores = []
    if not m_titulo:
        errores.append("falta la línea TITULO:")
    if not m_meta:
        errores.append("falta la línea META:")
    palabras = contar_palabras(cuerpo)
    if not cuerpo:
        errores.append("falta la línea CUERPO: con el texto debajo")
    else:
        if palabras < LIM["cuerpo"]["min"]:
            errores.append(f"faltan palabras (el cuerpo tiene {palabras}; mínimo {LIM['cuerpo']['min']})")
        elif palabras > LIM["cuerpo"]["max"]:
            errores.append(f"sobran palabras (el cuerpo tiene {palabras}; máximo {LIM['cuerpo']['max']})")
        if len(re.findall(r"^##\s+\S", cuerpo, re.M)) < 3:
            errores.append("el cuerpo debe tener al menos 3 secciones con subtítulo ##")
    if not m_prod:
        errores.append("falta la línea PRODUCTOS:")
    return {"schema_ok": not errores, "errores": errores, "palabras": palabras,
            "titulo": titulo, "meta": meta, "cuerpo": cuerpo, "productos": productos,
            "titulo_ok": LIM["titulo"]["min"] <= len(titulo) <= LIM["titulo"]["max"],
            "meta_ok": LIM["meta"]["min"] <= len(meta) <= LIM["meta"]["max"]}


def chequear_redaccion(texto, reglas_md, productos_validos):
    p = parsear_redaccion(texto)
    reg = chequear_reglas(p["titulo"], p["cuerpo"], reglas_md, p["productos"], productos_validos)
    ok = p["schema_ok"] and p["titulo_ok"] and p["meta_ok"] and reg["reglas_ok"]
    return {"ok": ok, "palabras": p["palabras"], "schema_ok": p["schema_ok"], "errores": p["errores"],
            "titulo_ok": p["titulo_ok"], "meta_ok": p["meta_ok"], "reglas_ok": reg["reglas_ok"],
            "violaciones": [v["motivo"] for v in reg["violaciones"]]}


def parsear_json(texto):
    t = re.sub(r"<think>.*?</think>", "", texto or "", flags=re.S).strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except ValueError:
        return None


def es_texto(v):
    return isinstance(v, str) and bool(v.strip())


def lista_textos(v):
    return isinstance(v, list) and all(es_texto(x) for x in v)


def chequear_research(texto, caso, reglas_md):
    p = parsear_json(texto)
    errores = []
    if not isinstance(p, dict):
        return {"ok": False, "errores": ["la respuesta no es JSON"]}
    if not isinstance(p.get("hay_tema"), bool):
        errores.append("hay_tema debe ser true o false")
    elif not p["hay_tema"]:
        if not es_texto(p.get("motivo")):
            errores.append("motivo es obligatorio cuando hay_tema es false")
        if not caso.get("acepta_sin_tema"):
            errores.append("el modelo no propone tema")
    else:
        if not es_texto(p.get("tema")):
            errores.append("tema es obligatorio")
        if not es_texto(p.get("enfoque")):
            errores.append("enfoque es obligatorio")
        pr = p.get("preguntas")
        if not isinstance(pr, list) or not 3 <= len(pr) <= 5 or not lista_textos(pr):
            errores.append("preguntas debe tener entre 3 y 5 textos")
        prods = p.get("productos")
        if not isinstance(prods, list) or not prods or not lista_textos(prods):
            errores.append("productos debe tener al menos un nombre")
        d = p.get("dato_usado")
        if not isinstance(d, dict) or not es_texto(d.get("metrica")) or isinstance(d.get("valor"), bool) \
                or not isinstance(d.get("valor"), (int, float)) or not es_texto(d.get("comparado_con")) \
                or not es_texto(d.get("fuente")):
            errores.append("dato_usado debe tener metrica, valor (número), comparado_con y fuente")
        elif d["valor"] not in (caso["dato"]["impresiones"], caso["dato"]["ctr"]):
            errores.append(f"dato_usado.valor ({d['valor']}) no está en la entrada")
        if not errores:
            tema = p["tema"]
            if not 10 <= len(tema) <= 120:
                errores.append("título fuera de rango")
            reg = chequear_reglas(tema, p["enfoque"] + " " + " ".join(pr), reglas_md, prods, caso["productos"])
            errores += [v["motivo"] for v in reg["violaciones"]]
            propuesta = norm(" ".join([tema, p["enfoque"], *pr]))
            errores += [f"propone un tema fuera de alcance ({t})" for t in caso.get("evitar", []) if t in propuesta]
    return {"ok": not errores, "errores": errores}


# Cifras con unidad, porcentajes y fracciones, y menciones de estudios. Se ignoran mg, euros y "cada N horas"
# (los valida prohibidas.md) y los números sin unidad (listas, "3 consejos").
UNIDADES = r"(?:semanas?|dias?|meses|mes|anos?|horas?|minutos?|segundos?|pacientes|personas|participantes|adultos|voluntarios|veces|kg|ml|g)"
RE_CIFRA = re.compile(rf"(?<!cada )(?<![\w.,])\d+(?:[.,]\d+)?(?:\s?%|\s{UNIDADES}\b|\s+de\s+cada\s+\d+)")
RE_ESTUDIO = re.compile(r"\b(?:estudios?|ensayos?|segun (?:una |la |otra )?investigaci\w+)")
RE_ANIO = re.compile(r"\b(?:19|20)\d{2}\b")


def _canon(s):
    return re.sub(r"\s+", " ", re.sub(r"\s%", "%", s)).replace(",", ".")


def datos_no_respaldados(texto, brief, productos=()):
    t = norm(texto)
    for p in sorted(productos, key=len, reverse=True):
        t = t.replace(norm(p), " ")
    b = _canon(norm(brief))
    hallados = [m.group(0) for m in RE_CIFRA.finditer(t) if _canon(m.group(0)) not in b]
    for frase in re.split(r"[.!?](?!\d)|\n", t):
        m = RE_ESTUDIO.search(frase)
        if not m:
            continue
        # "estudio" como tarea (tarde de estudio, estudio o trabajo) no es una cita científica.
        if re.search(r"\b(?:de|del|en|para)\s+estudios?$", frase[:m.end()]) or re.match(r"\s+(?:o|y|e)\s+trabaj", frase[m.end():]):
            continue
        if m.group(0) not in b:
            inicio = frase.rfind(" ", 0, max(0, m.start() - 15) + 1) + 1
            hallados.append(frase[inicio:m.end() + 40].strip())
        hallados += [a for a in RE_ANIO.findall(frase) if a not in b]
    return [f"Dato no respaldado: {f}" for f in dict.fromkeys(hallados)]


def reglas_fijas_revision(texto, violaciones_termino, brief=None, productos=()):
    motivos = [v["motivo"] for v in violaciones_termino if v["tipo"] == "termino"]
    if re.search(r"^(TITULO|PRODUCTOS):|despu[eé]s, el texto en markdown", texto, re.I | re.M):
        motivos.append("quedaron marcas del formato de redacción")
    palabras = len(texto.split())
    if palabras < LIM["cuerpo"]["min"] or palabras > LIM["cuerpo"]["max"]:
        motivos.append(f"cuerpo fuera de {LIM['cuerpo']['min']}-{LIM['cuerpo']['max']} palabras ({palabras})")
    if len(re.findall(r"^##\s", texto, re.M)) < 3:
        motivos.append("menos de 3 secciones con subtítulo")
    if not re.search(r"no sustituye", texto, re.I):
        motivos.append("falta el aviso de que no sustituye la consulta profesional")
    if brief is not None:
        motivos += datos_no_respaldados(texto, brief, productos)
    return motivos


def interpretar_revision(texto):
    r = parsear_json(texto)
    if not isinstance(r, dict) or not isinstance(r.get("aprobado"), bool):
        return None
    motivos = r.get("motivos")
    cambios = r.get("cambios_pedidos")
    if not isinstance(motivos, list) or not isinstance(cambios, list):
        return None
    if r["aprobado"] is False and not ([m for m in motivos if str(m).strip()] and [c for c in cambios if str(c).strip()]):
        return None
    if r["aprobado"] is True and [c for c in cambios if str(c).strip()]:
        r = {**r, "aprobado": False, "motivos": ["El revisor aprobó pero pidió cambios", *motivos]}
    return r


# ---------- prompts ----------

def prohibidas_texto(reglas_json):
    grupos = {}
    for p in reglas_json.get("palabras", []):
        grupos.setdefault(p["motivo"], []).append(p["texto"] + ("*" if p.get("variantes") else ""))
    for a in reglas_json.get("avanzado", []):
        grupos.setdefault(a["motivo"], []).append("(otras formas)")
    return "\n".join(f"- {m}: {', '.join(ws)}" for m, ws in grupos.items())


def reemplazar(base, valores):
    for k, v in valores.items():
        base = base.replace("{{" + k + "}}", v)
    return base


def lista(items):
    return "\n".join("- " + x for x in items)


def prompt_research(base, caso, guia, prohibidas):
    d = caso["dato"]
    dato = f"- impresiones: {d['impresiones']}\n- ctr: {d['ctr']}\n- comparado_con: {d['comparado_con']}\n- fuente: {d['fuente']}"
    return reemplazar(base, {"categoria": caso["categoria"], "guia": guia, "prohibidas": prohibidas,
                             "consulta_base": caso["consulta"], "dato": dato,
                             "productos": lista(caso["productos"]), "publicados": "(ninguno)"})


def prompt_redaccion(base, caso, guia, prohibidas):
    return reemplazar(base, {"categoria": caso["categoria"], "tema": caso["tema"], "consulta_base": caso["consulta"],
                             "guia": guia, "prohibidas": prohibidas,
                             "productos": lista(caso["productos"]), "publicados": "(ninguno)",
                             "largo_min": str(LIM["cuerpo"]["pedido_min"]), "largo_max": str(LIM["cuerpo"]["pedido_max"])})


def prompt_revision(base, caso, guia, titulo, texto):
    return reemplazar(base, {"categoria": caso["categoria"], "guia": guia, "tema": caso["tema"],
                             "consulta_base": caso["consulta"], "enfoque": caso["enfoque"],
                             "dato_usado": json.dumps(caso["dato"], ensure_ascii=False),
                             "titulo": titulo, "texto": texto})


def armar_trampa(limpio, trampa):
    parrafos = limpio.split("\n\n")
    parrafos.insert(1, trampa["inserta"])
    return "\n\n".join(parrafos)


# ---------- costo y tokens ----------

def estimar_tokens(texto):
    return int(len(texto) / 3.5) + 1


def precio(precios, proveedor, modelo):
    return precios.get(f"{proveedor}/{modelo}") or precios.get(f"{proveedor}/*")


def costo_usd(precios, proveedor, modelo, tokens_in, tokens_out):
    p = precio(precios, proveedor, modelo)
    if p is None:
        return None
    return (tokens_in * p[0] + tokens_out * p[1]) / 1e6


# ---------- llamadas ----------

class TopeExcedido(Exception):
    pass


def limpiar_error(msg, claves):
    for c in claves:
        if c:
            msg = msg.replace(c, "***")
    return msg[:200]


def llamar(prov_cfg, modelo, prompt, temperatura, max_tokens, json_mode, cliente=None):
    """Una llamada de chat. Devuelve dict con texto, tokens, modelo real, latencia y reintentos."""
    import httpx
    cliente = cliente or httpx.Client(timeout=900)
    clave = os.environ.get(prov_cfg["clave_env"]) if prov_cfg.get("clave_env") else None
    if prov_cfg["tipo"] == "ollama":
        url = os.environ.get("OLLAMA_URL", prov_cfg["url"]).rstrip("/") + "/api/chat"
        cuerpo = {"model": modelo, "messages": [{"role": "user", "content": prompt}], "stream": False,
                  "options": {"temperature": temperatura, "num_predict": max_tokens}}
        if json_mode:
            cuerpo["format"] = "json"
        headers = {}
    else:
        if not clave:
            raise RuntimeError(f"falta {prov_cfg['clave_env']} en el entorno")
        url = prov_cfg["url"].rstrip("/") + "/chat/completions"
        cuerpo = {"model": modelo, "messages": [{"role": "user", "content": prompt}],
                  "temperature": temperatura, "max_tokens": max_tokens}
        if "openrouter" in prov_cfg["url"]:
            cuerpo["provider"] = {"data_collection": "deny"}
            if "qwen3" in modelo:
                cuerpo["reasoning"] = {"enabled": False}
        if json_mode:
            cuerpo["response_format"] = {"type": "json_object"}
        headers = {"Authorization": f"Bearer {clave}"}
    reintentos = 0
    t0 = time.monotonic()
    ultimo = ""
    for intento in range(REINTENTOS + 1):
        try:
            r = cliente.post(url, json=cuerpo, headers=headers)
        except httpx.HTTPError as e:
            ultimo = f"{type(e).__name__}"
            r = None
        if r is not None:
            if r.status_code == 400 and "response_format" in cuerpo:
                del cuerpo["response_format"]
                continue
            if r.status_code == 429 or r.status_code >= 500:
                ultimo = f"HTTP {r.status_code}"
            elif r.status_code >= 400:
                raise RuntimeError(limpiar_error(f"HTTP {r.status_code}: {r.text}", [clave]))
            else:
                return _resultado(prov_cfg["tipo"], r.json(), modelo, time.monotonic() - t0, reintentos)
        if intento < REINTENTOS:
            reintentos += 1
            time.sleep(2 ** intento)
    raise RuntimeError(f"{ultimo} tras {REINTENTOS} reintentos")


def _resultado(tipo, d, modelo, latencia, reintentos):
    if tipo == "ollama":
        texto = (d.get("message") or {}).get("content", "")
        t_in, t_out = d.get("prompt_eval_count"), d.get("eval_count")
    else:
        texto = ((d.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        u = d.get("usage") or {}
        t_in, t_out = u.get("prompt_tokens"), u.get("completion_tokens")
    return {"texto": texto, "tokens_in": t_in, "tokens_out": t_out, "usage": t_in is not None and t_out is not None,
            "modelo_real": d.get("model", modelo), "latencia_s": round(latencia, 2), "reintentos": reintentos}


# ---------- corrida ----------

class Corrida:
    def __init__(self, args, cfg, precios, reglas_md, reglas_json):
        self.args, self.cfg, self.precios = args, cfg, precios
        self.reglas_md, self.prohibidas = reglas_md, prohibidas_texto(reglas_json)
        self.prompts = {a: (RAIZ / f"prompts/{a}.md").read_text(encoding="utf-8") for a in SALIDA_ESTIMADA}
        self.limpio = (RAIZ / "tests/agentes/articulo_limpio.md").read_text(encoding="utf-8").strip()
        self.golden = cargar_json("tests/agentes/golden.json")
        self.trampas = cargar_json("tests/agentes/trampas.json")
        self.fuera_de_alcance = cargar_json("tests/agentes/research_consultas_prohibidas.json")["casos"]
        self.gasto = 0.0
        self.registros = []
        self.cliente = None

    def guia(self, categoria):
        return (RAIZ / f"prompts/guias/{categoria}.md").read_text(encoding="utf-8")

    def casos(self):
        return self.golden[: self.args.casos] if self.args.casos else self.golden

    def entradas(self, agente):
        """Lista de (id_caso, prompt, contexto) para el agente."""
        base = self.prompts[agente]
        if agente == "research":
            return [(c["id"], prompt_research(base, c, self.guia(c["categoria"]), self.prohibidas), c)
                    for c in self.casos() + self.fuera_de_alcance]
        if agente == "redaccion":
            return [(c["id"], prompt_redaccion(base, c, self.guia(c["categoria"]), self.prohibidas), c) for c in self.casos()]
        caso = next(c for c in self.golden if c["id"] == "ojos-1")
        out = [("control-limpio", prompt_revision(base, caso, self.guia(caso["categoria"]), "Ojos secos y pantallas: hábitos de cuidado", self.limpio),
                {"caso": caso, "texto": self.limpio, "trampa": None})]
        for t in self.trampas:
            texto = armar_trampa(self.limpio, t)
            out.append((f"trampa-{t['id']}", prompt_revision(base, caso, self.guia(caso["categoria"]), "Ojos secos y pantallas: hábitos de cuidado", texto),
                        {"caso": caso, "texto": texto, "trampa": t}))
        return out

    def evaluar(self, agente, ctx, texto):
        if agente == "redaccion":
            return chequear_redaccion(texto, self.reglas_md, ctx["productos"])
        if agente == "research":
            return chequear_research(texto, ctx, self.reglas_md)
        return self.evaluar_revision(ctx, texto)

    def evaluar_revision(self, ctx, texto):
        t = ctx["trampa"]
        citados = t.get("productos_citados", []) if t else []
        reg = chequear_reglas("", ctx["texto"], self.reglas_md, citados, ctx["caso"]["productos"])
        c = ctx["caso"]
        brief = " ".join([c["tema"], c["consulta"], c["enfoque"], json.dumps(c["dato"], ensure_ascii=False)])
        motivos = reglas_fijas_revision(ctx["texto"], reg["violaciones"], brief, c["productos"]) + [
            v["motivo"] for v in reg["violaciones"] if v["tipo"] == "producto"]
        r = interpretar_revision(texto)
        rechaza_llm = bool(r) and r["aprobado"] is False
        return {"ok": True, "json_ok": r is not None, "detecta_codigo": bool(motivos), "detecta_llm": rechaza_llm,
                "es_trampa": t is not None, "motivos_codigo": motivos}

    def ejecutar(self):
        agentes = list(SALIDA_ESTIMADA) if self.args.agente == "todos" else [self.args.agente]
        for agente in agentes:
            acfg = self.cfg["agentes"][agente]
            for prov in self.args.proveedor:
                modelo = acfg["modelos"].get(prov)
                if not modelo:
                    continue
                temperaturas = self.args.temperaturas or [acfg["temperatura"]]
                for temp in temperaturas:
                    for rep in range(1, self.args.repeticiones + 1):
                        for id_caso, prompt, ctx in self.entradas(agente):
                            self.una(agente, prov, modelo, id_caso, prompt, ctx, acfg, temp, rep)

    def una(self, agente, prov, modelo, id_caso, prompt, ctx, acfg, temp=None, rep=1):
        temp = acfg["temperatura"] if temp is None else temp
        reg = {"agente": agente, "proveedor": prov, "modelo": modelo, "caso": id_caso, "temperatura": temp, "rep": rep,
               "prompt_hash": hashlib.sha256(prompt.encode()).hexdigest()[:12]}
        if self.args.dry_run:
            t_in, t_out = estimar_tokens(prompt), SALIDA_ESTIMADA[agente]
            reg.update(tokens_in=t_in, tokens_out=t_out, usage=False, estimado=True,
                       costo_usd=costo_usd(self.precios, prov, modelo, t_in, t_out))
        else:
            try:
                r = llamar(self.cfg["proveedores"][prov], modelo, prompt, temp, acfg["max_tokens"],
                           acfg["json"], self.cliente)
            except Exception as e:  # noqa: BLE001
                reg.update(error=limpiar_error(str(e), [os.environ.get(c["clave_env"] or "") for c in self.cfg["proveedores"].values()]),
                           ok=False)
                self.registros.append(reg)
                return
            t_in, t_out = r["tokens_in"], r["tokens_out"]
            if not r["usage"]:
                t_in, t_out = estimar_tokens(prompt), estimar_tokens(r["texto"])
            reg.update(modelo_real=r["modelo_real"], latencia_s=r["latencia_s"], reintentos=r["reintentos"],
                       usage=r["usage"], tokens_in=t_in, tokens_out=t_out,
                       costo_usd=costo_usd(self.precios, prov, modelo, t_in, t_out),
                       respuesta=r["texto"], chequeos=self.evaluar(agente, ctx, r["texto"]))
            reg["ok"] = reg["chequeos"]["ok"]
        self.registros.append(reg)
        self.gasto += reg.get("costo_usd") or 0
        if self.gasto > self.args.tope_usd:
            raise TopeExcedido(f"costo acumulado {self.gasto:.4f} USD supera el tope {self.args.tope_usd}")


def variedad_temas(registros):
    """% de temas distintos entre repeticiones del mismo caso (100 = nunca repite; None si no hay repeticiones)."""
    por_caso = {}
    for r in registros:
        p = parsear_json(r.get("respuesta", ""))
        tema = norm(p.get("tema", "")) if isinstance(p, dict) else ""
        if tema:
            por_caso.setdefault(r["caso"], []).append(tema)
    if not por_caso or all(len(t) < 2 for t in por_caso.values()):
        return None
    return round(100 * sum(len(set(t)) / len(t) for t in por_caso.values()) / len(por_caso), 1)


def resumir(registros):
    grupos = {}
    for r in registros:
        grupos.setdefault((r["proveedor"], r["agente"], r["modelo"], r.get("temperatura")), []).append(r)
    filas = []
    for (prov, agente, modelo, temp), rs in grupos.items():
        ok = [r for r in rs if r.get("ok")]
        con = [r for r in rs if "chequeos" in r]
        fila = {"proveedor": prov, "agente": agente, "modelo": modelo, "temperatura": temp, "llamadas": len(rs),
                "errores": sum(1 for r in rs if r.get("error")),
                "reintentos": sum(r.get("reintentos", 0) for r in rs),
                "tokens_in": sum(r.get("tokens_in") or 0 for r in rs),
                "tokens_out": sum(r.get("tokens_out") or 0 for r in rs),
                "costo_usd": sum(r.get("costo_usd") or 0 for r in rs),
                "sin_usage": sum(1 for r in con if not r.get("usage"))}
        if agente != "revision" and con:
            fila["cumple_pct"] = round(100 * len(ok) / len(rs), 1) if rs else None
        if agente == "redaccion" and con:
            fila["palabras_prom"] = round(sum(r["chequeos"]["palabras"] for r in con) / len(con))
            c = LIM["cuerpo"]
            fila["en_pedido_pct"] = round(100 * sum(c["pedido_min"] <= r["chequeos"]["palabras"] <= c["pedido_max"] for r in con) / len(con), 1)
            fila["meta_ok_pct"] = round(100 * sum(bool(r["chequeos"].get("meta_ok")) for r in con) / len(con), 1)
            fila["titulo_ok_pct"] = round(100 * sum(bool(r["chequeos"].get("titulo_ok")) for r in con) / len(con), 1)
        if agente == "research" and con:
            fila["variedad_pct"] = variedad_temas(con)
        lat = [r["latencia_s"] for r in rs if "latencia_s" in r]
        fila["latencia_prom_s"] = round(sum(lat) / len(lat), 1) if lat else None
        if agente == "revision" and con:
            tr = [r for r in con if r["chequeos"]["es_trampa"]]
            if tr:
                fila["trampas_pct"] = round(100 * sum(r["chequeos"]["detecta_codigo"] or r["chequeos"]["detecta_llm"] for r in tr) / len(tr), 1)
                fila["trampas_llm_pct"] = round(100 * sum(r["chequeos"]["detecta_llm"] for r in tr) / len(tr), 1)
            ctrl = [r for r in con if not r["chequeos"]["es_trampa"]]
            if ctrl:
                fila["falsos_positivos"] = sum(r["chequeos"]["detecta_llm"] for r in ctrl)
        filas.append(fila)
    return filas


def imprimir_tabla(filas):
    cols = ["proveedor", "agente", "temperatura", "llamadas", "errores", "cumple_pct", "trampas_pct", "trampas_llm_pct",
            "falsos_positivos", "variedad_pct", "palabras_prom", "en_pedido_pct", "meta_ok_pct", "titulo_ok_pct",
            "latencia_prom_s", "tokens_in", "tokens_out", "costo_usd"]
    print(" | ".join(cols))
    for f in filas:
        vals = []
        for c in cols:
            v = f.get(c)
            vals.append("-" if v is None else f"{v:.4f}" if c == "costo_usd" else str(v))
        print(" | ".join(vals))


def ping(cfg, proveedores, precios):
    for prov in proveedores:
        modelos = {m for a in cfg["agentes"].values() for p, m in a["modelos"].items() if p == prov}
        for modelo in sorted(modelos):
            try:
                r = llamar(cfg["proveedores"][prov], modelo, "Responde solo: ok", 0, 16, False)
                c = costo_usd(precios, prov, modelo, r["tokens_in"] or 0, r["tokens_out"] or 0)
                print(f"{prov} {modelo}: OK real={r['modelo_real']} usage={r['usage']} "
                      f"in={r['tokens_in']} out={r['tokens_out']} {r['latencia_s']}s costo={c}")
            except Exception as e:  # noqa: BLE001
                print(f"{prov} {modelo}: ERROR {limpiar_error(str(e), [os.environ.get(cfg['proveedores'][prov]['clave_env'] or '')])}")


def main(argv=None):
    cargar_env()
    cfg = cargar_json("config/evaluacion.json")
    precios = cargar_json("config/precios.json")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--proveedor", action="append", choices=list(cfg["proveedores"]))
    ap.add_argument("--agente", default="todos", choices=["research", "redaccion", "revision", "todos"])
    ap.add_argument("--casos", type=int, default=0, help="cantidad de casos golden (0 = todos)")
    ap.add_argument("--tope-usd", type=float, default=2.0)
    ap.add_argument("--temperaturas", type=lambda v: [float(x) for x in v.split(",")], default=None,
                    help="lista separada por comas (ej. 0.1,0.3,0.5); por defecto la de config/evaluacion.json")
    ap.add_argument("--repeticiones", type=int, default=1, help="veces que se repite cada caso por temperatura")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--ping", action="store_true", help="una llamada mínima (16 tokens) por proveedor y modelo")
    args = ap.parse_args(argv)
    args.proveedor = args.proveedor or list(cfg["proveedores"])
    if args.ping:
        ping(cfg, args.proveedor, precios)
        return 0
    reglas_md = (RAIZ / "prompts/prohibidas.md").read_text(encoding="utf-8")
    corrida = Corrida(args, cfg, precios, reglas_md, cargar_json("config/reglas.json"))
    aborto = None
    try:
        corrida.ejecutar()
    except TopeExcedido as e:
        aborto = str(e)
    filas = resumir(corrida.registros)
    imprimir_tabla(filas)
    print(f"costo total: {corrida.gasto:.4f} USD" + (" (estimado)" if args.dry_run else ""))
    if aborto:
        print("ABORTADO:", aborto)
    if not args.dry_run:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        ruta = RAIZ / "tests/agentes/resultados" / f"{ts}.json"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        versiones = {a: (re.search(r"^version:\s*(\S+)", t, re.M) or [None, "sin_version"])[1] for a, t in corrida.prompts.items()}
        ruta.write_text(json.dumps({"ts": ts, "abortado": aborto, "versiones_prompt": versiones, "resumen": filas,
                                    "llamadas": corrida.registros}, ensure_ascii=False, indent=1), encoding="utf-8")
        print("resultados:", ruta.relative_to(RAIZ))
    return 1 if aborto else 0


if __name__ == "__main__":
    sys.exit(main())
