.PHONY: build test shell load-orders simulate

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
