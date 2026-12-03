PY := .venv/bin/python
M ?=

.PHONY: setup data analysis report check test export

setup:
	python3 -m venv .venv
	$(PY) -m pip install -q -r requirements.txt

data:
	$(PY) scripts/run_pipeline.py data

analysis:
	$(PY) scripts/run_pipeline.py analysis

report:
	$(PY) scripts/report_status.py

check:
	$(PY) scripts/check_project.py $(if $(M),--milestone $(M))

test:
	$(PY) -m pytest -q tests

export:
	$(PY) scripts/export_case_study.py
