import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ferro.panel import datos
from ferro.panel.app import app

DATOS = json.loads((Path(__file__).parent / "fixtures_panel.json").read_text(encoding="utf-8"))


def test_listar_ciclos_cuenta_revisiones_y_ordena():
    ciclos = datos.listar_ciclos(DATOS)
    assert [c["id"] for c in ciclos] == ["158"]
    c = ciclos[0]
    assert c["resultado"] == "revision_humana" and c["resultado_texto"] == "Revisión humana"
    assert c["intentos"] == 2 and c["fecha"] == "18 nov, 20:13"


def test_detalle_ciclo_arma_pasos_con_reescritura_entre_revisiones():
    d = datos.detalle_ciclo(DATOS, "158")
    assert [p["nombre"] for p in d["pasos"]] == ["Buscar tema", "Escribir borrador", "Revisar", "Escribir de nuevo", "Revisar"]
    assert d["pasos"][2]["detalle"].startswith("Rechazado: ")
    assert d["tiene_borrador"] and d["titulo"]
    assert datos.detalle_ciclo(DATOS, "999") is None


def test_borrador_de_ciclo_asocia_la_ultima_revision_al_unico_borrador_guardado():
    b = datos.borrador_de_ciclo(DATOS, "158")
    assert len(b["intentos"]) == 1
    assert b["intentos"][0]["aprobado"] is False and b["intentos"][0]["motivo"]


def test_opciones_listan_borradores_por_revisar():
    o = datos.opciones(DATOS)
    assert any(x["id"] == "borrador-x" and x["estado"] == "borrador" for x in o["revisar"])
    assert o["ultimo"]["id"] == "158"


def test_extracto_corta_en_palabra_completa():
    assert datos._extracto("## Título\n" + "palabra " * 80).endswith("…")


def test_api_con_n8n_simulado(monkeypatch):
    monkeypatch.setattr(datos, "traer_datos", lambda: DATOS)
    enviado = {}
    monkeypatch.setattr(datos, "_pedir", lambda m, r, c=None, e=60: enviado.update(m=m, r=r, c=c) or {"aceptado": True})
    cliente = TestClient(app)
    assert cliente.get("/api/ciclos").json()["ciclos"][0]["id"] == "158"
    assert cliente.get("/api/ciclos/158/borrador").status_code == 200
    assert cliente.get("/api/ciclos/999").status_code == 404
    assert cliente.post("/api/ejecutar", json={"accion": "ciclo", "categoria": "ojos"}).status_code == 202
    assert enviado["r"] == "/webhook/panel-ejecutar" and enviado["c"]["categoria"] == "ojos"
    assert cliente.post("/api/ejecutar", json={"accion": "borrar"}).status_code == 422
    for p in ("/ejecutar", "/historial", "/borrador", "/static/panel.css"):
        assert cliente.get(p).status_code == 200


def test_api_devuelve_502_si_n8n_no_responde(monkeypatch):
    def caido():
        raise datos.N8nNoDisponible("sin conexión")

    monkeypatch.setattr(datos, "traer_datos", caido)
    assert TestClient(app).get("/api/ciclos").status_code == 502


def _cliente_feedback(monkeypatch, datos_panel=DATOS):
    monkeypatch.setattr(datos, "traer_datos", lambda: datos_panel)
    enviado = {}
    monkeypatch.setattr(datos, "_pedir", lambda m, r, c=None, e=60: enviado.update(m=m, r=r, c=c) or {"ok": True})
    return TestClient(app), enviado


def test_feedback_feliz_llama_al_webhook(monkeypatch):
    cliente, enviado = _cliente_feedback(monkeypatch)
    r = cliente.post("/api/feedback", json={"borrador_id": "borrador-x", "veredicto": "cambios_menores", "motivo": "Falta la fuente"})
    assert r.status_code == 201 and r.json() == {"ok": True}
    assert enviado["m"] == "POST" and enviado["r"] == "/webhook/panel-feedback"
    assert enviado["c"] == {"borrador_id": "borrador-x", "veredicto": "cambios_menores", "motivo": "Falta la fuente", "quien": "dueño"}


def test_feedback_aprobado_no_exige_motivo(monkeypatch):
    cliente, _ = _cliente_feedback(monkeypatch)
    assert cliente.post("/api/feedback", json={"borrador_id": "b1", "veredicto": "aprobado"}).status_code == 201


def test_feedback_rechaza_veredicto_invalido_y_motivo_faltante(monkeypatch):
    cliente, enviado = _cliente_feedback(monkeypatch)
    assert cliente.post("/api/feedback", json={"borrador_id": "b1", "veredicto": "meh", "motivo": "x"}).status_code == 422
    assert cliente.post("/api/feedback", json={"borrador_id": "b1", "veredicto": "rechazado", "motivo": "  "}).status_code == 422
    assert cliente.post("/api/feedback", json={"borrador_id": "", "veredicto": "aprobado"}).status_code == 422
    assert cliente.post("/api/feedback", json={"borrador_id": "b1", "veredicto": "aprobado", "motivo": "x" * 1001}).status_code == 422
    assert enviado == {}


def test_borrador_incluye_feedback_del_borrador():
    bid = datos.borrador_de_ciclo(DATOS, "158")["borrador_id"]
    con = {
        **DATOS,
        "feedback": [
            {"borrador_id": bid, "veredicto": "aprobado", "motivo": "", "quien": "dueño", "fecha": "2026-11-19T10:00:00Z"},
            {"borrador_id": bid, "veredicto": "rechazado", "motivo": "Tono", "quien": "Ana", "fecha": "2026-11-19T12:00:00Z"},
            {"borrador_id": "otro", "veredicto": "aprobado", "motivo": "", "quien": "x", "fecha": "2026-11-19T11:00:00Z"},
        ],
    }
    fb = datos.borrador_de_ciclo(con, "158")["feedback"]
    assert [f["veredicto"] for f in fb] == ["rechazado", "aprobado"] and fb[0]["quien"] == "Ana"
    assert datos.borrador_de_ciclo(DATOS, "158")["feedback"] == []


def test_traer_datos_tolera_feedback_ausente(monkeypatch):
    datos._cache["datos"] = None
    monkeypatch.setattr(datos, "_pedir", lambda m, r, c=None, e=60: {"temas": [], "borradores": [], "eventos": []})
    assert datos.traer_datos()["feedback"] == []
    datos._cache["datos"] = None
