SHELL := /bin/bash
PYTHON := python3
VENV   := venv
PIP    := $(VENV)/bin/pip
PY     := $(VENV)/bin/python
UV     := $(VENV)/bin/uvicorn

.DEFAULT_GOAL := help

# ── Colours ────────────────────────────────────────────────────────────────
BOLD  := \033[1m
RESET := \033[0m
GREEN := \033[32m
CYAN  := \033[36m
AMBER := \033[33m

# ── Helpers ────────────────────────────────────────────────────────────────
define log
	@printf "$(BOLD)$(GREEN)>>$(RESET) $(1)\n"
endef

define warn
	@printf "$(BOLD)$(AMBER)!!$(RESET) $(1)\n"
endef

# ═══════════════════════════════════════════════════════════════════════════
# SETUP
# ═══════════════════════════════════════════════════════════════════════════

.PHONY: venv
venv:            ## Create Python virtual environment
	$(call log,Creating virtual environment in ./$(VENV))
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip --quiet
	@printf "$(BOLD)$(CYAN)   venv ready — activate with: source $(VENV)/bin/activate$(RESET)\n"

.PHONY: install
install: venv    ## Install all Python dependencies
	$(call log,Installing Python dependencies)
	$(PIP) install -r requirements.txt --quiet
	@printf "$(BOLD)$(GREEN)   Python deps installed$(RESET)\n"

.PHONY: install-ui
install-ui:      ## Install React UI dependencies
	$(call log,Installing UI dependencies (npm))
	cd ui && npm install

.PHONY: init-db
init-db:         ## Initialise SQLite schema + seed default rules
	$(call log,Initialising database and RAG index)
	@mkdir -p data outputs uploads
	$(PY) main.py --init

.PHONY: pull-models
pull-models:     ## Pull required Ollama models (llama3.1 + nomic-embed-text)
	$(call log,Pulling Ollama models — this may take a few minutes)
	ollama pull llama3.1
	ollama pull nomic-embed-text

.PHONY: setup
setup: install install-ui init-db  ## Full first-time setup (venv + deps + ui + db)
	$(call log,Setup complete!)
	@printf "\n"
	@printf "$(BOLD)Next steps:$(RESET)\n"
	@printf "  1. Pull Ollama models : $(CYAN)make pull-models$(RESET)\n"
	@printf "  2. Start the API      : $(CYAN)make api$(RESET)\n"
	@printf "  3. Start the UI       : $(CYAN)make ui$(RESET)\n"
	@printf "  4. Process a file     : $(CYAN)make run FILE=path/to/file.xlsx$(RESET)\n"
	@printf "\n"

# ═══════════════════════════════════════════════════════════════════════════
# RUN SERVICES
# ═══════════════════════════════════════════════════════════════════════════

.PHONY: api
api:             ## Start FastAPI REST server (port 8000)
	$(call log,Starting FastAPI server on http://localhost:8000)
	$(UV) api.app:app --host 127.0.0.1 --port 8000 --reload

.PHONY: ui
ui:              ## Start React dev server (port 5173)
	$(call log,Starting React UI on http://localhost:5173)
	cd ui && npm run dev

.PHONY: mcp
mcp:             ## Start FastMCP tool server (port 8001)
	$(call log,Starting FastMCP server on port 8001)
	$(PY) mcp_server.py

.PHONY: build-ui
build-ui:        ## Build React UI for production
	$(call log,Building React UI)
	cd ui && npm run build

# ═══════════════════════════════════════════════════════════════════════════
# PIPELINE
# ═══════════════════════════════════════════════════════════════════════════

FILE ?= ""
MODE ?= batch

.PHONY: run
run:             ## Process a file: make run FILE=data.xlsx [MODE=batch|stream]
	@if [ -z "$(FILE)" ]; then \
		printf "$(BOLD)\033[31mError:$(RESET) specify FILE — e.g. make run FILE=data/employees.xlsx\n"; \
		exit 1; \
	fi
	$(call log,Processing $(FILE) in $(MODE) mode)
	$(PY) main.py --file $(FILE) --mode $(MODE)

.PHONY: run-stream
run-stream:      ## Process a file in stream mode: make run-stream FILE=data.csv
	@$(MAKE) run FILE=$(FILE) MODE=stream

# ═══════════════════════════════════════════════════════════════════════════
# DEV UTILITIES
# ═══════════════════════════════════════════════════════════════════════════

.PHONY: reset-db
reset-db:        ## Delete and re-initialise the database (destructive!)
	$(call warn,Resetting database — all data will be lost)
	rm -f data/dataharmonizer.db
	rm -rf data/chroma
	$(PY) main.py --init

.PHONY: shell
shell:           ## Open a Python shell inside the venv
	$(PY) -i -c "from database.setup import init_db; print('DB helpers loaded')"

.PHONY: check-ollama
check-ollama:    ## Check that Ollama is running and models are available
	$(call log,Checking Ollama)
	@curl -sf http://localhost:11434/api/tags > /dev/null && \
		printf "$(GREEN)  Ollama is running$(RESET)\n" || \
		printf "\033[31m  Ollama is NOT running — start with: ollama serve$(RESET)\n"
	@$(PY) -c "import ollama; m=[x['name'] for x in ollama.list()['models']]; \
		print('  Models: ' + ', '.join(m) if m else '  No models found')" 2>/dev/null || true

.PHONY: clean
clean:           ## Remove generated outputs and caches
	$(call log,Cleaning outputs and caches)
	rm -rf outputs/*.xlsx outputs/*.json
	find . -type d -name __pycache__ -not -path '*/venv/*' | xargs rm -rf
	find . -name '*.pyc' -not -path '*/venv/*' -delete

.PHONY: clean-all
clean-all: clean ## Remove venv + ui node_modules + database (full reset)
	$(call warn,Removing venv, node_modules, uploads and database)
	rm -rf $(VENV) ui/node_modules ui/dist data/dataharmonizer.db data/chroma uploads/

# ═══════════════════════════════════════════════════════════════════════════
# HELP
# ═══════════════════════════════════════════════════════════════════════════

.PHONY: help
help:            ## Show this help
	@printf "\n$(BOLD)DataHarmonizer$(RESET)\n\n"
	@printf "$(BOLD)SETUP$(RESET)\n"
	@grep -E '^(setup|venv|install|install-ui|init-db|pull-models):.*##' $(MAKEFILE_LIST) | \
		awk -F '##' '{printf "  $(CYAN)%-18s$(RESET) %s\n", $$1, $$2}'
	@printf "\n$(BOLD)SERVICES$(RESET)\n"
	@grep -E '^(api|ui|mcp|build-ui):.*##' $(MAKEFILE_LIST) | \
		awk -F '##' '{printf "  $(CYAN)%-18s$(RESET) %s\n", $$1, $$2}'
	@printf "\n$(BOLD)PIPELINE$(RESET)\n"
	@grep -E '^(run|run-stream):.*##' $(MAKEFILE_LIST) | \
		awk -F '##' '{printf "  $(CYAN)%-18s$(RESET) %s\n", $$1, $$2}'
	@printf "\n$(BOLD)UTILITIES$(RESET)\n"
	@grep -E '^(reset-db|shell|check-ollama|clean|clean-all):.*##' $(MAKEFILE_LIST) | \
		awk -F '##' '{printf "  $(CYAN)%-18s$(RESET) %s\n", $$1, $$2}'
	@printf "\n$(BOLD)Variables$(RESET)\n"
	@printf "  $(CYAN)FILE$(RESET)  path to input file (required for run targets)\n"
	@printf "  $(CYAN)MODE$(RESET)  batch or stream (default: batch)\n"
	@printf "\n$(BOLD)Quick start$(RESET)\n"
	@printf "  make setup            # first-time setup\n"
	@printf "  make pull-models      # download Ollama models\n"
	@printf "  make api              # start backend (terminal 1)\n"
	@printf "  make ui               # start frontend (terminal 2)\n"
	@printf "  make run FILE=my.xlsx # process a file\n"
	@printf "\n"
