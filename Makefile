.PHONY: build test shell load-orders prestashop-check load-api producto-stock simulate n8n-up n8n-down ollama-up

# n8n local en http://localhost:5678 (datos y credenciales en el volumen n8n_data, fuera del repo)
n8n-up: ollama-up
	docker compose --profile n8n up -d n8n

# Levanta Ollama en el host, accesible desde Docker, si no está respondiendo
ollama-up:
	@curl -sf http://localhost:11434/api/tags >/dev/null || { \
		echo "Levantando Ollama (log en data/ollama.log)"; \
		OLLAMA_HOST=0.0.0.0:11434 nohup ollama serve >data/ollama.log 2>&1 & \
		for i in 1 2 3 4 5 6 7 8 9 10; do curl -sf http://localhost:11434/api/tags >/dev/null && break; sleep 1; done; }
	@curl -sf http://localhost:11434/api/tags | grep -q 'qwen2.5:7b' || echo "Falta el modelo: ollama pull qwen2.5:7b"

n8n-down:
	docker compose --profile n8n stop n8n

# Panel local en http://localhost:8080 (edita las reglas de Revisión)
panel-up:
	PANEL_UID=$$(id -u) PANEL_GID=$$(id -g) docker compose --profile panel up -d --build panel

panel-down:
	docker compose --profile panel stop panel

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
