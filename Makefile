PY := .venv/bin
DBT := $(PY)/dbt --profiles-dir .

setup:
	python3.11 -m venv .venv
	$(PY)/pip install -r requirements.txt
	mkdir -p lake/data

build:
	$(DBT) build

explore:
	$(PY)/python scripts/explore.py

docs:
	$(DBT) docs generate && $(DBT) docs serve

reset:
	rm -rf lake target logs && mkdir -p lake/data
