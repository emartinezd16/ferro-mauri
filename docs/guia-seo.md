# Guía: página "SEO" (Looker Studio)

Objetivo: ver cuánto tráfico trae Google sin pagar, y detectar páginas que aparecen mucho y reciben pocos clics (candidatas a mejorar título y descripción).

> Datos simulados (`SIMULADO_*.csv`). Los nombres de los menús de Looker Studio pueden variar. El boceto está en el lienzo de diseño (`SEO`); en Looker Studio queda parecido, no idéntico.

## Fuente y campos

- Fuente nueva: `search_console_diario` (desde `data/simulated/SIMULADO_search_console_diario.csv`, vía Google Sheets). Columnas: `fecha`, `pagina`, `clics`, `impresiones`, `posicion`. `fecha` como Fecha (AAAA-MM-DD).
- Campos calculados (Add a field en la fuente):
  - `ctr` = `SUM(clics) / SUM(impresiones)`, porcentaje con 1 decimal
  - `posicion_media` = `SUM(posicion * impresiones) / SUM(impresiones)`, 1 decimal (ponderada por impresiones; el promedio simple distorsiona)

## Estilo de la página

Igual que las otras páginas: fondo `#F6F7F9`, recuadros blancos con borde `#E2E6EB`, cartel amarillo (`#FEF3C7`, texto `#6B3F03`) con "Datos simulados: no son cifras reales. Esta vista llega en la v1 del roadmap, cuando haya acceso a Search Console."

## Elementos

1. **Selector de fechas** (arriba a la derecha): mes en curso (1 al 31 de octubre de 2026).
2. **Cuatro tarjetas** (Scorecard, rango Auto):
   - **Clics orgánicos** = `clics` (suma).
   - **Impresiones** = `impresiones` (suma).
   - **CTR medio** = `ctr`.
   - **Posición media** = `posicion_media`.
3. **Tabla "Páginas con muchas impresiones y pocos clics":**
   - Dimensión: `pagina`. Métricas: `impresiones`, `clics`, `ctr`, `posicion_media`.
   - Orden: `impresiones` descendente. Rango Auto.
   - Formato condicional solo sobre `ctr`:
     - Datos simulados (todas las páginas rondan 6 %): menor que 6,3 % rojo claro (`#FDE7E4`, texto `#8A1C12`), menor que 6,6 % amarillo (`#FDEFC9`, texto `#6B3F03`), el resto verde (`#DDF3E6`, texto `#14532D`).
     - Con datos reales: menor que 1,5 % rojo, menor que 3 % amarillo.
   - Texto debajo: "Aparecen en Google pero casi nadie entra: candidatas a mejorar título y descripción."
4. **Bloque de texto "Tráfico orgánico frente al caso de éxito de la agencia":** Text box con: "La agencia publica +59 % de transacciones y +34 % de tráfico orgánico en 12 meses. Hipótesis por validar: esas cifras salen de GA4, que mide solo una parte de las ventas. Aquí se contrastan con PrestaShop y Search Console."
5. **Opcional, transacciones orgánicas de GA4:** línea por mes con `transacciones` de `ga4_diario`, filtro `fuente_medio = google / organic`. Rango Custom (12 meses). El boceto no lo incluye.


## Formato y origen (ajustes del revisor, 20-nov-2026)

- Pie de página: "Fuente: Google Search Console."
- Encabezados de la tabla en español: Página, Impresiones, Clics en url, URL CTR, Posición media (renombrar la métrica en Setup).
- Fijar el orden en Setup → Sort: `Impresiones` descendente. Al renombrar o hacer clic en un encabezado puede quedar el orden por Página; el export a PDF toma el orden guardado en Setup, no el de la vista.

## Trampas

- Desactivar Cross-filtering en cada gráfico: Setup → Chart interactions.
- Si una página aparece repetida, `fecha` quedó como dimensión de la tabla.
- El CTR es una proporción: en las reglas de formato condicional los umbrales van como `0,063` y `0,066` (no `6,3`). Con `6,3` toda la columna sale del mismo color.
- En Looker la regla de más abajo gana a las de arriba. Orden correcto: 1) `menor que 0,066` amarillo, 2) `menor que 0,063` rojo, 3) `mayor o igual que 0,066` verde. Con `igual que` el verde no se aplica.
- Los umbrales de CTR de la demo no valen para datos reales: las páginas de ficha suelen estar entre 1 % y 5 %.

## Pendiente con datos reales

- Search Console exportado a BigQuery (acceso de administrador pendiente) y el histórico vía API.
- Cruce con PrestaShop para validar el +59 % de transacciones de la agencia.
