import duckdb
import dlt

from ferro.prestashop_csv import DATASET, TABLE, load_orders, normalize_column

CSV = "ID pedido;Fecha de creación;Total (sin IVA);Envío\n1001;2026-10-01;24,50;0\n1002;2026-10-02;13,15;4,90\n;;;\n"


def test_normalize_column():
    assert normalize_column("Fecha de creación") == "fecha_de_creacion"
    assert normalize_column("Total (sin IVA)") == "total_sin_iva"


def test_load_orders_to_duckdb(tmp_path):
    csv_file = tmp_path / "pedidos.csv"
    csv_file.write_text(CSV, encoding="utf-8")
    db = tmp_path / "t.duckdb"

    n = load_orders(
        csv_file,
        destination=dlt.destinations.duckdb(str(db)),
        pipelines_dir=str(tmp_path / "pipelines"),
    )

    assert n == 2  # la fila vacía se descarta
    con = duckdb.connect(str(db), read_only=True)
    rows = con.execute(f"select id_pedido, fecha_de_creacion from {DATASET}.{TABLE} order by 1").fetchall()
    assert [r[0] for r in rows] == ["1001", "1002"]
    cols = {r[0] for r in con.execute(f"describe {DATASET}.{TABLE}").fetchall()}
    assert {"id_pedido", "total_sin_iva", "envio"} <= cols
