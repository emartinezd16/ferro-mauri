# Guía: conectar datos reales al dashboard (Looker Studio)

Objetivo: tomar el informe "Ferro Mauri - Dashboard v0" (datos simulados) y dejar una copia con datos reales de Google Ads, GA4 y Search Console.

> Los nombres de los menús de Looker Studio pueden variar. Los nombres de campos reales se confirman al conectar cada fuente.

## Quién lo hace

Una persona con acceso a Google Ads, GA4 y Search Console en su cuenta de Gmail. Esa cuenta será la propietaria de la copia.

## Antes de empezar

- El informe v0 debe estar compartido con esa cuenta como **editor**.
- No se arma de cero: se copia el informe y se cambian las fuentes.

## Pasos

1. **Copiar el informe.** Abrir el v0 → menú Archivo → Hacer una copia. Nombre sugerido: "Ferro Mauri - Dashboard (datos reales)". Dejar el v0 intacto como referencia.
2. **Crear las fuentes reales** (Recurso → Administrar fuentes de datos agregadas → Agregar una fuente de datos):
   - Google Ads
   - Google Analytics 4
   - Search Console (tipo "Impresiones del sitio" o "por URL", según la tabla de páginas)
3. **Reemplazar la fuente en cada gráfico.** Seleccionar el gráfico → Setup → Data source → elegir la real. Si un campo no se reasigna solo, elegirlo a mano.
4. **Recrear los campos calculados** en las fuentes reales: `roas`, `ctr`, `posicion_media`, `equilibrio` (ver cada `docs/guia-*.md`).
5. **Credenciales de datos.** En cada fuente: Credenciales de datos → "Propietario", para que quien mire el informe no necesite acceso a Ads, GA4 ni Search Console.
6. **Quitar los carteles amarillos** de "Datos simulados" en las páginas ya conectadas.
7. **Revisar contra la fuente.** Comparar un mes cerrado con la plataforma original (Ads, GA4, Search Console). Si no cuadra, no publicar.

## Checklist por página

| Página | Fuente real | Estado |
|---|---|---|
| Calidad de medición | PrestaShop (pedidos) + GA4 | Falta definir cómo llegan los pedidos |
| Pauta | Google Ads | Conector nativo |
| SEO | Search Console | Conector nativo |
| Producto y stock | Ads por producto + Farmatic | Pendiente: sin conector hoy |
| Resumen | Cifras del deck (hoja manual) | Se mantiene hasta tener las demás |

## Sin conector nativo

- **Pedidos de PrestaShop:** exportar a CSV → Google Sheets (como hoy) o cargar a BigQuery. A definir.
- **Farmatic (coste y margen por producto):** falta el contacto del proveedor y el formato del export.

## Trampas

- Al cambiar de fuente, los campos con otro nombre quedan en rojo: reasignarlos uno por uno.
- Los umbrales de color (CTR, ROAS) de la demo no valen para datos reales; revisarlos con los valores reales.
- Las fechas por defecto de cada gráfico se conservan; verificar que el rango tenga datos reales.
