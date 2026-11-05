#!/usr/bin/env bash
# seal.sh <dir> — deterministic directory hash (P00.1 §3.11)
#
#   hash = find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum
#
# Paths are made relative (cd into the directory) so the same tree always seals to the same
# value regardless of the caller's cwd. Used to freeze corpus/vectors at P02 / P00.4.
set -euo pipefail

if [ "$#" -ne 1 ]; then
  echo "usage: seal.sh <dir>" >&2
  exit 2
fi

dir="$1"
if [ ! -d "$dir" ]; then
  echo "seal.sh: not a directory: $dir" >&2
  exit 2
fi

hash="$(
  cd "$dir"
  find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1
)"

echo "$hash"
