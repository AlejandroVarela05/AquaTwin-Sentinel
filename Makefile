PY ?= .venv/bin/python
.PHONY: install modelo validar test servidor capturas informes todo
install:
	python3 -m venv .venv && $(PY) -m pip install -r requirements.lock && $(PY) -m pip install -e . && $(PY) -m playwright install chromium
modelo:
	$(PY) model/generar_modelo.py
validar:
	$(PY) scripts/run_validation.py
test:
	$(PY) -m pytest
servidor:
	./scripts/run_local.sh
capturas:
	$(PY) scripts/capture_screens.py
informes:
	$(PY) reports/build_reports.py
todo: validar test informes
