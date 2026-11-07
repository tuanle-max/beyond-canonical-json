"""Off-chain total-cost-of-ownership back-of-the-envelope model (P06, reviewer request).

Every number below is a constant supplied by the Lead (2026 pricing) or an arithmetic consequence of
those constants. Nothing is fetched from the network; the sources are quoted in-code and reproduced in
the manuscript. The model emits:

* ``derived/results/tco_model.json``   -- the numbers + constants (machine readable), and
* ``derived/results/tco_model.tex``    -- the LaTeX paragraph + table for insertion into the Discussion.

On-chain cost is O(1) per epoch (one signing transaction anchors the batch root); the off-chain envelope
scales O(N) with credential volume, which is the point of this table.
"""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
RESULTS = ROOT / "derived" / "results"

# 2026 pricing constants (Lead-supplied; sources: AWS Pricing, Pinata, Algonode -- accessed Oct 2026).
COST_IPFS_PINATA_USD_PER_GB_MONTH = 0.08   # Pinata dedicated pinning
COST_S3_ARCHIVE_USD_PER_GB_MONTH = 0.004   # AWS S3 Glacier Deep Archive
COST_INDEXER_API_USD_PER_MILLION_REQ = 50.0  # Algonode/Infura paid tier
COST_COMPUTE_USD_PER_MILLION_INVOCATIONS = 0.20  # serverless VC generation
AVG_VC_SIZE_KB = 4.5                        # average W3C VC + Merkle proof size
REDUNDANCY_COPIES = 2                       # one hot pin + one archive
MONTHS_PER_YEAR = 12
VERIFY_READS_PER_CRED_YEAR = 1              # one indexer read per credential verification
COMPUTE_INVOCATIONS_PER_CRED = 1            # one serverless call (VC gen + merkle proof)

CREDENTIAL_TIERS = (10_000, 100_000)


def storage_gb(n_credentials: int) -> float:
    return n_credentials * AVG_VC_SIZE_KB / (1024 * 1024)


def row(n_credentials: int) -> dict:
    gib = storage_gb(n_credentials)
    storage_usd_year = gib * (COST_IPFS_PINATA_USD_PER_GB_MONTH + COST_S3_ARCHIVE_USD_PER_GB_MONTH) \
        * REDUNDANCY_COPIES * MONTHS_PER_YEAR
    indexer_usd_year = n_credentials * VERIFY_READS_PER_CRED_YEAR \
        * COST_INDEXER_API_USD_PER_MILLION_REQ / 1_000_000
    compute_usd_year = n_credentials * COMPUTE_INVOCATIONS_PER_CRED \
        * COST_COMPUTE_USD_PER_MILLION_INVOCATIONS / 1_000_000
    return {
        "credentials": n_credentials,
        "storage_gb": round(gib, 4),
        "storage_usd_year": round(storage_usd_year, 2),
        "indexer_usd_year": round(indexer_usd_year, 2),
        "compute_usd_year": round(compute_usd_year, 2),
        "total_usd_year": round(storage_usd_year + indexer_usd_year + compute_usd_year, 2),
    }


def build_tex(rows: list[dict]) -> str:
    lines = [
        "\\paragraph{Off-chain total cost of ownership.}",
        "Complementing the on-chain commitment cost, which is $O(1)$ per epoch (one signing transaction "
        "anchors the batch root regardless of how many credentials the epoch contains), the off-chain "
        "envelope scales $O(N)$ with credential volume: content-addressed storage, API-indexer reads and "
        "serverless verification are each billed per credential or per byte. Table~\\ref{tab:tco-estimation} "
        "gives a back-of-the-envelope estimate at two tiers using 2026 pricing constants -- the numbers "
        "are order-of-magnitude indications, not a procurement quote, and are reproduced by "
        "\\texttt{scripts/tco\\_model.py}.",
        "",
        "\\begin{table}[t]",
        "\\caption{Estimated off-chain TCO (annual, USD). Storage assumes two redundant copies "
        "(IPFS Pinata $\\$0.08$/GB/month plus S3 Glacier Deep Archive $\\$0.004$/GB/month) $\\times$ 12 "
        "months; indexer at $\\$50$/million requests with one verification read per credential per year; "
        "compute at $\\$0.20$/million serverless invocations. Sources: AWS Pricing, Pinata, Algonode "
        "(accessed Oct 2026). On-chain cost is $O(1)$ per epoch.}",
        "\\label{tab:tco-estimation}",
        "\\centering",
        "\\small",
        "\\begin{tabular}{lrrrrr}",
        "\\toprule",
        "Credentials/yr & Storage (GB) & Storage (USD) & Indexer (USD) & Compute (USD) & Total (USD) \\\\",
        "\\midrule",
    ]
    for r in rows:
        lines.append(
            f"{r['credentials']:,} & {r['storage_gb']:.4f} & {r['storage_usd_year']:.2f} & "
            f"{r['indexer_usd_year']:.2f} & {r['compute_usd_year']:.2f} & {r['total_usd_year']:.2f} \\\\"
        )
    lines += [
        "\\bottomrule",
        "\\end{tabular}",
        "\\end{table}",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    rows = [row(n) for n in CREDENTIAL_TIERS]
    payload = {
        "task": "P06 camera-ready TCO",
        "constants": {
            "ipfs_pinata_usd_per_gb_month": COST_IPFS_PINATA_USD_PER_GB_MONTH,
            "s3_archive_usd_per_gb_month": COST_S3_ARCHIVE_USD_PER_GB_MONTH,
            "indexer_api_usd_per_million_req": COST_INDEXER_API_USD_PER_MILLION_REQ,
            "compute_usd_per_million_invocations": COST_COMPUTE_USD_PER_MILLION_INVOCATIONS,
            "avg_vc_size_kb": AVG_VC_SIZE_KB,
        },
        "tiers": rows,
        "sources": "AWS Pricing, Pinata, Algonode (accessed Oct 2026); constants supplied by the Lead",
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "tco_model.json").write_text(json.dumps(payload, indent=2) + "\n",
                                            encoding="utf-8")
    (RESULTS / "tco_model.tex").write_text(build_tex(rows), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    print("\nwrote derived/results/tco_model.json and derived/results/tco_model.tex")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())