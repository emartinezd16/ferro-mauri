"""Prepara el CSV de la pestaña "Producto y stock (acumulado 2026)".

Entrada: export de PrestaShop (CN;DESCRIPCION;UNIDADES_VENDIDAS;STOCK_ACTUAL;PRECIO_BASE_CON_IVA).
Las unidades vienen multiplicadas por FACTOR; solo se confían rankings y proporciones.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

FACTOR = 27
DIAS = 319
STOCK_BAJO = 15
STOCK_ANOMALO = 99000
UNIDADES_MIN_COBERTURA = 6
UMBRAL_COBERTURA_DIAS = 14
COLA_LARGA = 2

COLUMNAS = [
    "ranking", "cn", "producto", "unidades_csv", "pct_ventas", "stock", "precio_con_iva",
    "estado", "top100", "pct_acumulado", "unidades_reales_est", "ingreso_estimado_con_iva",
    "pct_ingresos", "cobertura_dias", "rotura_inminente", "es_pack", "stock_anomalo", "cola_larga",
]


def leer(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return [
            {
                "cn": r["CN"].strip(),
                "producto": " ".join(r["DESCRIPCION"].split()),
                "unidades_csv": int(r["UNIDADES_VENDIDAS"]),
                "stock": int(r["STOCK_ACTUAL"]),
                "precio_con_iva": float(r["PRECIO_BASE_CON_IVA"]),
            }
            for r in csv.DictReader(fh, delimiter=";")
        ]


def calcular(filas: list[dict]) -> list[dict]:
    filas = sorted(filas, key=lambda d: -d["unidades_csv"])
    total = sum(d["unidades_csv"] for d in filas)
    ingreso_total = sum(d["unidades_csv"] / FACTOR * d["precio_con_iva"] for d in filas)
    acumulado = 0.0
    for i, d in enumerate(filas, 1):
        reales = d["unidades_csv"] / FACTOR
        acumulado += d["unidades_csv"] / total
        es_pack = bool(re.search(r"-\s*P\w*$", d["cn"]))
        anomalo = d["stock"] >= STOCK_ANOMALO
        mide_cobertura = d["stock"] > 0 and reales >= UNIDADES_MIN_COBERTURA and not es_pack and not anomalo
        cobertura = round(d["stock"] / (reales / DIAS), 1) if mide_cobertura else ""
        d.update(
            ranking=i,
            pct_ventas=round(d["unidades_csv"] / total, 6),
            pct_acumulado=round(acumulado, 6),
            top100="Sí" if i <= 100 else "No",
            estado="Agotado" if d["stock"] <= 0 else ("Stock bajo" if d["stock"] <= STOCK_BAJO else "OK"),
            es_pack="Sí" if es_pack else "No",
            stock_anomalo="Sí" if anomalo else "No",
            unidades_reales_est=round(reales),
            ingreso_estimado_con_iva=round(reales * d["precio_con_iva"], 2),
            pct_ingresos=round(reales * d["precio_con_iva"] / ingreso_total, 6),
            cobertura_dias=cobertura,
            rotura_inminente="Sí" if cobertura != "" and cobertura < UMBRAL_COBERTURA_DIAS else "No",
            cola_larga="Sí" if reales <= COLA_LARGA else "No",
        )
    return filas


def generar(entrada: Path, salida: Path) -> int:
    filas = calcular(leer(entrada))
    salida.parent.mkdir(parents=True, exist_ok=True)
    with open(salida, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNAS)
        writer.writeheader()
        writer.writerows({c: d[c] for c in COLUMNAS} for d in filas)
    return len(filas)
