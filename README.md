# Ferro Mauri — datos y dashboard

Pipeline que junta ventas, pauta y medición de Farmacia Ferro Mauri en un solo almacén.
Contexto del proyecto: `.claude/PROJECT_CONTEXT.md`. Diseño del dashboard: `docs/dashboard-esquema.md`.

## Arquitectura (v0)

Fuentes → dlt (Python, en Docker) → almacén → vistas SQL → Looker Studio.
Desarrollo con DuckDB local; producción con BigQuery (`FERRO_DESTINATION=bigquery`).

## Estado

| Fuente | Estado |
|---|---|
| PrestaShop (CSV de pedidos) | Listo: `make load-orders FILE=data/inbox/pedidos.csv` |
| Google Ads, GA4, Search Console | Pendiente: falta el acceso de lectura a las cuentas |
| PrestaShop API | Código listo y probado con datos simulados; falta la clave: `make prestashop-check`, `make load-api DESDE=2026-01-01` |
| Farmatic | Pendiente: falta el export de coste |
| Vistas SQL (`sql/views/`) | Pendiente: se escriben con el CSV real, para no inventar columnas |

## Uso

```bash
cp .env.example .env
make build
make test
make load-orders FILE=data/inbox/pedidos.csv
```

Todo corre en Docker. Los datos (`data/`) y `.env` no se commitean.

## Reglas

- Ninguna clave en el repo ni en el chat: secretos en `.env` o en el gestor de secretos.
- `conversacion-ferro-mauri.md` queda fuera del repo (`.gitignore`) porque menciona cuentas de terceros.
