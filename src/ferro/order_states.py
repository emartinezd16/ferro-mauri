"""Clasificación de los estados de pedido de PrestaShop.

Todos los estados se cargan; `cuenta_como_venta` solo define qué entra en los
ingresos y el ROAS real. `None` es una zona gris a confirmar con la clienta.
Los reembolsos se restan aparte, por eso no cuentan como venta.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

SIN_CLASIFICAR = "sin_clasificar"

# nombre del estado -> (grupo, cuenta_como_venta)
ESTADOS: dict[str, tuple[str, bool | None]] = {
    "Pago aceptado": ("venta_confirmada", True),
    "Pago remoto aceptado": ("venta_confirmada", True),
    "Preparación en curso": ("venta_confirmada", True),
    "En tránsito": ("venta_confirmada", True),
    "Enviado": ("venta_confirmada", True),
    "Entregado": ("venta_confirmada", True),
    "Autorizado. Puede recoger su pedido": ("venta_confirmada", True),
    "Pedido pendiente por falta de stock (pagado)": ("falta_stock", True),
    "Pedido pendiente por falta de stock (no pagado)": ("falta_stock", False),
    "En espera de pago por cheque": ("pago_pendiente", False),
    "En espera de pago por transferencia bancaria": ("pago_pendiente", None),
    "En espera de validación por contra reembolso.": ("pago_pendiente", None),
    "Esperando el pago con PayPal": ("pago_pendiente", False),
    "Esperando el pago con tarjeta de crédito": ("pago_pendiente", False),
    "Esperando el pago con un método de pago local": ("pago_pendiente", False),
    "Esperando la captura": ("pago_pendiente", False),
    "Awaiting for PayPal payment": ("pago_pendiente", False),
    "PayPal Payment Pending": ("pago_pendiente", False),
    "Cancelado": ("cancelado", False),
    "Cancel by the customer (Google Shopping Action)": ("cancelado", False),
    "Error en pago": ("error_pago", False),
    "Reembolsado": ("devolucion", False),
    "Reembolso parcial": ("devolucion", False),
    "Google order pending shipment": ("google_shopping", None),
    "Validation in Progress (Google Shopping Action)": ("google_shopping", False),
}


def _norm(name: str) -> str:
    text = unicodedata.normalize("NFKD", name.strip())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^0-9a-z]+", " ", text.lower()).strip()


_POR_NOMBRE = {_norm(k): v for k, v in ESTADOS.items()}


def clasificar(name: str) -> tuple[str, bool | None]:
    return _POR_NOMBRE.get(_norm(name), (SIN_CLASIFICAR, None))


def dim_order_states(states: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Une los estados de la tienda (id, nombre) con su clasificación."""
    out = []
    for s in states:
        grupo, venta = clasificar(s["name"])
        out.append(
            {
                "id_estado": s["id"],
                "nombre": s["name"],
                "grupo": grupo,
                "cuenta_como_venta": venta,
            }
        )
    return out
