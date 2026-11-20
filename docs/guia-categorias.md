# Guía: página "Categorías" (Looker Studio)

Objetivo: comparar categorías por ventas, margen y ROAS frente a su equilibrio, para ver dónde rinde la pauta.

> Datos simulados (`SIMULADO_*.csv`). Mantener visible el cartel "Datos simulados: no son cifras reales".

## Cómo se arma

Duplicar la página "Producto y stock" (clic derecho en la página → Duplicar) y renombrarla **Categorías**. Hereda fondo, selector de fechas y cartel. Borrar las tres tarjetas y el gráfico "Peso de los productos para los ojos".

## Fuente y campos

- Fuente: `producto_mes`, la misma de "Producto y stock". Campos calculados: `margen_pct`, `equilibrio` y `roas` (ver `docs/guia-producto-stock.md`).

## Elementos

1. **Tabla "Ventas, margen y ROAS por categoría":**
   - Dimensión: `categoria`.
   - Métricas: Ventas del mes (`ventas_sin_iva`, € sin decimales), Margen (`margen_pct`, porcentaje), Equilibrio, ROAS e Inversión (`inversion`, € sin decimales).
   - Orden: Ventas del mes descendente. Rango Auto.
   - ROAS y Equilibrio van juntos: el ROAS de una categoría solo se interpreta frente a su propio equilibrio.
2. **Barras "Ventas por categoría":** barras horizontales, dimensión `categoria`, métrica `ventas_sin_iva`, etiquetas de datos en € sin decimales, sin leyenda (Style → Legend: None).
3. **Pie:** "Fuente: ventas y stock de PrestaShop (cifras simuladas); inversión y conversión de Google Ads."

## Trampas

- Mantener la tabla dentro de su recuadro: si se pasa, el paginador queda sobre el gráfico de abajo.
- Desactivar Cross-filtering en cada gráfico: Setup → Chart interactions.
- Al duplicar la página, la tabla conserva la dimensión `producto`: cambiarla a `categoria` y quitar la columna `que_hacer`.
