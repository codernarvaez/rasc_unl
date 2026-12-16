# ==============================================================================
# Makefile — Server-5K (RASC-UNL)
# Ejecuta operaciones de despliegue y administración sin entrar al contenedor.
# ==============================================================================

COMPOSE ?= docker compose
WEB     ?= web
DB      ?= postgres

JUECES  ?= 20
CLEAR   ?= 0
PROD    ?= 1

CLEAR_FLAG := $(if $(filter 1 true yes,$(CLEAR)),--clear,)
PROD_FLAG  := $(if $(filter 1 true yes,$(PROD)),--production,)
REPLACE_FLAG := $(if $(filter 1 true yes,$(CLEAR)),--replace,)
WIPE    ?= 0
WIPE_FLAG := $(if $(filter 1 true yes,$(WIPE)),--wipe,)

.DEFAULT_GOAL := help
.PHONY: help env deploy up down restart status logs logs-all migrate admin createsuperuser shell import seed-unl5k seed-dev backup

help: ## Muestra esta ayuda con todos los comandos disponibles
	@echo "═══════════════════════════════════════════════════════════════════════"
	@echo "  RASC-UNL (Server-5K) — Comandos disponibles"
	@echo "═══════════════════════════════════════════════════════════════════════"
	@grep -E '^[a-zA-Z0-9_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "Ejemplos útiles:"
	@echo "  make env                                         # Crea .env desde .env.example"
	@echo "  make deploy                                      # Construye, levanta, migra y crea admin"
	@echo "  make import FILE=equipos_2026.xlsx COMP=\"UNL 5K 2026\""
	@echo "  make import FILE=equipos_2026.xlsx COMP=\"UNL 5K 2026\" WIPE=1   # Borra todo antes de importar"
	@echo "  make seed-unl5k                                  # Carga datos 2025 (modo producción)"
	@echo "  make backup                                      # Respalda PostgreSQL en ./backups/"
	@echo "═══════════════════════════════════════════════════════════════════════"

env: ## Crea .env a partir de .env.example (si aún no existe) con permisos 600
	@if [ -f .env ]; then \
		echo "El archivo .env ya existe (no se sobrescribió)."; \
	else \
		cp .env.example .env && chmod 600 .env && \
		echo "Archivo .env creado con permisos 600. Edítalo antes de ejecutar 'make deploy'."; \
	fi

deploy: ## Construye y levanta contenedores (migra, compila estáticos y crea admin)
	$(COMPOSE) up -d --build

up: ## Levanta los contenedores sin reconstruir la imagen
	$(COMPOSE) up -d

down: ## Detiene los contenedores (conserva los volúmenes de datos)
	$(COMPOSE) down

restart: ## Reinicia el contenedor web (Daphne/Django)
	$(COMPOSE) restart $(WEB)

status: ## Muestra el estado y healthcheck de los contenedores
	$(COMPOSE) ps

logs: ## Muestra los logs en vivo del servidor web
	$(COMPOSE) logs -f $(WEB)

logs-all: ## Muestra los logs en vivo de todos los servicios (web, postgres, redis)
	$(COMPOSE) logs -f

migrate: ## Ejecuta las migraciones de Django manualmente
	$(COMPOSE) exec $(WEB) python manage.py migrate --noinput

admin: ## Crea el superusuario definido en .env (idempotente)
	$(COMPOSE) exec $(WEB) python manage.py init_admin

createsuperuser: ## Crea un superusuario adicional de forma interactiva
	$(COMPOSE) exec $(WEB) python manage.py createsuperuser

shell: ## Abre la consola interactiva de Django (manage.py shell)
	$(COMPOSE) exec $(WEB) python manage.py shell

import: ## Importa un Excel/CSV desde el host (Uso: make import FILE=datos.xlsx COMP="UNL 5K 2026" [PROD=1] [CLEAR=1] [WIPE=1])
	@if [ -z "$(FILE)" ] || [ -z "$(COMP)" ]; then \
		echo "Uso: make import FILE=archivo.xlsx COMP=\"Nombre Competencia\" [PROD=1] [CLEAR=1] [WIPE=1]"; \
		exit 1; \
	fi
	@if [ ! -f "$(FILE)" ]; then \
		echo "Error: No existe el archivo '$(FILE)'."; \
		exit 1; \
	fi
	@EXT="$${FILE##*.}"; \
	$(COMPOSE) exec -T $(WEB) sh -c "rm -rf /tmp/import_out && mkdir -p /tmp/import_out"; \
	$(COMPOSE) cp "$(FILE)" "$(WEB):/tmp/import_input.$$EXT"; \
	$(COMPOSE) exec $(WEB) python manage.py importar_equipos "/tmp/import_input.$$EXT" \
		--competencia "$(COMP)" $(PROD_FLAG) $(REPLACE_FLAG) $(WIPE_FLAG) --output-dir /tmp/import_out; \
	$(COMPOSE) cp "$(WEB):/tmp/import_out/." ./; \
	$(COMPOSE) exec -T $(WEB) sh -c "rm -rf /tmp/import_input.$$EXT /tmp/import_out"; \
	chmod 600 credenciales_*.* 2>/dev/null || true; \
	echo "Credenciales extraídas al directorio actual con permisos 600."

seed-unl5k: ## Carga los datos históricos 2025 y extrae credenciales al host (acepta PROD=1 CLEAR=1)
	$(COMPOSE) exec $(WEB) python manage.py unl5k_2025 $(PROD_FLAG) $(CLEAR_FLAG)
	$(COMPOSE) cp "$(WEB):/app/credenciales_unl5k_2025.txt" ./credenciales_unl5k_2025.txt
	$(COMPOSE) exec -T $(WEB) rm -f /app/credenciales_unl5k_2025.txt
	@chmod 600 ./credenciales_unl5k_2025.txt
	@echo "Credenciales guardadas en ./credenciales_unl5k_2025.txt (permisos 600)."

seed-dev: ## Genera datos de prueba (acepta JUECES=20 CLEAR=1) y extrae credenciales al host
	$(COMPOSE) exec $(WEB) python manage.py populate_data --jueces $(JUECES) $(CLEAR_FLAG)
	$(COMPOSE) cp "$(WEB):/app/credenciales_jueces.txt" ./credenciales_jueces.txt
	$(COMPOSE) exec -T $(WEB) rm -f /app/credenciales_jueces.txt
	@chmod 600 ./credenciales_jueces.txt
	@echo "Credenciales guardadas en ./credenciales_jueces.txt (permisos 600)."

backup: ## Genera un respaldo SQL de PostgreSQL en ./backups/
	@mkdir -p backups && chmod 700 backups
	@STAMP=$$(date +%Y%m%d_%H%M%S); \
	OUT="backups/backup_$${STAMP}.sql"; \
	DB_USER=$$(grep -E '^POSTGRES_USER=' .env 2>/dev/null | cut -d= -f2- || echo server5k); \
	DB_NAME=$$(grep -E '^POSTGRES_DB=' .env 2>/dev/null | cut -d= -f2- || echo server5k); \
	DB_USER=$${DB_USER:-server5k}; \
	DB_NAME=$${DB_NAME:-server5k}; \
	$(COMPOSE) exec -T $(DB) pg_dump -U "$$DB_USER" "$$DB_NAME" > "$$OUT" && \
	chmod 600 "$$OUT" && \
	echo "Respaldo creado exitosamente en $$OUT"
