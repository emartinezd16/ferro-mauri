# Valores hardcodeados en los flujos de n8n

Auditoría del 2026-11-24 sobre `n8n/workflows/*.json`. Sirve para saber qué hay que tocar al pasar a producción o al cambiar una regla. Ya salen de config: modelo, proveedor, temperatura y `max_tokens` (`config/modelos.json`), y las palabras prohibidas (`config/reglas.json`).

## Bloquean el paso a producción

| Valor | Dónde | Qué pasa en producción |
|---|---|---|
| IDs de hojas (`1AO89AaOf...`) y de pestañas | Todos los nodos Google Sheets (Research, Redacción, Revisión, registrador, panel) | Apuntan a la hoja de prueba "Ferro Mauri - Prueba F0". Hay que cambiarlos en cada nodo. El repo guarda IDs vacíos en varios; al importar se copian de la versión viva. |
| IDs de subflujos (`18Rp0OTOK412aaeT`, `ChequearReglas01`, `ChequearTope01`, `Nql4...`, `gMaL...`, `n3xN...`, `qnns...`) | Nodos Execute Workflow de agentes, ciclo y panel | Son de esta instancia. En otra instancia los IDs cambian y hay que reasignarlos. |
| `http://localhost:5678` | `sistema-registrar-evento` (enlace a la ejecución) | Los enlaces del registro apuntan a localhost. |
| `http://localhost:8080` | Ciclo, "Armar aviso de fin de ciclo" | El aviso lleva enlaces al panel local. |
| `chatId` y `sendTo` vacíos en el repo | Avisos de Telegram y Gmail (ciclo y `sistema-avisar-error`) | Se completan a mano en la instancia viva. Al reimportar se pierden. |
| Credencial `openrouter` (id fijo) | Revisión, Research, Redacción | Hay que crearla con ese mismo id o reasignarla. |
| `Europe/Madrid` | Registrador | Fija la zona de las fechas del registro. |
| Datos simulados | `datos-cargar-fuentes` (productos SIM-xxx, artículos `ejemplo.invalid`, Search Console) | Producción necesita las fuentes reales. |

## Límites en `config/modelos.json` (clave `limites`)

Desde el 2026-11-24 salen de config (más las temperaturas, incluida `temperatura_ajustes` de META y TÍTULO en Redacción): topes de costo (`limites.costo`: diario y mensual en USD), largo del cuerpo (mínimo, máximo, objetivo, y rango que piden el prompt y el reintento), META, TÍTULO, título de tema y CTR máximo. Los nodos los leen de `Resolver modelo`, el prompt de Redacción usa `{{largo_min}}` y `{{largo_max}}`, y `scripts/evaluar_agentes.py` usa los mismos valores. Si falta la clave, `Resolver modelo` corta con un error claro. Se quedaron en `modelos.json` (y no en un archivo aparte) para no agregar nodos de lectura en cada flujo.

## Reglas de negocio que siguen dentro de los nodos

| Valor | Dónde | Nota |
|---|---|---|
| Preguntas 3-5 | Research, validadores | |
| Categorías `['ojos', 'colesterol', 'cabello']` | Ciclo, `Elegir categoría de hoy` | Excluye efp y suplementos por la decisión legal. Si cambia el marco legal hay que editar el nodo. |
| Cron `0 9 * * 1,4` | Ciclo | Lunes y jueves a las 9. El cron está apagado. |
| 2 intentos en total (bucle desenrollado) | Ciclo | Cambiar el número obliga a duplicar nodos. |
| Aviso legal "no sustituye la consulta..." | Redacción, `Validar borrador` | Texto fijo que se agrega si falta. |
| Veredictos `aprobado/cambios_menores/cambios_mayores/rechazado`, tope de 1000 caracteres | Panel, `Validar feedback` | |
| Chequeos de cifras y años contra el contexto | Revisión, `Aplicar reglas fijas` | Hay un falso positivo abierto ("s una tarde de estudio..."). |

## Parámetros técnicos del LLM

| Valor | Dónde |
|---|---|
| `num_ctx` 4096 / 6144 / 2048, `num_predict` 120 (META) y 60 (TÍTULO) | Redacción, llamadas a Ollama y a OpenRouter |
| Timeouts: 120 s, 180 s, 300 s y 600 s según el nodo | Todos los nodos HTTP al LLM |
| Reintentos 3 veces con 4 s de espera | Nodos OpenRouter |
| `data_collection: deny` | Todas las llamadas a OpenRouter (se quiere fijo, por datos de salud) |
| `reasoning: {enabled: false}` si el modelo contiene `qwen3` | Nodos OpenRouter. Si se usa otro modelo con razonamiento, no se apaga. |
| `qwen2.5:7b` y `gemma3:12b` como modelo de respaldo si la respuesta no trae `model` | Validadores de Research y Redacción |

## Riesgos concretos

1. Al reimportar un flujo desde el repo se pierden los IDs de hojas, `chatId` y `sendTo`. Hay que copiarlos de la versión viva.
2. Las categorías del ciclo siguen en un nodo que corre antes de leer la config; para moverlas hay que reordenar el ciclo.
3. Otro modelo de razonamiento en OpenRouter gastaría los tokens pensando.
4. Los costos en el registro dependen de filas `openrouter` en la hoja `precios_modelo`.

## Mejoras posibles

- Leer las categorías del ciclo desde config (hay que leer la config antes de elegir la categoría).
- Usar variables de la instancia para las URL de n8n y del panel.

## Avisos (actualizado 2026-11-24)
Los destinatarios de los avisos de fin de ciclo y de error ya no están en los nodos: salen de `config/avisos.json`, que edita la pantalla Ajustes del panel. El archivo no se versiona (tiene correos y IDs de chat); `config/avisos.ejemplo.json` muestra el formato. Si el archivo falta o los dos canales están apagados, no se envía nada.
