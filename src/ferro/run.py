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

    api = sub.add_parser("prestashop-api", help="Cargar pedidos, productos y stock desde la API de PrestaShop")
    api.add_argument("--desde", help="Fecha inicial de pedidos (AAAA-MM-DD)")

    ps_stock = sub.add_parser("producto-stock", help="Generar el CSV de la pestaña Producto y stock (acumulado)")
    ps_stock.add_argument("entrada", type=Path)
    ps_stock.add_argument("--salida", type=Path, default=Path("data/producto_stock_acumulado.csv"))

    sub.add_parser("prestashop-check", help="Verificar que la API de PrestaShop está activa y con permisos")

    sim = sub.add_parser("simulate", help="Generar CSV SIMULADOS para prototipar el dashboard")
    sim.add_argument("--out", type=Path, default=Path("data/simulated"))

    args = parser.parse_args()
    if args.source == "prestashop-orders":
        n = load_orders(args.csv)
        print(f"Cargadas {n} filas en ferro_raw.raw_prestashop_orders")
    elif args.source == "prestashop-api":
        from ferro.prestashop_api import PrestashopClient, load_api

        for tabla, n in load_api(PrestashopClient.from_env(), args.desde).items():
            print(f"{tabla}: {n} filas")
    elif args.source == "prestashop-check":
        from ferro.prestashop_api import PrestashopClient

        res = PrestashopClient.from_env().check()
        print(f"PrestaShop {res['version'] or '(versión no informada)'}")
        for recurso, estado in res["recursos"].items():
            print(f"  {recurso}: {estado}")
    elif args.source == "producto-stock":
        from ferro.producto_stock import generar

        print(f"{generar(args.entrada, args.salida)} filas en {args.salida}")
    elif args.source == "simulate":
        from ferro.simulate import generate

        for p in generate(args.out):
            print(p)


if __name__ == "__main__":
    main()
