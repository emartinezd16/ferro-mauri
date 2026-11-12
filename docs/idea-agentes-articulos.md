# Idea: agencia de agentes para artículos de blog

Estado: idea anotada, sin diseñar. Para retomar después del dashboard.

## Objetivo

Un stack de 3 agentes que produce borradores de artículos para el blog de la tienda, y un farmacéutico los revisa antes de publicar.

## Agentes

1. **Research:** mira los productos de una categoría y investiga el mercado de España, por ciudad.
2. **Escritura:** redacta el post siguiendo la lógica y el estilo de lo ya publicado (aprende de los artículos existentes).
3. **Revisión:** deja el borrador listo para que el farmacéutico lo apruebe o lo descarte.

## Ritmo

- 2 artículos por semana.
- Flujo: borrador → revisión del farmacéutico → OK o descarte.

## Categorías, en orden

1. Productos de ojos
2. Colesterol
3. Cabello / pelo
4. EFP (productos de farmacia que se pueden vender online)

## Pendiente de definir

- Fuente de productos y categorías (PrestaShop: `products`, `categories`; ver conexión de PrestaShop).
- Dónde se guardan los borradores y cómo los revisa el farmacéutico.
- Reglas de contenido de salud (claims permitidos, medicamentos).
- Cómo se mide si un artículo funciona (Search Console por página).
