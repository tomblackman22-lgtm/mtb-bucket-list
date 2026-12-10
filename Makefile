# make build  -> docs/index.html (map) + docs/gpx/*.gpx + build/MTB_Quest_Map.xlsx
PY ?= python
export PYTHONPATH := src

.PHONY: build test scan serve
build:
	$(PY) -m mtbquest build
test:
	$(PY) -m pytest -q
scan:
	$(PY) tools/privacy_scan.py
serve:
	$(PY) -m http.server 8000 --directory docs
