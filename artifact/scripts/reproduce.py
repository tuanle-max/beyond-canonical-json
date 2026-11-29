#!/usr/bin/env python3
"""reproduce — single entry point for reviewers.

Sub-commands
------------
manifest        verify every shipped file against MANIFEST.sha256
verify-only     recompute the paper's counts from the shipped data (no engine, no Docker)
run-python      re-run the Python engine on the 630-occurrence corpus into reviewer_out/
run-docker-go   re-run the Go engine inside the pinned golang image into reviewer_out/
archival        re-derive the archival reconciliations into reviewer_out/
all             verify-only + run-python (+ run-docker-go when Docker is available)

Nothing in this script writes into the shipped tree: every generated file goes to
``reviewer_out/`` (override with ``--out``).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ART = Path(__file__).resolve().parents[1]
OUT = ART / "reviewer_out"
GO_IMAGE = "golang@sha256:167053a2bb901972bf2c1611f8f52c44d5fe7e762e5cab213708d82c421614db"
PY = sys.executable


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def ok(msg: str) -> None:
    print("  [ok]   " + msg)


def bad(msg: str) -> None:
    print("  [FAIL] " + msg)


def cmd_manifest(args) -> int:
    man = ART / "MANIFEST.sha256"
    bad_files, n = [], 0
    for line in man.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        n += 1
        f = ART / rel
        if not f.is_file() or sha(f) != digest:
            bad_files.append(rel)
    print("MANIFEST.sha256: %d entries, %d mismatches" % (n, len(bad_files)))
    for b in bad_files[:10]:
        bad(b)
    return 0 if not bad_files else 1


def cmd_verify_only(args) -> int:
    script = ART / "scripts" / "verify_claims.py"
    cmd = [PY, str(script)]
    if args.json:
        args.out.mkdir(parents=True, exist_ok=True)
        cmd += ["--json", str(args.out / "verify_claims.json")]
    return subprocess.run(cmd).returncode


def _compare(got_path: Path, exp_path: Path) -> dict:
    got = {r["record_id"]: r for r in read_jsonl(got_path)}
    exp = {r["record_id"]: r for r in read_jsonl(exp_path)}
    fields = ("admission", "reason_code", "canonical_sha256", "leaf_digest")
    diff, n = [], 0
    for rid, e in exp.items():
        g = got.get(rid)
        if g is None:
            diff.append([rid, "MISSING"])
            continue
        n += 1
        for f in fields:
            if e.get(f) != g.get(f):
                diff.append([rid, f, e.get(f), g.get(f)])
                break
    return {"compared": n, "expected": len(exp), "mismatches": len(diff),
            "samples": diff[:5], "status": "PASS" if not diff and n == len(exp) else "FAIL"}


def cmd_run_python(args) -> int:
    engine = ART / "engines/python/boo.py"
    corpus = ART / "corpora/e1/e1_records.jsonl"
    out = args.out / "e1_py.jsonl"
    args.out.mkdir(parents=True, exist_ok=True)
    if not engine.is_file() or not corpus.is_file():
        bad("missing engine or corpus"); return 1
    proc = subprocess.run([PY, str(engine), "adjudicate", "--in", str(corpus),
                           "--out", str(out)], capture_output=True, text=True)
    if proc.returncode != 0:
        bad("python engine exited %d: %s" % (proc.returncode, proc.stderr[-300:]))
        return proc.returncode
    res = _compare(out, ART / "expected/e1/e1_py.jsonl")
    (args.out / "RUN_PYTHON.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print("  python re-run: %d/%d records, %d mismatches -> %s"
          % (res["compared"], res["expected"], res["mismatches"], res["status"]))
    return 0 if res["status"] == "PASS" else 1


def cmd_run_go(args) -> int:
    if not shutil.which("docker"):
        bad("docker not found; use --verify-only (pinned Go outputs are shipped)")
        return 2
    corpus = ART / "corpora/e1/e1_records.jsonl"
    src = ART / "engines/go"
    if not src.is_dir() or not corpus.is_file():
        bad("missing Go engine or corpus"); return 1
    args.out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(corpus, args.out / "e1_records.jsonl")
    cmd = ["docker", "run", "--rm",
           "-v", "%s:/work" % src.resolve(),
           "-v", "%s:/data" % args.out.resolve(),
           "-w", "/work", GO_IMAGE, "bash", "-c",
           "/usr/local/go/bin/go build -o /tmp/boo . && "
           "/tmp/boo adjudicate /data/e1_records.jsonl /data/e1_go.jsonl"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        bad("docker run exited %d: %s" % (proc.returncode, proc.stderr[-400:]))
        return proc.returncode
    res = _compare(args.out / "e1_go.jsonl", ART / "expected/e1/e1_go.jsonl")
    (args.out / "RUN_DOCKER_GO.json").write_text(json.dumps(res, indent=2) + "\n",
                                                 encoding="utf-8")
    print("  go re-run: %d/%d records, %d mismatches -> %s"
          % (res["compared"], res["expected"], res["mismatches"], res["status"]))
    return 0 if res["status"] == "PASS" else 1


def cmd_archival(args) -> int:
    rc = 0
    for name in ("reconcile_archived_records.py", "reconcile_archived_comparator.py"):
        script = ART / "scripts" / name
        proc = subprocess.run([PY, str(script), "--artifact-root", str(ART),
                               "--out", str(args.out)], capture_output=True, text=True)
        print("%s -> rc=%d %s" % (name, proc.returncode, proc.stdout.strip()[:120]))
        if proc.returncode:
            bad(proc.stderr.strip()[-300:])
            rc = proc.returncode
    return rc


def cmd_all(args) -> int:
    for step in (cmd_manifest, cmd_verify_only, cmd_run_python, cmd_archival):
        print("\n== %s" % step.__name__.replace("cmd_", ""))
        rc = step(args)
        if rc:
            print("stopped at %s (rc=%d)" % (step.__name__, rc))
            return rc
    if shutil.which("docker") and not args.no_docker:
        print("\n== run-docker-go")
        rc = cmd_run_go(args)
        if rc:
            return rc
    else:
        print("\n== run-docker-go skipped (no Docker or --no-docker); "
              "the pinned Go outputs remain verifiable via verify-only")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(prog="reproduce", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", type=Path, default=OUT, help="output directory (default reviewer_out/)")
    p.add_argument("--json", action="store_true", help="also write machine-readable reports")
    p.add_argument("--no-docker", action="store_true", help="skip the Docker-based Go leg")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("manifest", cmd_manifest), ("verify-only", cmd_verify_only),
                     ("run-python", cmd_run_python), ("run-docker-go", cmd_run_go),
                     ("archival", cmd_archival), ("all", cmd_all)):
        sub.add_parser(name).set_defaults(f=fn)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    return args.f(args)


if __name__ == "__main__":
    sys.exit(main())

