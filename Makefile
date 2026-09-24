NAME        := Fly_In
PYTHON      := python3
VENV        := .venv
BIN         := $(VENV)/bin
PIP         := $(BIN)/pip
PY          := $(BIN)/python

# SRCS        := astar.py parser.py visualizer.py
MAP         ?= maps/easy/01_linear_path.txt

FLAKE8      := $(BIN)/flake8
MYPY        := $(BIN)/mypy

MYPY_FLAGS  := --warn-return-any
MYPY_FLAGS  += --warn-unused-ignores
MYPY_FLAGS  += --ignore-missing-imports
MYPY_FLAGS  += --disallow-untyped-defs
MYPY_FLAGS  += --check-untyped-defs
MYPY_FLAGS  += --strict

PYCACHE     := find . -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true

.PHONY: all run venv install lint clean fclean re check-tk

all: run

run: $(VENV)
	$(PY) -m src $(MAP)

venv:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip

install: venv
	$(PIP) install flake8 mypy

# lint: $(FLAKE8) $(MYPY)
# 	$(FLAKE8) $(SRCS)
# 	$(MYPY) . $(MYPY_FLAGS)

clean:
	@$(PYCACHE)
	@rm -rf .mypy_cache .pytest_cache

fclean: clean
	rm -rf $(VENV)

re: fclean all

$(FLAKE8) $(MYPY):
	@$(MAKE) install


check-tk:
	@$(PY) -c "import tkinter" 2>/dev/null \
		&& echo "✅ tkinter OK" \
		|| (echo "❌ tkinter manquant. Installe python3-tk (Debian/Ubuntu) ou brew install python-tk (macOS)"; exit 1)