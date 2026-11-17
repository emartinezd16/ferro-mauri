# Observabilidad de los flujos de n8n

Cada agente registra una fila por ejecución en la hoja `registro_agentes` llamando al subflujo `[Sistema] Registrar evento` (`n8n/workflows/sistema-registrar-evento.json`). El subflujo calcula el costo y hace upsert. No llama al LLM.

Estado: el subflujo se probó en n8n con el ciclo semanal completo (2026-11-17): Research escribe `<id>-research` (tokens de Ollama, `local_cero`) y el ciclo escribe `<id>-ciclo` (`sin_tokens`, no llama al LLM), con el mismo `ejecucion_padre_id`. Redacción y Revisión todavía no lo llaman. Los casos de prueba de la sección 5 no se ejecutaron uno por uno.

Requisito: el subflujo tiene que estar **publicado (activo)** en n8n. Si no, el llamador falla con "Workflow is not active". No ejecutar `Iniciar prueba` a mano con datos reales: pisa la fila `prueba-001-research`.

## 1. Hoja `registro_agentes`

Una fila por ejecución de un agente. Clave de upsert: `id_evento` = `{ejecucion_id}-{agente}`. Reejecutar con el mismo `id_evento` actualiza la fila, no la duplica.

| Columna | Qué guarda |
|---|---|
| id_evento | Clave única: `{ejecucion_id}-{agente}` |
| inicio | Inicio de la ejecución (Europe/Madrid, `YYYY-MM-DD HH:mm:ss`) |
| fin | Momento del registro (Europe/Madrid) |
| duracion_s | `fin` menos `inicio`, en segundos |
| flujo | Nombre del flujo que llama |
| agente | Agente (`research`, `redaccion`, `revision`) |
| paso | Paso o nodo lógico del agente |
| ejecucion_id | ID de la ejecución del llamador |
| ejecucion_padre_id | ID de la ejecución que lo disparó (ciclo semanal), si hay |
| enlace_ejecucion | URL a la ejecución en n8n (vacío si falta `flujo_id`) |
| entorno | `local` o `produccion` (por defecto `local`). El ciclo lo toma de `config/modelos.json`; Research aún no lo recibe |
| categoria | Categoría del contenido |
| entidad_id | Tema, producto o artículo procesado |
| resultado | `ok`, `descartado`, `sin_datos` o `error` |
| motivo | Motivo del descarte o del error |
| nodo_error | Nodo donde falló, si `resultado` es `error` |
| proveedor | `local`, `openai`, `anthropic`, etc. |
| modelo | Nombre del modelo |
| version_prompt | Versión del prompt de `prompts/` |
| llm_llamadas | Cantidad de llamadas al LLM |
| tokens_entrada | Tokens de entrada |
| tokens_salida | Tokens de salida |
| tokens_origen | `respuesta`, `estimado` o `ninguno` |
| duracion_llm_s | Tiempo total del LLM en segundos |
| precio_entrada_usd_1m | Precio de entrada usado (USD por millón de tokens) |
| precio_salida_usd_1m | Precio de salida usado (USD por millón de tokens) |
| costo_usd | Costo calculado; vacío si no hay precio |
| costo_estado | `calculado`, `local_cero`, `sin_tokens` o `sin_precio` |
| registrado_en | Momento en que se escribió la fila |

## 2. Hoja `precios_modelo`

Una fila por modelo y período de vigencia. La completa una persona.

| Columna | Qué guarda |
|---|---|
| proveedor | Mismo valor que usa el agente en `proveedor` |
| modelo | Mismo valor que usa el agente en `modelo` |
| precio_entrada_usd_1m | USD por millón de tokens de entrada |
| precio_salida_usd_1m | USD por millón de tokens de salida |
| vigente_desde | `YYYY-MM-DD` |
| vigente_hasta | `YYYY-MM-DD`; vacío si sigue vigente |

Se elige la fila cuyo período contiene la fecha de `inicio`; si hay varias, la de `vigente_desde` más reciente. Proveedor y modelo se comparan sin distinguir mayúsculas.

## 3. Reglas de costo

`costo_usd = tokens_entrada / 1e6 * precio_entrada_usd_1m + tokens_salida / 1e6 * precio_salida_usd_1m`

Se evalúan en este orden:

1. Proveedor `local`: se guardan los tokens, `costo_usd = 0`, `costo_estado = local_cero`.
2. Sin tokens en la respuesta: se estiman con caracteres / 4 (`texto_entrada`, `texto_salida`), `tokens_origen = estimado`, `costo_estado = sin_tokens`. El costo se calcula con la estimación solo si hay precio. Sin textos tampoco: tokens 0, `tokens_origen = ninguno`, `costo_usd` vacío.
3. Modelo ausente de `precios_modelo`: `costo_usd` vacío (no 0), `costo_estado = sin_precio`.
4. En cualquier otro caso: `costo_estado = calculado`.

Los precios usados se guardan en la fila, así un cambio posterior de precios no altera el histórico.

Ollama (`/api/chat`) devuelve `prompt_eval_count` (entrada), `eval_count` (salida) y `total_duration` (nanosegundos). El agente los convierte: `tokens_entrada`, `tokens_salida` y `duracion_llm_s = total_duration / 1e9`.

## 4. Cómo se llama el subflujo

Execute Workflow hacia `[Sistema] Registrar evento`. El trigger `Recibir evento` usa "Accept all data" (sin campos tipados): cada llamador arma el evento en un nodo Set previo (`Armar evento de ...`) y el Execute Workflow va sin mapeo de campos. Tras importar los flujos hay que elegir el subflujo en cada nodo Execute Workflow `Registrar ...` sin rellenar campos (n8n los vacía al elegir el subflujo). Dentro del subflujo `$execution.id` es el del subflujo, por eso el llamador pasa su propio `ejecucion_id` e `inicio` (`{{ $execution.id }}` y la hora de arranque, ISO 8601, guardada al inicio del flujo). El subflujo no tiene flujo de error propio.

| Campo de entrada | Obligatorio | Nota |
|---|---|---|
| ejecucion_id | si | `$execution.id` del llamador |
| agente | si | Forma el `id_evento` |
| inicio | si | ISO 8601, del llamador |
| flujo | si | Nombre del flujo |
| flujo_id | no | Para armar `enlace_ejecucion` (`$workflow.id`) |
| paso, ejecucion_padre_id, entorno, categoria, entidad_id | no | `entorno` por defecto `local` |
| resultado, motivo, nodo_error | no | `resultado`: `ok`, `descartado`, `sin_datos`, `error` |
| proveedor, modelo, version_prompt | no | `proveedor = local` para Ollama |
| llm_llamadas, tokens_entrada, tokens_salida, duracion_llm_s | no | Numéricos; si faltan los tokens se estiman |
| texto_entrada, texto_salida | no | Solo para estimar tokens |

La URL base de n8n está en la constante `URL_BASE_N8N` (`http://localhost:5678`) dentro del nodo `Calcular costo y armar fila`; hay que cambiarla en el servidor.

Para probar sin llamador: ejecutar `Iniciar prueba`, que arma un evento de ejemplo en `Armar evento de ejemplo` y lo pasa por el resto del subflujo.

## 5. Casos de prueba (n8n local, datos simulados)

Preparación: crear las hojas con los encabezados de las secciones 1 y 2, asignar la credencial de Google al importar y elegir documento y hoja en los dos nodos de Sheets. En `precios_modelo` cargar una fila ficticia: `openai`, `modelo-prueba`, 1, 1, `2026-01-01`, vacío. Editar los valores de `Armar evento de ejemplo` para cada caso.

Después de elegir documento y hoja en `Guardar evento (upsert)`, n8n borra la selección de **Column to match on**: volver a elegir `id_evento`. Sin eso agrega una fila nueva en cada ejecución en lugar de actualizar.

| Caso | Entrada | Resultado esperado |
|---|---|---|
| a. Modelo local con tokens | `proveedor=local`, `modelo=modelo-local-ejemplo`, `tokens_entrada=1200`, `tokens_salida=300` | `tokens_origen=respuesta`, `costo_usd=0`, `costo_estado=local_cero` |
| b. Precio ficticio, modelo no local | `proveedor=openai`, `modelo=modelo-prueba`, `tokens_entrada=1000000`, `tokens_salida=500000` | `costo_usd=1.5` (1 + 0.5), `costo_estado=calculado`, precios 1 y 1 guardados |
| c. Respuesta sin tokens | `proveedor=openai`, `modelo=modelo-prueba`, tokens vacíos, `texto_entrada` de 400 caracteres, `texto_salida` de 80 | `tokens_entrada=100`, `tokens_salida=20`, `tokens_origen=estimado`, `costo_estado=sin_tokens`, `costo_usd=0.00012` |
| d. Modelo ausente | `proveedor=openai`, `modelo=no-existe`, `tokens_entrada=10`, `tokens_salida=10` | `costo_usd` vacío, `costo_estado=sin_precio`, precios vacíos |
| e. Mismo `id_evento` dos veces | Ejecutar `Iniciar prueba` dos veces sin cambiar `ejecucion_id` ni `agente` | Una sola fila en `registro_agentes`, con `fin` y `registrado_en` de la segunda ejecución |

La lógica de costo de a, b, c y d se comprobó fuera de n8n con valores simulados. Dentro de n8n solo se verificó el caso a (Research con Ollama) y la fila del ciclo; quedan pendientes b, c, d y el upsert del caso e.
