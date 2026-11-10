# Ferro Mauri — Contexto del proyecto

Diagnóstico digital y propuesta para el ecommerce de Farmacia Ferro Mauri (Sants, Barcelona).
Contacto del cliente: Joan. Operadora del ecommerce: María. Fuente: deck "Ferro Mauri — Diagnóstico y propuesta" (noviembre de 2026) y la conversación original (`conversacion-ferro-mauri.md`).

> Las cifras salen del deck. El detalle de cálculo no está disponible. Lo marcado **(por validar)** hay que confirmarlo con datos de origen.

## Plan de trabajo (orden de ejecución)

1. **Primero: dashboard** conectado a todo lo que se pueda.
2. **Después: stack de agentes** sobre ese dashboard.

El dashboard va primero porque hoy no hay medición fiable: GA4 ve ≈27 % de los pedidos. Sin datos confiables, los agentes optimizarían a ciegas.

### Dashboard — fuentes de datos
- PrestaShop (pedidos, ventas, stock): es la fuente de verdad de las ventas.
- Google Analytics (GA4).
- Google Ads.
- ERP/CRM: Farmatic (farmacia). Si solo exporta archivos, la actualización será diaria y no en tiempo real.
- Search Console y Boardfy (precios): contemplados en la propuesta del deck.

### Stack de agentes (borrador, falta definir)
- Research en base a Ads y Analytics.
- (Anotación incompleta: falta completar el listado.)
- Del deck: email (reposición de productos para los ojos y carrito abandonado), pauta en Google, SEO y contenido, stock y precios.
- Regla: nada se publica ni se gasta sin aprobación. María publica y el farmacéutico aprueba lo que habla de salud.

## El negocio
- 287.447 € vendidos online en 12 meses, sin IVA (PrestaShop).
- ≈556 pedidos al mes (5.564 de enero a octubre de 2026).
- 35 % de las ventas son productos para los ojos.
- 4,6 ★ con 273 reseñas en Google.

## Costes y margen
- Costes digitales: ≈6.973 € al mes. La mayor partida es la agencia iSocialWeb, con 2.619 €.
- Margen bruto estimado: 17 % en medicamentos (4.080 €/mes) y 30 % en parafarmacia (7.200 €/mes) **(por validar con Farmatic)**.
- Con el coste real, el ROAS de Google Ads es 3x frente a un equilibrio de 6x.
- Con el modelo de agentes, el coste baja a ≈5.500–6.250 €/mes. El ahorro es de ≈720–1.470 €/mes, sin contar recortes de pauta.
- Pendientes de cuantificar: transporte, Opiniones Verificadas, Mailjet y mantenimiento de módulos.

## Problemas por urgencia
| Problema | Cuándo |
|---|---|
| Campaña de medicamentos en Google (puede suspender la cuenta de Ads) | Semana 1 |
| Precio de coste visible en la web | Semana 1 |
| Accesos en manos de la agencia | Semana 1 |
| Medición: GA4 ve ≈27 % de los pedidos y ≈42 % de las ventas | Semanas 1–4 |
| Web lenta y sitemap roto | Semanas 1–4 |
| Coste de transporte sin medir (71 % de los pedidos no paga envío) | Semanas 1–6 |
| Fichas con promesas de salud (riesgo legal) | Semanas 8–13 |

Otros hallazgos: superventas sin stock con la pauta activa, y desde agosto más inversión con menos retorno (ROAS de 1,7x en octubre).

## Roadmap sugerido (13 semanas)
0. Llaves y cortes seguros (semana 1): accesos de administrador, pausar medicamentos, tope de 1.500 € en Ads.
1. **Tablero y datos** (semanas 1–6): conectar las fuentes y arreglar medición y problemas técnicos.
2. Email, piloto (semanas 4–8).
3. Salida de la agencia (semanas 6–10): traspaso y recorte de pauta según el tablero.
4. Contenido con agentes (semanas 8–13).
Soporte técnico (desde la semana 6): 1.000–1.500 €/mes, estimado y sin proveedor nombrado en el documento. Instagram queda fuera del plan.
Cada fase avanza cuando cumple su control. La fase 1 termina cuando las ventas del tablero cuadran con PrestaShop.

## Pendientes y bloqueos
- Pedidos de PrestaShop por mes (enero a octubre), para confirmar si la caída de agosto es real.
- Coste por envío y cuántos pedidos son Click & Go.
- Origen de los ≈10.000 emails (define si se puede hacer email marketing).
- Accesos de administrador: Google Ads, Merchant Center, GTM, hosting y PrestaShop.
- Contacto del proveedor de Farmatic.
- Datos de Google Ads y GA4 llegan solo hasta el 27/10: octubre está incompleto. La conexión de Windsor.ai está limitada por el plan gratuito (1 cuenta). Actualizar octubre cuando se libere o se pague.
- Revisar el informe completo antes de compartirlo con Joan. No lo tenemos en este repo.
- La propuesta comercial del soporte técnico se presenta aparte del informe diagnóstico.

## Contexto sobre la agencia
iSocialWeb publica un caso de éxito sobre Ferro Mauri (`iSocialWeb.png`): +59 % transacciones, +34 % tráfico orgánico, 12 meses, estrategia de enlazado interno. **Hipótesis (por validar):** esas cifras vienen de GA4, que mide una parte de las ventas, así que no son comparables con PrestaShop.

## Notas de gestión
- No guardar en este archivo cuentas, correos de acceso ni credenciales.
- Si el proyecto pasa a git, commitear este archivo (no gitignorearlo).
