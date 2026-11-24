# Valores hardcodeados en los flujos de n8n

Auditoría del 2026-11-24 sobre `n8n/workflows/*.json`. Sirve para saber qué hay que tocar al pasar a producción o al cambiar una regla. Ya salen de config: modelo, proveedor, temperatura y `max_tokens` (`config/modelos.json`), y las palabras prohibidas (`config/reglas.json`).

## Bloquean el paso a producción

| Valor | Dónde | Qué pasa en producción |
|---|---|---|
| IDs de hojas (`1AO89AaOf...`) y de pestañas | Todos los nodos Google Sheets (Research, Redacción, Revisión, registrador, panel) | Apuntan a la hoja de prueba "Ferro Mauri - Prueba F0". Hay que cambiarlos en cada nodo. El repo guarda IDs vacíos en varios; al importar se copian de la versión viva. |
| IDs de subflujos (`18Rp0OTOK412aaeT`, `ChequearReglas01`, `Nql4...`, `gMaL...`, `n3xN...`, `qnns...`) | Nodos Execute Workflow de agentes, ciclo y panel | Son de esta instancia. En otra instancia los IDs cambian y hay que reasignarlos. |
| `http://localhost:5678` | `sistema-registrar-evento` (enlace a la ejecución) | Los enlaces del registro apuntan a localhost. |
| `http://localhost:8080` | Ciclo, "Armar aviso de fin de ciclo" | El aviso lleva enlaces al panel local. |
| `chatId` y `sendTo` vacíos en el repo | Avisos de Telegram y Gmail (ciclo y `sistema-avisar-error`) | Se completan a mano en la instancia viva. Al reimportar se pierden. |
| Credencial `openrouter` (id fijo) | Revisión, Research, Redacción | Hay que crearla con ese mismo id o reasignarla. |
| `Europe/Madrid` | Registrador | Fija la zona de las fechas del registro. |
| Datos simulados | `datos-cargar-fuentes` (productos SIM-xxx, artículos `ejemplo.invalid`, Search Console) | Producción necesita las fuentes reales. |

## Reglas de negocio dentro de los nodos (no están en config)

| Valor | Dónde | Nota |
|---|---|---|
| Largo del cuerpo 550-900 palabras | Redacción (2 validadores), Revisión (`Aplicar reglas fijas`) | El prompt pide 650-750. El mensaje de Revisión dice "700-900" y el reintento de Redacción pide "unas 800". Los cuatro números deberían salir de un solo lugar. |
| Objetivo 700 en los mensajes `faltan N palabras` | Redacción (validadores) | Está en el texto del error, no en la regla. |
| META 120-155 caracteres (y 90 como mínimo aceptable) | Redacción (validadores y `Ajustar META`) | |
| TÍTULO 10-70 caracteres | Redacción (validadores, `Validar borrador`, `Ajustar TÍTULO`) | |
| Título de tema 10-120 caracteres | Research, `Validar propuesta` | |
| Preguntas 3-5 | Research, validadores | |
| CTR < 0,03 para elegir tema | Research, `Elegir tema candidato` | Umbral de oportunidad fijo. |
| Categorías `['ojos', 'colesterol', 'cabello']` | Ciclo, `Elegir categoría de hoy` | Excluye efp y suplementos por la decisión legal. Si cambia el marco legal hay que editar el nodo. |
| Cron `0 9 * * 1,4` | Ciclo | Lunes y jueves a las 9. El cron está apagado. |
| 2 intentos en total (bucle desenrollado) | Ciclo | Cambiar el número obliga a duplicar nodos. |
| Aviso legal "no sustituye la consulta..." | Redacción, `Validar borrador` | Texto fijo que se agrega si falta. |
| Veredictos `aprobado/cambios_menores/cambios_mayores/rechazado`, tope de 1000 caracteres | Panel, `Validar feedback` | |
| Chequeos de cifras y años contra el contexto | Revisión, `Aplicar reglas fijas` | Hay un falso positivo abierto ("s una tarde de estudio..."). |

## Parámetros técnicos del LLM

| Valor | Dónde |
|---|---|
| `num_ctx` 4096 / 6144 / 2048, `num_predict` 120 (META) y 60 (TÍTULO), temperatura 0,2 en META y TÍTULO | Redacción, llamadas a Ollama y a OpenRouter |
| Timeouts: 120 s, 180 s, 300 s y 600 s según el nodo | Todos los nodos HTTP al LLM |
| Reintentos 3 veces con 4 s de espera | Nodos OpenRouter |
| `data_collection: deny` | Todas las llamadas a OpenRouter (se quiere fijo, por datos de salud) |
| `reasoning: {enabled: false}` si el modelo contiene `qwen3` | Nodos OpenRouter. Si se usa otro modelo con razonamiento, no se apaga. |
| `qwen2.5:7b` y `gemma3:12b` como modelo de respaldo si la respuesta no trae `model` | Validadores de Research y Redacción |

## Riesgos concretos

1. Al reimportar un flujo desde el repo se pierden los IDs de hojas, `chatId` y `sendTo`. Hay que copiarlos de la versión viva.
2. Para cambiar el largo del artículo hay que tocar el prompt, 3 nodos y 2 mensajes.
3. Otro modelo de razonamiento en OpenRouter gastaría los tokens pensando.
4. Los costos en el registro dependen de filas `openrouter` en la hoja `precios_modelo`.

## Mejoras posibles

- Mover los umbrales de largo (cuerpo, META, TÍTULO, CTR, intentos) a `config/reglas.json` o a un `config/limites.json` y leerlos igual que `modelos.json`.
- Leer las categorías del ciclo desde config.
- Usar variables de la instancia para las URL de n8n y del panel.
