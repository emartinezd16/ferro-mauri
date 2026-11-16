# Pedido de accesos y datos — Ferro Mauri

Documento para enviar al cliente. Para armar el tablero de ventas y pauta se necesitan accesos de **solo lectura**.
No enviar contraseñas: cada acceso se da invitando por correo desde la propia cuenta, y las claves técnicas se mandan por un canal seguro, nunca por mail ni chat.

## Prioridad 1 (semana 1)

| Sistema | Qué se necesita | Cómo |
|---|---|---|
| Google Ads | Acceso de solo lectura (Estándar o inferior) a la cuenta | Invitar a `[correo del equipo]` desde Ajustes → Acceso y seguridad |
| Google Analytics 4 | Rol **Visor** en la propiedad | Administrar → Gestión de acceso |
| Search Console | Usuario con permiso **Restringido** | Ajustes → Usuarios y permisos |
| Google Merchant Center | Acceso **Estándar** (solo lectura) | Para datos de producto y stock |
| PrestaShop | Clave de API **de solo lectura** (permiso GET) sobre pedidos, líneas de pedido, productos, stock y categorías | Por canal seguro. Alternativa: usuario de base de datos de solo lectura |

## Estado de respuestas del cliente (2026-11-16)

| Punto | Estado |
|---|---|
| URL y versión | `https://farmaciaferromauri.com/`, PrestaShop 8.2.3 |
| Clave de API de solo lectura | Bloqueado: la clienta no tiene permiso en Isocialweb (agencia) |
| API activa y accesible | Sin confirmar: depende del desarrollador |
| Estados de pedidos | Recibido (captura). Faltan definir cuáles cuentan como venta |
| Coste y margen (Farmatic/Nixfarma) | Pendiente: Santi (Nixfarma) vuelve en ~1 semana |
| Estadísticas de ventas 2026 | Recibido: `ventas-2026.csv` (1.226 productos). Acumulado 2026 a la fecha, sin detalle por fecha ni pedido; stock al 15-11-2026. Según la clienta sale de PrestaShop. Las unidades son todas múltiplos de 27 (casi 500.000 en total) y no cuadran con ~556 pedidos al mes: se usan solo rankings y proporciones |
| Google Ads, GA4, Search Console | Conectados al dashboard (tabs Pauta, Calidad de medición y SEO con datos reales). Calidad de medición usa pedidos simulados hasta tener la API |
| Ads por producto | `Offer ID` y `Product Title` existen en la fuente de Ads; falta probar que traigan datos y el formato del ID |
| Tab "Producto y stock (acumulado 2026)" | Armada en Looker con el CSV (`data/producto_stock_acumulado.csv`, no se commitea): agotados, top 100 y stock bajo. Provisoria hasta tener la API |
| Código de la API de PrestaShop | Listo y probado con datos simulados (`make prestashop-check`, `make load-api`); falta la clave |

Bloqueos abiertos: la clave de API de PrestaShop y la confirmación de que está activa (dependen de Isocialweb) y el coste por producto (Santi, Nixfarma). Pauta tiene el ROAS mal calculado: usa "Target ROAS" en vez de valor de conversión sobre coste.

Estados vistos en PrestaShop 8.2.3 (26.772 pedidos): Pago aceptado, Pago remoto aceptado, Preparación en curso, En tránsito, Enviado, Entregado, Autorizado (recoger), Cancelado, Reembolsado, Reembolso parcial, Error en pago, varios "en espera de pago" (cheque, transferencia, contra reembolso, PayPal, tarjeta, local), pendiente por falta de stock (pagado / no pagado) y estados de Google Shopping y PayPal.

## Prioridad 2

| Sistema | Qué se necesita |
|---|---|
| Google Tag Manager | Acceso de lectura al contenedor |
| Proyecto de datos en Google Cloud | Que el cliente cree un proyecto propio (con facturación a su nombre) y agregue al equipo. Así los datos quedan en la cuenta del cliente |
| Farmatic (ERP) | Contacto del proveedor y formato posible de exportación (archivo o API): precio de coste, stock y ventas por producto |

## Propiedad de las cuentas

Hoy los accesos de administrador están en manos de la agencia. Se pide que **el cliente figure como propietario/administrador** de Google Ads, Merchant Center, GTM, hosting y PrestaShop. Es independiente de lo que necesita el equipo.

## Datos a enviar (archivos, en una carpeta compartida)

- Pedidos de enero a octubre de 2026, una fila por pedido y sus líneas de producto.
- Productos más vendidos.
- Pedidos por mes, para confirmar si la caída de agosto es real.
- Coste de envío por pedido y cuántos pedidos son Click & Go.
- Origen de los ≈10.000 correos (define si se puede hacer email marketing).
- Costes pendientes: transporte, Opiniones Verificadas, Mailjet y mantenimiento de módulos.

## Notas internas (no enviar)

- Los CSV recibidos se dejan en `data/inbox/` (no se commitean).
- No guardar cuentas, correos de acceso ni claves en el repo.
- Fuente de cada acceso y para qué se usa: ver `docs/dashboard-esquema.md`.
