#!/usr/bin/env bash
# new_run.sh <task_id> <cmd...> — run a command in a manifest-backed run directory (P00.1 §3.10)
#
#   run_id        = <UTC compact timestamp>_<task_id>
#   run dir       = runs/<run_id>/
#   stdout+stderr = runs/<run_id>/run.log (tee)
#   runs/manifest.csv gets one appended row:
#     run_id,timestamp_utc,task_id,command,seed,config_sha256,output_sha256
#
# seed:        taken from $SEED only (AGENTS.md R3 — only protocol-manifest seeds)
# config hash: sha256 of $CONFIG when that env var names a readable file, else empty
# output hash: sha256 of the produced run.log
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MANIFEST="$ROOT/runs/manifest.csv"
HEADER='run_id,timestamp_utc,task_id,command,seed,config_sha256,output_sha256'

if [ "$#" -lt 2 ]; then
  echo "usage: new_run.sh <task_id> <cmd...>" >&2
  exit 2
fi

task_id="$1"
shift
command_str="$*"

ts_compact="$(date -u +%Y%m%dT%H%M%SZ)"
ts_iso="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
run_id="${ts_compact}_${task_id}"
run_dir="$ROOT/runs/$run_id"
log="$run_dir/run.log"

mkdir -p "$run_dir"

# CSV field: always quoted, embedded quotes doubled (AGENTS.md: manifest is machine-read).
csv_field() { printf '"%s"' "$(printf '%s' "$1" | sed 's/"/""/g')"; }

{
  printf '# run_id: %s\n' "$run_id"
  printf '# task_id: %s\n' "$task_id"
  printf '# command: %s\n' "$command_str"
  printf '# cwd: %s\n' "$(pwd)"
  printf '# started_utc: %s\n' "$ts_iso"
  printf '# seed: %s\n' "${SEED:-}"
  printf '# --- output ---\n'
} > "$log"

set +e
"$@" 2>&1 | tee -a "$log"
rc="${PIPESTATUS[0]}"
set -e
{
  printf '# --- end: exit_code=%s ---\n' "$rc"
  printf '# finished_utc: %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
} >> "$log"

output_sha="$(sha256sum "$log" | cut -d' ' -f1)"
config_sha=""
if [ -n "${CONFIG:-}" ] && [ -f "$CONFIG" ]; then
  config_sha="$(sha256sum "$CONFIG" | cut -d' ' -f1)"
fi

[ -f "$MANIFEST" ] || printf '%s\n' "$HEADER" > "$MANIFEST"
printf '%s,%s,%s,%s,%s,%s,%s\n' \
  "$run_id" "$ts_iso" "$task_id" "$(csv_field "$command_str")" \
  "$(csv_field "${SEED:-}")" "$(csv_field "$config_sha")" "$(csv_field "$output_sha")" \
  >> "$MANIFEST"

printf 'new_run: %s (exit_code=%s, log=%s)\n' "$run_id" "$rc" "runs/$run_id/run.log" >&2
exit "$rc"
