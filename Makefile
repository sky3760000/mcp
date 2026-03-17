.PHONY: help venv run-venv setup install db run-mcp run-agent lint test

PYTHONPATH  := $(shell pwd)
VENV        := venv
PYTHON      := $(VENV)/bin/python
PIP         := $(VENV)/bin/pip

help:
	@echo "Available commands:"
	@echo "  make venv       - Create a Python virtual environment"
	@echo "  make setup      - Create venv, install dependencies, seed database"
	@echo "  make install    - Install Python dependencies into venv"
	@echo "  make db         - Initialise / reseed the SQLite database"
	@echo "  make run-mcp    - Start the MCP tool server   (port 8000)"
	@echo "  make run-agent  - Start the AI agent server   (port 9000)"
	@echo "  make lint       - Run ruff linter"
	@echo "  make test       - Run pytest"

venv:
	python3 -m venv $(VENV)
	@echo "Virtual environment created. Activate with: source $(VENV)/bin/activate"


setup: venv install db

install:
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

db:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) scripts/setup_db.py

run-mcp:
	PYTHONPATH=$(PYTHONPATH) $(VENV)/bin/uvicorn src.mcp_server.server:app \
		--host 127.0.0.1 --port 8000 --reload

run-agent:
	PYTHONPATH=$(PYTHONPATH) $(VENV)/bin/uvicorn src.agent.api.app:app \
		--host 0.0.0.0 --port 9000 --reload

lint:
	$(VENV)/bin/ruff check src/ tests/

test:
	PYTHONPATH=$(PYTHONPATH) $(VENV)/bin/pytest tests/ -v
