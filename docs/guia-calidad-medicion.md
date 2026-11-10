# Guía: página "Calidad de medición" (Looker Studio)

Objetivo: mostrar qué porcentaje de los pedidos reales de PrestaShop llega a GA4 y a Google Ads. Es el control de cierre de la fase 1: las ventas del tablero deben cuadrar con PrestaShop.

> Los datos actuales son simulados (`SIMULADO_*.csv`, columna `es_simulado`). Dejar visible el aviso en la página. Los nombres de los menús de Looker Studio pueden variar: verificar en la interfaz.

## Fuentes y columnas

| Fuente | Columnas usadas | Grano |
|---|---|---|
| `pedidos` (PrestaShop) | `pedido_id`, `fecha`, `importe_sin_iva` | 1 fila por pedido |
| `ga4_diario` | `fecha`, `transacciones`, `ingresos` | fecha × fuente/medio |
| `ads_diario` | `fecha`, `conversiones`, `valor_conversion` | fecha × campaña |

Al conectar cada hoja, fijar `fecha` como tipo **Fecha (AAAA-MM-DD)**. Con fechas ISO no hace falta campo calculado de fecha.

## Combinación de datos (Blend)

1. Crear una combinación con `pedidos` como tabla izquierda.
2. Unir `ga4_diario` y `ads_diario` por `fecha`, con tipo **Combinación externa izquierda**.
3. Métricas de cada tabla:
   - `pedidos`: **Record Count** (cuenta de pedidos) y `importe_sin_iva` (suma).
   - `ga4_diario`: `transacciones` (suma) e `ingresos` (suma).
   - `ads_diario`: `conversiones` (suma) y `valor_conversion` (suma).
4. Dimensión de la combinación: `fecha`. Para la vista mensual, usar `fecha` con granularidad **Año-Mes** en cada gráfico.

## Campos calculados

Crearlos en la combinación. Sustituir los nombres de métrica por los que muestre la interfaz.

| Campo | Fórmula | Qué mide |
|---|---|---|
| Cobertura de pedidos GA4 | `SUM(transacciones) / SUM(Record Count)` | % de pedidos reales que GA4 registra (hoy ≈27 %) |
| Cobertura de ventas GA4 | `SUM(ingresos) / SUM(importe_sin_iva)` | % de la facturación que GA4 registra (hoy ≈42 %) |
| Cobertura de pedidos Ads | `SUM(conversiones) / SUM(Record Count)` | % de pedidos que Ads atribuye a anuncios |
| Pedidos sin medir | `SUM(Record Count) - SUM(transacciones)` | Pedidos que GA4 no vio |

Formato de los tres primeros: **Porcentaje**.

## Gráficos de la página

1. **Scorecards (arriba):** pedidos totales, transacciones GA4, cobertura de pedidos GA4, cobertura de ventas GA4.
2. **Serie mensual (líneas):** pedidos frente a transacciones GA4 y a conversiones de Ads, por mes.
3. **Cobertura por mes (barras):** cobertura de pedidos GA4, con línea de referencia en 100 %.
4. **Tabla mensual:** mes, pedidos, transacciones, cobertura de pedidos, ventas PrestaShop, ingresos GA4, cobertura de ventas. Formato condicional: cobertura < 50 % en rojo, ≥ 90 % en verde.
5. **Cartel fijo:** "Datos simulados: no son cifras reales" mientras haya fuentes simuladas.

## Control de cierre

- Con datos reales, la fase 1 se cierra cuando las **ventas del tablero cuadran con PrestaShop**. Esta página mide cuánto falta para eso.
- Con datos simulados, solo se valida que las fórmulas y los gráficos funcionan. La cobertura simulada es aleatoria (30–75 % por mes) y no representa la realidad.

## Pendiente con datos reales

- Cargar el export de pedidos de PrestaShop (enero a octubre) en `data/inbox/`.
- Octubre queda incompleto: Ads y GA4 llegan solo hasta el 27/10.
- Si se captura `gclid` o UTM en los pedidos, se puede medir la atribución por campaña; sin eso, es una aproximación.
