El mejor resultado es que cada lunes el farmacéutico tenga un borrador listo para aprobar en cinco minutos. El tema tiene que servir para traer gente que busca algo que la farmacia vende, el texto tiene que ser seguro y no repetir lo ya publicado, y vos tenés que saber cuánto costó y dónde falló, si falló.

**Research: elegir el tema correcto.** No buscás el tema más lindo, sino el que tenga demanda real (búsquedas o temporada), productos con stock que encajen y que no se haya cubierto antes. Lo bueno es que justifique la elección con un dato que se pueda verificar. Si no hay ningún tema bueno, mejor que diga "no hay" a que invente uno.

**Redacción: un artículo que responda la búsqueda y que se pueda publicar sin tocarlo.** El lector tiene que terminar entendiendo su problema y sabiendo qué hacer, incluido cuándo ir al farmacéutico o al médico. Los productos aparecen como ayuda, no como venta. El éxito se mide por cuántas veces Revisión lo aprueba de entrada y por cuánto lo corrige el farmacéutico: lo ideal es casi nada.

**Revisión: que nunca pase algo peligroso, sin frenar lo que está bien.** Es el agente más importante, porque en salud un error cuesta caro: una dosis, una promesa de cura o un dato inventado. Su objetivo no es pulir el estilo, es encontrar los problemas. Si rechaza, tiene que decir exactamente qué cambiar, para que Redacción lo arregle en el segundo intento. Si rechaza artículos buenos, también está fallando.

**Orquestador: que el ciclo sea predecible.** Corre solo, no duplica artículos si lo relanzás, y si algo falla para con un error claro en vez de publicar basura. Al final siempre queda un borrador o un motivo de por qué no lo hay.

**Observabilidad: poder decidir con números.** Por cada agente tenés que poder responder cuánto tarda, cuánto cuesta en producción, cuántos reintentos hace y qué versión del prompt anduvo mejor. Con eso decidís qué modelo usar en cada agente: por ejemplo, uno barato para Research y Redacción y uno mejor para Revisión.

Para medir si el sistema anda, yo miraría tres números: qué porcentaje de artículos aprueba el farmacéutico sin cambios, cuánto cuesta cada artículo publicado y cuántos ciclos terminan sin borrador.  
  
  
Que en research aparezca un porcentaje comparativo:  
  
**Fuente de datos.** Google Trends sirve para la tendencia relativa: una escala de 0 a 100 que compara una semana contra otra, y es gratis. Search Console te da las búsquedas reales que trajeron gente al sitio, si la tienda lo tiene conectado. Y PrestaShop te da las ventas o visitas por categoría, que es la demanda propia.

1. **Cálculo en n8n, con código.** Por cada tema candidato, por ejemplo: `variacion = (ultimas_4_semanas - mismas_4_semanas_año_pasado) / año_pasado`. También podés comparar contra el mes anterior, pero ahí te mete ruido la estacionalidad.
2. **Research recibe los números ya calculados** y solo elige y justifica: "protector solar: +50% de búsquedas vs. mismo período 2025 (Google Trends, España), 12 productos en stock". En la salida suma `metrica`, `valor`, `comparado_con` y `fuente`, y Revisión o el código chequean que el número esté en la entrada.
