#!/usr/bin/env python3
"""Generate the 200 golden vectors for the canon-drift hashing formulas (P00.4, CR-0004).

Anchor modes for ``expected_output`` - Python's ``hashlib`` is deliberately NOT used to produce the
expected values of the 160 non-``root_chain`` vectors:

* 30 ``root_chain`` vectors come straight from the manifest (ground truth ``r_curr``);
* 10 ``root_chain`` vectors continuing the chain, and the 160 leaf/internal/s2 vectors, are anchored
  by an **OS-level** SHA-256 tool run over the raw pre-image written to a temp file:
  ``Get-FileHash -Algorithm SHA256`` (Windows) or ``sha256sum`` (POSIX). ``canon.hashing`` then
  recomputes each digest and must agree, otherwise the run stops (**S3**).

The pre-images are written once and hashed in a single OS invocation (``Get-ChildItem | Get-FileHash``
/ ``sha256sum *.bin``) so the run stays fast; the exact command is recorded in
``derived/os_hash_evidence.log`` together with every per-vector digest (acceptance A3 audit trail).

Determinism: seed 42 (AGENTS.md R3), synthetic inputs only - no salt, receipt, credential or payer
value from the pilot is reused. ``canon.hashing.*_pre_image`` guarantees the OS tool hashes exactly
the bytes the formulas hash.

Usage:
    .venv/Scripts/python scripts/gen_golden_vectors.py
"""

from __future__ import annotations

import json
import pathlib
import platform
import random
import shutil
import subprocess
import tempfile

import rfc8785

from canon import hashing

SEED = 42
REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT_PATH = REPO_ROOT / "vectors" / "golden_v1.json"
EVIDENCE_PATH = REPO_ROOT / "derived" / "os_hash_evidence.log"
MANIFEST_PATH = REPO_ROOT / "docs" / "drtrea_mainnet_manifest.json"

STATUSES = ("COUNTERSIGNED", "PROVISIONAL", "DISPUTED")
CRED_LENGTHS = (1, 3, 8, 16, 33, 64, 255, 256, 300)


class OsAnchor:
    """Stage pre-images, hash every staged file with ONE OS command, expose the digests."""

    def __init__(self, workdir: pathlib.Path) -> None:
        self.workdir = workdir
        self.staged: list[tuple[str, pathlib.Path, int]] = []
        self.digests: dict[str, str] = {}
        self.command = ""
        self.cross_checked: tuple[str, str, str] | None = None
        self.tool = "Get-FileHash -Algorithm SHA256" if platform.system() == "Windows" else "sha256sum"

    def stage(self, label: str, pre_image: bytes) -> str:
        path = self.workdir / f"{label}.bin"
        path.write_bytes(pre_image)
        self.staged.append((label, path, len(pre_image)))
        return label

    def cross_check(self, label: str) -> str:
        """Verify one OS digest with a second, independent OS tool."""
        path = next(path for name, path, _ in self.staged if name == label)
        if platform.system() == "Windows":
            completed = subprocess.run(
                ["certutil", "-hashfile", str(path), "SHA256"], capture_output=True, text=True, check=False
            )
            lines = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
            digest = lines[1].replace(" ", "").lower() if completed.returncode == 0 and len(lines) > 1 else ""
            tool = "certutil -hashfile <file> SHA256"
        else:
            completed = subprocess.run(["sha256sum", str(path)], capture_output=True, text=True, check=False)
            digest = completed.stdout.split()[0].lower() if completed.returncode == 0 else ""
            tool = "sha256sum <file>"
        if digest != self.digests[label]:
            raise RuntimeError(
                f"OS tools disagree for {label}: Get-FileHash={self.digests[label]} {tool}={digest or '<no output>'}"
            )
        self.cross_checked = (label, tool, digest)
        return digest

    def flush(self) -> None:
        """Hash every staged pre-image with ONE OS-tool invocation."""
        if not self.staged:
            return
        if platform.system() == "Windows":
            script = (
                f"Get-ChildItem -LiteralPath '{self.workdir}' -Filter *.bin | "
                "Get-FileHash -Algorithm SHA256 | "
                "ForEach-Object { $_.Hash.ToLower() + '\t' + $_.Path }"
            )
            completed = None
            for exe in ("pwsh", "powershell"):
                candidate = subprocess.run(
                    [exe, "-NoProfile", "-NonInteractive", "-Command", script],
                    capture_output=True, text=True, check=False,
                )
                if candidate.returncode == 0 and candidate.stdout.strip():
                    completed = candidate
                    self.command = f'{exe} -NoProfile -NonInteractive -Command "{script}"'
                    break
            if completed is None:
                raise RuntimeError(
                    "Get-FileHash could not be executed by pwsh or powershell: "
                    + str(candidate.stderr.strip()[:400])
                )
        else:
            self.command = f'sha256sum "{self.workdir}"/*.bin'
            completed = subprocess.run(
                ["sh", "-c", self.command], capture_output=True, text=True, check=False,
            )
        if completed.returncode != 0:
            raise RuntimeError(
                f"OS hash tool failed (exit {completed.returncode}): {completed.stderr.strip()[:400]}"
            )
        for line in completed.stdout.splitlines():
            line = line.rstrip("\n")
            if not line.strip():
                continue
            digest, _, path_text = line.partition("\t")
            if not path_text:  # POSIX sha256sum output uses two spaces
                digest, _, path_text = line.partition("  ")
            digest = digest.strip().lower()
            label = pathlib.Path(path_text.strip()).stem
            if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise RuntimeError(f"OS hash tool returned an unexpected value: {line!r}")
            self.digests[label] = digest
        missing = [label for label, _, _ in self.staged if label not in self.digests]
        if missing:
            raise RuntimeError(
                f"OS hash tool returned no digest for {len(missing)} staged file(s), e.g. {missing[:3]}"
            )

    def digest(self, label: str) -> str:
        return self.digests[label]


def _s3_check(label: str, os_digest: str, py_digest: str) -> None:
    if os_digest != py_digest:
        raise SystemExit(
            f"S3: OS-level SHA-256 != canon.hashing output for {label}\n"
            f"    OS = {os_digest}\n    py = {py_digest}\n"
            "    The formula must NOT be adjusted; report this pair to the Lead."
        )


def hex32(rng: random.Random) -> str:
    return rng.randbytes(32).hex()


def ascii_blob(rng: random.Random, length: int) -> str:
    alphabet = "abcdefghijklmnopqrstuvwxyz0123456789-_"
    return "".join(rng.choice(alphabet) for _ in range(length))
def build_vectors(rng: random.Random, anchor: OsAnchor, manifest: list[dict]) -> list[dict]:
    vectors: list[dict] = []
    pending: list[tuple[dict, str, object]] = []

    # ---- 30 root_chain vectors anchored on the manifest (ground truth r_curr) ----
    for batch in manifest:
        j, r_prev, merkle_root, expected = batch["j"], batch["r_prev"], batch["merkle_root"], batch["r_curr"]
        computed = hashing.root_chain(j, bytes.fromhex(r_prev), bytes.fromhex(merkle_root)).hex()
        if computed != expected:
            raise SystemExit(
                f"S2: root_chain mismatch at j={j}\n    manifest r_curr = {expected}\n    computed        = {computed}"
            )
        vectors.append(
            {
                "type": "root_chain",
                "input": {"j": j, "r_prev": r_prev, "merkle_root": merkle_root},
                "expected_output": expected,
                "source": "manifest",
            }
        )

    # ---- 10 root_chain vectors continuing the chain, OS-anchored (flushed per step) ----
    chain_prev = manifest[-1]["r_curr"]
    next_j = manifest[-1]["j"] + 1
    for offset in range(10):
        j = next_j + offset
        merkle_root = rng.randbytes(32).hex()
        pre_image = hashing.root_chain_pre_image(j, bytes.fromhex(chain_prev), bytes.fromhex(merkle_root))
        label = anchor.stage(f"{len(vectors) + 1:03d}_root_chain", pre_image)
        anchor.flush()
        expected = anchor.digest(label)
        _s3_check(
            label,
            expected,
            hashing.root_chain(j, bytes.fromhex(chain_prev), bytes.fromhex(merkle_root)).hex(),
        )
        vectors.append(
            {
                "type": "root_chain",
                "input": {"j": j, "r_prev": chain_prev, "merkle_root": merkle_root},
                "expected_output": expected,
                "source": "os-hash",
            }
        )
        chain_prev = expected

    # ---- 160 leaf / internal / s2 vectors: stage pre-images, one OS flush, then verify ----
    def emit(vector_type: str, input_data: dict, pre_image: bytes, py_digest) -> None:
        vector = {"type": vector_type, "input": input_data, "expected_output": None, "source": "os-hash"}
        vectors.append(vector)
        pending.append((vector, anchor.stage(f"{len(vectors):03d}_{vector_type}", pre_image), py_digest))

    for _ in range(40):
        seq, h, receipt_hash, status = rng.randrange(1, 1_000_000), hex32(rng), hex32(rng), rng.choice(STATUSES)
        emit(
            "leaf_legacy",
            {"seq": seq, "h": h, "receipt_hash": receipt_hash, "status": status},
            hashing.leaf_legacy_pre_image(seq, h, receipt_hash, status),
            lambda seq=seq, h=h, receipt_hash=receipt_hash, status=status: hashing.leaf_legacy(
                seq, h, receipt_hash, status
            ).hex(),
        )

    for _ in range(40):
        left, right = hex32(rng), hex32(rng)
        emit(
            "internal_node",
            {"left": left, "right": right},
            hashing.internal_node_pre_image(bytes.fromhex(left), bytes.fromhex(right)),
            lambda left=left, right=right: hashing.internal_node(bytes.fromhex(left), bytes.fromhex(right)).hex(),
        )

    for index in range(40):
        pid_32 = hex32(rng)
        canonical = rfc8785.dumps({"batch": index + 1, "digest": hex32(rng), "status": rng.choice(STATUSES)})
        emit(
            "leaf_v2",
            {"pid_32": pid_32, "canonical_bytes": canonical.hex()},
            hashing.leaf_v2_pre_image(bytes.fromhex(pid_32), canonical),
            lambda pid_32=pid_32, canonical=canonical: hashing.leaf_v2(bytes.fromhex(pid_32), canonical).hex(),
        )

    for _ in range(20):
        cred_id, status_nonce = ascii_blob(rng, rng.choice(CRED_LENGTHS)), hex32(rng)
        emit(
            "s2_leaf_v1",
            {"cred_id": cred_id, "status_nonce": status_nonce},
            hashing.s2_leaf_v1_pre_image(cred_id, status_nonce),
            lambda cred_id=cred_id, status_nonce=status_nonce: hashing.s2_leaf_v1(cred_id, status_nonce).hex(),
        )

    for _ in range(20):
        epid_32 = hex32(rng)
        cred_id = ascii_blob(rng, rng.choice(CRED_LENGTHS))
        status_nonce = ascii_blob(rng, rng.choice(CRED_LENGTHS))
        emit(
            "s2_leaf_v2",
            {"epid_32": epid_32, "cred_id": cred_id, "status_nonce": status_nonce},
            hashing.s2_leaf_v2_pre_image(bytes.fromhex(epid_32), cred_id, status_nonce),
            lambda epid_32=epid_32, cred_id=cred_id, status_nonce=status_nonce: hashing.s2_leaf_v2(
                bytes.fromhex(epid_32), cred_id, status_nonce
            ).hex(),
        )

    anchor.flush()
    anchor.cross_check(pending[0][1])
    for vector, label, py_digest in pending:
        expected = anchor.digest(label)
        _s3_check(label, expected, py_digest())
        vector["expected_output"] = expected

    return vectors
def main() -> int:
    rng = random.Random(SEED)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    workdir = pathlib.Path(tempfile.mkdtemp(prefix="canon-drift-p00.4-preimages-"))
    anchor = OsAnchor(workdir)
    try:
        vectors = build_vectors(rng, anchor, manifest)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    if len(vectors) != 200:
        raise SystemExit(f"S3: expected 200 vectors, generated {len(vectors)}")
    if any(vector["expected_output"] is None for vector in vectors):
        raise SystemExit("S3: some vectors have no expected_output")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(vectors, indent=2) + "\n", encoding="utf-8", newline="\n")

    by_source: dict[str, int] = {}
    for vector in vectors:
        by_source[vector["source"]] = by_source.get(vector["source"], 0) + 1

    staged = {label: size for label, _, size in anchor.staged}
    header = [
        "# OS-anchored expected_output evidence (P00.4, CR-0004)",
        f"# host tool: {anchor.tool}",
        f"# command (single batched invocation): {anchor.command}",
        f"# OS-anchored vectors: {len(anchor.digests)} (160 leaf/internal/s2 + 10 synthetic root_chain)",
        f"# manifest-anchored vectors: {by_source.get('manifest', 0)}",
        (
            f"# cross-check: {anchor.cross_checked[0]} re-hashed with {anchor.cross_checked[1]} -> identical"
            if anchor.cross_checked
            else "# cross-check: not performed"
        ),
        "# columns: label | pre_image_bytes | os_sha256",
    ]
    lines = [f"{label}\t{staged[label]}\t{digest}" for label, digest in anchor.digests.items()]
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text("\n".join(header + lines) + "\n", encoding="utf-8", newline="\n")

    counts: dict[str, int] = {}
    for vector in vectors:
        counts[vector["type"]] = counts.get(vector["type"], 0) + 1
    print(f"wrote {OUT_PATH.name}: {len(vectors)} vectors, seed={SEED}")
    for kind in ("leaf_legacy", "internal_node", "root_chain", "leaf_v2", "s2_leaf_v1", "s2_leaf_v2"):
        print(f"  {kind:<14} {counts.get(kind, 0)}")
    print(f"  OS-anchored: {len(anchor.digests)}   manifest-anchored: {by_source.get('manifest', 0)}")
    print(f"  evidence log: {EVIDENCE_PATH.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())