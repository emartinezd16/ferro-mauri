# Ferro Mauri — resumen del proyecto

Estado al 2026-11-10. Detalle: `.claude/PROJECT_CONTEXT.md` (contexto) y `docs/dashboard-esquema.md` (diseño del dashboard).

## Qué es

Farmacia Ferro Mauri (Sants, Barcelona). Contacto: Joan. Operadora del ecommerce: María.
Vende ≈287.000 € al año online (sin IVA), ≈556 pedidos al mes. El 35 % son productos para los ojos.

Plan en dos etapas:

1. **Dashboard de datos** (primero).
2. **Stack de agentes** sobre el dashboard: email, pauta, SEO y contenido, stock y precios.
   Nada se publica ni se gasta sin aprobación; el farmacéutico aprueba lo que habla de salud.

El dashboard va primero porque la medición actual no es fiable: GA4 ve solo ≈27 % de los pedidos y ≈42 % de las ventas. Sin datos confiables, los agentes optimizarían a ciegas.

## Hallazgos del diagnóstico

- Costes digitales ≈6.973 €/mes; la agencia iSocialWeb es la mayor partida (2.619 €).
- ROAS real de Google Ads: 3x frente a un equilibrio de 6x. En octubre bajó a 1,7x.
- Campaña de medicamentos en Google: puede suspender la cuenta de Ads.
- Precio de coste visible en la web.
- Accesos (Ads, Merchant Center, GTM, hosting, PrestaShop) en manos de la agencia.
- Web lenta y sitemap roto.
- Superventas sin stock con la pauta activa.
- Fichas con promesas de salud (riesgo legal).

## Glosario

| Término | Qué significa |
|---|---|
| **Valor de conversión** | Euros de ventas que Google Ads atribuye a los anuncios. Es facturación, no ganancia. |
| **ROAS** | Facturación por cada euro gastado en anuncios: valor de conversión ÷ gasto. ROAS 3x = 3 € de venta por 1 € de anuncio. |
| **Equilibrio (6x)** | ROAS mínimo para no perder plata: 1 ÷ margen. Con margen del 17 % (medicamentos) ≈ 6x; con 30 % (parafarmacia) ≈ 3,3x. Márgenes **por validar con Farmatic**. |
| **Cobertura de medición** | Porcentaje de los pedidos reales de PrestaShop que GA4 registra (hoy ≈27 %). |
| **Blend** | En Data Studio, unir dos fuentes por una clave común (aquí, la fecha). |

En el informe, la regla "ROAS < 6" pinta de rojo las campañas por debajo del equilibrio.

## Qué se hizo

- **Informe v0 en Data Studio** ("Ferro Mauri - Dashboard v0"), con 3 fuentes: pedidos, `ga4_diario`, `ads_diario`.
  - Datos **simulados** (`SIMULADO_*.csv`): no presentarlos al cliente como reales.
  - Vía CSV → Google Sheets → conector de Sheets, con fechas ISO (YYYY-MM-DD).
  - Las 5 páginas están armadas: Resumen, Calidad de medición, Pauta, Producto y stock y SEO. Guías de armado en `docs/guia-*.md`.
  - Resumen usa las cifras del deck (hoja manual `data/manual/resumen_diagnostico.csv`), no los datos simulados.
  - Producto y stock usa `SIMULADO_producto_mes.csv` (ventas + Ads por producto simulado).
  - Estado del dashboard v0: completo en contenido. Diferencias de estilo con los bocetos (fuente, bordes, colores de gráficos, encabezados de tabla) sin resolver.
- **Repo** `emartinezd16/ferro-mauri` (privado): pipeline dlt en Docker, DuckDB en desarrollo y BigQuery en producción. La carga de pedidos desde CSV funciona (`make load-orders`).

## Qué sigue

1. Pedir accesos y el export de pedidos (`docs/accesos.md`) para pasar de datos simulados a reales.
2. Opcional en Resumen: tarjeta de margen restante (4.307 €/mes) y subtítulos.
3. Pulir el estilo para acercarlo a los bocetos, si se quiere mostrar al cliente.
4. Vista de oportunidad por producto con Ads real por producto (ver sección siguiente).

Roadmap de 13 semanas:

| Semanas | Fase |
|---|---|
| 1 | Llaves y cortes seguros: accesos de administrador, pausar medicamentos, tope de 1.500 € en Ads |
| 1–6 | Tablero y datos (cierra cuando las ventas del tablero cuadran con PrestaShop) |
| 4–8 | Piloto de email |
| 6–10 | Salida de la agencia |
| 8–13 | Contenido con agentes |

## Idea: dónde invertir más en Ads, por producto

Objetivo: ver qué productos conviene empujar con anuncios y en cuáles la inversión rinde poco.

- **Qué mostrar por producto:** gasto, valor de conversión, ROAS, margen, stock y su equilibrio propio (1 ÷ margen del producto, no un 6x fijo).
- **Cómo clasificar:**
  - ROAS por encima del equilibrio del producto y con stock → candidato a más inversión.
  - ROAS por debajo del equilibrio → recortar o revisar.
  - Stock en 0 con pauta activa → alerta (ya es un hallazgo).
- **Datos que faltan:** hoy `fact_ads_daily` tiene el grano campaña × día. Hace falta un reporte por producto de Google Ads/Merchant Center (nueva tabla, p. ej. `fact_ads_product_daily`) y el coste por producto de Farmatic (`dim_product`).
- **Límite a recordar:** el ROAS histórico describe lo gastado hasta hoy. Gastar más en un producto no garantiza el mismo retorno, porque suele bajar al crecer la inversión. Sirve para priorizar pruebas, no para proyectar ventas.
- **Dependencias:** accesos de lectura a Ads y Merchant Center, y Farmatic (v2 del esquema). Hasta entonces se puede prototipar con márgenes por categoría (17 % / 30 %).

## Bloqueos

- Acceso de lectura a Google Ads, GA4 y Search Console (a pedir a Joan). El acceso vía Windsor.ai está limitado por el plan gratuito (1 cuenta).
- Export real de pedidos y de productos más vendidos (a dejar en `data/inbox/`); con eso se escriben las vistas SQL.
- Accesos de administrador y acceso a PrestaShop API.
- Contacto del proveedor de Farmatic.
- Proyecto GCP del cliente sin decidir.
- Datos de Ads y GA4 hasta el 27/10: octubre incompleto.

## Reglas

- No guardar cuentas, correos de acceso ni credenciales en el repo.
- `conversacion-ferro-mauri.md` queda fuera del repo (`.gitignore`).
