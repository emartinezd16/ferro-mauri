# Guía: página "Pauta" (Looker Studio)

Objetivo: ver si la pauta de Google Ads rinde por encima del equilibrio (ROAS 6x) y si la inversión del mes respeta el tope de 1.500 €.

> Datos simulados (`SIMULADO_*.csv`). Los nombres de los menús de Looker Studio pueden variar. El boceto de referencia está en el lienzo de diseño (`Pauta`); en Looker Studio queda parecido, no idéntico.

## Fuente y campo

- Fuente: `ads_diario`. `fecha` como Fecha (AAAA-MM-DD).
- Campo calculado `roas` = `SUM(valor_conversion) / SUM(inversion)`, 2 decimales.
- Siempre cociente de sumas, nunca promedio ni suma de ratios por fila. Tipo Número (no Porcentaje), mostrado como `1,8x`.

## Estilo de la página

- **Theme and layout** → Layout: ancho 1280. Fondo de página `#F6F7F9`.
- Recuadros blancos detrás de cada gráfico (Insert → Rectangle, fondo `#FFFFFF`, borde `#E2E6EB`, esquinas redondeadas, Order → Send to back).
- Cartel amarillo (`#FEF3C7`, texto `#6B3F03`): "Datos simulados: no son cifras reales".
- Cartel rojo (`#FDE7E4`, texto `#8A1C12`): alerta por gasto en campaña de medicamentos.

## Elementos

1. **Selector de fechas** (arriba a la derecha): dejarlo en el mes en curso (1 al 31 de octubre).
2. **Tarjetas:** Inversión, Valor de conversión, ROAS y Conversiones (0 decimales), con una nota debajo ("tope: 1.500 €", "ventas que Google atribuye", "equilibrio: 6x").
3. **Barra del tope:** Bullet chart, métrica `inversion`, Target `1500`, rangos 1000 / 1500 / 2500. Default date range en Custom (mes en curso).
4. **ROAS por mes:** línea con `roas`, eje Y de 4 a 7, línea de referencia constante en 6 ("Equilibrio 6x"). Default date range Custom (12 meses) para que el selector no la filtre.
5. **Tabla por campaña:** Campaña, Inversión, Valor de conversión, ROAS. Formato condicional solo en ROAS: < 6 rojo claro, ≥ 6 verde claro.
6. **Barras de ROAS por campaña:** barras horizontales, eje 0 a 10, línea de referencia constante en 6.


## Formato y origen (ajustes del revisor, 20-nov-2026)

- Pie de página con la fuente: "Fuente: Google Ads." (texto chico, abajo a la izquierda).
- € sin decimales en tarjetas y en la columna Costo de la tabla (precisión 0; no usar formato compacto `2.08K`).
- Tabla por campaña: las 5 filas deben verse enteras. Si la última sale cortada, estirar la tabla hacia abajo y revisar que no pise el pie.

## Trampas

- Un clic en un gráfico filtra toda la página (filtro cruzado). Desactivarlo en cada gráfico: Setup → Chart interactions → quitar Cross-filtering.
- El selector de fechas filtra solo los gráficos con rango Auto. Los gráficos con rango Custom lo ignoran.

## Pendiente con datos reales

- Bloque "ROAS reportado frente a real": requiere el export de pedidos de PrestaShop y las tres definiciones de coste del deck.
- Tarjeta "Campañas bajo el equilibrio": no se armó (necesita un cálculo por campaña).
