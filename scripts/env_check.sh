#!/usr/bin/env bash
# env_check.sh — snapshot toolchain versions into logs/env_versions.txt (P00.1 §3.9)
# Required tools: python3 node npm go rustc cargo git pdflatex
# Exit 1 + list of missing tools if any tool is absent.
set -u
set -o pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$ROOT/logs/env_versions.txt"
TOOLS=(python3 node npm go rustc cargo git pdflatex)

mkdir -p "$ROOT/logs"

missing=()
{
  printf '# canon-drift — environment snapshot\n'
  printf '# command: bash scripts/env_check.sh\n'
  printf '# host: %s\n' "$(uname -s -m 2>/dev/null || echo unknown)"
  printf '# generated_utc: %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  printf '#\n'
  printf '# %-12s %-8s %s\n' TOOL STATUS VERSION
} > "$OUT"

for tool in "${TOOLS[@]}"; do
  if command -v "$tool" >/dev/null 2>&1; then
    # Go spells its version flag as a sub-command (`go version`); everything else uses --version.
    case "$tool" in
      go) version="$("$tool" version 2>&1 | head -n 1)" ;;
      *)  version="$("$tool" --version 2>&1 | head -n 1)" ;;
    esac
    [ -n "${version:-}" ] || version="(no --version output)"
    printf '%-13s %-8s %s\n' "$tool" OK "$version" >> "$OUT"
  else
    printf '%-13s %-8s %s\n' "$tool" MISSING "-" >> "$OUT"
    missing+=("$tool")
  fi
done

if [ "${#missing[@]}" -gt 0 ]; then
  printf 'env_check: FAIL — missing tools: %s\n' "${missing[*]}" >&2
  printf 'env_check: see logs/env_versions.txt\n' >&2
  exit 1
fi

printf 'env_check: OK — %d/%d tools present (log: logs/env_versions.txt)\n' \
  "${#TOOLS[@]}" "${#TOOLS[@]}"
exit 0
