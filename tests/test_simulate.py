import csv

from ferro.simulate import generate


def _rows(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_generate_marks_everything_as_simulated(tmp_path):
    paths = generate(tmp_path)
    assert len(paths) == 5
    for p in paths:
        assert p.name.startswith("SIMULADO_")
        rows = _rows(p)
        assert rows and all(r["es_simulado"] == "true" for r in rows)


def test_generate_is_deterministic(tmp_path):
    a = generate(tmp_path / "a")
    b = generate(tmp_path / "b")
    for pa, pb in zip(a, b):
        assert pa.read_text() == pb.read_text()


def test_ga4_never_exceeds_prestashop_orders(tmp_path):
    paths = {p.stem: p for p in generate(tmp_path)}
    orders = sum(1 for _ in _rows(paths["SIMULADO_pedidos"]))
    ga4 = sum(int(r["transacciones"]) for r in _rows(paths["SIMULADO_ga4_diario"]))
    assert 0 < ga4 < orders
