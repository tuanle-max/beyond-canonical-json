# canon-drift — experiment campaign driver (P00.1 skeleton)
#
# Targets: setup | env-check | venv | npm-pins | rust-init | smoke | test | build-tex | seal
#
# NOTE (Windows hosts): C:/WINDOWS/system32/bash.exe is a WSL relay stub and cannot execute the
# scripts below, and make resolves its recipe shell by searching PATH — where C:\WINDOWS\system32
# comes before any user entry. Prepending Git for Windows' bin directory makes both make's own
# shell lookup and the literal `bash scripts/*.sh` calls resolve to a real bash. The 8.3 short
# path is used because GNU make cannot pass a shell path containing spaces.
ifeq ($(OS),Windows_NT)
  export PATH := C:/PROGRA~1/Git/bin;$(PATH)
  SHELL := C:/PROGRA~1/Git/bin/bash.exe
  PYTHON ?= py -3.12
  VENV_BIN ?= .venv/Scripts
else
  PYTHON ?= python3.12
  VENV_BIN ?= .venv/bin
endif

.PHONY: setup env-check venv npm-pins rust-init smoke test build-tex seal

setup: venv npm-pins rust-init

env-check:
	@bash scripts/env_check.sh

venv:
	$(PYTHON) -m venv .venv
	$(VENV_BIN)/pip install -r pins/requirements.in

npm-pins:
	npm install --prefix pins

rust-init:
	cd crates/boo && cargo build

smoke:
	@echo "implemented @P00.2"

test:
	pytest -q py/

build-tex:
	pdflatex -halt-on-error -output-directory tex/build tex/manuscript.tex

seal:
	@bash scripts/seal.sh
