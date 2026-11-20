# Guía: página "Pauta y stock" (Looker Studio)

Objetivo: mostrar cuánto de la inversión en Ads se gasta en productos sin stock.

> Datos simulados (`SIMULADO_*.csv`). Mantener visible el cartel "Datos simulados: no son cifras reales".

## Cómo se arma

Duplicar la página "Producto y stock" (clic derecho → Duplicar) y renombrarla **Pauta y stock**. Dejar el selector de fechas, el cartel y la tarjeta "Sin stock con pauta activa"; borrar el resto.

## Fuente y campos

- Fuente: `producto_mes`, la misma de "Producto y stock".
- Campo calculado `inversion_sin_stock` = `SUM(CASE WHEN stock = 0 THEN inversion ELSE 0 END)`, Moneda € sin decimales.
- `stock` es una foto mensual: el rango debe ser un solo mes.

## Elementos

1. **Tarjeta "Inversión sin stock":** `inversion_sin_stock`.
2. **Tarjeta "% de la inversión sin stock":** `inversion_sin_stock / SUM(inversion)`, porcentaje.
3. **Tarjeta "Productos sin stock con pauta":** copiada de "Producto y stock".
4. **Tabla "Pauta en productos sin stock":**
   - Dimensión `producto`; métricas `categoria`, `inversion` (€ sin decimales, encabezado "Inversión"), `stock` y `roas`.
   - Filtro: `que_hacer` = `Sin stock con pauta`.
   - Orden fijado en Setup → Sort: `inversion` descendente (el export a PDF toma ese orden y no el de la vista).
5. **Pie:** "Fuente: ventas y stock de PrestaShop (cifras simuladas); inversión de Google Ads."

## Trampas

- Sin el filtro de `que_hacer`, la tabla muestra todos los productos con pauta, también los que tienen stock.
- Desactivar Cross-filtering en cada gráfico: Setup → Chart interactions.
