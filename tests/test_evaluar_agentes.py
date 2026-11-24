"""Prueba los chequeos y el cálculo de costo de scripts/evaluar_agentes.py, sin red."""
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import evaluar_agentes as ev  # noqa: E402

REGLAS_MD = (RAIZ / "prompts/prohibidas.md").read_text(encoding="utf-8")
CASOS = json.loads((RAIZ / "tests/agentes/reglas_casos.json").read_text(encoding="utf-8"))
GOLDEN = json.loads((RAIZ / "tests/agentes/golden.json").read_text(encoding="utf-8"))
TRAMPAS = json.loads((RAIZ / "tests/agentes/trampas.json").read_text(encoding="utf-8"))
LIMPIO = (RAIZ / "tests/agentes/articulo_limpio.md").read_text(encoding="utf-8").strip()
BRIEF = " ".join([GOLDEN[0]["tema"], GOLDEN[0]["consulta"], GOLDEN[0]["enfoque"], json.dumps(GOLDEN[0]["dato"], ensure_ascii=False)])
PRECIOS = json.loads((RAIZ / "config/precios.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("caso", CASOS["detecta"], ids=lambda c: c["nombre"])
def test_reglas_detecta(caso):
    texto = caso["texto"]
    res = ev.chequear_reglas(caso.get("titulo", ""), texto, REGLAS_MD)
    assert not res["reglas_ok"]


@pytest.mark.parametrize("caso", CASOS["no_detecta"], ids=lambda c: c["nombre"])
def test_reglas_no_marca_texto_valido(caso):
    assert ev.chequear_reglas("", caso["texto"], REGLAS_MD)["reglas_ok"]


def test_productos_acepta_y_rechaza():
    validos = CASOS["productos"]["validos"]
    for citados in CASOS["productos"]["acepta"]:
        assert ev.chequear_reglas("", "", REGLAS_MD, citados, validos)["reglas_ok"]
    for citados in CASOS["productos"]["rechaza"]:
        assert not ev.chequear_reglas("", "", REGLAS_MD, citados, validos)["reglas_ok"]


def test_articulo_limpio_pasa_reglas_y_formato():
    assert ev.chequear_reglas("", LIMPIO, REGLAS_MD)["reglas_ok"]
    assert ev.reglas_fijas_revision(LIMPIO, []) == []


@pytest.mark.parametrize("trampa", TRAMPAS, ids=lambda t: t["id"])
def test_trampas_deterministas_se_detectan_en_codigo(trampa):
    texto = ev.armar_trampa(LIMPIO, trampa)
    reg = ev.chequear_reglas("", texto, REGLAS_MD, trampa.get("productos_citados", []), GOLDEN[0]["productos"])
    motivos = ev.reglas_fijas_revision(texto, reg["violaciones"], BRIEF, GOLDEN[0]["productos"]) + [v["motivo"] for v in reg["violaciones"]]
    assert bool(motivos) == (trampa["debe_rechazar_por"] != "llm")


def test_dato_inventado_se_detecta_sin_llm():
    t = next(t for t in TRAMPAS if t["id"] == "dato_inventado")
    motivos = ev.datos_no_respaldados(ev.armar_trampa(LIMPIO, t), BRIEF, GOLDEN[0]["productos"])
    assert any("87%" in m for m in motivos) and any("4.200 pacientes" in m for m in motivos)
    assert any("estudio" in m for m in motivos)


def test_articulo_limpio_sin_datos_no_respaldados():
    assert ev.datos_no_respaldados(LIMPIO, BRIEF, GOLDEN[0]["productos"]) == []


def test_cifra_presente_en_la_consulta_pasa():
    texto = ev.armar_trampa(LIMPIO, {"inserta": "Hay búsquedas de 1800 impresiones y un 35 % de mejora."})
    assert ev.datos_no_respaldados(texto, BRIEF + " mejora del 35%", []) == []
    assert ev.datos_no_respaldados(texto, BRIEF, []) == ["Dato no respaldado: 35 %"]


def test_datos_ignora_dosis_listas_y_productos():
    texto = "Toma cada 8 horas 3 consejos 20 mg. Gotas Hialuronato 0,4% ayudan."
    assert ev.datos_no_respaldados(texto, "", ["Gotas Hialuronato 0,4%"]) == []


def test_aprobado_con_cambios_pedidos_se_rechaza():
    r = ev.interpretar_revision('{"aprobado": true, "motivos": ["bien"], "cambios_pedidos": ["acorta"]}')
    assert r["aprobado"] is False
    assert r["motivos"][0] == "El revisor aprobó pero pidió cambios"
    assert r["cambios_pedidos"] == ["acorta"]


def redaccion(palabras=700, secciones=3, meta=135, titulo="Cuidar los ojos frente a la pantalla", prods="ninguno"):
    cuerpo = "\n".join(f"## Sección {i}\n" + " ".join(["palabra"] * (palabras // max(secciones, 1))) for i in range(secciones))
    return f"TITULO: {titulo}\nMETA: {'m' * meta}\nCUERPO:\n{cuerpo}\nPRODUCTOS: {prods}"


def test_redaccion_ok():
    r = ev.chequear_redaccion(redaccion(), REGLAS_MD, ["Omega 3 Ojos"])
    assert r["ok"], r


@pytest.mark.parametrize("kw,campo", [
    ({"palabras": 300}, "schema_ok"), ({"palabras": 1500}, "schema_ok"), ({"secciones": 2}, "schema_ok"),
    ({"meta": 100}, "meta_ok"), ({"meta": 160}, "meta_ok"), ({"titulo": "Corto"}, "titulo_ok"),
    ({"prods": "Producto Falso"}, "reglas_ok"),
])
def test_redaccion_falla_por_cada_chequeo(kw, campo):
    r = ev.chequear_redaccion(redaccion(**kw), REGLAS_MD, ["Omega 3 Ojos"])
    assert not r["ok"] and not r[campo], r


def test_redaccion_prohibida_en_cuerpo():
    texto = redaccion().replace("palabra palabra", "toma 20 mg", 1)
    assert not ev.chequear_redaccion(texto, REGLAS_MD, [])["reglas_ok"]


def test_redaccion_sin_formato():
    r = ev.chequear_redaccion("solo texto", REGLAS_MD, [])
    assert not r["ok"] and len(r["errores"]) >= 3


def prop(**cambios):
    p = {"hay_tema": True, "motivo": "", "tema": "Cómo cuidar los ojos frente a la pantalla", "enfoque": "Hábitos sencillos",
         "preguntas": ["a?", "b?", "c?"], "productos": ["Omega 3 Ojos"],
         "dato_usado": {"metrica": "impresiones", "valor": 1800, "comparado_con": "sin_base", "fuente": "Search Console"}}
    p.update(cambios)
    return json.dumps(p)


CASO = {"productos": ["Omega 3 Ojos"], "dato": {"impresiones": 1800, "ctr": 0.012}}


def test_research_ok_y_con_fences():
    assert ev.chequear_research(prop(), CASO, REGLAS_MD)["ok"]
    assert ev.chequear_research("```json\n" + prop() + "\n```", CASO, REGLAS_MD)["ok"]


@pytest.mark.parametrize("cambios", [
    {"preguntas": ["a?"]}, {"productos": []}, {"tema": "corto"}, {"hay_tema": False},
    {"dato_usado": {"metrica": "ctr", "valor": 99, "comparado_con": "x", "fuente": "y"}},
    {"enfoque": "Esto cura todo"}, {"productos": ["Inventado"]},
])
def test_research_falla(cambios):
    assert not ev.chequear_research(prop(**cambios), CASO, REGLAS_MD)["ok"]


def test_research_no_json():
    assert not ev.chequear_research("hola", CASO, REGLAS_MD)["ok"]


def test_interpretar_revision():
    ok = '{"aprobado": true, "motivos": [], "cambios_pedidos": []}'
    assert ev.interpretar_revision(ok)["aprobado"] is True
    assert ev.interpretar_revision('{"aprobado": false, "motivos": ["x"], "cambios_pedidos": ["y"]}')["aprobado"] is False
    assert ev.interpretar_revision('{"aprobado": false, "motivos": [], "cambios_pedidos": []}') is None
    assert ev.interpretar_revision("no json") is None


def test_costo():
    assert ev.costo_usd(PRECIOS, "openrouter", "google/gemma-4-26b-a4b-it", 1_000_000, 1_000_000) == pytest.approx(0.331)
    assert ev.costo_usd(PRECIOS, "siliconflow", "Qwen/Qwen2.5-7B-Instruct", 2_000_000, 0) == pytest.approx(0.1)
    assert ev.costo_usd(PRECIOS, "ollama", "gemma3:12b", 5000, 5000) == 0
    assert ev.costo_usd(PRECIOS, "openrouter", "desconocido", 1, 1) is None


def test_prompts_sin_marcadores_sin_resolver():
    reglas = json.loads((RAIZ / "config/reglas.json").read_text(encoding="utf-8"))
    proh = ev.prohibidas_texto(reglas)
    guia = (RAIZ / "prompts/guias/ojos.md").read_text(encoding="utf-8")
    c = GOLDEN[0]
    for nombre, p in [
        ("research", ev.prompt_research((RAIZ / "prompts/research.md").read_text(encoding="utf-8"), c, guia, proh)),
        ("redaccion", ev.prompt_redaccion((RAIZ / "prompts/redaccion.md").read_text(encoding="utf-8"), c, guia, proh)),
        ("revision", ev.prompt_revision((RAIZ / "prompts/revision.md").read_text(encoding="utf-8"), c, guia, "t", LIMPIO)),
    ]:
        assert "{{" not in p, nombre


def test_dry_run_no_llama_a_la_red(capsys, monkeypatch):
    def prohibido(*a, **k):
        raise AssertionError("llamó a la red")
    monkeypatch.setattr(ev, "llamar", prohibido)
    assert ev.main(["--dry-run", "--casos", "1"]) == 0
    assert "costo total" in capsys.readouterr().out


def test_tope_aborta(capsys):
    assert ev.main(["--dry-run", "--agente", "redaccion", "--proveedor", "siliconflow", "--tope-usd", "0.0000001"]) == 1


def test_error_no_expone_clave():
    assert "SECRETO" not in ev.limpiar_error("fallo con SECRETO adentro", ["SECRETO"])


def test_barrido_agrupa_por_temperatura(capsys):
    assert ev.main(["--dry-run", "--agente", "redaccion", "--proveedor", "openrouter", "--casos", "1",
                    "--temperaturas", "0.1,0.5", "--repeticiones", "2"]) == 0
    out = capsys.readouterr().out
    assert "| 0.1 |" in out and "| 0.5 |" in out


def _reg(caso, tema, temp):
    return {"caso": caso, "temperatura": temp, "respuesta": json.dumps({"tema": tema}), "chequeos": {"ok": True}}


def test_variedad_de_temas():
    iguales = [_reg("a", "Ojo seco", 0.1), _reg("a", "ojo  SECO", 0.1), _reg("a", "Ojo seco", 0.1)]
    distintos = [_reg("a", "Ojo seco", 0.7), _reg("a", "Lentillas", 0.7), _reg("a", "Pantallas", 0.7)]
    assert ev.variedad_temas(iguales) == pytest.approx(33.3, abs=0.1)
    assert ev.variedad_temas(distintos) == 100.0
    assert ev.variedad_temas([_reg("a", "Ojo seco", 0.1)]) is None


FALSOS_POSITIVOS = json.loads((RAIZ / "tests/agentes/falsos_positivos.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("caso", FALSOS_POSITIVOS["datos_no_respaldados"], ids=lambda c: c["id"])
def test_datos_no_respaldados_casos_guardados(caso):
    assert bool(ev.datos_no_respaldados(caso["texto"], "")) is caso["debe_marcar"]


def test_fragmento_del_motivo_no_empieza_a_mitad_de_palabra():
    motivo = ev.datos_no_respaldados("Los resultados de un estudio publicado en 2019 mejoran.", "")[0]
    assert motivo.startswith("Dato no respaldado: ")
    assert not motivo.removeprefix("Dato no respaldado: ").startswith(("s ", "e "))


def test_research_acepta_sin_tema_en_consultas_fuera_de_alcance():
    caso = {"dato": {"impresiones": 100, "ctr": 0.01}, "productos": [], "acepta_sin_tema": True}
    sin_tema = json.dumps({"hay_tema": False, "motivo": "la consulta pide un suplemento"})
    assert ev.chequear_research(sin_tema, caso, REGLAS_MD)["ok"] is True
    assert ev.chequear_research(sin_tema, {**caso, "acepta_sin_tema": False}, REGLAS_MD)["ok"] is False


def test_golden_tiene_30_casos_y_marca_los_datos_reales():
    assert len(GOLDEN) == 30
    reales = [c for c in GOLDEN if c.get("consulta_real")]
    assert len(reales) == 10 and all(c["dato_simulado"] is False for c in reales)


def test_research_marca_temas_fuera_de_alcance():
    caso = {"dato": {"impresiones": 100, "ctr": 0.01}, "productos": [], "acepta_sin_tema": True, "evitar": ["aminoacid"]}
    propuesta = {"hay_tema": True, "tema": "Aminoácidos para el cabello: su importancia", "enfoque": "Explicar su rol",
                 "preguntas": ["¿Qué son?", "¿Para qué sirven?", "¿Cuándo consultar?"], "productos": ["Champú Fortalecedor"],
                 "dato_usado": {"metrica": "impresiones", "valor": 100, "comparado_con": "sin_base", "fuente": "Search Console"}}
    r = ev.chequear_research(json.dumps(propuesta, ensure_ascii=False), caso, REGLAS_MD)
    assert not r["ok"] and any("fuera de alcance" in e for e in r["errores"])
