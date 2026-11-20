# Guía: página "Resumen" (Looker Studio)

Objetivo: mostrar en una pantalla la métrica central del diagnóstico: cuánto del margen bruto se va en coste digital, y cómo rinde la pauta frente a su equilibrio.

> Esta página usa las cifras del diagnóstico (deck de noviembre de 2026), no los CSV simulados: los simulados dan otros totales (ventas 220.748 €, ROAS 5,25). Los márgenes están por validar con Farmatic. Los nombres de los menús de Looker Studio pueden variar.

## Fuente

Una hoja nueva de Google Sheets, `resumen_diagnostico`, cargada a mano (formato largo):

| bloque | concepto | valor |
|---|---|---|
| ventas | ventas_12m | 287447 |
| ventas | pedidos_mes | 556 |
| costes | Agencia iSocialWeb | 2619 |
| costes | Resto | 4354 |
| comparativa | Margen con 17 % | 4080 |
| comparativa | Margen con 30 % | 7200 |
| comparativa | Coste digital | 6973 |
| roas | ROAS real | 3 |
| roas | ROAS octubre | 1,7 |

- `valor` como número. Si la hoja está en configuración regional española, el decimal va con coma (`1,7`); con punto queda como texto.
- Sin fechas: esta página no lleva selector de fechas.
- Cada concepto aparece una sola vez en la hoja: repetirlo en dos bloques duplica la suma en las tarjetas filtradas por `concepto`.
- Los dos márgenes son escenarios sobre las mismas ventas (≈24.000 €/mes), no se suman: 17 % = piso (todo medicamentos), 30 % = techo (todo parafarmacia).
- Campos calculados: `margen_restante_17` = `SUM(CASE WHEN concepto = 'Margen con 17 %' THEN valor END) - SUM(CASE WHEN concepto = 'Coste digital' THEN valor END)` (−2.893 €) y `margen_restante_30` con `'Margen con 30 %'` (+227 €).

## Estilo de la página

Igual que las otras: fondo `#F6F7F9`, recuadros blancos con borde `#E2E6EB`, cartel amarillo (`#FEF3C7`, texto `#6B3F03`) con "Cifras del diagnóstico (deck de noviembre de 2026). Los márgenes están por validar con Farmatic."

## Elementos

1. **Cuatro tarjetas** (Scorecard, métrica `valor` suma; cada una con su filtro en Setup → Add a filter → Include):
   - **Ventas online, 12 meses:** `concepto` = `ventas_12m`. Formato número con símbolo € al final. Nota: "sin IVA (PrestaShop)".
   - **Pedidos al mes:** `concepto` = `pedidos_mes`. Nota: "5.564 de enero a octubre".
   - **Margen bruto estimado:** dos tarjetas, una por escenario: `concepto` = `Margen con 17 %` (4.080 €/mes) y `concepto` = `Margen con 30 %` (7.200 €/mes). Nota: "rango mensual según mezcla de ventas".
   - **Coste digital:** `bloque` = `costes` (suma 6.973 €/mes). Número en rojo `#B42318`. Nota: "agencia: 2.619 €".
2. **Coste digital frente al margen** (recuadro con título y subtítulo "La métrica central del diagnóstico: cuánto del margen se va en el coste digital"):
   - Gráfico de barras horizontales, dimensión `concepto`, métrica `valor`, filtro `bloque` = `comparativa`. Márgenes en `#0F766E` (17 %) y `#5EAA9F` (30 %), coste en `#B42318`.
   - Debajo, dos tarjetas con `margen_restante_17` (−2.893 €/mes) y `margen_restante_30` (+227 €/mes) y el texto "Margen que queda tras el coste digital".
3. **ROAS de Google Ads:**
   - Barras horizontales, dimensión `concepto`, métrica `valor`, filtro `bloque` = `roas`. Eje X de 0 a 7. Línea de referencia constante en 6 ("Equilibrio 6x").
   - Sin leyenda (Style → Legend: None): la serie "valor" no aporta.
   - Texto: "Equilibrio: 6x (con 17 % de margen). Por debajo de esa línea cada euro de anuncio pierde plata."
4. **A dónde va el coste digital:** barras agrupadas (no apiladas), una barra por partida. Dimensión: un campo constante `todo` = `'Coste'`; desglose: `concepto`; métrica `valor`; filtro `bloque` = `costes`. Style → Show data labels, formato Moneda € sin decimales (4.354 € y 2.619 €); se mantiene la leyenda (Resto, Agencia iSocialWeb). Texto: "Agencia iSocialWeb · 2.619 € (38 %) · Resto · 4.354 € (62 %). Pendientes de cuantificar: transporte, Opiniones Verificadas, Mailjet, módulos."

## Formato (ajustes del revisor, 20-nov-2026)

- Todas las tarjetas y gráficos en € van con precisión 0 (métrica → lápiz → Tipo: Moneda → Euro, 0 decimales).
- El aviso amarillo cumple de línea de origen: no lleva pie "Fuente" aparte.
- La configuración regional no se puede forzar en Looker: separadores de miles y decimales (`2,185 €`, `8.75%`) dependen del idioma del navegador de quien mira.

## Trampas

- Cada tarjeta y gráfico necesita su filtro. Sin filtro suma todas las filas de la hoja.
- Desactivar Cross-filtering en cada gráfico: Setup → Chart interactions.
- Las cifras son estáticas: cambiarlas es editar la hoja, no el informe.

## Pendiente con datos reales

- Ventas, pedidos y ROAS salen de PrestaShop y Google Ads (conectados a BigQuery) en lugar de la hoja.
- Margen real por producto con Farmatic.
- Costes de transporte, Opiniones Verificadas, Mailjet y módulos, hoy sin cuantificar.
