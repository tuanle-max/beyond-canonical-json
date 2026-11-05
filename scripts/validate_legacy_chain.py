#!/usr/bin/env python3
"""Root-chain validation for legacy manifests (P00.4) and real artifacts (P00.6).

For every batch the script recomputes

    r_computed = H(0x02 || j:uint64_be || r_prev || MerkleRoot(B_j))

with ``canon.hashing.root_chain`` and compares it with the manifest's chained root.

Key-name adapter
----------------
Artifacts in the wild use different names. ``KEY_ADAPTER`` maps the campaign names onto the
accepted aliases; the mapping actually used is printed and can be written to the report. The
``merkle_root`` slot is only filled from explicit Merkle-root names - a chained root such as
``root_hex`` is NEVER reinterpreted as ``MerkleRoot(B_j)``, because the two are different values
and guessing would fabricate a match.

Exit codes
----------
0  every batch matched
1  at least one batch did not match (or could not be recomputed - see the ``error_if_any`` column)

STOP discipline: if a mismatch appears, the formula must NOT be adjusted (P00.4 S2 / P00.6 S2).
"""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys

from canon import hashing

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = REPO_ROOT / "docs" / "drtrea_mainnet_manifest.json"
DEFAULT_CSV = REPO_ROOT / "derived" / "legacy_validation.csv"

KEY_ADAPTER: dict[str, tuple[str, ...]] = {
    "j": ("j", "batch_id", "batch_index", "index"),
    "r_prev": ("r_prev", "prev_root", "prev_root_hex", "previous_root"),
    "merkle_root": ("merkle_root", "merkleRoot", "merkle_root_hex", "events_root"),
    "r_curr": ("r_curr", "current_root", "currentRoot", "root_hex", "chained_root"),
    "tx_id": ("tx_id", "tx_hash", "transaction_id"),
    "block": ("block", "included_block_no", "block_no", "block_height"),
}


def pick(record: dict, field: str) -> tuple[object, str | None]:
    for key in KEY_ADAPTER[field]:
        if key in record:
            return record[key], key
    return None, None


def load_batches(path: pathlib.Path) -> list[dict]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        for key in ("batches", "records", "manifest", "items"):
            if isinstance(payload.get(key), list):
                payload = payload[key]
                break
    if not isinstance(payload, list) or not payload:
        raise SystemExit(f"{path}: expected a non-empty list of batches")
    return [batch for batch in payload if isinstance(batch, dict)]


def validate(manifest_path: pathlib.Path, csv_path: pathlib.Path, columns: str,
             live_csv: pathlib.Path | None, j_offset: int) -> int:
    batches = load_batches(manifest_path)

    sidecar: dict[str, dict] = {}
    if live_csv and live_csv.is_file():
        for row in csv.DictReader(live_csv.open(encoding="utf-8")):
            sidecar[row.get("batch_id", "")] = row

    used: dict[str, set[str]] = {field: set() for field in KEY_ADAPTER}
    rows: list[list[str]] = []
    mismatches: list[str] = []
    unrecomputable: list[str] = []

    for index, batch in enumerate(batches):
        j_raw, key_j = pick(batch, "j")
        r_prev, key_prev = pick(batch, "r_prev")
        merkle_root, key_merkle = pick(batch, "merkle_root")
        r_curr, key_curr = pick(batch, "r_curr")
        tx_id, key_tx = pick(batch, "tx_id")
        block, key_block = pick(batch, "block")
        for field, key in (("j", key_j), ("r_prev", key_prev), ("merkle_root", key_merkle),
                           ("r_curr", key_curr), ("tx_id", key_tx), ("block", key_block)):
            if key:
                used[field].add(key)

        companion = sidecar.get(str(j_raw)) if sidecar else None
        if companion is not None:
            tx_id = tx_id if tx_id is not None else companion.get("tx_id")
            block = block if block is not None else companion.get("included_block_no")

        j = int(j_raw) + j_offset if j_raw is not None else index + j_offset
        expected = str(r_curr) if r_curr is not None else ""
        computed = ""
        error = ""
        match = False

        if merkle_root is None:
            error = ("missing per-batch events Merkle root: the manifest exposes only the chained "
                     "root and predecessor link, so H(0x02||j||r_prev||MerkleRoot(B_j)) cannot be "
                     "recomputed (see CR-0006)")
            unrecomputable.append(f"j={j} tx_id={tx_id}")
        else:
            try:
                computed = hashing.root_chain(
                    j, bytes.fromhex(str(r_prev).removeprefix("0x")),
                    bytes.fromhex(str(merkle_root).removeprefix("0x")),
                ).hex()
            except Exception as exc:  # malformed hex / wrong length
                error = f"recomputation failed: {type(exc).__name__}: {exc}"
            else:
                match = computed == expected
                if not match:
                    mismatches.append(f"j={j}\n    expected(r_curr) = {expected}\n    computed        = {computed}")

        rows.append([str(j), str(tx_id or ""), str(block or ""), expected, computed,
                     "true" if match else "false", error])

    header = (["j", "tx_id", "block", "r_curr", "match"] if columns == "legacy"
              else ["j", "tx_id", "block", "r_curr_expected", "r_curr_computed", "match", "error_if_any"])
    if columns == "legacy":
        rows = [[r[0], r[1], r[2], r[3], r[5]] for r in rows]

    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)

    print(f"manifest : {manifest_path.name} ({len(batches)} batches)")
    for field in ("j", "r_prev", "merkle_root", "r_curr", "tx_id", "block"):
        keys = ", ".join(sorted(used[field])) or "<none>"
        print(f"  adapter {field:<11} <- {keys}")
    matched = sum(1 for row in rows if row[header.index("match")] == "true")
    print(f"{matched}/{len(rows)} root-chain recomputations match")
    if unrecomputable:
        print(f"NOT RECOMPUTABLE: {len(unrecomputable)} batch(es) - missing MerkleRoot(B_j)", file=sys.stderr)
        print("  " + "; ".join(unrecomputable[:3]) + (" …" if len(unrecomputable) > 3 else ""), file=sys.stderr)
    if mismatches:
        print("MISMATCHES (STOP - do not adjust the formula):", file=sys.stderr)
        for line in mismatches[:3]:
            print("  " + line, file=sys.stderr)
    return 0 if matched == len(rows) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--csv", default=str(DEFAULT_CSV))
    parser.add_argument("--columns", choices=("legacy", "extended"), default="legacy")
    parser.add_argument("--live-csv", help="optional companion CSV with tx_id / block per batch_id")
    parser.add_argument("--j-offset", type=int, default=0,
                        help="added to the manifest's batch id before hashing (0 keeps 0-based ids)")
    args = parser.parse_args(argv)
    return validate(pathlib.Path(args.manifest), pathlib.Path(args.csv), args.columns,
                    pathlib.Path(args.live_csv) if args.live_csv else None, args.j_offset)


if __name__ == "__main__":
    raise SystemExit(main())