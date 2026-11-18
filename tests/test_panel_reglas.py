import json
import re

import pytest
from fastapi.testclient import TestClient

from ferro.panel import reglas
from ferro.panel.app import app

PALABRAS = [
    {"texto": "curación", "variantes": False, "motivo": "Promesas de cura"},
    {"texto": "garantiza", "variantes": True, "motivo": "Promesas de cura"},
    {"texto": "€", "variantes": False, "motivo": "Precios"},
    {"texto": "euros", "variantes": False, "motivo": "Precios"},
]
AVANZADO = [{"motivo": "Precios", "patron": "\\d+\\s?mg"}]


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    for nombre in ("config", "prompts", "data"):
        (tmp_path / nombre).mkdir()
        monkeypatch.setenv(f"{nombre.upper()}_DIR", str(tmp_path / nombre))
    (tmp_path / "config" / "reglas.json").write_text(json.dumps({"palabras": PALABRAS, "avanzado": AVANZADO}), encoding="utf-8")
    return tmp_path


def test_palabra_a_regex_tolera_tildes_frases_y_variantes():
    assert reglas.palabra_a_regex("garantiza", True) == r"g[aá]r[aá]nt[ií]z[aá]\w*"
    assert reglas.palabra_a_regex("garantiza*") == r"g[aá]r[aá]nt[ií]z[aá]\w*"
    assert reglas.palabra_a_regex("con  receta") == r"c[oó]n\s+r[eé]c[eé]t[aá]"
    assert reglas.palabra_a_regex("a.b(c)") == r"[aá]\.b\(c\)"
    assert re.fullmatch(reglas.palabra_a_regex("curación"), "CURACION", re.IGNORECASE)


def test_compilar_agrupa_por_motivo_y_separa_simbolos():
    lista = reglas.compilar(PALABRAS, AVANZADO)
    assert [r["tema"] for r in lista] == ["Promesas de cura", "Precios", "Precios", "Precios"]
    assert lista[1]["patron"] == "[eé][uúü]r[oó]s"
    assert lista[2]["patron"].startswith("~") and "€" in lista[2]["patron"]
    assert lista[3]["patron"] == "\\d+\\s?mg"


def test_guardar_escribe_json_y_archivo_generado_con_backup(entorno):
    marca = reglas.guardar(PALABRAS, AVANZADO)
    generado = (entorno / "prompts" / "prohibidas.md").read_text(encoding="utf-8")
    assert generado.startswith("# ARCHIVO GENERADO")
    assert "Promesas de cura | c[uúü]r[aá]c[ií][oó]n|g[aá]r[aá]nt[ií]z[aá]\\w*\n" in generado
    assert "Precios | ~€\n" in generado
    assert (entorno / "data" / "backups" / f"reglas-{marca}.json").exists()
    assert reglas.leer() == {"palabras": PALABRAS, "avanzado": AVANZADO}


def test_guardar_sin_avanzado_conserva_las_reglas_avanzadas(entorno):
    reglas.guardar(PALABRAS[:2])
    assert reglas.leer()["avanzado"] == AVANZADO


def test_guardar_normaliza_asterisco_final_a_variantes(entorno):
    reglas.guardar([{"texto": "milagro*", "variantes": False, "motivo": ""}], [])
    assert reglas.leer()["palabras"] == [{"texto": "milagro", "variantes": True, "motivo": "Palabra prohibida"}]


@pytest.mark.parametrize(
    "palabras,avanzado",
    [
        ([], []),
        ([{"texto": " "}], []),
        ([{"texto": "*"}], []),
        ([{"texto": "x\ny"}], []),
        ([{"texto": "x", "motivo": "a|b"}], []),
        ([{"texto": "Curación"}, {"texto": "curacion"}], []),
        ([{"texto": "x"}], [{"motivo": "m", "patron": "~"}]),
        ([{"texto": "x"}], [{"motivo": "", "patron": "y"}]),
    ],
)
def test_guardar_rechaza_datos_invalidos_sin_tocar_archivos(entorno, palabras, avanzado):
    antes = (entorno / "config" / "reglas.json").read_text(encoding="utf-8")
    with pytest.raises(reglas.ReglaInvalida):
        reglas.guardar(palabras, avanzado)
    assert (entorno / "config" / "reglas.json").read_text(encoding="utf-8") == antes
    assert not (entorno / "prompts" / "prohibidas.md").exists()


def test_api_obtiene_compila_y_guarda(entorno):
    cliente = TestClient(app)
    assert len(cliente.get("/api/palabras").json()["palabras"]) == 4
    assert len(cliente.post("/api/compilar", json={"palabras": PALABRAS}).json()["reglas"]) == 4
    ok = cliente.put("/api/palabras", json={"palabras": PALABRAS})
    assert ok.status_code == 200 and ok.json()["guardadas"] == 4
    assert reglas.leer()["avanzado"] == AVANZADO
    assert cliente.put("/api/palabras", json={"palabras": []}).status_code == 200
    assert cliente.put("/api/palabras", json={"palabras": [], "avanzado": []}).status_code == 422
    assert cliente.get("/").status_code == 200
