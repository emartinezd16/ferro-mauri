# Guía: página "Producto y stock" (Looker Studio)

Objetivo: ver en qué productos conviene invertir más en Ads, cuáles recortar y cuáles tienen la pauta activa sin stock. Cada producto se compara con su propio equilibrio (1 ÷ su margen), no con un 6x fijo.

> Datos simulados (`SIMULADO_*.csv`). Los nombres de los menús de Looker Studio pueden variar. El boceto está en el lienzo de diseño (`Producto y stock`); en Looker Studio queda parecido, no idéntico.

## Fuente y campos

- Fuente: `producto_mes` (una fila por producto y mes). Columnas: `mes`, `producto`, `categoria`, `unidades`, `ventas_sin_iva`, `coste_unitario`, `stock`, `inversion`, `valor_conversion`. `mes` como Fecha (AAAA-MM-DD).
- Si la hoja ya tiene `ventas_producto_mes`, agregar las columnas `inversion` y `valor_conversion` (mismo orden de filas) y refrescar los campos de la fuente.
- Campos calculados (Add a field en la fuente):
  - `margen_eur` = `ventas_sin_iva - unidades * coste_unitario`
  - `margen_pct` = `SUM(margen_eur) / SUM(ventas_sin_iva)`, porcentaje
  - `equilibrio` = `SUM(ventas_sin_iva) / SUM(margen_eur)`, 1 decimal
  - `roas` = `SUM(valor_conversion) / SUM(inversion)`, 1 decimal
  - `que_hacer` (por fila, no agregado):
    ```
    CASE
      WHEN stock = 0 AND inversion > 0 THEN 'Sin stock con pauta'
      WHEN valor_conversion / inversion < ventas_sin_iva / (ventas_sin_iva - unidades * coste_unitario) THEN 'Recortar o revisar'
      WHEN valor_conversion / inversion >= 1.25 * ventas_sin_iva / (ventas_sin_iva - unidades * coste_unitario) THEN 'Más inversión'
      ELSE 'Mantener'
    END
    ```
  - `grupo_ojos` = `CASE WHEN categoria = 'ojos' THEN 'Ojos' ELSE 'Resto' END`
- `stock` es una foto mensual: no se suma, y el rango debe ser un solo mes.

## Estilo de la página

Igual que Pauta: ancho 1280, fondo `#F6F7F9`, recuadros blancos con borde `#E2E6EB`, cartel amarillo (`#FEF3C7`, texto `#6B3F03`) con "Datos simulados: no son cifras reales".

## Elementos

1. **Selector de fechas** (arriba a la derecha): dejarlo en el último mes completo (1 al 31 de octubre de 2026).
2. **Tres tarjetas** (Scorecard, rango Auto). Todas cuentan productos con `COUNT_DISTINCT(CASE WHEN que_hacer = '…' THEN producto END)`:
   - **Candidatos a más inversión** = `'Más inversión'`. Nota: "ROAS bien por encima de su equilibrio y con stock". Número verde.
   - **Para recortar o revisar** = `'Recortar o revisar'`. Nota: "ROAS por debajo de su equilibrio". Número rojo.
   - **Sin stock con pauta activa** = `'Sin stock con pauta'`. Nota: "se paga por clics que no pueden vender". Número naranja.
3. **Tabla "Dónde conviene invertir más en Ads":**
   - Dimensiones: `producto`, `categoria`, `que_hacer` (no agregar `mes`).
   - Métricas: `ventas_sin_iva` (renombrar "Ventas del mes"), `margen_pct` ("Margen"), `equilibrio`, `roas`, `stock` (agregado Máx.).
   - Orden: `que_hacer` o `roas` descendente. Rango Auto.
   - Formato condicional sobre `que_hacer`: "Más inversión" verde (`#DDF3E6`), "Recortar o revisar" rojo (`#FDE7E4`), "Sin stock con pauta" ámbar (`#FDEFC9`).
   - Pie de texto: "Más inversión: ROAS al menos 25 % sobre el equilibrio y con stock. El ROAS histórico no garantiza el mismo retorno al gastar más: sirve para decidir qué probar."
4. **Peso de los productos para los ojos:** una sola barra, tipo Stacked bar 100 % (o barra horizontal apilada), dimensión de desglose `grupo_ojos`, métrica `ventas_sin_iva`. Rango Custom (12 meses). Nota: "35 % de las ventas (cifra del deck)".


## Formato y origen (ajustes del revisor, 20-nov-2026)

- Pie de página: "Fuente: ventas y stock de PrestaShop (cifras simuladas); inversión y conversión de Google Ads."
- Ventas del mes en € sin decimales.
- `que_hacer` ya no tiene la regla "Pausar: medicamentos": los medicamentos se evalúan por ROAS como el resto. Pendiente validar con legal.

## Trampas

- Desactivar Cross-filtering en cada gráfico: Setup → Chart interactions.
- Si la tabla muestra muchas filas repetidas por producto, quedó `mes` como dimensión o el rango abarca varios meses.
- Si la tarjeta de sin stock da un número alto, el rango abarca varios meses (el stock se cuenta una vez por mes).
- `que_hacer` es por fila: funciona porque con un mes seleccionado hay una fila por producto.
- Márgenes salen de `coste_unitario` simulado; con Farmatic se reemplaza por el coste real.

## Pendiente con datos reales

- La tabla de Ads por producto (`fact_ads_product_daily`, de Google Ads / Merchant Center) reemplaza las columnas simuladas `inversion` y `valor_conversion`.
- Margen real por producto: requiere Farmatic.
