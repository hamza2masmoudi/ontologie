# Makefile — Cartographe
# Commandes principales : bootstrap, rebuild, test, run, eval

.PHONY: help bootstrap rebuild test run eval clean verify stats fetch ingest load serve

# Variables
COMPOSE_FILE := docker-compose.yml
PROJECT_DIR := /Users/hamza/cartographe
PYTHON := python3.12
PIP := pip3.12
VENV := $(PROJECT_DIR)/.venv

help:
	@echo "Cartographe — Commandes disponibles:"
	@echo "  make bootstrap    # fetch + ingest + load + verify (initial setup)"
	@echo "  make rebuild      # reconstruct from raw files only (clean Neo4j)"
	@echo "  make test         # run all tests (unit, property, contract, parity)"
	@echo "  make run          # start Neo4j + API (docker compose up)"
	@echo "  make serve        # start API only (assumes Neo4j running)"
	@echo "  make eval         # run evaluation corpus"
	@echo "  make verify       # independent verification (raw vs Neo4j)"
	@echo "  make stats        # show source statistics"
	@echo "  make fetch        # download all Tier 1 sources"
	@echo "  make ingest       # parse raw files to curated YAML"
	@echo "  make load         # load curated YAML into Neo4j"
	@echo "  make clean        # stop containers, remove volumes"

# ===== ENVIRONNEMENT =====

venv:
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip
	$(VENV)/bin/pip install -r requirements.lock

install: venv
	$(VENV)/bin/pip install -e $(PROJECT_DIR)

# ===== DOCKER / NEO4J =====

docker-up:
	docker compose -f $(COMPOSE_FILE) up -d neo4j
	@echo "Waiting for Neo4j healthcheck..."
	@until docker compose -f $(COMPOSE_FILE) exec neo4j cypher-shell -u neo4j -p password "RETURN 1" >/dev/null 2>&1; do sleep 2; done
	@echo "Neo4j ready"

docker-down:
	docker compose -f $(COMPOSE_FILE) down

docker-clean:
	docker compose -f $(COMPOSE_FILE) down -v

docker-logs:
	docker compose -f $(COMPOSE_FILE) logs -f

# ===== PIPELINE DONNÉES =====

fetch:
	@echo "=== FETCH: Downloading Tier 1 sources ==="
	$(VENV)/bin/cartographe fetch --all --tier 1

ingest:
	@echo "=== INGEST: Parsing raw files to curated YAML ==="
	$(VENV)/bin/cartographe ingest --all

load:
	@echo "=== LOAD: Loading curated YAML into Neo4j ==="
	$(VENV)/bin/cartographe load --all

verify:
	@echo "=== VERIFY: Independent verification (raw vs Neo4j) ==="
	$(VENV)/bin/cartographe verify --all

stats:
	@echo "=== STATS: Source statistics ==="
	$(VENV)/bin/cartographe stats --all

# ===== BOOTSTRAP / REBUILD =====

bootstrap: docker-up fetch ingest load verify stats
	@echo "=== BOOTSTRAP COMPLETE ==="

rebuild: docker-clean docker-up fetch ingest load verify stats
	@echo "=== REBUILD COMPLETE ==="

# ===== TESTS =====

test: test-unit test-property test-contract test-parity
	@echo "=== ALL TESTS PASSED ==="

test-unit:
	$(VENV)/bin/pytest tests/unit -v --tb=short

test-property:
	$(VENV)/bin/pytest tests/property -v --tb=short

test-contract:
	$(VENV)/bin/pytest tests/contract -v --tb=short

test-parity:
	$(VENV)/bin/pytest tests/parity -v --tb=short

test-fuzz:
	$(VENV)/bin/pytest tests/fuzz -v --tb=short

# ===== API / SERVE =====

serve:
	@echo "=== Starting API on :8000 ==="
	$(VENV)/bin/cartographe serve --host 0.0.0.0 --port 8000

run: docker-up serve

# ===== EVALUATION =====

eval:
	@echo "=== Running evaluation corpus ==="
	$(VENV)/bin/python eval/run_eval.py

eval-report:
	@cat eval/report.md

# ===== UTILITAIRES =====

clean: docker-clean
	rm -rf $(VENV) __pycache__ .pytest_cache .coverage htmlcov

lint:
	$(VENV)/bin/ruff check src/
	$(VENV)/bin/mypy src/

format:
	$(VENV)/bin/ruff format src/
	$(VENV)/bin/black src/

# Génération docs
docs:
	$(VENV)/bin/cartographe stats --output docs/SOURCES.md
	$(VENV)/bin/cartographe verify --output docs/VERIFY_REPORT.md

# Vérification environnement
check-env:
	@echo "Checking environment..."
	@which $(PYTHON) || echo "Python 3.12 not found"
	@docker --version || echo "Docker not found"
	@ollama --version 2>/dev/null || echo "Ollama not found (optional)"
	@echo "Project dir: $(PROJECT_DIR)"