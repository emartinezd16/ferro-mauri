# Términos que Revisión rechaza antes de llamar al LLM (reglas fijas).
# Formato, una línea por regla: etiqueta | patrón
# El patrón es una expresión regular, sin distinguir mayúsculas, y debe coincidir con la palabra completa.
# Un patrón que empiece con ~ no exige límites de palabra (para símbolos como €).
# Las líneas que empiezan con # se ignoran.
promesa de cura | cura|curar|curan|curará|curaría|curaci[oó]n|curativ\w*
garantía | garantiza\w*|garantizad\w*
milagro | milagro\w*
dosis | dosis|posolog[ií]a|miligramos|\d+\s?mg|mg
frecuencia de toma | cada\s+\d+\s+horas
estatinas | estatinas?|atorvastatina|simvastatina|rosuvastatina|pravastatina
suplementos | suplement\w*|complement\w*\s+alimenticio\w*
levadura de arroz rojo | arroz\s+rojo|monacolina\w*
medicamento con receta | con\s+receta|bajo\s+receta|receta\s+m[eé]dica
precio | ~€|euros?
envío | env[ií]os?
