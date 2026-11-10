"""Genera datos SIMULADOS para prototipar el dashboard sin acceso a las cuentas.

Los rangos son arbitrarios: no reproducen ni aproximan las cifras reales de la
farmacia. Cada archivo se llama SIMULADO_*.csv y cada fila lleva
es_simulado = true, para que nadie lo confunda con datos reales.
Misma semilla -> mismos archivos.
"""

from __future__ import annotations

import csv
import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

START = date(2025, 11, 1)
END = date(2026, 10, 31)

PRODUCTS = [
    ("Producto A", "ojos", 8.0, 14.0),
    ("Producto B", "ojos", 6.5, 11.0),
    ("Producto C", "parafarmacia", 12.0, 20.0),
    ("Producto D", "parafarmacia", 9.0, 15.5),
    ("Producto E", "medicamentos", 4.0, 5.0),
    ("Producto F", "medicamentos", 7.0, 8.5),
    ("Producto G", "cosmetica", 10.0, 19.0),
    ("Producto H", "complementos", 15.0, 27.0),
]
CAMPAIGNS = ["SIMULADO - Marca", "SIMULADO - Shopping", "SIMULADO - PMax ojos", "SIMULADO - Medicamentos"]
SOURCES = ["google / cpc", "google / organic", "(direct) / (none)", "email / newsletter", "instagram / social"]
PAGES = [f"/producto-{c}" for c in "abcdefgh"] + ["/", "/categoria/ojos", "/categoria/cosmetica"]


def _days() -> list[date]:
    return [START + timedelta(days=i) for i in range((END - START).days + 1)]


def _write(out: Path, name: str, header: list[str], rows: list[list]) -> Path:
    path = out / f"SIMULADO_{name}.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header + ["es_simulado"])
        for r in rows:
            w.writerow(r + ["true"])
    return path


def generate(out: Path, seed: int = 42) -> list[Path]:
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    days = _days()

    orders, per_day = [], defaultdict(int)
    oid = 100000
    for d in days:
        n = rng.randint(6, 18) + (3 if d.weekday() < 5 else 0)
        for _ in range(n):
            oid += 1
            per_day[d] += 1
            orders.append([oid, d.isoformat(), round(rng.uniform(9, 75), 2),
                           rng.choice([0, 0, 0, 0, 3.9, 4.9]), rng.random() < 0.15])
    p_orders = _write(out, "pedidos", ["pedido_id", "fecha", "importe_sin_iva", "envio_cobrado", "click_collect"], orders)

    sales = []
    for d in days[::30]:
        for name, cat, cost, price in PRODUCTS:
            units = rng.randint(5, 120)
            stock = rng.choice([0, rng.randint(3, 200), rng.randint(3, 200)])
            sales.append([d.strftime("%Y-%m-01"), name, cat, units, round(units * price, 2), cost, stock])
    p_sales = _write(out, "ventas_producto_mes", ["mes", "producto", "categoria", "unidades", "ventas_sin_iva", "coste_unitario", "stock"], sales)

    ads = []
    for d in days:
        for c in CAMPAIGNS:
            spend = round(rng.uniform(3, 30), 2)
            roas = rng.uniform(1.5, 9.0)
            value = round(spend * roas, 2)
            clicks = int(spend / rng.uniform(0.2, 0.9))
            ads.append([d.isoformat(), c, spend, clicks, clicks * rng.randint(8, 30),
                        round(value / rng.uniform(20, 45), 1), value])
    p_ads = _write(out, "ads_diario", ["fecha", "campana", "inversion", "clics", "impresiones", "conversiones", "valor_conversion"], ads)

    ga4, cover = [], {}
    for d in days:
        key = d.strftime("%Y-%m")
        cover.setdefault(key, rng.uniform(0.3, 0.75))
        seen = int(per_day[d] * cover[key])
        weights = [rng.random() for _ in SOURCES]
        for s, w in zip(SOURCES, weights):
            tx = round(seen * w / sum(weights))
            ga4.append([d.isoformat(), s, rng.randint(40, 900), tx, round(tx * rng.uniform(15, 45), 2)])
    p_ga4 = _write(out, "ga4_diario", ["fecha", "fuente_medio", "sesiones", "transacciones", "ingresos"], ga4)

    gsc = []
    for d in days:
        for page in PAGES:
            imp = rng.randint(50, 3000)
            gsc.append([d.isoformat(), page, int(imp * rng.uniform(0.01, 0.12)), imp, round(rng.uniform(2, 35), 1)])
    p_gsc = _write(out, "search_console_diario", ["fecha", "pagina", "clics", "impresiones", "posicion"], gsc)

    return [p_orders, p_sales, p_ads, p_ga4, p_gsc]
