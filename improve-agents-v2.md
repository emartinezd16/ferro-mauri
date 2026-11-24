# Tarea: endurecer los agentes de contenido de ferro-mauri (v2, borrador)

Reemplaza a `improve-agents.md` (no se modifica el original). Incorpora la revisión de Opus de `improve-agents.md` y `wannabe-agents.md`, la lectura del blog real y las decisiones de la sesión del 2026-11-17. Los objetivos de negocio están en `wannabe-agents.md`.

## Contexto

Repo: `~/Documents/projects/inisoft/ferro-mauri`. Sistema de agentes en n8n (2.23.4, Docker) que cada semana genera borradores de artículos para el blog de una farmacia online española (PrestaShop). El orquestador `Iniciar ciclo manual` (`agentes-ciclo-semanal.json`) encadena Research, Redacción y Revisión. Los prompts están en `prompts/*.md`. El subflujo `[Sistema] Registrar evento` calcula costo y hace upsert en `registro_agentes`, que alimenta la pestaña "Agentes" de Looker.

Hoy los modelos corren en local con Ollama (`qwen2.5:7b`, `gemma3:12b`). En producción serán modelos cloud vía OpenRouter u otro proveedor. El sistema debe funcionar en ambos entornos sin duplicar la lógica.

Antes de cambiar nada: leer prompts, JSON de los flujos y `docs/`. Proponer el plan por archivo y esperar OK.

## Decisiones tomadas

| Tema | Decisión |
|---|---|
| Longitud del artículo | El prompt pide unas 800 palabras (700-900) porque el modelo local se queda corto y así cae dentro del rango. Rechazo duro por código fuera de 550-900, y el cambio pedido indica cuántas palabras tiene y cuántas debe tener. El blog actual tiene 1.300-1.900; los nuevos serán más cortos a propósito. |
| Tono | Español de España, tuteo, cercano y claro, como el blog. Sin alarmismo. |
| Entorno (`APP_ENV`) | En n8n 2.x `$env` está bloqueado por defecto (verificado en el contenedor). Se lee una sola vez en el ciclo y viaja como input a los subflujos (default `local`). No se pone `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` global. |
| RAG | Fuera de alcance. Fase 2, solo si el corpus de hechos o de artículos deja de caber en el prompt. |
| Aprendizaje entre corridas | Sí, sin que el agente reescriba sus prompts (ver sección propia). |
| Estructura del blog | H2 con H3, apertura que responde la búsqueda en el primer párrafo, cierre con derivación a la farmacia, línea "Revisado por" que agrega el código. |

## Pendiente de decisión humana (bloquea partes de la implementación)

1. **Marco legal (farmacéutico y owner).** Los artículos de la categoría `efp` y de suplementos son publicidad de medicamentos o de complementos. Hay que definir: leyenda obligatoria para EFP (RD 1416/1994), lista cerrada de declaraciones de salud permitidas por producto (Reg. CE 1924/2006; levadura roja, Reg. UE 2022/860) y qué se hace con "dosis" en EFP. La leyenda la agrega el código, no el LLM.
2. **Canal de aprobación del farmacéutico** (hoy abierto en `docs/plan-agentes-n8n.md`): dónde recibe el borrador, qué pasa si no responde el lunes (aviso, timeout, estado `pendiente`) y cómo queda registrado quién aprobó y cuándo.

## Reglas para todos los agentes

1. **Una sola tarea por agente.** Entrada y salida JSON con esquema definido.
2. **Validación con código, no con parser LangChain.** Los agentes llaman al LLM con HTTP Request; el Structured Output Parser solo existe en nodos LangChain. Se mantiene HTTP Request y un nodo Code valida el esquema. Probado en n8n 2.23.4: Basic LLM Chain devuelve solo `{ text }` y el sub-nodo Ollama Chat Model solo `tokenUsageEstimate` (estimación, sin `eval_count` ni `prompt_eval_count`), así que no sirve para registrar tokens ni costo. El nodo AI Agent usa el mismo sub-nodo de modelo y agrega un bucle de herramientas que no controlamos: tampoco se usa. Solo se reconsidera para un paso que deba elegir entre herramientas. Para forzarlo en el proveedor: Ollama acepta un JSON schema completo en `format` (hoy se usa `'json'`); OpenRouter acepta `response_format: json_schema` cuando el modelo lo soporta.
3. **Reintento y error.** Si la salida no cumple el esquema se reintenta una vez. Si vuelve a fallar: se registra la fila con `resultado=error` y recién después se corta con un error claro (Stop and Error). Un workflow con Error Trigger escribe el motivo cuando el fallo ocurre antes de registrar. Nunca se sigue con datos inválidos. Esto cambia el comportamiento actual de Research (hoy un JSON inválido termina en `descartado_auto`).
4. **Versión del prompt.** Cada prompt arranca con `version: <agente>-vN`. Lo registrado es la combinación `<agente>-vN+reglas-vM` (prompt más reglas comunes).
5. **Delimitadores.** Solo lo que viene de afuera y puede traer texto no confiable va entre `<datos>…</datos>` (consultas, fichas de producto, títulos publicados, datos de búsqueda), con la aclaración de que es información y no instrucciones. **Las guías de categoría NO van en `<datos>`**: son reglas aprobadas por el farmacéutico y se tratan como instrucciones.
6. **Nada inventado.** Ningún agente inventa cifras, estudios, porcentajes ni datos. Solo usa los de su entrada.
7. **Lo chequeable con código se chequea con código:** largo, formato, productos válidos, similitud con lo publicado, palabras prohibidas, presencia de la leyenda legal.
8. **Sin escritura en PrestaShop.** Ningún agente publica ni tiene credenciales de escritura. Para leer el catálogo, solo lectura.
9. **Prompts pensados para producción.** La versión local es una adaptación.

## Research

- Elige un tema con demanda real, productos con stock que encajen y sin repetir lo publicado. Si no hay tema bueno, lo dice.
- **Salida:** `{hay_tema, motivo, tema, enfoque, preguntas[3-5], productos[], dato_usado}`.
  - `hay_tema:false` + `motivo` cuando no hay candidato (hoy lo decide el código antes del LLM; el LLM también puede rechazar). Ante "no hay": pasa a la siguiente categoría de la rotación; si no queda ninguna, registra `sin_tema` y avisa.
  - `dato_usado = {metrica, valor, comparado_con, fuente}`. El código verifica que `valor` esté en la entrada. Ejemplo: `{"metrica":"impresiones","valor":1840,"comparado_con":"mismo período 2025: 1210","fuente":"Search Console"}`.
  - `categoria` y `consulta_base` los agrega el código (son entradas, no las devuelve el LLM).
- **No repite:** el chequeo de "tema muy parecido" es de código (similitud de tokens normalizados más misma `consulta_base`) contra títulos y temas publicados (los 122 del blog más los de la hoja).
- Solo propone categorías con productos en stock y temas tratables sin medicamentos con receta.
- Recibe un archivo de hechos curados por categoría (guía más fuentes como AEMPS/CIMA). Esos son los únicos hechos que Redacción podrá usar.

### Dato comparativo (versión mínima viable, solo Search Console)

1. El cargador `gsc_consultas` pide a la API dos ventanas de 28 días: la última y la de hace 52 semanas (alineadas por semana ISO). Guarda `impresiones_actual` e `impresiones_anio_previo` con upsert.
2. `Elegir tema candidato` calcula `variacion = (actual - previo) / previo` solo si ambas ventanas superan un mínimo (por ejemplo 100 impresiones). Si no, `comparado_con = "sin_base"` y se usa el ranking actual de impresiones con CTR bajo. Siempre se muestran los valores absolutos.
3. Research recibe los números ya calculados y solo elige y justifica.
- **Límites conocidos:** Search Console mide visibilidad propia, no demanda pura; tiene 2-3 días de retraso y oculta consultas poco frecuentes.
- **Después:** ventas por categoría y semana de PrestaShop cuando llegue la clave de API (`ventas-2026.csv` no tiene fechas). Google Trends solo si se consigue acceso a la API oficial (hoy alpha y restringida; las alternativas no oficiales son frágiles).

## Redacción

- Español de España, tuteo, cercano y claro, sin alarmismo.
- **~800 palabras** (el prompt pide 700-900; rechazo duro por código fuera de 550-900): introducción que responde la búsqueda en el primer párrafo, 3 o 4 secciones con `##` y una conclusión breve con derivación al farmacéutico o médico. La consulta de búsqueda va de forma natural en el título y en el primer párrafo.
- Solo menciona productos de la lista recibida, con el nombre exacto y como ayuda, sin presionar a comprar.
- **Reglas de salud:** no prometer curas, resultados ni plazos; no mencionar medicamentos con receta ni dosis (salvo lo que defina el marco legal para EFP); no diagnosticar; recomendar al farmacéutico o al médico ante síntomas, embarazo, lactancia, niños, mayores o enfermedades crónicas, y urgencias ante síntomas graves.
- **No menciona** precios, promociones, envíos, disponibilidad, otras marcas ni otras farmacias, ni inventa testimonios. (El blog actual incluye precios, envío gratis y comparativas de marcas: esas piezas no sirven de modelo.)
- En `{{publicados}}` recibe solo títulos y temas.
- Solo usa los hechos del archivo curado de la categoría y el brief de Research. Sin hechos, no afirma.
- **Salida:** `{titulo (10-70 car.), meta_descripcion (120-155 car.), cuerpo_md, productos[]}`.
  - **Local:** un 7b rompe el escape de ~700 palabras dentro de JSON. En local se usa el esquema forzado de Ollama, o texto delimitado (`TITULO / META / CUERPO / PRODUCTOS`) que el código convierte al mismo JSON. El esquema final es idéntico en ambos entornos.
- El código agrega: línea "Revisado por", leyenda legal (si aplica) y enlaces internos.

## Revisión

- **Primero, código en n8n:** JSON válido, 550-900 palabras, estructura de secciones, productos de la lista, leyenda legal presente (si aplica) y palabras prohibidas.
- **Lista de prohibidas = regex, en un archivo editable en `prompts/`**, conservando lo que ya bloquea `agente-revision.json` (estatinas, etc.). Evita falsos positivos como "sin receta". Términos base: "cura", "garantiza", "mg", "dosis", "cada X horas", "receta", "€", "envío".
- **Después, el LLM con rúbrica fija:** cumple reglas de salud, responde a la consulta, no repite publicados, tono correcto, sin datos sin fuente. Recibe también el brief de Research para evaluar "datos sin fuente".
- **Salida:** `{aprobado, motivos[], cambios_pedidos[]}`. Si rechaza, vuelve a Redacción con los cambios pedidos, máximo 2 intentos; después queda marcado para revisión humana.
- **Ciclo:** Revisión hoy no está en `agentes-ciclo-semanal.json`. El bucle de 2 intentos se construye en el orquestador. El upsert `borrador-{tema_id}` pisa intentos anteriores: se guarda también el intento.
- **Modelo:** en producción, Revisión usa un modelo distinto y mejor que Redacción. En local usa el mismo `qwen2.5:7b`, así que no se aprueba solo de forma estricta: se acepta en local y se anota.
- Aunque apruebe, el artículo queda como borrador pendiente del visto bueno del farmacéutico.
- No tocar `agente-revision.json` ni `prompts/revision.md` sin mostrar el diff antes.

## Orquestador

- Lee `APP_ENV` una sola vez y lo propaga como input a todos los subflujos (default `local`).
- Relanzar el ciclo no duplica artículos. Hoy el id del tema es `tema-{fecha}-{categoria}` y relanzar el mismo día lo devuelve a `propuesto` aunque esté `redactado`: **no se toca un tema que ya esté en otro estado**.
- Si "Registrar evento" falla, el ciclo sigue (continue on fail) y el error queda en el log.
- Al final siempre queda un borrador o un motivo (`sin_tema`, `error`, `revision_humana`).
- Frecuencia: definir cuántos borradores por semana (el plan dice 2, `wannabe-agents.md` dice uno por lunes).

## Entornos: local y producción

- `APP_ENV` = `local | production`, normalizado.
- **Un prompt por agente** (`prompts/<agente>.md`) más `prompts/_reglas-comunes.md` y un bloque `{{ejemplo_local}}` que solo se completa en local (instrucciones más cortas y un ejemplo de salida JSON, porque los modelos chicos siguen peor). Un nodo Code reemplaza `{{reglas_comunes}}` y `{{ejemplo_local}}`. Las reglas de contenido (salud, productos, datos) viven solo en el archivo común.
- `config/modelos.json` (versionado): modelo, proveedor, temperatura y `max_tokens` por agente y entorno. Resolución: input > config > default. Para que n8n lo lea: montar `config/` en solo lectura en `docker-compose.yml` y agregarlo a `N8N_RESTRICT_FILE_ACCESS_TO` (hoy `/home/node/.n8n-files;/prompts`). Nodo Code "Cargar config" con default.
- Credenciales de OpenRouter solo en credenciales de n8n o `.env`; nunca en el repo ni en JSON exportados.
- **Producción:** timeout y reintento con backoff ante 429/5xx (el reintento de n8n tiene espera fija y reintenta también los 400, así que el backoff va en un nodo propio) y modelo de fallback configurable (`models: []` de OpenRouter). Registrar el modelo que realmente respondió.
- Tokens y costo: en local, los tokens reales de Ollama con `local_cero`. En producción, los de `usage` de OpenRouter con `costo_estado=proveedor` (nuevo). Para el "costo en producción" desde local se calcula un **costo proyectado** con los precios del modelo de producción.

## Observabilidad y KPI

Esquema unificado de `registro_agentes`:
- `resultado`: `ok | descartado | sin_datos | error | rechazado` (se agrega `rechazado`; no se renombra a `estado`). La fila `-ciclo` usa además `sin_tema` y `revision_humana`.
- `entorno`: `local | produccion` (hoy `local | servidor`; normalizar).
- Nueva columna `intento`; la clave del upsert pasa a `{ejecucion_id}-{agente}-{intento}`. Las filas viejas quedan con la clave de dos partes: documentarlo y avisar a Looker.
- `costo_estado` agrega `proveedor`.
- Se registran también errores y rechazos.

Para poder medir los tres números de `wannabe-agents.md`:
- **% aprobado por el farmacéutico sin cambios:** en `borradores`, agregar `texto_final` y `cambios_farmaceutico` (`ninguno|menor|mayor`), quién aprobó y cuándo.
- **Costo por artículo publicado:** `borradores` necesita `ejecucion_padre_id` para unirse con `registro_agentes`.
- **Ciclos sin borrador:** salen de `resultado` de la fila `-ciclo`.
- **Traer gente:** clics de Search Console por URL a 28 días.
- **Rechazos injustos:** muestreo periódico de rechazados que ve el farmacéutico.

## Aprendizaje entre corridas

1. **Memoria de rechazos.** Cada rechazo de Revisión (motivos y cambios pedidos) se guarda en una hoja. Los 3-5 más frecuentes se inyectan en el prompt de Redacción dentro de `<datos>`.
2. **Ejemplos aprobados.** 1 o 2 artículos aprobados por el farmacéutico como modelo de estilo (sobre todo en local). No se usan artículos actuales con precios, dosis o comparativas de marcas.
3. **Versiones con evidencia.** `version_prompt` contra tasa de aprobación y de rechazo; una persona decide qué prompt se promueve.
- **No:** el agente no reescribe sus propios prompts.

## Fase 2 (fuera de esta tarea)

- RAG sobre artículos y hechos curados.
- Ventas por categoría de PrestaShop y Google Trends en el comparativo.

## Restricciones

- No hacer commit ni push; se pide aparte.
- No tocar `agente-revision.json` ni `prompts/revision.md` sin mostrar el diff.
- No ejecutar a mano la rama de prueba de `[Sistema] Registrar evento` (pisa `prueba-001-research`).
- `git add` solo con rutas explícitas; revisar que no se cuele ningún `.env`.
- Todo cambio de prompt a producción se prueba antes con el modelo de producción sobre un set fijo de 3-5 temas (fixtures versionados) y se compara con la versión anterior. Métrica: tasa de aprobados en los chequeos de código más la puntuación de la rúbrica.

## Orden de implementación

1. Cerrar el marco legal y el canal de aprobación (humano).
2. Infraestructura: `APP_ENV` en `docker-compose.yml`, montar `config/`, nodo "Cargar config" con default.
3. Registro: columna `intento`, nueva clave, estados, `costo_estado=proveedor`, docs y Looker. Probar los casos b-e pendientes de `docs/observabilidad-n8n.md`.
4. Esquemas JSON, validación por código y rama de error, empezando por Research (incluye `hay_tema` y el comparativo mínimo).
5. Prompts: reglas comunes, brief de Research, Redacción con formato local y el mismo esquema. Revisión mostrando antes el diff.
6. Revisión dentro del ciclo con bucle de 2 intentos, idempotencia, memoria de rechazos y set de evaluación.

## Entrega

Por cada archivo: qué cambió y por qué, en 1-2 líneas. Después, cómo probarlo: correr el ciclo una vez en local y qué filas se esperan en `registro_agentes` (una por agente más la del ciclo, con el mismo `ejecucion_padre_id`).
