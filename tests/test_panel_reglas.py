import json
import re

import pytest
from fastapi.testclient import TestClient

from ferro.panel import reglas
from ferro.panel.app import app

TEMAS = [
    {"nombre": "Promesas de cura", "explicacion": "", "palabras": ["curación", "garantiza*"], "avanzado": []},
    {"nombre": "Precios", "explicacion": "", "palabras": ["€", "euros"], "avanzado": ["\\d+\\s?mg"]},
]


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    for nombre in ("config", "prompts", "data"):
        (tmp_path / nombre).mkdir()
        monkeypatch.setenv(f"{nombre.upper()}_DIR", str(tmp_path / nombre))
    (tmp_path / "config" / "reglas.json").write_text(json.dumps({"temas": TEMAS}), encoding="utf-8")
    return tmp_path


def test_palabra_a_regex_tolera_tildes_frases_y_comodin():
    assert reglas.palabra_a_regex("garantiza*") == r"g[aá]r[aá]nt[ií]z[aá]\w*"
    assert reglas.palabra_a_regex("con  receta") == r"c[oó]n\s+r[eé]c[eé]t[aá]"
    assert reglas.palabra_a_regex("a.b(c)") == r"[aá]\.b\(c\)"
    assert re.fullmatch(reglas.palabra_a_regex("curación"), "CURACION", re.IGNORECASE)


def test_compilar_separa_simbolos_y_reglas_avanzadas():
    lista = reglas.compilar(TEMAS)
    assert [r["tema"] for r in lista] == ["Promesas de cura", "Precios", "Precios", "Precios"]
    assert lista[2]["patron"].startswith("~") and "€" in lista[2]["patron"]
    assert lista[3]["patron"] == "\\d+\\s?mg"


def test_guardar_escribe_json_y_archivo_generado_con_backup(entorno):
    marca = reglas.guardar(TEMAS)
    generado = (entorno / "prompts" / "prohibidas.md").read_text(encoding="utf-8")
    assert generado.startswith("# ARCHIVO GENERADO")
    assert "Promesas de cura | c[uúü]r[aá]c[ií][oó]n|g[aá]r[aá]nt[ií]z[aá]\\w*\n" in generado
    assert "Precios | ~€\n" in generado
    assert (entorno / "data" / "backups" / f"reglas-{marca}.json").exists()
    assert reglas.leer() == [{**t, "explicacion": ""} for t in TEMAS]


@pytest.mark.parametrize(
    "temas",
    [
        [],
        [{"nombre": " ", "palabras": ["x"], "avanzado": []}],
        [{"nombre": "a|b", "palabras": ["x"], "avanzado": []}],
        [{"nombre": "a", "palabras": [], "avanzado": []}],
        [{"nombre": "a", "palabras": ["*"], "avanzado": []}],
        [{"nombre": "a", "palabras": ["x\ny"], "avanzado": []}],
        [{"nombre": "a", "palabras": ["x"], "avanzado": ["~"]}],
        [{"nombre": "A", "palabras": ["x"], "avanzado": []}, {"nombre": "a", "palabras": ["y"], "avanzado": []}],
    ],
)
def test_guardar_rechaza_temas_invalidos_sin_tocar_archivos(entorno, temas):
    antes = (entorno / "config" / "reglas.json").read_text(encoding="utf-8")
    with pytest.raises(reglas.ReglaInvalida):
        reglas.guardar(temas)
    assert (entorno / "config" / "reglas.json").read_text(encoding="utf-8") == antes
    assert not (entorno / "prompts" / "prohibidas.md").exists()


def test_api_obtiene_compila_y_guarda(entorno):
    cliente = TestClient(app)
    assert len(cliente.get("/api/temas").json()["temas"]) == 2
    assert len(cliente.post("/api/compilar", json={"temas": TEMAS}).json()["reglas"]) == 4
    ok = cliente.put("/api/temas", json={"temas": TEMAS})
    assert ok.status_code == 200 and ok.json()["guardados"] == 2
    assert cliente.put("/api/temas", json={"temas": []}).status_code == 422
    assert cliente.get("/").status_code == 200
