#!/bin/sh
set -e
mkdir -p out
python3 /w/inputs/python/corrected_python_boo.py adjudicate --in /w/r1/raw/go/rec_E1.jsonl --out out/py_E1.jsonl
for f in /w/r1/kat_engine/in/commit_*.json; do b=$(basename $f .json); /w/boo_v24_linux commit $f out/$b.json; done
python3 /w/r1_review/verify_all.py
