"""Cliente de solo lectura del Webservice de PrestaShop (8.x) y carga al almacén.

Config por entorno: PRESTASHOP_URL (https://tienda.com) y PRESTASHOP_API_KEY.
La clave va como usuario de Basic Auth, sin contraseña.
"""

from __future__ import annotations

import os
from typing import Any, Iterator

import dlt
import requests

from ferro.order_states import dim_order_states
from ferro.prestashop_csv import DATASET, default_destination

RECURSOS = ["orders", "order_details", "order_states", "products", "stock_availables", "categories"]
PAGE_SIZE = 200


class PrestashopError(RuntimeError):
    pass


def localized(value: Any) -> Any:
    """Los campos multi-idioma llegan como [{'id': .., 'value': ..}]; se toma el primero."""
    if isinstance(value, list) and value and isinstance(value[0], dict) and "value" in value[0]:
        return value[0]["value"]
    return value


def flatten(row: dict[str, Any]) -> dict[str, Any]:
    """Aplana idiomas y deja las asociaciones como columnas hijas de dlt."""
    return {k: localized(v) for k, v in row.items()}


class PrestashopClient:
    def __init__(self, base_url: str, api_key: str, session: requests.Session | None = None):
        self.base = base_url.rstrip("/") + "/api"
        self.session = session or requests.Session()
        self.session.auth = (api_key, "")

    @classmethod
    def from_env(cls) -> "PrestashopClient":
        url, key = os.getenv("PRESTASHOP_URL"), os.getenv("PRESTASHOP_API_KEY")
        if not url or not key:
            raise PrestashopError("Faltan PRESTASHOP_URL y PRESTASHOP_API_KEY en el entorno (.env)")
        return cls(url, key)

    def _get(self, path: str, params: dict[str, str]) -> requests.Response:
        resp = self.session.get(f"{self.base}/{path}", params={"output_format": "JSON", **params}, timeout=60)
        if resp.status_code in (401, 403):
            raise PrestashopError(f"{path}: sin permiso ({resp.status_code}); revisar permisos GET de la clave")
        if resp.status_code == 503:
            raise PrestashopError("El Webservice está desactivado en la tienda")
        if resp.status_code >= 400:
            raise PrestashopError(f"{path}: HTTP {resp.status_code}")
        return resp

    def iter_resource(
        self, resource: str, filters: dict[str, str] | None = None, page_size: int = PAGE_SIZE
    ) -> Iterator[dict[str, Any]]:
        offset = 0
        while True:
            params = {"display": "full", "limit": f"{offset},{page_size}", **(filters or {})}
            payload = self._get(resource, params).json()
            rows = payload.get(resource, []) if isinstance(payload, dict) else []
            yield from (flatten(r) for r in rows)
            if len(rows) < page_size:
                return
            offset += page_size

    def check(self) -> dict[str, Any]:
        """Estado de la API: versión de PrestaShop y acceso GET a cada recurso necesario."""
        root = self._get("", {})
        resultado: dict[str, Any] = {"version": root.headers.get("PSWS-Version"), "recursos": {}}
        for recurso in RECURSOS:
            try:
                self._get(recurso, {"limit": "1", "display": "[id]"})
                resultado["recursos"][recurso] = "ok"
            except PrestashopError as exc:
                resultado["recursos"][recurso] = str(exc)
        return resultado


def order_filters(desde: str | None) -> dict[str, str]:
    return {"filter[date_add]": f"[{desde},9999-12-31]", "date": "1"} if desde else {}


def load_api(
    client: PrestashopClient,
    desde: str | None = None,
    destination: Any = None,
    pipelines_dir: str | None = None,
) -> dict[str, int]:
    """Carga pedidos, líneas, estados, productos, stock y categorías. Devuelve filas por tabla."""
    estados = list(client.iter_resource("order_states"))
    tablas: dict[str, list[dict[str, Any]]] = {
        "raw_prestashop_orders": list(client.iter_resource("orders", order_filters(desde))),
        "raw_prestashop_order_details": list(client.iter_resource("order_details")),
        "raw_prestashop_products": list(client.iter_resource("products")),
        "raw_prestashop_stock_availables": list(client.iter_resource("stock_availables")),
        "raw_prestashop_categories": list(client.iter_resource("categories")),
        "dim_order_states": dim_order_states(estados),
    }
    pipeline = dlt.pipeline(
        pipeline_name="ferro_prestashop_api",
        destination=destination or default_destination(),
        dataset_name=DATASET,
        pipelines_dir=pipelines_dir,
    )
    for tabla, filas in tablas.items():
        if filas:
            pipeline.run(filas, table_name=tabla, write_disposition="replace")
    return {t: len(f) for t, f in tablas.items()}
