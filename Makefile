# SPDX-License-Identifier: WTFPL
# Based on code from https://github.com/bachya/simplisafe-python/blob/dev/Makefile
black:
	poetry run black teslajsonpy
coverage:
	poetry run pytest -s --verbose --cov-report term-missing --cov-report xml --cov=teslajsonpy tests -Wi -Wd:::teslajsonpy
clean:
	rm -rf dist/ build/ .egg teslajsonpy.egg-info/
init:
	pip3 install --upgrade pip poetry
	poetry lock
	poetry install
lint: flake8 docstyle pylint
flake8:
	poetry run flake8 teslajsonpy
docstyle:
	poetry run pydocstyle teslajsonpy
pylint:
	poetry run pylint teslajsonpy
publish: 
	poetry publish
test:
	poetry run pytest -s --verbose tests -Wi -Wd:::teslajsonpy
typing:
	poetry run mypy --ignore-missing-imports teslajsonpy
# Docs tools live in docs/requirements.txt, not in the Poetry environment.
# Sphinx needs Python 3.11 or newer: make docs DOCS_PYTHON=python3.13
DOCS_PYTHON ?= python3
docs: docstyle
	$(DOCS_PYTHON) -m venv docs/_build/venv
	docs/_build/venv/bin/pip install -r docs/requirements.txt
	docs/_build/venv/bin/sphinx-build -b html -d docs/_build/doctrees docs docs/html