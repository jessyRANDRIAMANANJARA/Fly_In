NAME        := Fly_In
PYTHON      := python3
VENV        := .venv
BIN         := $(VENV)/bin
PIP         := $(BIN)/pip
PY          := $(BIN)/python

# ✅ ADAPTER CES SRCS
SRCS        := src/models/zone.py \
               src/models/connection.py \
               src/models/drone.py \
               src/models/__init__.py \
               src/parser/config_parser.py \
               src/parser/exceptions.py \
               src/parser/__init__.py \
               src/simulation/engine.py \
               src/simulation/output.py \
               src/simulation/__init__.py \
               src/pathfinding/astar.py \
               src/pathfinding/planner.py \
               src/pathfinding/__init__.py \
               src/visualization/visualizer.py \
               src/visualization/__init__.py \
               src/__init__.py \
               src/__main__.py \
               src/utils.py \

MAP         ?= maps/easy/01_linear_path.txt

FLAKE8      := flake8
MYPY        := mypy

MYPY_FLAGS  := --warn-return-any
MYPY_FLAGS  += --warn-unused-ignores
MYPY_FLAGS  += --disallow-untyped-defs
MYPY_FLAGS  += --check-untyped-defs

.PHONY: all run venv install lint clean fclean re

all: run

run: $(VENV)
	$(PY) -m src $(MAP)

venv:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip

install: venv
	$(PIP) install flake8 mypy pytest

lint: 
	@echo "Running flake8..."
	@$(FLAKE8) $(SRCS)
	@echo "Running mypy..."
	@$(MYPY) $(SRCS) $(MYPY_FLAGS)

lint-strict: lint
	@$(MYPY) . --strict

clean:
	@find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	@find . -name "*.pyc" -delete
	@echo "Clean done!"

fclean: clean
	@rm -rf $(VENV)
	@echo "Fclean done!"

re: fclean install run
