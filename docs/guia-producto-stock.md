# Guía: página "Producto y stock" (Looker Studio)

Objetivo: ver qué productos venden y dejan margen, cuáles no tienen stock y cuál es el equilibrio de ROAS de cada uno (1 ÷ margen).

> Datos simulados (`SIMULADO_*.csv`). Los nombres de los menús de Looker Studio pueden variar.

## Fuente y campos

- Fuente nueva: `ventas_producto_mes` (desde `data/simulated/SIMULADO_ventas_producto_mes.csv`, vía Google Sheets). `mes` como Fecha (AAAA-MM-DD).
- Campos calculados (Add a field en la fuente):
  - `coste_total` = `unidades * coste_unitario`
  - `margen_eur` = `ventas_sin_iva - coste_total`
  - `margen_pct` = `SUM(margen_eur) / SUM(ventas_sin_iva)`, formato porcentaje
  - `equilibrio` = `SUM(ventas_sin_iva) / SUM(margen_eur)`, 1 decimal (es 1 ÷ margen)
- `stock` es una foto mensual: no se suma. En tablas usar el agregado Máx. con rango del último mes.

## Estilo de la página

Igual que Pauta: ancho 1280, fondo `#F6F7F9`, recuadros blancos con borde `#E2E6EB`, cartel amarillo de "Datos simulados". Cartel rojo (`#FDE7E4`, texto `#8A1C12`) si hay productos sin stock.

## Elementos

1. **Selector de fechas** (arriba a la derecha): mes en curso.
2. **Tarjetas:** Ventas sin IVA, Margen (€), Margen (%), Productos sin stock (conteo; ver trampa 2).
3. **Ventas por categoría:** barras horizontales, dimensión `categoria`, métrica `ventas_sin_iva`. Rango Auto.
4. **Margen por categoría:** barras, dimensión `categoria`, métrica `margen_pct`.
5. **Tabla por producto:** Producto, Categoría, Unidades, Ventas, Margen %, Equilibrio, Stock (Máx.). Rango: último mes. Formato condicional:
   - Stock = 0 → rojo claro.
   - Stock entre 1 y 20 → amarillo claro (stock bajo).
6. **Ventas por mes y categoría:** líneas o barras apiladas, dimensión `mes` (año-mes), desglose `categoria`. Rango Custom (12 meses) para que el selector no la filtre.

## Trampas

- Desactivar Cross-filtering en cada gráfico: Setup → Chart interactions.
- Productos sin stock: la tarjeta necesita un campo `sin_stock` = `CASE WHEN stock = 0 THEN 1 ELSE 0 END`, sumado en el último mes. Si la suma da más de un mes, el rango no está en Custom.
- El margen sale del `coste_unitario` simulado. Con Farmatic se reemplaza por el coste real.

## Pendiente con datos reales

- **Productos sin stock con pauta activa:** requiere una tabla de Ads por producto (`fact_ads_product_daily`, de Google Ads / Merchant Center). Hoy `ads_diario` es por campaña. Cuando exista: blend `ventas_producto_mes` + ads por producto, filtro `stock = 0` y `inversion > 0`.
- **ROAS por producto frente a su equilibrio** y clasificación (candidato a más inversión / recortar): misma dependencia.
- **Peso de productos para los ojos (35 %):** se ve en el gráfico 3 con la categoría `ojos`.
