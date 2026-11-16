import csv

from ferro.producto_stock import generar

ENTRADA = (
    "CN;DESCRIPCION;UNIDADES_VENDIDAS;STOCK_ACTUAL;PRECIO_BASE_CON_IVA\n"
    '000001;"PRODUCTO FUERTE";2700;10;10.00\n'
    '000002;"PRODUCTO AGOTADO";1350;0;20.00\n'
    '000003-P3;"PACK SIN CONTROL";540;999000;5.00\n'
    '000004;"COLA LARGA";27;50;3.00\n'
)


def correr(tmp_path):
    entrada, salida = tmp_path / "in.csv", tmp_path / "out.csv"
    entrada.write_text(ENTRADA, encoding="utf-8")
    n = generar(entrada, salida)
    with open(salida, encoding="utf-8", newline="") as fh:
        return n, {r["cn"]: r for r in csv.DictReader(fh)}


def test_ranking_y_estados(tmp_path):
    n, f = correr(tmp_path)
    assert n == 4
    assert f["000001"]["ranking"] == "1"
    assert f["000002"]["estado"] == "Agotado"
    assert f["000001"]["estado"] == "Stock bajo"
    assert f["000004"]["estado"] == "OK"


def test_cobertura_y_rotura(tmp_path):
    _, f = correr(tmp_path)
    # 100 unidades reales en 319 días con stock 10 -> 31,9 días
    assert f["000001"]["cobertura_dias"] == "31.9"
    assert f["000001"]["rotura_inminente"] == "No"


def test_pack_anomalo_y_cola_larga(tmp_path):
    _, f = correr(tmp_path)
    assert f["000003-P3"]["es_pack"] == "Sí"
    assert f["000003-P3"]["stock_anomalo"] == "Sí"
    assert f["000003-P3"]["cobertura_dias"] == ""
    assert f["000004"]["cola_larga"] == "Sí"
    assert f["000004"]["cobertura_dias"] == ""
