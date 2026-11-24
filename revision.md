# Revisión ferro-mauri: orquestación, ops y evaluación (19/11/2026)

**Cuál es la versión actual:** `n8n/workflows/` (modificada entre el 17 y el 19/11; ahí ya está el bucle de Revisión). `n8n/workflows-local/` es del 16/11, está en `.gitignore` y es anterior. Tomala como vieja y no la edites.

## 1. Orquestación (`agentes-ciclo-semanal.json`)
Cómo corre: cron `0 9 * * 1,4`, manual o subflujo → Elegir categoría → lee `/config/modelos.json` → Research → IF tema → Redacción → Revisión 1 → si rechaza con cambios, Redacción con `cambios_pedidos` → Revisión 2 → `Resolver resultado final` (ok | descartado | error | revision_humana) → Registrar evento. El estado vive en las hojas (`temas`, `borradores`) y no se pasa entre agentes. Está bien así.
Lo que está bien: un solo reintento acotado, la salida siempre trae un motivo, cada agente valida el esquema en código, reintenta una vez y corta con Stop and Error, y Revisión pasa primero las reglas fijas (`prohibidas.md`) y después el LLM.
Lo que está mal o es frágil:
- **El entorno no llega a ningún lado.** `Resolver entorno` solo se usa para la etiqueta del log. Los nodos HTTP tienen la URL de Ollama y el modelo fijos (`agente-*.json` / "Pedir … al LLM local": `qwen2.5:7b`, `gemma3:12b`, temperatura fija), y `config/modelos.json` se ignora (Research usa 0.3 en el nodo y la config dice 0.1). Hoy "production" sigue llamando a Ollama.
- **Se pierde `entorno` del input.** `Elegir categoría de hoy` devuelve solo `{categoria, inicio, ciclo_id}`, así que `Resolver entorno` nunca ve `base.entorno` y el input del ciclo no pisa la config, contra lo que dice `docs/convencion-n8n.md` §8.
- **Falta EFP en la rotación.** `cats = ['ojos','colesterol','cabello']`, pero la nota del flujo y `docs/plan-agentes-n8n.md:29` dicen 4. Si es a propósito por el marco legal, ponelo en la nota.
- **El reintento corrige un problema por vez.** `[Agente] Revisión` / "Aplicar reglas fijas" hace `break` en la primera regla que falla y Redacción arregla solo esa. Si hay dos violaciones, el intento 2 se quema y termina en revision_humana.
- **Los largos no coinciden.** El prompt pide 700-900 palabras (`prompts/redaccion.md:37`), el código acepta 550-900 y `improve-agents-v2.md:17` pide 600-800 con objetivo 700.
- **Revisión no recibe la consulta ni el brief de Research** (`prompts/revision.md:11`, solo título y texto). No puede juzgar "responde la consulta" ni "datos sin fuente".
- **"Registrar sin tema propuesto" (Redacción) es un noOp:** no registra nada y el ciclo lo etiqueta como "descartado" en lugar de "sin tema".
- **No es idempotente:** `tema-{fecha}-{categoria}`. Si relanzás el mismo día, se pisa el tema y el borrador (ya anotado en v2:87). Tampoco hay lock: el webhook del panel y el cron pueden correr a la vez.
- **No hay aprobación humana en el flujo.** Falta `[Revisión] Respuesta farmacéutico` (fase F3, `plan-agentes-n8n.md:12`) y el panel solo muestra y ejecuta. Mientras no se publique, alcanza, pero es lo que cierra el ciclo y da la métrica principal.
- **Webhooks del panel sin autenticación** (`panel-api.json`: `panel-ejecutar`, `panel-datos`). En local va porque escucha en 127.0.0.1; en el servidor del cliente cualquiera puede disparar ciclos y gastar tokens.

## 2. Ops
Lo que hay: `registro_agentes` con tokens, costo por `precios_modelo`, `version_prompt`, enlace a la ejecución y `ejecucion_padre_id`. Prompts versionados en archivos montados como solo lectura, n8n fijado en 2.23.4, TZ Madrid, `.env` en `.gitignore` y sin claves en el repo.
Lo que falta:
- **Avisar error no avisa nunca.** Ningún flujo tiene `settings.errorWorkflow`, y el nodo final es un noOp ("pendiente de canal"). Un error a las 9 de la mañana no se entera nadie.
- **Redacción no registra su corrida exitosa.** Solo hay "Armar evento de error de Redacción". Justo el agente más caro (`gemma3:12b`, 2048 tokens más la llamada de META) no tiene costo en Looker.
- **Valores fijos en el código:** `proveedor: 'local'` en los `Armar evento`, `URL_BASE_N8N = 'http://localhost:5678'` en "Calcular costo y armar fila", y `intento` nunca se envía (siempre queda 1).
- **Faltan tres cosas para producción:** el nodo para OpenRouter (credencial de n8n, backoff ante 429/5xx, modelo de fallback y guardar `usage` y el modelo que realmente respondió), un tope de costo por ciclo y el respaldo del volumen `n8n_data`.
- **No se versionan las reglas:** el panel edita `config/reglas.json` → `prompts/prohibidas.md`, pero esa versión no se registra.
- **Los exports no cumplen §7.** `agente-research.json` y `sistema-registrar-evento.json` traen el ID de la Sheet y el de la credencial, mientras Redacción, Revisión y el panel vienen vacíos (documentId/sheetName en blanco). No son secretos, pero si importás `workflows/` tal cual, Redacción y Revisión no corren hasta que reasignes 9 nodos de Sheets.
- **Secretos:** no encontré ninguno en el repo.

## 3. Evaluación
Lo que hay: chequeos en código (esquema, productos con stock, prohibidas, largo, secciones, aviso), Revisión con LLM, y tests en Python para el panel, las reglas y PrestaShop. `docs/guia-calidad-medicion.md` es sobre la cobertura de GA4/Ads en el dashboard, no sobre los agentes.
Lo que falta, todo chico:
- **Set fijo de casos (golden):** 5-8 casos en `tests/agentes/` con entrada (categoría, consulta, productos) y lo que se espera. Sumá 3 borradores "trampa" para Revisión: uno con dosis, uno con promesa de cura y otro con un dato inventado, que tiene que rechazar sí o sí. Hoy no existe ninguno; v2:135 lo menciona pero no está.
- **Regresión:** un script, o un flujo `[Prueba] Eval`, que corra el set con prompt y modelo nuevos y compare con la versión anterior: % que pasa los chequeos de código, % de trampas detectadas, palabras y costo. Sin esto, elegir entre Gemini y Qwen es a ojo.
- **Chequeos débiles en código:**
  - El regex de Research y Redacción usa `\b` sin `u`, así que "curará" no matchea, y es una lista distinta a la de `prohibidas.md`. Usá la misma lista en los tres.
  - El match de productos con `includes` en las dos direcciones es laxo: un nombre corto pasa por casi cualquiera. Mejor igualdad exacta normalizada, o por ID.
- **Medición después de publicar:** clics y CTR de Search Console por URL a 28 días, unidos al borrador. Depende de que haya acceso a Search Console.
- **Feedback humano:** `cambios_farmaceutico` (ninguno|menor|mayor) y el motivo, desde el canal de aprobación. Es la métrica principal de `wannabe-agents.md:13`.

## 4. Tus notas
`wannabe-agents.md` define bien los objetivos y los 3 números. `improve-agents-v2.md` va bien encaminado y corrige cosas reales de v1 (`$env` bloqueado, sin parser de LangChain, Search Console como base del comparativo). Ojo: v2:79 dice que Revisión no está en el ciclo, y ya lo está. Actualizalo.
Lo que sobra para 3 agentes y 2 corridas por semana:
- Un prompt local y uno de producción por agente más `_reglas-comunes`, `{{ejemplo_local}}` y costo proyectado. Alcanza con un solo prompt y un bloque opcional para local.
- La memoria de rechazos con un top 5 inyectado: con 8 artículos por mes no hay volumen. Arrancá por la lista de prohibidas y la guía.
- La similitud por tokens contra 122 títulos: alcanza con igualdad normalizada y la misma `consulta_base`.
- RAG ya lo dejaste afuera, bien.

## 5. Prioridades (de lo más chico a lo más grande)
1. Configurar `errorWorkflow` en los 7 flujos y conectar un canal real (mail o Telegram) en Avisar error. Hoy los fallos no se ven.
2. Agregar `Armar evento` y `Registrar` al camino ok de Redacción, y mandar `intento` en todos los eventos. Sin esto falta el costo principal.
3. Unificar los largos (un solo número en el prompt, el código y la nota) y hacer que Revisión devuelva todas las violaciones, no la primera. Así el reintento sirve.
4. Usar el entorno de verdad: propagarlo desde el input y armar URL, modelo y temperatura con `config/modelos.json` en un nodo "Resolver modelo" por agente. Es lo que habilita OpenRouter.
5. Set golden más las 3 trampas de Revisión, con un script de regresión. Es lo que te deja elegir modelo y prompt con números.
6. Canal de aprobación del farmacéutico con timeout → `pendiente`, guardando `cambios_farmaceutico`. Cierra el ciclo y da el KPI principal. Después: idempotencia por estado del tema y auth en los webhooks antes de pasar al servidor.
