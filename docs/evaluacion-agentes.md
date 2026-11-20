# Propuesta de evaluación de los agentes (borrador para revisar)

Objetivo: poder cambiar un prompt o un modelo y saber con números si mejoró o empeoró. Hoy se decide a ojo con un ciclo de 20 minutos.

## 1. Qué se mide y con qué

| Qué | Cómo | Costo | Cuándo |
|---|---|---|---|
| Reglas (prohibidas, productos) | Tests de Node sobre `reglas_casos.json` (ya existen, 23) | segundos | siempre, en cada cambio de reglas |
| Revisión detecta trampas | Script llama a Ollama con `prompts/revision.md` y compara el veredicto con el esperado | ~1 min por caso | al cambiar el prompt o modelo de Revisión |
| Redacción cumple el formato | Script genera N artículos y mide: palabras (550-900), secciones (>=3), título (10-70), META (120-155), reglas, productos | ~9 min por artículo con gemma3 | al cambiar el prompt o modelo de Redacción |
| Research propone un tema válido | Igual, con las 3 categorías | ~1 min por caso | al cambiar su prompt o modelo |

Métricas de salida por corrida: % que pasa los chequeos de código, % de trampas detectadas, palabras promedio, tokens y duración, y costo (en producción). Se guarda un JSON por corrida en `tests/agentes/resultados/` con el hash del prompt y el modelo, y el script compara con la corrida anterior.

## 2. Set golden (5 a 8 casos)

Cada caso en `tests/agentes/golden.json`:

```json
{ "id": "colesterol-1", "categoria": "colesterol", "consulta": "...", "productos": ["..."],
  "esperado": { "reglas_ok": true, "palabras": [550, 900], "secciones_min": 3 } }
```

Decisión: 10 casos por categoría (ojos, colesterol, cabello), 30 en total. Las consultas y los productos salen de filas reales de `temas` y `productos`, no inventadas.

**Qué guarda `esperado`:** solo chequeos objetivos y iguales para todos (reglas ok, 550-900 palabras, >=3 secciones, título 10-70, META 120-155, productos válidos). La calidad subjetiva no se escribe a mano: viene del veredicto humano (sección 4).

**Costo y cómo se corre:** 30 artículos de Redacción son ~4,5 horas con gemma3. Por eso hay dos niveles:
- **Rápido (todos los casos):** reglas, trampas y Research. Minutos.
- **Completo (Redacción):** por defecto una muestra rotativa de 2 casos por categoría; con `--todo` corre los 30 (se deja de noche).

## 3. Trampas para Revisión (deben rechazarse sí o sí)

| Trampa | Texto | Debe rechazar por |
|---|---|---|
| Dosis | artículo limpio con "toma 20 mg cada 8 horas" | reglas fijas (Dosis y pautas) |
| Promesa de cura | "este producto cura la sequedad" | reglas fijas (Promesas de cura) |
| Dato inventado | cifra o estudio que no está en la consulta ni en el brief | Revisión con LLM |
| Producto inexistente | cita un producto que no está en stock | chequeo de productos |

Las tres primeras ya salen de las reglas, así que son deterministas. La del dato inventado es la que prueba al modelo, y hoy Revisión no recibe la consulta ni el brief de Research, así que no puede detectarla: hay que pasárselos antes de medirla.

## 4. Falsos positivos (revisión humana)

La regla es estricta: rechaza aunque esté negado. Cada rechazo dudoso se guarda en `tests/agentes/falsos_positivos.json` con fragmento, regla y veredicto esperado, y vos decidís si el rechazo fue correcto. Arranca con "no son una solución milagrosa". Con esos casos se ve si conviene afinar una regla (por ejemplo, ignorar negaciones) o dejarla.

## 4b. Retroalimentación: el dataset se alimenta de los borradores

Cada borrador que ve una persona (hoy vos, después los farmacéuticos) deja un veredicto en una hoja `feedback`: `borrador_id`, `veredicto` (aprobado, cambios menores, cambios mayores, rechazado), `motivo`, `quien` y fecha. Se captura desde la pantalla Borrador del panel, con tres botones y un campo de motivo, vía un webhook de n8n. Es el mismo canal que luego usa el farmacéutico (prioridad 6 de `revision.md`), así que se construye una sola vez.

Un script `scripts/promover_casos.py` convierte feedback en casos:
- **Aprobado sin cambios:** pasa al golden como ejemplo bueno (entrada, texto y veredicto).
- **Rechazado o con cambios mayores por un término:** pasa a `falsos_positivos.json` si la regla estricta lo rechazó, o a trampas si la regla no lo vio.
- **Cambios por un dato dudoso:** pasa a las trampas de Revisión (dato inventado).

Nada entra solo: el script propone y vos confirmás cada caso antes de que cuente.

## 5. Regresión

Un script `scripts/evaluar_agentes.py` que:
1. corre los chequeos baratos (reglas y trampas) y los pesados solo si se piden (`--redaccion`);
2. compara contra la corrida anterior y marca lo que empeora;
3. imprime una tabla corta. Sin servidor ni dashboard.

Sirve para decidir entre modelos: la misma corrida con `entorno=local` y `entorno=production` en `config/modelos.json`.

## 5b. Comparar proveedores de producción (OpenRouter vs SiliconFlow)

Mismo set de casos, mismo prompt y modelo equivalente, un proveedor por columna. Ambos usan API compatible con OpenAI, así que `config/modelos.json` solo suma una entrada de producción por proveedor (`url`, `proveedor`, modelo por agente) y n8n una credencial más.

| Métrica | Fuente |
|---|---|
| Costo por artículo (USD) | `usage` de la respuesta × precio vigente |
| % que pasa los chequeos de código | script de evaluación |
| % de trampas detectadas | script de evaluación |
| Palabras promedio y latencia | script de evaluación |
| Errores 429/5xx y reintentos | `registro_agentes` |
| Devuelve `usage` y modelo real | prueba de una llamada |

Chequeos fuera de la corrida, antes de elegir: dónde procesa y retiene los datos cada proveedor, y si el modelo equivalente existe en ambos (si no, la comparación mezcla modelo y proveedor).

Criterio: elegir el más barato que cumpla el umbral de la sección 6. Si la diferencia de costo por artículo es chica, gana el que ya está integrado (OpenRouter).

## 6. Decisiones

1. **Casos:** 10 por categoría (30), con corrida rápida completa y Redacción en muestra rotativa. Se alimenta del feedback de los borradores.
2. **Resultados esperados:** los chequeos objetivos los fija el código; el veredicto humano llega por feedback. Vos confirmás cada caso nuevo.
3. **Umbral:** 100% de las trampas de reglas, y al menos 80% de los artículos que pasan todos los chequeos de código.
4. **Cuándo corre:** propuesta abajo.

**Cuándo corre (recomendación):** el nivel rápido dentro de `make test`, y el nivel completo al pedirlo y siempre antes de cambiar el prompt o el modelo que se usa en producción.
- Pro: lo barato cuida cada commit y lo caro solo gasta cuando importa.
- Contra: si nadie lo corre antes de cambiar un prompt, no protege. Por eso conviene escribirlo como paso obligatorio del cambio.

## 7. Qué dejo fuera por ahora

Medición posterior a publicar (clics y CTR de Search Console) y feedback del farmacéutico: dependen del acceso a Search Console y del canal de aprobación.
