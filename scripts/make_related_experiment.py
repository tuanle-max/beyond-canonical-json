"""Build Related_experiment.zip — the curated, reproduction-complete package for the manuscript.

The zip contains only what is needed to reproduce and verify every number in the IEEE Access
manuscript (commit cdd5283): sources, frozen data products, evidence bundle, docs, and the README.
Build artifacts (.venv, .git, __pycache__, target/, tex/build, intermediate derived dot-dirs) and
pre-existing nested zips are excluded.

    python3 scripts/make_related_experiment.py
"""
from __future__ import annotations

import glob
import pathlib
import shutil
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "Related_experiment.zip"

DIRS = ["scripts", "py", "crates", "go", "schema", "configs", "vectors", "derived",
        "docs", "tests", "pins", "EVIDENCE_BUNDLE_G1_R2", "tex", "logs", "runs", "raw"]
FILES = ["README.md", "AGENTS.md", "Makefile", ".gitattributes", ".gitignore",
         "J01_GROUND_TRUTH.csv", "J02_ABLATION_RAW.csv", "REPLAY_140_SELECTION.csv",
         "REPLAY_220_BYTE_COMPARISONS.csv", "report_all.md", "VERIFY_REPORT.md",
         "SHA256SUMS.txt", "F9A_MANIFEST_PROOF_AUDIT.md"]

GLOBAL_SKIP = {".git", ".venv", ".pytest_cache", "__pycache__", "target", "node_modules"}
DERIVED_SKIP = {".corpus_pairs", ".funnel_pairs", ".lint_pairs", ".lint_scratch_test",
                ".p012b_scratch", ".p03_pairs"}
SKIP_SUFFIX = {".pyc", ".exe", ".zip", ".o", ".rlib", ".rmeta", ".so"}


def ignored(dirpath, names):
    p = pathlib.Path(dirpath)
    skip = set()
    for n in names:
        full = p / n
        if n in GLOBAL_SKIP:
            skip.add(n); continue
        if n in DERIVED_SKIP and "derived" in full.parts:
            skip.add(n); continue
        if n == "build" and "tex" in full.parts:
            skip.add(n); continue
        if full.is_file() and full.suffix in SKIP_SUFFIX:
            skip.add(n)
        if n in ("EVIDENCE_BUNDLE_G1.zip", "EVIDENCE_BUNDLE_G1_R2.zip"):
            skip.add(n)
    return skip


def main() -> int:
    if OUT.exists():
        OUT.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        stage = pathlib.Path(tmp) / "related_experiment"
        stage.mkdir()
        for d in DIRS:
            src = ROOT / d
            if src.is_dir():
                shutil.copytree(src, stage / d, ignore=ignored)
        for f in FILES:
            src = ROOT / f
            if src.exists():
                shutil.copy2(src, stage / f)
        # task reports (root-level TASK_REPORT_*.md)
        for f in glob.glob("TASK_REPORT_*.md"):
            shutil.copy2(ROOT / f, stage / f)

        count, total = 0, 0
        with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
            for entry in sorted(stage.rglob("*")):
                if entry.is_file():
                    zf.write(entry, entry.relative_to(stage).as_posix())
                    count += 1
                    total += entry.stat().st_size
        print("wrote %s (%d files, %d bytes)" % (OUT, count, total))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())