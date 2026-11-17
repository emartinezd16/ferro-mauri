# Plan: agentes de artículos en n8n

Decisiones tomadas: agentes **por rol** (research, escritura, revisión) con la categoría como parámetro; arranque con **las 4 categorías** (ojos, colesterol, cabello/pelo, EFP); 2 artículos por semana; el farmacéutico aprueba o descarta. Todo se construye y prueba con datos `SIMULADO_*` antes de pedir credenciales al cliente. Reglas de armado: `docs/convencion-n8n.md`.

## Fases

| Fase | Qué se hace | Prueba | Depende de |
|---|---|---|---|
| F0 | Montar `./prompts:/prompts:ro` y `./config:/config:ro` en `docker-compose.yml`, crear `prompts/guias/` con 4 plantillas, flujo `[Sistema] Avisar error`, y una Sheet de prueba en cuenta Google propia | Ejecución manual que lee un prompt y escribe una fila | Nada |
| F1 | `[Datos] Cargar fuentes` con un nodo Code que lee los CSV simulados | Correrlo 2 veces: la cantidad de filas no cambia (upsert) | Nada |
| F2 | Subflujos `[Agente] Research`, `Redacción` y `Revisión`, con salida estructurada | 4 categorías × 1 tema simulado, JSON válido en las 4 | Clave de LLM y guías aprobadas por el farmacéutico |
| F3 | `[Agentes] Ciclo semanal` y `[Revisión] Respuesta farmacéutico` | Aprobar, descartar y dejar vencer el timeout (debe quedar "pendiente") | Canal de revisión del farmacéutico |
| F4 | Cambiar el nodo Code por Search Console, PrestaShop y artículos publicados | Comparar contra las plataformas | Credenciales del cliente |
| F5 | Migrar al servidor del cliente (respaldo, HTTPS, acceso restringido, credenciales) | Ejecución completa en el servidor | Acceso al servidor |

## Flujos y paso de datos

- `[Datos] Cargar fuentes`: semanal y manual; upsert en `gsc_consultas`, `productos`, `articulos_publicados`.
- `[Agentes] Ciclo semanal`: 2 veces por semana; elige la categoría, lee `config/modelos.json` para resolver el entorno y llama en orden a Research, Redacción y Revisión con `{categoria, tema_id}`.
- `[Revisión] Respuesta farmacéutico`: formulario o webhook, un enlace por borrador, con timeout.
- `[Sistema] Avisar error`: Error Trigger.
- Los agentes no se hablan entre sí: el estado vive en las hojas.
  - `temas`: propuesto → en_redaccion → redactado | descartado_auto.
  - `borradores`: borrador → revisado_auto → enviado → aprobado | descartado | pendiente.
  - A `borradores` se agregan `categoria`, `version_prompt`, `aprobado_por`, `fecha_decision`, `motivo_descarte`. Se agregan las hojas `guias` y `aprendizajes`.

## Cuatro categorías sin perder calidad

- **Rotación:** ojos → colesterol → cabello → EFP, 2 por semana (cada categoría sale cada 2 semanas). Sin tema con señal (CTR bajo y producto con stock) se pasa a la siguiente y se registra.
- **Guía por categoría** en `prompts/guias/<categoria>.md`: tono, afirmaciones permitidas y prohibidas, productos que no se pueden nombrar, fuentes aceptadas.
- **Criterio mínimo antes del farmacéutico** (si falla, va a `descartado_auto` con motivo):
  - JSON válido y largo dentro del rango.
  - Sin términos de la lista negra (promesas de curación, medicamentos con receta).
  - Cada producto citado existe en `productos` con stock.
  - El tema no repite ninguno de `articulos_publicados`.
  - La revisión del LLM no marca dudas bloqueantes.

## Aprendizaje

- De cada decisión se guarda en `aprendizajes`: categoría, decisión, motivo (lista cerrada más texto), comentario, título, versión del prompt y fecha.
- Entra en el prompt: la guía de la categoría, los 3 aprobados y los 5 descartes más recientes de esa categoría, y los títulos publicados. Tope fijo de tokens.
- Si un motivo de descarte se repite 3 veces, se propone sumarlo a la guía con un commit en `prompts/`.

## Riesgos

- **Contenido de salud:** bloquea F2 hasta que el farmacéutico apruebe las 4 guías.
- **Alucinaciones:** se mitigan cruzando contra `productos` y con fuentes aceptadas. "Mercado por ciudad" no tiene fuente de datos: queda fuera del alcance hasta que la haya.
- **Cuotas de Google y PrestaShop:** reintentos y lotes. Las credenciales del cliente bloquean F4.
- **Costo de tokens:** bajo con 2 artículos por semana; tope por llamada y registro. Falta decidir el LLM, la clave y quién paga (bloquea F2).
- **Difícil de revertir:** publicar sin aprobación (el flujo nunca publica) y migrar con datos reales sin respaldo (F5).

## Decisiones abiertas

1. Qué LLM y qué clave se usan, y quién paga.
2. Cómo recibe el farmacéutico los borradores (formulario, email o Sheet).
3. Cuenta Google de prueba para la Sheet (propia, nunca la del cliente).

## A verificar en n8n 2.23.4

Nodo de lectura de archivos del disco, modo "Append or Update" de Sheets, nodo de espera con timeout y su comportamiento.
