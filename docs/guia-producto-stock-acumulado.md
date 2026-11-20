# Guía: pestaña "Producto y stock (acumulado 2026)" (Looker Studio)

Objetivo: ver qué productos fuertes están agotados o por agotarse, con el CSV de ventas que pasó la clienta. Es una vista **provisoria**: acumulado 2026 a la fecha, sin fechas por pedido. Se reemplaza cuando llegue la API de PrestaShop (pedidos con fecha) y el coste de Farmatic.

## Origen y límites de los datos

- Fuente: export de PrestaShop con el filtro de todo (incluye todos los estados de pedido). Columnas: `CN;DESCRIPCION;UNIDADES_VENDIDAS;STOCK_ACTUAL;PRECIO_BASE_CON_IVA`. Período: 1-ene a 15-nov-2026; el stock es el del 15-11-2026.
- Todas las unidades son múltiplos de 27 (probable duplicación del reporte, sin confirmar). Se usan **rankings y proporciones**; los valores absolutos son estimados (unidades ÷ 27).
- Ingresos y cobertura son estimados: precio de lista con IVA, sin descuentos, y 319 días de ventas.
- Pendiente de confirmar con la clienta: si el stock es solo online o compartido con el mostrador.

## Generar el CSV

```bash
make producto-stock FILE=ventas-2026.csv
```

Escribe `data/producto_stock_acumulado.csv` (no se commitea). Los parámetros están al inicio de `src/ferro/producto_stock.py`: `FACTOR` 27, `DIAS` 319, `STOCK_BAJO` 15, `STOCK_ANOMALO` 99000, `UMBRAL_COBERTURA_DIAS` 14, `COLA_LARGA` 2.

Importarlo a una Google Sheet (coma como separador) y cargar `cn` como **texto**, para no perder los ceros a la izquierda. Al reemplazar la hoja, refrescar los campos de la fuente.

## Campos

| Campo | Qué es |
|---|---|
| `ranking` | Posición por unidades vendidas |
| `pct_ventas`, `pct_acumulado` | Peso del producto y suma acumulada, sobre las unidades |
| `estado` | `Agotado` (stock ≤ 0), `Stock bajo` (1 a 15), `OK` |
| `top100` | `Sí` si está entre los 100 primeros del ranking |
| `unidades_reales_est` | Unidades ÷ 27 |
| `ingreso_estimado_con_iva`, `pct_ingresos` | Unidades estimadas × precio, y su peso sobre el total |
| `cobertura_dias` | Stock ÷ (unidades estimadas ÷ 319). Vacío si el stock es 0, hay menos de 6 unidades estimadas, es un pack o el stock es anómalo |
| `rotura_inminente` | `Sí` si la cobertura es menor a 14 días |
| `es_pack` | CN con sufijo de pack (`-P3`, `- P2`, `-PD`) |
| `stock_anomalo` | Stock ≥ 99.000 (packs sin gestión de stock propia) |
| `cola_larga` | 2 unidades estimadas o menos |

## Estilo de la página

Igual que las demás: fondo `#F6F7F9`, recuadros blancos con borde `#E2E6EB`, cartel amarillo (`#FEF3C7`, texto `#6B3F03`):

> Provisorio: acumulado 2026 a la fecha, sin detalle por fecha. Stock al 15-11-2026, cobertura e ingresos estimados.

## Elementos

Todas las tarjetas con valor grande y etiqueta chica. Colores: rojo para lo agotado, naranja para rotura inminente, gris para el resto. `Cross-filtering` desactivado en cada gráfico.

| Tarjeta | Fórmula |
|---|---|
| Productos agotados (293) | `SUM(CASE WHEN estado = 'Agotado' THEN 1 ELSE 0 END)` |
| Agotados en el top 100 (15) | `SUM(CASE WHEN estado = 'Agotado' AND top100 = 'Sí' THEN 1 ELSE 0 END)` |
| % de ventas en agotados (11,18 %) | `SUM(CASE WHEN estado = 'Agotado' THEN pct_ventas END)` |
| % de ingresos en agotados (22,78 %) | `SUM(CASE WHEN estado = 'Agotado' THEN pct_ingresos END)` |
| Rotura inminente (9) | `SUM(CASE WHEN rotura_inminente = 'Sí' THEN 1 ELSE 0 END)` |
| Cola larga (680) | `SUM(CASE WHEN cola_larga = 'Sí' THEN 1 ELSE 0 END)` |

Tabla **"Agotados con más ventas"**: filtro `estado = Agotado`; columnas `producto`, `ranking`, `stock`, `pct_ventas`; orden por `ranking` ascendente.

Tabla **"Rotura inminente"**: filtro `rotura_inminente = Sí`; columnas `producto`, `stock`, `cobertura_dias` ("Días de cobertura"), `ranking`; orden por `cobertura_dias` ascendente. Debe mostrar 9 filas.

## Trampas

- No usar `COUNT_DISTINCT(cn)`: pierde las filas sin CN y los duplicados (da 289 agotados en lugar de 293).
- `top100` y `estado` deben ser dimensiones; si Looker las toma como métricas muestra `1` en lugar de `Sí`.
- Una tabla sin filtro de `rotura_inminente` muestra las 1.226 filas con cobertura vacía.
- `pct_*` en formato porcentaje, o se ve `0,23` en lugar de `22,78 %`.


## Formato y origen (ajustes del revisor, 20-nov-2026)

- Pie de página: "Fuente: export de PrestaShop, 1-ene a 15-nov-2026. Stock al 15-11-2026."
- Los datos salen de un CSV simulado: el cartel "Provisorio" se mantiene.

## Para cuando llegue la API

Reemplazar por la versión con fechas: ventas por producto y mes, stock real (con foto diaria), margen con el coste de Farmatic y Ads por producto (`Offer ID`). Ver `docs/guia-producto-stock.md`.
