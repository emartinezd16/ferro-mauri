# Entregable: agentes de contenido del blog (borrador)

Define qué recibe el cliente y bajo qué condiciones. Es un borrador para alinear antes de implementar: los puntos marcados **[abierto]** dependen de una decisión pendiente. Los objetivos de negocio están en `wannabe-agents.md` y la implementación en `improve-agents-v2.md`.

## 1. Qué recibe el cliente

Cada semana, un **borrador de artículo listo para aprobar en unos 5 minutos**, con:
- título (10-70 caracteres), meta descripción (120-155), cuerpo en Markdown de unas 700 palabras, y lista de productos mencionados;
- el tema elegido y el dato que lo justifica (métrica, valor, comparación, fuente);
- el resultado de la revisión automática (aprobado o motivos), y la leyenda legal si aplica;
- si no hay tema bueno o algo falla: un registro con el motivo, nunca un artículo inventado.

**Dónde aparece [abierto]:** hoy en la hoja `borradores` de Google Sheets. Falta definir si el farmacéutico la usa directamente o recibe aviso (correo, mensaje).

## 2. Cómo se aprueba

- Ningún artículo se publica solo. El sistema **no tiene credenciales de escritura** en PrestaShop ni en el blog.
- El farmacéutico revisa, marca `aprobado` o `descartado` y, si edita, deja el texto final y el nivel de cambio (`ninguno`, `menor`, `mayor`).
- **[abierto]** Canal de aprobación, qué pasa si no responde el lunes, y registro de quién aprobó y cuándo.

## 3. Qué corre en el servidor del cliente

| Pieza | Detalle |
|---|---|
| n8n | Los flujos de `n8n/workflows/` (3 agentes, orquestador, subflujos de sistema). En reposo usa unos 500 MiB de RAM y casi nada de CPU. |
| Modelo | **Producción:** LLM en la nube (OpenRouter u otro), sin GPU local. **Desarrollo:** Ollama en local, no se instala en el cliente. |
| Datos | Google Sheets (consultas, productos, artículos publicados, borradores, registro de agentes). Lectura de PrestaShop y Search Console, solo lectura. |
| Frecuencia | Un ciclo semanal (a confirmar: 1 o 2 borradores por semana). |

Requisitos orientativos del servidor (validar con una corrida real): 1-2 vCPU, 2 GB de RAM y disco para la base de n8n. Tener activa la limpieza de ejecuciones antiguas (`EXECUTIONS_DATA_PRUNE`).

### Versión de n8n

- Los flujos se desarrollaron y probaron en **n8n 2.23.4** (Docker). No sabemos qué versión tiene el cliente ni si ya usa n8n.
- Diferencias conocidas entre versiones: en n8n 2.x el acceso a variables de entorno desde nodos Code está bloqueado por defecto, y las versiones de nodos (por ejemplo los de IA) varían.
- **Si el cliente ya tiene n8n:** importar y probar los flujos en su versión antes de entregar, y fijar la versión mínima soportada.
- **Si no tiene:** se entrega un `docker-compose.yml` con la versión fijada y una guía de instalación, para que el entorno sea reproducible.
- **[abierto]** Confirmar con el cliente: versión de n8n, dónde se hospeda y quién lo mantiene.

## 4. Costo y límites

- **Costo por artículo:** se registra por agente en `registro_agentes`. En local es 0; en producción sale del uso real de tokens que devuelve el proveedor. Hasta tener precios del modelo elegido se calcula un costo proyectado.
- **Límites:** el sistema propone borradores; no diagnostica, no recomienda dosis y no hace promesas de curación. Las reglas de salud se chequean con código, no solo con el modelo.
- **No incluye:** publicación automática, escritura en PrestaShop, creación de imágenes, ni búsqueda semántica sobre artículos (fase 2).

## 5. Cómo se mide si funciona

1. % de artículos que el farmacéutico aprueba **sin cambios**.
2. **Costo por artículo publicado.**
3. % de ciclos que terminan **sin borrador** (y por qué: sin tema, error o revisión humana).

Se ven en la pestaña "Agentes" de Looker, alimentada por `registro_agentes`. Complementario: clics de Search Console por artículo a 28 días.

## 6. Accesos y credenciales

- Google Sheets y Search Console (cuenta de servicio o credencial OAuth de n8n).
- API de PrestaShop, **solo lectura** (pendiente de pedir a Isocialweb).
- Clave del proveedor del LLM (OpenRouter u otro), guardada en las credenciales de n8n, nunca en el repositorio.
- No se compartirán credenciales por correo ni se guardarán en los JSON exportados.

## 7. Qué hacer si algo falla

- Todo ciclo deja un borrador o un registro con el motivo (`sin_tema`, `error`, `revision_humana`).
- Un flujo de error común avisa de los fallos. **[abierto]** A quién y por qué canal.
- Cada fila de `registro_agentes` trae el enlace a la ejecución en n8n. Ese enlace deja de servir cuando n8n limpia ejecuciones antiguas (por defecto a los 14 días).

## 8. Fuera de alcance y pendientes

- **[abierto] Marco legal:** leyenda obligatoria para medicamentos sin receta, lista de declaraciones de salud permitidas por producto, y qué se hace con la posología. Lo define el farmacéutico titular o el responsable del cliente.
- **[abierto]** Cuántos borradores por semana.
- Fase 2: búsqueda semántica (RAG), ventas por categoría de PrestaShop y Google Trends en el dato comparativo.
