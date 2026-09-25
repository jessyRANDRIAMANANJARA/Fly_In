NAME        := Fly_In
PYTHON      := python3
VENV        := .venv
BIN         := $(VENV)/bin
PIP         := $(BIN)/pip
PY          := $(BIN)/python

SRCS        := parse/parser.py path_find_algo/agent_planner.py \
				path_find_algo/astar.py path_find_algo/reserve_table.py \
				visual/visualizer.py parse/__init__.py path_find_algo/__init__.py \
				src/__init__.py src/utils.py visual/__init__.py \

MAP         ?= maps/easy/01_linear_path.txt

FLAKE8      := flake8
MYPY        := mypy

MYPY_FLAGS  := --warn-return-any
MYPY_FLAGS  += --warn-unused-ignores
MYPY_FLAGS  += --ignore-missing-imports
MYPY_FLAGS  += --disallow-untyped-defs
MYPY_FLAGS  += --check-untyped-defs

.PHONY: all run venv install lint clean fclean re check-tk

all: run

run: $(VENV)
	$(PY) -m src $(MAP)

venv:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip

install: venv
	$(PIP) install flake8 mypy

lint: 
	@$(FLAKE8) $(SRCS)
	@$(MYPY) $(SRCS) $(MYPY_FLAGS)

lint-strict: lint
	@$(MYPY) . --strict

clean:
	@find . -type d -name __pycache__ -exec rm -rf {} +
	@find . -type d -name .pytest_cache -exec rm -rf {} +
	@find . -type d -name .mypy_cache -exec rm -rf {} +
	@find . -name "*.pyc" -delete
	@echo "All cached file are cleaned!!"

fclean: clean
	@rm -rf $(VENV)
	@echo "All cached file are cleaned with .venv file!!"

re: fclean venv all

check-tk:
	@$(PY) -c "import tkinter" 2>/dev/null \
		&& echo "✅ tkinter OK" \
		|| (echo "❌ tkinter manquant. Installe python3-tk (Debian/Ubuntu) ou brew install python-tk (macOS)"; exit 1)