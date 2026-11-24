import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ferro.panel import datos, reglas, sugerencias
from ferro.panel.app import app

DATOS = json.loads((Path(__file__).parent / "fixtures_panel.json").read_text(encoding="utf-8"))


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    for nombre in ("config", "prompts", "data"):
        (tmp_path / nombre).mkdir()
        monkeypatch.setenv(f"{nombre.upper()}_DIR", str(tmp_path / nombre))
    return tmp_path


def test_variantes_cubre_singular_y_plural_aunque_se_escriba_en_plural():
    import re

    patron = reglas.palabra_a_regex("aminoácidos", True)
    for texto in ("aminoácido", "aminoacidos", "AMINOÁCIDOS"):
        assert re.fullmatch(patron, texto, re.I)
    assert reglas.raiz("aminoácidos", True) == "aminoácido"
    assert reglas.raiz("dosis", False) == "dosis"


def test_avisos_guardar_y_leer(entorno, monkeypatch):
    monkeypatch.setattr("ferro.panel.avisos.TELEGRAM_HABILITADO", True)
    cliente = TestClient(app)
    assert cliente.get("/api/avisos").json()["correo"]["destinatarios"] == []
    cuerpo = {"correo": {"activo": True, "destinatarios": [" a@x.com ", "", "b@x.com"]}, "telegram": {"activo": True, "chats": [{"id": "-100123456", "nombre": "Grupo"}]}}
    assert cliente.put("/api/avisos", json=cuerpo).status_code == 200
    leido = cliente.get("/api/avisos").json()
    assert leido["correo"]["destinatarios"] == ["a@x.com", "b@x.com"]
    assert leido["telegram"]["chats"] == [{"id": "-100123456", "nombre": "Grupo"}]


@pytest.mark.parametrize(
    "correo,telegram",
    [
        ({"activo": True, "destinatarios": ["sin-arroba"]}, {"activo": False, "chats": []}),
        ({"activo": True, "destinatarios": ["a@x.com", "A@x.com"]}, {"activo": False, "chats": []}),
        ({"activo": True, "destinatarios": []}, {"activo": False, "chats": []}),
        ({"activo": False, "destinatarios": []}, {"activo": True, "chats": [{"id": "abc", "nombre": ""}]}),
        ({"activo": False, "destinatarios": []}, {"activo": True, "chats": []}),
    ],
)
def test_avisos_invalidos(entorno, monkeypatch, correo, telegram):
    monkeypatch.setattr("ferro.panel.avisos.TELEGRAM_HABILITADO", True)
    assert TestClient(app).put("/api/avisos", json={"correo": correo, "telegram": telegram}).status_code == 422


def test_sugerencias_ordena_por_impresiones_y_marca_cubiertas(entorno):
    (entorno / "config" / "terminos_sensibles.json").write_text(json.dumps({"terminos": ["pastilla", "aminoácid"]}), encoding="utf-8")
    (entorno / "data" / "search_console_consultas_28d.csv").write_text(
        "Query,Impressions,Url Clicks,URL CTR,Average Position\npastillas para el pelo,1709,3,0.01,7\naminoacidos para el cabello,1791,3,0.01,7\n", encoding="utf-8"
    )
    palabras = [{"texto": "pastillas", "variantes": True, "motivo": ""}]
    res = sugerencias.sugerir(palabras)
    assert [i["raiz"] for i in res["items"]] == ["aminoácid", "pastilla"]
    assert [i["cubierta"] for i in res["items"]] == [False, True]


def test_sugerencias_sin_csv(entorno):
    assert sugerencias.sugerir([]) == {"hay_datos": False, "items": []}


def _ev(agente, inicio, resultado="ok", **extra):
    return {"agente": agente, "ejecucion_id": extra.pop("id", inicio), "inicio": inicio, "fin": inicio, "duracion_s": 10, "categoria": "ojos", "resultado": resultado, "motivo": "", **extra}


def test_progreso_avanza_etapa_por_etapa():
    previo = _ev("research", "2026-11-20 10:00:00")
    sin = datos.progreso({"eventos": [previo]}, "2026-11-20 10:00:00")
    assert [p["estado"] for p in sin["pasos"]] == ["en_curso", "espera", "espera", "espera"]
    con_tema = datos.progreso({"eventos": [previo, _ev("research", "2026-11-21 09:00:00")]}, "2026-11-20 10:00:00")
    assert [p["estado"] for p in con_tema["pasos"]] == ["listo", "en_curso", "espera", "espera"]
    rechazo = datos.progreso({"eventos": [previo, _ev("research", "2026-11-21 09:00:00"), _ev("revision", "2026-11-21 09:05:00", "revision_humana")]}, "2026-11-20 10:00:00")
    assert rechazo["pasos"][1]["estado"] == "en_curso"
    todo = [previo, _ev("research", "2026-11-21 09:00:00"), _ev("revision", "2026-11-21 09:05:00"), _ev("ciclo", "2026-11-21 08:59:59", id="c1")]
    fin = datos.progreso({"eventos": todo}, "2026-11-20 10:00:00")
    assert fin["terminado"] and fin["ciclo_id"] == "c1" and [p["estado"] for p in fin["pasos"]] == ["listo"] * 4


def test_uso_suma_costos_del_dia_y_del_mes():
    ev = [{"inicio": "2026-11-24 10:00:00", "costo_usd": "0.02"}, {"inicio": "2026-11-03 10:00:00", "costo_usd": 0.01}, {"inicio": "2026-10-30 10:00:00", "costo_usd": 1}]
    u = datos.uso({"eventos": ev}, 0.5, 5, hoy="2026-11-24")
    assert (u["dia"], u["mes"], u["hay_datos"]) == (0.02, 0.03, True)
    assert datos.uso({"eventos": [{"inicio": "x"}]}, 0.5, 5)["hay_datos"] is False


def test_pendientes_excluye_los_que_ya_tienen_feedback():
    base = json.loads(json.dumps(DATOS))
    sin = datos.pendientes(base)
    assert sin["total"] == 1 and sin["items"][0]["ciclo_id"] == "158" and sin["items"][0]["titulo"]
    bid = datos.borrador_de_ciclo(base, "158")["borrador_id"]
    base["feedback"] = [{"borrador_id": bid, "veredicto": "aprobado"}]
    assert datos.pendientes(base)["total"] == 0


def test_telegram_deshabilitado_se_guarda_apagado(entorno):
    cuerpo = {"correo": {"activo": True, "destinatarios": ["a@x.com"]}, "telegram": {"activo": True, "chats": []}}
    cliente = TestClient(app)
    assert cliente.put("/api/avisos", json=cuerpo).status_code == 200
    leido = cliente.get("/api/avisos").json()
    assert leido["telegram"]["activo"] is False and leido["telegram_disponible"] is False


def test_ciclo_en_curso_no_cuenta_como_terminado():
    arranque = _ev("ciclo", "2026-11-21 08:59:59", "en_curso", id="c1")
    previo = _ev("research", "2026-11-20 10:00:00")
    res = datos.progreso({"eventos": [previo, arranque]}, "2026-11-20 10:00:00")
    assert res["terminado"] is False
    assert datos.listar_ciclos({"eventos": [arranque]})[0]["resultado_texto"] == "En curso"
