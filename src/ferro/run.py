"""CLI: python -m ferro.run <fuente> [argumentos]"""

from __future__ import annotations

import argparse
from pathlib import Path

from ferro.prestashop_csv import load_orders


def main() -> None:
    parser = argparse.ArgumentParser(prog="ferro")
    sub = parser.add_subparsers(dest="source", required=True)

    ps = sub.add_parser("prestashop-orders", help="Cargar CSV de pedidos de PrestaShop")
    ps.add_argument("csv", type=Path)

    sim = sub.add_parser("simulate", help="Generar CSV SIMULADOS para prototipar el dashboard")
    sim.add_argument("--out", type=Path, default=Path("data/simulated"))

    args = parser.parse_args()
    if args.source == "prestashop-orders":
        n = load_orders(args.csv)
        print(f"Cargadas {n} filas en ferro_raw.raw_prestashop_orders")
    elif args.source == "simulate":
        from ferro.simulate import generate

        for p in generate(args.out):
            print(p)


if __name__ == "__main__":
    main()
