# Dashboard Ferro Mauri — esquema v0 (borrador)

Objetivo: una sola fuente de verdad para ventas, pauta, medición y stock, antes de montar los agentes.
Criterio de cierre de la fase 1 (del roadmap): **las ventas del tablero cuadran con PrestaShop**.

## Arquitectura

Fuentes → carga cruda → modelo (tablas limpias) → vistas del dashboard → alertas.

| Fuente | Vía de carga | Frecuencia | Estado |
|---|---|---|---|
| PrestaShop | Webservice API o lectura de la base de datos | Diaria (idealmente cada hora) | Por definir |
| Google Ads | Data Transfer Service a BigQuery, o API | Diaria | Necesita acceso de administrador |
| GA4 | Export nativo a BigQuery (sin histórico) + Data API para histórico | Diaria | Necesita acceso de administrador |
| Search Console | Bulk export a BigQuery + API para histórico | Diaria | Necesita acceso de administrador |
| Farmatic (ERP) | Export de archivos o API, a definir con el proveedor | Diaria | Bloqueado: falta contacto del proveedor |
| Costes fijos | Tabla manual (agencia, María, hosting, licencias) | Mensual | Se puede cargar ya, con datos del deck |

## Modelo de datos (tablas)

| Tabla | Grano | Campos clave |
|---|---|---|
| `fact_orders` | 1 fila por pedido | fecha, importe sin IVA, estado, método de envío, coste de envío cobrado, gclid/UTM si existen |
| `fact_order_lines` | 1 fila por línea de pedido | pedido, producto, unidades, precio |
| `dim_product` | 1 fila por producto | categoría, precio de venta, **coste (Farmatic)**, stock actual |
| `stock_snapshot` | producto × día | stock |
| `fact_ads_daily` | campaña × día | inversión, clics, impresiones, conversiones, valor de conversión |
| `fact_ga4_daily` | fuente/medio × día | sesiones, transacciones, ingresos |
| `fact_gsc_daily` | página × consulta × día | clics, impresiones, posición |
| `fact_costs_monthly` | concepto × mes | importe, fuente |

## Vistas del dashboard

### 1. Resumen
- Ventas, pedidos, ticket medio (mes y acumulado de 12 meses).
- Margen bruto estimado (17 % medicamentos, 30 % parafarmacia, hasta tener Farmatic).
- Coste digital del mes frente al margen: la métrica central del diagnóstico.
- Inversión en Ads y ROAS.

### 2. Calidad de medición
- Pedidos PrestaShop frente a pedidos GA4, y frente a conversiones de Ads.
- Porcentaje de cobertura por mes (hoy: ≈27 %).
- Es el control de cierre de la fase 1.

### 3. Pauta (Google Ads)
- Inversión, clics, conversiones y ROAS por campaña y por mes.
- **ROAS reportado frente a ROAS real**: real = ventas de PrestaShop atribuibles dividido por el coste, con las tres definiciones del deck (solo inversión, más gestión, más agencia).
- Línea de equilibrio en 6x.
- Control del tope de inversión (1.500 €/mes).

### 4. Producto y stock
- Ventas y margen por categoría y por producto.
- **Productos sin stock con pauta activa** (cruce de Ads con PrestaShop): caso de Olistic Women, Next Women y NS Cardioprotect.
- Peso de productos para los ojos (35 % de las ventas).

### 5. SEO
- Clics, impresiones y posición media (Search Console).
- Tráfico orgánico de GA4, para contrastar con el caso de éxito de iSocialWeb.
- Páginas con más impresiones y menos clics.

### 6. Envíos
- Porcentaje de pedidos sin envío pagado (hoy: 71 %).
- Coste de transporte por pedido y proporción de Click & Go.
- Bloqueado hasta tener el coste real de transporte.

### 7. Email (fase 2)
- Reposición de productos para los ojos y carrito abandonado.
- Se agrega cuando exista base legal para el email marketing.

## Alertas (las que luego consumen los agentes)

| Alerta | Condición |
|---|---|
| Campaña de medicamentos activa | Gasto > 0 en campañas de medicamentos |
| Tope superado | Inversión del mes > 1.500 € |
| Pauta sobre producto agotado | Stock = 0 y campaña activa |
| Medición desalineada | Diferencia PrestaShop frente a GA4 por encima del umbral definido |
| ROAS bajo | ROAS real por debajo de 6x en un periodo definido |

## Hoja de ruta de construcción

- **v0:** PrestaShop + Google Ads + GA4 + costes manuales. Vistas 1, 2 y 3.
- **v1:** + Search Console. Vista 5 y alertas.
- **v2:** + Farmatic. Margen real por producto (vista 4).
- **v3:** + envíos y email. Vistas 6 y 7.

## Preguntas abiertas
- PrestaShop: ¿Webservice API o lectura directa de la base de datos?
- ¿Se captura `gclid` o UTM en los pedidos? Sin eso, la atribución de ventas a Ads es una aproximación.
- Farmatic: formato de exportación (archivo o API) y frecuencia.
- Herramienta de visualización: Looker Studio (rápida, limitada) o Metabase (más flexible, necesita hosting).
- ¿Dónde vive la base de datos? Recomendado: en la cuenta del cliente (BigQuery).
