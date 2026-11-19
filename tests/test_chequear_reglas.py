"""Prueba el código real del subflujo [Sistema] Chequear reglas con Node, sobre config/reglas.json y prompts/prohibidas.md."""
import json
import shutil
import subprocess
import unicodedata
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FLUJO = RAIZ / "n8n/workflows/sistema-chequear-reglas.json"
CASOS = json.loads((RAIZ / "tests/agentes/reglas_casos.json").read_text(encoding="utf-8"))
REGLAS_MD = (RAIZ / "prompts/prohibidas.md").read_text(encoding="utf-8")
REGLAS_JSON = json.loads((RAIZ / "config/reglas.json").read_text(encoding="utf-8"))

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="requiere node")

RUNNER = r"""
const fs = require('fs');
const { codigo, tareas } = JSON.parse(fs.readFileSync(0, 'utf8'));
const salida = tareas.map((t) => {
  const mock = (nombre) => ({ first: () => ({ json: nombre === 'Recibir texto' ? t.entrada : { data: t.reglas } }) });
  try { return { ok: true, r: new Function('$', codigo)(mock)[0].json }; }
  catch (e) { return { ok: false, error: String(e.message) }; }
});
process.stdout.write(JSON.stringify(salida));
"""


def _codigo() -> str:
    nodos = json.loads(FLUJO.read_text(encoding="utf-8"))["nodes"]
    return next(n for n in nodos if n["name"] == "Chequear reglas")["parameters"]["jsCode"]


def correr(entradas, reglas=REGLAS_MD):
    tareas = [{"entrada": e, "reglas": reglas} for e in entradas]
    p = subprocess.run(
        ["node", "-e", RUNNER],
        input=json.dumps({"codigo": _codigo(), "tareas": tareas}),
        capture_output=True, text=True, check=True,
    )
    return json.loads(p.stdout)


def _texto(c):
    t = c["texto"]
    return unicodedata.normalize("NFD", t) if c.get("nfd") else t


@pytest.mark.parametrize("caso", CASOS["detecta"], ids=lambda c: c["nombre"])
def test_detecta_el_termino(caso):
    (res,) = correr([{"titulo": caso.get("titulo", ""), "texto": _texto(caso)}])
    assert res["ok"], res
    assert not res["r"]["reglas_ok"]
    assert any(v["tipo"] == "termino" for v in res["r"]["violaciones"])


@pytest.mark.parametrize("caso", CASOS["no_detecta"], ids=lambda c: c["nombre"])
def test_no_marca_texto_valido(caso):
    (res,) = correr([{"titulo": "", "texto": caso["texto"]}])
    assert res["ok"] and res["r"]["reglas_ok"], res


def test_cada_palabra_de_reglas_json_se_detecta_con_y_sin_tildes_y_en_mayusculas():
    entradas, esperadas = [], []
    for p in REGLAS_JSON["palabras"]:
        base = p["texto"].rstrip("*")
        sin_tildes = "".join(c for c in unicodedata.normalize("NFD", base) if unicodedata.category(c) != "Mn")
        for variante in {base, base.upper(), sin_tildes}:
            entradas.append({"titulo": "", "texto": f"Frase con {variante} en medio."})
            esperadas.append(variante)
    for variante, res in zip(esperadas, correr(entradas)):
        assert res["ok"] and not res["r"]["reglas_ok"], f"no detectó «{variante}»"


def test_todas_las_violaciones_se_devuelven_juntas():
    (res,) = correr([{"titulo": "", "texto": "Con arroz rojo y suplementos por 10 €."}])
    etiquetas = {v["etiqueta"] for v in res["r"]["violaciones"]}
    assert {"Levadura de arroz rojo", "Suplementos", "Precios"} <= etiquetas


@pytest.mark.parametrize("citados", CASOS["productos"]["acepta"])
def test_productos_validos_por_igualdad_normalizada(citados):
    (res,) = correr([{"titulo": "", "texto": "Texto limpio.", "productos_citados": citados, "productos_validos": CASOS["productos"]["validos"]}])
    assert res["ok"] and res["r"]["reglas_ok"], res


@pytest.mark.parametrize("citados", CASOS["productos"]["rechaza"])
def test_productos_que_no_son_iguales_se_rechazan(citados):
    (res,) = correr([{"titulo": "", "texto": "Texto limpio.", "productos_citados": citados, "productos_validos": CASOS["productos"]["validos"]}])
    assert res["ok"] and any(v["tipo"] == "producto" for v in res["r"]["violaciones"]), res


def test_sin_reglas_cargadas_falla_en_vez_de_aprobar():
    (res,) = correr([{"titulo": "", "texto": "Texto limpio."}], reglas="# solo comentarios\n")
    assert not res["ok"] and "no tiene reglas" in res["error"]


def test_la_correccion_incluye_la_frase_donde_aparece_el_termino():
    (res,) = correr([{"titulo": "", "texto": "Un texto largo. Algunos usan arroz rojo para el colesterol según dicen. Otra frase."}])
    v = next(x for x in res["r"]["violaciones"] if x["etiqueta"] == "Levadura de arroz rojo")
    assert "arroz rojo" in v["contexto"] and "colesterol" in v["contexto"]
    assert v["contexto"] in v["cambio"]
