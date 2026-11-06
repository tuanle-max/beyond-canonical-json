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

.PHONY: setup env-check venv npm-pins rust-init rust-release smoke test build-tex seal lint-canon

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

# ---- smoke: cross-language JCS gate (P00.2) -------------------------------------------
# Three independent implementations — Python rfc8785, the vendored ES6 JavaScript reference
# implementation (pins/js/canonicalize.js) and the pinned Go module — must agree byte-for-byte
# on the 20 frozen documents of scripts/fixtures/smoke_docs.json.
SMOKE_FIXTURE ?= scripts/fixtures/smoke_docs.json
SMOKE_TMP     ?= logs/smoke

smoke:
	@test -d $(SMOKE_TMP) || mkdir -p $(SMOKE_TMP)
	@$(VENV_BIN)/python scripts/smoke_py.py $(SMOKE_FIXTURE) > $(SMOKE_TMP)/py.raw
	@node scripts/smoke_js.js $(SMOKE_FIXTURE) > $(SMOKE_TMP)/js.raw
	@cd go && go build -o ../$(SMOKE_TMP)/go-smoke.exe ./smoke
	@./$(SMOKE_TMP)/go-smoke.exe $(SMOKE_FIXTURE) > $(SMOKE_TMP)/go.raw
	@paste -d '|' $(SMOKE_TMP)/py.raw $(SMOKE_TMP)/js.raw $(SMOKE_TMP)/go.raw | awk -F'|' 'BEGIN { printf "%-3s %-5s %s\n", "#", "SMOKE", "canonical bytes (python leg)" } { n++; ok = ($$1 == $$2 && $$2 == $$3); if (ok) { printf "%-3d %-5s %s\n", n, "PASS", substr($$1, 1, 84) } else { bad++; printf "%-3d %-5s %s\n", n, "FAIL", substr($$1, 1, 84); printf "       py: %s\n       js: %s\n       go: %s\n", $$1, $$2, $$3 } } END { printf "----\n%d/%d byte-identical (py==js==go)\n", n - bad, n; exit (bad > 0) }'

# ---- test: unit + json.dumps guard suite (P00.2) ---------------------------------------
test:
	$(VENV_BIN)/pytest -q py/

build-tex:
	export TEXINPUTS=".:tex//:$(TEXINPUTS)" && pdflatex -halt-on-error -output-directory tex/build tex/manuscript.tex

seal:
	@bash scripts/seal.sh

# ---- lint-canon: six-check CI guard (P01.4 / P01.4b) -----------------------------------
# C1 profile pid · C2 pins · C3 200 golden vectors · C4 py==js==go differential ·
# C5 BOO negative controls + abstentions · C6 source guards. Exit 0 iff 6/6 PASS.
# C5 needs the RELEASE oracle binary: run `make rust-release` first in a clean tree.
LINT_PYTHON ?= $(VENV_BIN)/python

rust-release:
	export PATH=/root/.cargo/bin:$$PATH && cd crates/boo && cargo build --release

lint-canon:
	@$(LINT_PYTHON) scripts/canonlint.py --keep-going
