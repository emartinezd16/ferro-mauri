.PHONY: build test shell load-orders prestashop-check load-api producto-stock simulate n8n-up n8n-down

# n8n local en http://localhost:5678 (datos y credenciales en el volumen n8n_data, fuera del repo)
n8n-up:
	docker compose --profile n8n up -d n8n

n8n-down:
	docker compose --profile n8n stop n8n

# Genera data/simulated/SIMULADO_*.csv (datos inventados, solo para prototipar)
simulate:
	docker compose run --rm app simulate

build:
	docker compose build

test:
	docker compose run --rm --entrypoint pytest app -q

shell:
	docker compose run --rm --entrypoint bash app

# make load-orders FILE=data/inbox/pedidos.csv
load-orders:
	docker compose run --rm app prestashop-orders $(FILE)

# Confirma que la API de PrestaShop está activa y con permisos
prestashop-check:
	docker compose run --rm app prestashop-check

# make load-api DESDE=2026-01-01
load-api:
	docker compose run --rm app prestashop-api $(if $(DESDE),--desde $(DESDE))

# make producto-stock FILE=ventas-2026.csv
producto-stock:
	docker compose run --rm app producto-stock $(FILE)
