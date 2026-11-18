# Convención para flujos de n8n

Todo flujo que armemos sigue estas reglas. Objetivo: que se lea de izquierda a derecha, sin líneas cruzadas y sin nodos pisados.

Versión de n8n fijada: **2.23.4** (la misma en local y en el servidor del cliente). Lo marcado "a verificar" se confirma contra esa versión al armar el primer flujo.

## 1. Orden del camino (coordenadas)

Las posiciones son `[x, y]` en el JSON del flujo. El eje `y` crece hacia abajo: arriba es `y` menor.

- **Medidas entre posiciones:** las distancias de esta sección se miden entre los `[x, y]` de dos nodos, no entre sus bordes. Si `[x, y]` es la esquina del nodo, el hueco real es menor (a verificar).
- **Camino principal:** una fila horizontal en `y = 0`, de izquierda a derecha, con un paso de **300** en `x`.
- **Separación mínima:** 300 en horizontal y **200** en vertical entre nodos. Nunca menos.
- **Cuadrícula:** coordenadas múltiplos de 20 (a verificar contra la cuadrícula del editor).
- **Sin superposición:** dos nodos nunca comparten zona.
- **Conexiones:** evitar que una línea pase por detrás de otro nodo. n8n traza las líneas, así que se revisa a ojo en bucles y reuniones.

### Franjas por rama

Cada rama reserva una franja vertical: **alto = cantidad de carriles × 200**. Una rama anidada se acomoda dentro de la franja de su rama madre, y las franjas de dos ramas distintas no se solapan nunca en el mismo tramo de `x`.

### IF

- Se escribe siempre la pregunta en positivo (`¿Tiene stock?`, no `¿Sin stock?`). **No se invierte el IF.**
- **True** va por un carril hacia **arriba** (`y = -200` respecto del IF) y **False** hacia **abajo** (`y = +200`). Si una rama necesita más de un carril, el otro lado se corre lo necesario para no chocar.
- Cada rama mantiene su carril: los nodos siguientes van a la derecha con la misma `y`.
- Una rama sin continuación termina en un nodo final claro, sin necesidad de unirse.

### Reunir ramas

- Después de un IF corre una sola rama. **No usar Merge para reunirlas**: conectar las dos ramas directo al nodo siguiente, que se ubica en el carril de origen, 300 a la derecha del nodo más lejano.
- Merge solo cuando las ramas corren en paralelo y todas entregan datos. Con tres o más entradas, ordenarlas de arriba hacia abajo.

### Switch

- Salidas de arriba hacia abajo, en el orden de las salidas, a 200 entre carriles y centradas sobre el carril del Switch. La salida por defecto va al final.

### AI Agent y sus subnodos

- Modelo, memoria, parser y herramientas cuelgan **debajo** del agente, a `y = +200`, repartidos en horizontal a 300 entre sí.
- Esa franja de 200 queda reservada: las ramas que salen del agente hacia abajo empiezan en `y = +400` como mínimo.

### Bucles, esperas y disparadores

- **Loop Over Items:** las salidas `loop` y `done` (orden a verificar) van por carriles distintos; el camino de vuelta pasa por debajo del bloque que se repite.
- **Wait o aprobación humana:** va en el camino principal, con timeout y una rama para "sin respuesta" (ver sección 4).
- **Varios disparadores** (Schedule y Manual): cada uno en su carril al inicio, y convergen en el primer nodo común.

### Subflujos

- Lo que se repite pasa a su propio flujo y se llama con Execute Workflow desde el camino principal. El subflujo sigue esta misma convención.

### Errores

- Un **flujo de error común** (con Error Trigger) avisa de los fallos. Es la opción por defecto.
- Si un flujo necesita un camino de error propio, va en un carril en `max(y) + 400`, sin cruzar otros carriles.

## 2. Nombres

- **Flujo:** `[Área] Acción`. Ejemplo: `[Datos] Search Console a Sheets`.
- **Nodos:** español, con verbo, nunca los nombres por defecto (`Traer consultas`, `Filtrar bajo CTR`).
- **IF y Switch:** el nombre es la pregunta, en positivo.

## 3. Notas (Sticky Notes)

- Una nota por bloque lógico, **arriba** del bloque: `y_nota = carril_superior - alto_nota - 100`.
- Contenido: propósito, entrada y salida, en una o dos líneas.
- Una nota al inicio con objetivo, disparador y dueño.

## 4. Revisión humana (contenido de salud)

- Nada pasa a "aprobado" ni se publica sin una acción explícita del farmacéutico.
- El paso de aprobación tiene timeout. Si vence, el borrador queda en "pendiente" y no se aprueba solo.
- Se registra quién aprobó o descartó y cuándo, junto con su comentario.

## 5. Prompts de los agentes

- Los prompts viven en archivos versionados del repo (`prompts/`), no escritos dentro del flujo.
- Con variables (categoría, ejemplos de descartes anteriores) y salida estructurada, validada con un parser.
- Un cambio de prompt es un cambio versionado, con su commit.

## 6. Datos en Sheets

- Cada carga lleva una clave única (`fecha_carga` + consulta + página) y se hace **upsert**, no append. Reejecutar un flujo no debe duplicar filas.
- Reintentos activos en los nodos que llaman APIs, y aviso por el flujo de error común.

## 7. Credenciales y exportación al repo

- Una credencial por servicio con nombre claro (`Google - Ferro Mauri`, `PrestaShop - solo lectura`). Ninguna clave dentro del flujo.
- Los flujos se exportan al repo (`n8n/workflows/`) **sin credenciales y sin datos fijados** (pinned data). Se revisa el JSON antes de commitear.
- Los IDs de credencial cambian entre local y servidor: se reasignan al importar.

## 8. Entornos

- Local y servidor usan la misma versión de n8n, fijada en `N8N_VERSION` (`docker-compose.yml`).
- Las pruebas usan datos simulados, nunca datos reales del cliente.
- El entorno (`local` o `production`) se resuelve en el ciclo con `config/modelos.json` (`entorno_default`), que n8n lee desde `/config` (montado en solo lectura). No se usa `$env`: n8n 2.x lo bloquea por defecto y no se desbloquea de forma global. Un input `entorno` al ciclo pisa el valor del archivo.
- `config/modelos.json` guarda modelo, temperatura y `max_tokens` por agente y entorno. En producción los modelos están en `null` hasta definirlos.

## Referencias entre flujos (instancia local)

Los nodos `Execute Workflow` guardan el ID del subflujo y su mapeo de inputs. Al importar el JSON en n8n y volver a elegir el subflujo, n8n **vacía el mapeo**. Por eso:

- Al importar, no vuelvas a elegir el subflujo: los IDs ya vienen en el archivo y se conservan si los subflujos tienen esos mismos IDs.
- Si hay que reasignarlos, completa el mapeo a mano y exporta de nuevo sobre el archivo del repo.
- Al editar el JSON, conserva los IDs y el mapeo de esta tabla.

Ciclo `[Agentes] Ciclo semanal` (`qnns5wTmfIF3l5Pi`):

| Nodo | Subflujo | ID | Inputs |
|---|---|---|---|
| Ejecutar Research | `[Agente] Research` | `n3xN4IhAUwSgYEa6` | `categoria` = `{{ $json.categoria }}`, `ejecucion_padre_id` = `{{ $json.ciclo_id }}` |
| Ejecutar Redacción | `[Agente] Redacción` | `Nql4qSVq3As4svb1` | `categoria` = `{{ $json.categoria }}`, `tema_id` = `{{ $json.id }}`, `ejecucion_padre_id` = `{{ $('Elegir categoría de hoy').first().json.ciclo_id }}` |
| Registrar borrador generado | `[Sistema] Registrar evento` | `18Rp0OTOK412aaeT` | passthrough (sin mapeo) |
| Registrar ciclo sin tema | `[Sistema] Registrar evento` | `18Rp0OTOK412aaeT` | passthrough (sin mapeo) |

Subflujo `[Agente] Research` (`n3xN4IhAUwSgYEa6`):

| Nodo | Subflujo | ID | Inputs |
|---|---|---|---|
| Registrar sin tema candidato | `[Sistema] Registrar evento` | `18Rp0OTOK412aaeT` | passthrough (sin mapeo) |
| Registrar evento de Research | `[Sistema] Registrar evento` | `18Rp0OTOK412aaeT` | passthrough (sin mapeo) |
| Registrar error de Research | `[Sistema] Registrar evento` | `18Rp0OTOK412aaeT` | passthrough (sin mapeo) |

Además hay que elegir de nuevo el documento y la hoja en `Guardar tema (upsert)` y las credenciales de Google.

Estos IDs son de la instancia local. En otra instancia (servidor del cliente) se reasignan al importar y se completa el mapeo a mano.

## 9. Antes de importar o entregar

1. Validar la estructura del JSON con la skill de Samautomation Workflows (valida estructura, no coordenadas).
2. Revisar las coordenadas contra la sección 1 (hasta que exista un script que lo haga).
3. Confirmar que ningún nombre de nodo quedó por defecto y que no hay secretos en el JSON.

## Ejemplo de disposición

```
                      [Traer stock] ──► [Guardar OK] ─┐           y = -200  (True)
                     /                                 \
[Inicio]─►[¿Tiene stock?]                               ├─► [Avisar]   y =    0
                     \                                 /
                      [Marcar sin stock] ──────────────┘          y = +200  (False)

 x:   0       300         600            900           1200
```

## Para después

Cuotas de Google (lotes), observabilidad, nombres de variables y expresiones, y un script que revise las coordenadas del JSON exportado.
