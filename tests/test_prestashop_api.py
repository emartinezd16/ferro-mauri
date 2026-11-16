import dlt
import duckdb
import pytest
import requests

from ferro.order_states import SIN_CLASIFICAR, clasificar
from ferro.prestashop_api import PrestashopClient, PrestashopError, load_api, localized, order_filters

ESTADOS = [
    {"id": "2", "name": [{"id": "1", "value": "Pago aceptado"}]},
    {"id": "6", "name": [{"id": "1", "value": "Cancelado"}]},
    {"id": "99", "name": [{"id": "1", "value": "Estado nuevo"}]},
]
PEDIDOS = [
    {"id": i, "current_state": "2", "date_add": f"2026-10-0{i} 10:00:00", "total_paid_tax_excl": "10.0"}
    for i in range(1, 4)
]


class FakeResponse:
    def __init__(self, payload, status=200, headers=None):
        self._payload, self.status_code, self.headers = payload, status, headers or {}

    def json(self):
        return self._payload


class FakeSession(requests.Session):
    """Sirve recursos fijos y respeta `limit=offset,count`."""

    def __init__(self, data, status=200):
        super().__init__()
        self.data, self.status, self.calls = data, status, []

    def get(self, url, params=None, **kwargs):
        self.calls.append((url, params))
        if self.status != 200:
            return FakeResponse({}, self.status)
        recurso = url.rsplit("/api", 1)[1].strip("/")
        if not recurso:
            return FakeResponse({}, headers={"PSWS-Version": "8.2.3"})
        filas = self.data.get(recurso, [])
        partes = [int(x) for x in params["limit"].split(",")]
        offset, count = partes if len(partes) == 2 else (0, partes[0])
        pagina = filas[offset : offset + count]
        return FakeResponse({recurso: pagina} if pagina else [])


def client(data=None, status=200):
    return PrestashopClient("https://tienda.test/", "clave", FakeSession(data or {}, status))


def test_clasificar_estados():
    assert clasificar("Pago aceptado") == ("venta_confirmada", True)
    assert clasificar("Preparación en curso")[1] is True
    assert clasificar("Pedido pendiente por falta de stock (pagado)") == ("falta_stock", True)
    assert clasificar("Cancelado") == ("cancelado", False)
    assert clasificar("Reembolso parcial") == ("devolucion", False)
    assert clasificar("En espera de validación por contra reembolso.")[1] is None
    assert clasificar("Algo nuevo") == (SIN_CLASIFICAR, None)


def test_localized():
    assert localized([{"id": "1", "value": "Hola"}]) == "Hola"
    assert localized("x") == "x"


def test_paginacion():
    c = client({"orders": PEDIDOS})
    assert len(list(c.iter_resource("orders", page_size=2))) == 3


def test_recurso_vacio():
    assert list(client().iter_resource("orders")) == []


def test_sin_permiso():
    with pytest.raises(PrestashopError, match="sin permiso"):
        list(client(status=401).iter_resource("orders"))


def test_webservice_desactivado():
    with pytest.raises(PrestashopError, match="desactivado"):
        list(client(status=503).iter_resource("orders"))


def test_check_informa_version_y_recursos():
    res = client({"orders": PEDIDOS}).check()
    assert res["version"] == "8.2.3"
    assert res["recursos"]["orders"] == "ok"


def test_filtro_desde():
    assert order_filters(None) == {}
    assert order_filters("2026-10-01") == {"filter[date_add]": "[2026-10-01,9999-12-31]", "date": "1"}
    c = client({"orders": PEDIDOS})
    list(c.iter_resource("orders", order_filters("2026-10-01")))
    assert c.session.calls[0][1]["filter[date_add]"] == "[2026-10-01,9999-12-31]"


def test_load_api_a_duckdb(tmp_path):
    c = client({"orders": PEDIDOS, "order_states": ESTADOS})
    db = tmp_path / "t.duckdb"

    conteo = load_api(
        c,
        destination=dlt.destinations.duckdb(str(db)),
        pipelines_dir=str(tmp_path / "pipelines"),
    )

    assert conteo["raw_prestashop_orders"] == 3
    assert conteo["raw_prestashop_products"] == 0
    con = duckdb.connect(str(db), read_only=True)
    estados = con.execute(
        "select nombre, grupo, cuenta_como_venta from ferro_raw.dim_order_states order by id_estado"
    ).fetchall()
    assert estados == [
        ("Pago aceptado", "venta_confirmada", True),
        ("Cancelado", "cancelado", False),
        ("Estado nuevo", SIN_CLASIFICAR, None),
    ]
