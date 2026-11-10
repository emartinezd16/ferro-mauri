"""Carga un CSV exportado de PrestaShop (Pedidos -> Exportar) al almacén.

Mientras no haya acceso a la API de PrestaShop, esta es la fuente de pedidos.
No se asumen nombres de columna: se normalizan (minúsculas, sin tildes, con
guiones bajos) y se cargan tal cual. El mapeo a `fact_orders` se hace en las
vistas SQL cuando llegue el export real.
"""

from __future__ import annotations

import csv
import os
import re
import unicodedata
from pathlib import Path
from typing import Any, Iterator

import dlt

DATASET = "ferro_raw"
TABLE = "raw_prestashop_orders"


def normalize_column(name: str) -> str:
    text = unicodedata.normalize("NFKD", name.strip())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^0-9a-zA-Z]+", "_", text).strip("_").lower()
    return text or "col"


def read_rows(path: Path) -> Iterator[dict[str, Any]]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        sample = fh.read(4096)
        fh.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=";,\t")
        except csv.Error:
            dialect = csv.excel
            dialect.delimiter = ";"
        reader = csv.reader(fh, dialect)
        header = [normalize_column(c) for c in next(reader)]
        seen: dict[str, int] = {}
        columns = []
        for col in header:
            seen[col] = seen.get(col, 0) + 1
            columns.append(col if seen[col] == 1 else f"{col}_{seen[col]}")
        for row in reader:
            if not any(cell.strip() for cell in row):
                continue
            yield dict(zip(columns, row))


def default_destination() -> Any:
    kind = os.getenv("FERRO_DESTINATION", "duckdb")
    if kind == "duckdb":
        return dlt.destinations.duckdb(os.getenv("FERRO_DUCKDB_PATH", "data/ferro.duckdb"))
    return kind


def load_orders(path: Path, destination: Any = None, pipelines_dir: str | None = None) -> int:
    """Reemplaza la tabla cruda con el contenido del CSV. Devuelve filas cargadas."""
    rows = list(read_rows(path))
    pipeline = dlt.pipeline(
        pipeline_name="ferro_prestashop",
        destination=destination or default_destination(),
        dataset_name=DATASET,
        pipelines_dir=pipelines_dir,
    )
    pipeline.run(rows, table_name=TABLE, write_disposition="replace")
    return len(rows)
