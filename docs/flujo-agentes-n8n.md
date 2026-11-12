# Flujo propuesto: agentes de artículos con n8n

Estado: propuesta para validar. Nombres de nodos y límites de n8n a confirmar en su versión.

## Objetivo

Cada semana, producir 2 borradores de artículos para el blog, en este orden de categorías: ojos, colesterol, cabello/pelo, EFP. El farmacéutico aprueba o descarta cada borrador.

## Flujo A: datos (1 vez por semana)

1. **Search Console** → consultas y páginas de los últimos 28 días (impresiones, clics, CTR, posición). Hoja `gsc_consultas`.
2. **PrestaShop** → productos, categorías y stock. Hoja `productos`. Sin datos de clientes.
3. **Artículos ya publicados** → título, URL y tema. Hoja `articulos_publicados` (evita repetir temas y da la lógica a seguir).

## Flujo B: agentes (2 veces por semana)

1. **Research:** elige la categoría que toca. Cruza las consultas de `gsc_consultas` (muchas impresiones y poco CTR) con los productos de esa categoría. Propone un tema y lo guarda en `temas` con estado "propuesto". Considera lo ya publicado para no repetir.
2. **Redacción:** escribe el borrador siguiendo el estilo de `articulos_publicados` y guía de tono. Lo guarda en `borradores` con estado "borrador".
3. **Revisión automática:** revisa reglas de contenido de salud (sin promesas de curación, sin afirmaciones sobre medicamentos) y marca dudas.
4. **Aprobación humana:** el farmacéutico recibe el borrador (email o formulario) y elige Aprobar o Descartar, con comentario. El estado se actualiza en `borradores`.
5. **Aprendizaje:** los descartes y comentarios se guardan y se pasan como ejemplo a la redacción siguiente.

## Hojas de Google Sheets

| Hoja | Columnas principales |
|---|---|
| `gsc_consultas` | fecha_carga, consulta, pagina, impresiones, clics, ctr, posicion |
| `productos` | id, nombre, categoria, stock, precio |
| `articulos_publicados` | url, titulo, categoria, fecha |
| `temas` | fecha, categoria, tema, consulta_base, estado |
| `borradores` | id, tema, texto, estado, comentario_revision, fecha |

## Dónde alojar n8n

| Opción | Pro | Contra |
|---|---|---|
| n8n Cloud | Sin infraestructura, listo en minutos | Costo mensual, credenciales en un tercero |
| Servidor propio (Docker) | Control total, sin costo de licencia | Hay que mantenerlo, actualizarlo y respaldarlo |

Decisión: el cliente tiene un servidor propio, así que n8n se desplegará ahí con Docker. Primero se arma y prueba el flujo en local (`make n8n-up`, http://localhost:5678) y después se migra al servidor.

Versión de n8n fijada en 2.23.4 (la misma en local y en el servidor). Los flujos siguen `docs/convencion-n8n.md`.

Pendiente al migrar: respaldo del volumen de datos, HTTPS y acceso restringido.

## Reglas de contenido de salud (a definir con el farmacéutico)

- Qué afirmaciones están permitidas por categoría.
- Qué productos no se pueden mencionar (medicamentos con receta).
- Fuentes aceptadas para respaldar datos.

## Pendientes

- Hosting de n8n (cloud o propio).
- Acceso a Search Console con credencial de Google para n8n.
- Clave de API de solo lectura de PrestaShop.
- Cómo recibe el farmacéutico los borradores (email, Sheet, formulario).
- Dónde se publican los artículos y quién los sube.
- Cómo se mide si un artículo funciona (Search Console por página, 28 días después).
