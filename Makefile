# Uso:
#   make setup       crea .venv e instala dependencias
#   make notebooks   ejecuta los notebooks en orden (regenera tablas y figuras)
#   make informe     compila informe/main.pdf con TinyTeX
#   make all         notebooks + informe

PY      := .venv/bin/python
TEXBIN  := $(HOME)/.TinyTeX/bin/x86_64-linux
LATEXMK := PATH=$(TEXBIN):$$PATH latexmk
NBS     := $(sort $(wildcard notebooks/0*.ipynb))

.PHONY: setup notebooks informe all limpiar

setup:
	python3 -m venv .venv
	$(PY) -m pip install -r requirements.txt
	$(PY) -m pip install -e .

notebooks:
	@for nb in $(NBS); do \
		echo "Ejecutando $$nb"; \
		$(PY) -m jupyter nbconvert --to notebook --execute --inplace "$$nb" || exit 1; \
	done

informe:
	cd informe && $(LATEXMK) -pdf -bibtex -outdir=build -interaction=nonstopmode -halt-on-error main.tex
	cp informe/build/main.pdf informe/main.pdf

all: notebooks informe

limpiar:
	rm -rf informe/build
