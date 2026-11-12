# Ferro Mauri: resumen del avance y pedido de PrestaShop

## 1. Qué hicimos

Armamos el dashboard en Looker Studio (5 páginas) y empezamos a reemplazar los datos simulados por datos reales.

| Página | Estado | Fuente |
|---|---|---|
| SEO | Con datos reales | Search Console |
| Pauta | Parte real, falta terminar | Google Ads |
| Calidad de medición | GA4 y Ads reales, pedidos simulados | GA4 + Ads + pedidos simulados |
| Producto y stock | Simulada | Hoja simulada (necesita PrestaShop y Farmatic) |
| Resumen | Manual | Cifras del deck (hoja manual) |

Lo que aprendimos en el camino:
- Los campos de Looker vienen en inglés (Cost, Total conv. value, Url Clicks, Average Position).
- La combinación de fuentes (blend) falló por la hoja de pedidos; rehacerla desde cero lo arregló.
- Las coberturas de Calidad de medición (GA4 frente a pedidos) no significan nada hasta tener los pedidos reales.
- Transacciones (GA4) y conversiones (Ads) caen desde agosto. Se confirma con los pedidos reales de PrestaShop.

## 2. Qué falta

- Pedidos, productos y stock reales (PrestaShop).
- Coste y margen por producto (Farmatic).
- Quitar los carteles de "datos simulados" a medida que cada página tenga datos reales.

## 3. Qué pedirle al cliente de PrestaShop

1. URL de la tienda y versión de PrestaShop (1.7, 8 o 9).
2. Una clave de API de solo lectura, creada en Parámetros avanzados → Webservice, con permiso de lectura sobre:
   - pedidos y sus líneas
   - estados de pedido
   - productos, stock y categorías
3. No dar acceso a clientes (no hacen falta y evitan problemas de privacidad, RGPD).
4. Confirmar con el hosting que la API esté activa y accesible desde fuera.
5. Decidir qué estados de pedido cuentan como venta (pagado, enviado, sin cancelados).
6. Farmatic (aparte): contacto del proveedor y formato del export de coste y margen por producto.

Alternativa a la API: un usuario de base de datos de solo lectura. Es menos recomendable porque obliga a abrir la base al exterior.

## 4. Cómo lo armamos

```
PrestaShop (API, solo lectura)
        ↓  script programado, una vez al día
Almacén de datos (Google Sheets al inicio, BigQuery después)
        ↓                          ↓
   Dashboard Looker        Frontend propio (más adelante)
```

- Un script lee la API todos los días y guarda los datos en un almacén propio.
- Looker y el frontend futuro leen de ahí, no de PrestaShop.
- Motivo: la API es lenta para agregados, tiene límites, y la clave queda en un solo servidor.

## 5. Próximos pasos

1. Enviar el pedido de la sección 3 al cliente.
2. Con la clave, construir el script y cargar los pedidos de enero a octubre.
3. Reemplazar los pedidos simulados y verificar que las ventas del tablero cuadren con PrestaShop (cierre de la fase 1).
4. Conectar Producto y stock cuando lleguen stock y costes.
5. Más adelante: frontend propio y el stack de agentes de artículos (ver `docs/idea-agentes-articulos.md`).
