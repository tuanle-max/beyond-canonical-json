"""Build and test EVIDENCE_BUNDLE_G1_R2 (self-contained, reproducible).

Steps: copy fixtures + shared oracle + the four CSVs into the bundle; write dependencies + README +
VERIFY_REPORT; generate the known-answer vectors; run the bundle g2 pipeline (REPLAY + 70 proofs), run
the independent verifier (positive/negative/KAT); write SHA256SUMS over every bundle file; then perform
the clean-extraction test (copy the bundle to a fresh temp dir, re-run the three entry points, and
compare the regenerated files' sha256 to SHA256SUMS.txt).

    python3 scripts/build_g1_r2_bundle.py
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import jcommon as J  # noqa: E402  (shared oracle; pure stdlib)
import rfc8785  # noqa: E402  (pinned third-party dep)

ROOT = pathlib.Path(__file__).resolve().parents[1]
B = ROOT / "EVIDENCE_BUNDLE_G1_R2"
FIX = ROOT / "derived" / "results"

SEM_MANIFEST = {"schema": "drtea-payment", "version": "1.0",
                "rules": ["timestamp-iso8601-utc-required",
                          "amount-decimal-2-round-half-up", "unicode-nfc"]}
VC_MANIFEST = {"algorithm": "sha256", "tree": "binary", "domain_sep": "0x0002"}


def _manifest_bytes(manifest):
    return json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")


PID32 = hashlib.sha256(_manifest_bytes(SEM_MANIFEST)).digest()
VC4 = hashlib.sha256(_manifest_bytes(VC_MANIFEST)).digest()[:4]
DOMAIN = b"\x00\x02"


def leaf(f_bytes):
    return hashlib.sha256(DOMAIN + PID32 + VC4 + f_bytes).hexdigest()


def node(l, r):
    return hashlib.sha256(bytes.fromhex(l) + bytes.fromhex(r)).hexdigest()


def known_answer_vectors():
    f1 = b'{"minor":25000}'
    f2 = b'{"cur":"USD"}'
    f3 = b'{"cur":"VND"}'
    l1, l2, l3 = leaf(f1), leaf(f2), leaf(f3)
    return {
        "vectors": [
            {"id": "KAT-1", "canonical_bytes_hex": f1.hex(), "pid_sem_hex": PID32.hex(),
             "v_commit_hex": VC4.hex(), "leaf_hash": l1, "root_hash": l1, "proof_path": []},
            {"id": "KAT-2", "canonical_bytes_hex": f2.hex(), "pid_sem_hex": PID32.hex(),
             "v_commit_hex": VC4.hex(), "leaf_hash": l2, "root_hash": node(l2, l3),
             "proof_path": [["R", l3]]},
            {"id": "KAT-3", "canonical_bytes_hex": f3.hex(), "pid_sem_hex": PID32.hex(),
             "v_commit_hex": VC4.hex(), "leaf_hash": l3, "root_hash": node(node(l1, l2), l3),
             "proof_path": [["L", node(l1, l2)]]},
        ]
    }


def copy_and_write():
    if B.exists():
        for child in B.iterdir():
            if child.name != "src":
                (shutil.rmtree(child) if child.is_dir() else child.unlink())
    for d in ("src", "fixtures", "dependencies", "proofs"):
        (B / d).mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "scripts" / "jcommon.py", B / "src" / "jcommon.py")
    for name in ("j01_cases.json", "j02_ablation.json", "r2b_sample_manifest.json"):
        shutil.copy(FIX / name, B / "fixtures" / name)
    for name in ("REPLAY_140_SELECTION.csv", "REPLAY_220_BYTE_COMPARISONS.csv",
                 "J01_GROUND_TRUTH.csv", "J02_ABLATION_RAW.csv"):
        shutil.copy(ROOT / name, B / name)
    (B / "dependencies" / "requirements.txt").write_text("rfc8785==0.1.3\n", encoding="utf-8")
    (B / "dependencies" / "DEPENDENCY_MANIFEST.md").write_text(
        "# Dependency manifest\n\n"
        "- `rfc8785==0.1.3` — the single third-party dependency. It is the canonical JSON (RFC 8785) "
        "encoder used by the *actual* canonicalization leg (`g2_actual_pipeline.py`, "
        "`independent_verifier.py` leaf recomputation). It is pinned because canonicalization must be "
        "byte-stable across runs.\n"
        "- Everything else (`jcommon.py`, the Merkle/verifier code) is Python standard library only "
        "(`hashlib`, `json`, `unicodedata`, `datetime`, `decimal`, `collections`, `re`).\n"
        "The pinned version matches `pins/requirements.in` in the parent repository.\n",
        encoding="utf-8")
    (B / "proofs" / "known_answer_vectors.json").write_text(
        json.dumps(known_answer_vectors(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("copied + wrote bundle skeleton")
    return 0
def run_pipeline(b):
    """Run the three bundle entry points in order; b is a bundle root (real or temp copy)."""
    env = dict(PYTHONPATH=str(b / "src"))
    r1 = subprocess.run([sys.executable, "src/g2_actual_pipeline.py"], cwd=str(b), env=env,
                        capture_output=True, text=True)
    r2 = subprocess.run([sys.executable, "src/gen_g1_evidence_bundle.py"], cwd=str(b), env=env,
                        capture_output=True, text=True)
    r3 = subprocess.run([sys.executable, "src/independent_verifier.py",
                         "--traces", "proofs/merkle_proof_traces.json",
                         "--known-answer", "proofs/known_answer_vectors.json",
                         "--out", "proofs/verification_results.json"],
                        cwd=str(b), env=env, capture_output=True, text=True)
    return (r1.returncode or r2.returncode or r3.returncode), (r1.stdout + r2.stdout + r3.stdout,
                                                              r1.stderr + r2.stderr + r3.stderr)


def hash_tree(b):
    out = {}
    for x in sorted(p for p in b.rglob("*") if p.is_file()):
        if "__pycache__" in x.parts or x.suffix == ".pyc":
            continue
        out[str(x.relative_to(b)).replace("\\", "/")] = hashlib.sha256(x.read_bytes()).hexdigest()
    return out


def write_sha_and_reports(b):
    (b / "VERIFY_REPORT.md").write_text(
        "# VERIFY_REPORT — EVIDENCE_BUNDLE_G1_R2\n\n"
        "Self-contained, dependency-pinned bundle. To reproduce from scratch:\n"
        "```\n"
        "pip install -r dependencies/requirements.txt\n"
        "python src/g2_actual_pipeline.py      # REPLAY_140/220 + proofs/merkle_proof_traces.json\n"
        "python src/gen_g1_evidence_bundle.py  # J01_GROUND_TRUTH.csv + J02_ABLATION_RAW.csv\n"
        "python src/independent_verifier.py --traces proofs/merkle_proof_traces.json \\\n"
        "    --known-answer proofs/known_answer_vectors.json --out proofs/verification_results.json\n"
        "```\n"
        "Every file's sha256 is listed in SHA256SUMS.txt. The 70 proof traces are the 70 leaves the G2\n"
        "actual pipeline committed (50 equivalent a-legs + 10 profile-mismatch + 10 regression); the 20\n"
        "ambiguous cases fail closed and yield no leaf. The independent verifier (stdlib only) re-derives\n"
        "proof validity and profile binding and, in the clean-extraction test, reproduces the bundle\n"
        "byte-for-byte.\n", encoding="utf-8")

    (b / "README.md").write_text(
        "# EVIDENCE_BUNDLE_G1_R2\n\n"
        "Layout: fixtures/ (j01_cases, j02_ablation, r2b_sample_manifest), src/ (jcommon oracle, g2\n"
        "actual pipeline, bundle generator, independent verifier), proofs/ (merkle traces, known-answer\n"
        "vectors, verification results), dependencies/ (pinned requirements + manifest), four CSVs\n"
        "(replay selection/replay byte comparisons/J01 ground truth/J02 ablation raw), VERIFY_REPORT.md,\n"
        "SHA256SUMS.txt. Reproduce with the three commands in VERIFY_REPORT.md.\n", encoding="utf-8")


def write_sha(b):
    body = ["# EVIDENCE_BUNDLE_G1_R2 SHA256 (every file)", ""]
    for rel in sorted(hash_tree(b)):
        body.append("%s  %s" % (hash_tree(b)[rel], rel))
    txt = "\n".join(body) + "\n"
    own = hashlib.sha256(txt.encode("utf-8")).hexdigest()
    txt += "%s  %s\n" % (own, "SHA256SUMS.txt")
    (b / "SHA256SUMS.txt").write_text(txt, encoding="utf-8", newline="\n")


def main() -> int:
    copy_and_write()
    # populate regenerable outputs by running the pipeline once inside the real bundle
    code, out = run_pipeline(B)
    if code:
        print("pipeline failed:\n", out[0][-2000:], out[1][-2000:])
        return code
    shutil.rmtree(B / "src" / "__pycache__", ignore_errors=True)
    write_sha_and_reports(B)
    write_sha(B)
    hashes = hash_tree(B)

    # ---- clean-extraction test --------------------------------------------------------------
    regen = ["REPLAY_140_SELECTION.csv", "REPLAY_220_BYTE_COMPARISONS.csv",
             "J01_GROUND_TRUTH.csv", "J02_ABLATION_RAW.csv",
             "proofs/merkle_proof_traces.json", "proofs/verification_results.json"]
    static = ["proofs/known_answer_vectors.json"]
    with tempfile.TemporaryDirectory() as tmp:
        target = pathlib.Path(tmp) / "extract"
        shutil.copytree(B, target)
        # remove regenerable outputs so the test must reproduce them
        for rel in regen:
            p = target / rel
            if p.exists():
                p.unlink()
        code2, _ = run_pipeline(target)
        results = []
        ok = code2 == 0
        for rel in regen + static:
            p = target / rel
            got = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING"
            want = hashes.get(rel, "?")
            results.append((rel, got == want, got, want))
            ok = ok and (got == want)
        print("=== clean-extraction test ===")
        for rel, match, got, want in results:
            print(("PASS " if match else "FAIL "), rel, got[:16], "vs", want[:16])
        print("overall:", "PASS" if ok else "FAIL")

    print("bundle at:", B)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())