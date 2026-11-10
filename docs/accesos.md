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
