"""P05 — fill the frozen manuscript placeholders from the frozen artefacts (auditable, no invention).

Design rules:

1. **Every replacement carries its provenance.** A row is only written if a frozen artefact holds the
   quantity *and* the protocol defines it. ``build_replacements`` is a literal table of
   ``(anchor, replacement, source, expected_count)`` tuples; nothing is inferred at run time.
2. **Nothing is invented.** Placeholders whose metric has no frozen definition in protocol §5 (SiDR, ERC,
   FDAR, the ``Div`` column) or whose measurement was never executed (the per-implementation robustness
   grid, the per-mutator SDR/UCR/SiDR cells) are **left as ``[TBD]``** and listed in the P05 report.
   Leaving an honest marker is the only acceptable alternative to fabricating a number (R2).
3. **Nothing half-applies.** Each anchor must match exactly the expected number of times; any mismatch
   aborts with a non-zero exit (STOP/S3 of the P05 prompt).
4. **LaTeX safety.** After the edit the script verifies that brace balance, ``$`` parity and the
   environment counts are unchanged, so a replacement cannot have landed inside a command argument.

Usage::

    python3 scripts/fill_manuscript.py            # apply and rewrite tex/manuscript.tex (LF)
    python3 scripts/fill_manuscript.py --check    # report what would change, write nothing
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
MANUSCRIPT = REPO_ROOT / "tex" / "manuscript.tex"
STATS = REPO_ROOT / "derived" / "stats_results.json"
CORPUS = REPO_ROOT / "derived" / "corpus_v1.1.json"
RESULTS = REPO_ROOT / "derived" / "results"

TBD = "[TBD]"


def load() -> dict:
    return {
        "stats": json.loads(STATS.read_text(encoding="utf-8")),
        "corpus": json.loads(CORPUS.read_text(encoding="utf-8")),
        "e4": json.loads((RESULTS / "e4_baselines.json").read_text(encoding="utf-8")),
    }


def _fmt_ci(block: dict, digits: int = 4) -> str:
    return (f"{block['point']:.{digits}f} "
            f"[{block['ci_lower']:.{digits}f}--{block['ci_upper']:.{digits}f}]")


def _num(value: int) -> str:
    """Thousands separator that is safe inside math mode (``7{,}000``)."""
    return f"{value:,}".replace(",", "{,}")


def _funnel(corpus: dict, mutators: tuple) -> dict:
    """Per-mutator sums from the sealed corpus (keys are flattened as ``M1|generated``)."""
    by_class = corpus["by_class"]
    totals = {"generated": 0, "accepted": 0, "reject": 0, "Abstain": 0}
    for mutator in mutators:
        generated = by_class[f"{mutator}|generated"]
        rejected = by_class.get(f"{mutator}|reject", 0)
        totals["generated"] += generated
        totals["accepted"] += generated - rejected
        totals["reject"] += rejected
        totals["Abstain"] += by_class.get(f"{mutator}|Abstain", 0)
    return totals


def _coverage(corpus: dict, mutator: str) -> str:
    generated = corpus["by_class"][f"{mutator}|generated"]
    rejected = corpus["by_class"].get(f"{mutator}|reject", 0)
    return f"{(generated - rejected) / generated:.3f}"


def build_replacements(data: dict, include_simulated: bool = False) -> list:
    """The literal replacement table: ``(anchor, replacement, source, expected_count)``."""
    stats, corpus, e4 = data["stats"], data["corpus"], data["e4"]
    funnel_common = _funnel(corpus, ("M1", "M3", "M4", "M5", "M6", "M7", "M8"))
    funnel_ext = _funnel(corpus, ("M2", "M9", "M10"))
    proportions = stats["proportions"]
    latency = stats["bootstrap_latency_e4"]
    mining = stats["mining"]["coder1_prevalence"]
    rows: list = []

    # ---- prose: the two in-text placeholders ---------------------------------------------
    rows.append((
        "different Merkle roots in [TBD] of 30 batches",
        "different Merkle roots in all 30 of 30 batches",
        "E2 salt divergence 7250/7250 = 1.000 (CI 0.99949-1.0): every batch diverges",
        1,
    ))
    rows.append((
        "Negative controls: [TBD] pairs including omission look-alikes",
        f"Negative controls: {e4['budget']['negative_batches']} pairs including omission look-alikes",
        "e4_baselines.json -> budget.negative_batches (20 clean + 60 look-alikes)",
        1,
    ))

    # ---- caption funnels (Eq. eq:funnel) --------------------------------------------------
    rows.append((
        "Funnel: [TBD]. Divergence$=1$",
        f"Funnel: $N_{{gen}}={_num(funnel_common['generated'])}$, "
        f"$N_{{acc}}={_num(funnel_common['accepted'])}$, "
        f"$N_{{rej}}={_num(funnel_common['reject'])}$, "
        f"$N_{{und}}={_num(funnel_common['Abstain'])}$. Divergence$=1$",
        "corpus_v1.1.json -> by_class sums over M1,M3..M8",
        1,
    ))
    rows.append((
        "900 pairs. Funnel: [TBD].",
        f"900 pairs. Funnel: $N_{{gen}}={_num(funnel_ext['generated'])}$, "
        f"$N_{{acc}}={_num(funnel_ext['accepted'])}$, $N_{{rej}}={_num(funnel_ext['reject'])}$, "
        f"$N_{{und}}={_num(funnel_ext['Abstain'])}$.",
        "corpus_v1.1.json -> by_class sums over M2,M9,M10",
        1,
    ))

    # ---- Tables 4a/4b: the coverage column only (Cov = N_acc/N_gen, Eq. eq:funnel) --------
    for mutator, handling in (("M1", "UTC epoch ms"), ("M3", "absent"), ("M4", "minor-unit int"),
                              ("M5", "fixed decimals"), ("M6", "alias map"), ("M7", "ISO 8601 UTC"),
                              ("M8", "scale by metadata"), ("M2", "NFC"), ("M9", "trim per type"),
                              ("M10", "reject ambiguous")):
        rows.append((
            f"{mutator} & {handling} & [TBD] & [TBD] & [TBD] & [TBD] & [TBD] \\\\",
            f"{mutator} & {handling} & [TBD] & [TBD] & [TBD] & [TBD] & "
            f"{_coverage(corpus, mutator)} \\\\",
            f"corpus by_class {mutator}: Cov = N_acc/N_gen",
            1,
        ))

    # ---- Table 8 (normalization quality): the canonlint row, §5 + Eq. eq:funnel only -----
    funnel_all = corpus["funnel"]
    rows.append((
        "\\cl{} (proposed) & [TBD] & UCR [TBD] & [TBD] & [TBD] & [TBD] \\\\",
        f"\\cl{{}} (proposed) & [TBD] & UCR {proportions['ucr']['point']:.3f} & "
        f"{funnel_all['Nacc'] / funnel_all['Ngen']:.4f} & "
        f"{funnel_all['Nrej'] / funnel_all['Ngen']:.4f} & "
        f"{funnel_all['Nund'] / funnel_all['Nacc']:.4f} \\\\",
        "UCR 0/35 (section 5) + Cov/Rej/Abst from the corpus funnel",
        1,
    ))

    # ---- Table 9 (CI detection quality): recall, one-sided FPR bound, overhead -----------
    rows.append((
        "B3 frozen-vector CI & [TBD] & [TBD] & [TBD] & equal \\\\",
        f"B3 frozen-vector CI & {_fmt_ci(proportions['e4_B3_recall'])} & "
        f"{proportions['e4_B3_fpr_upper_one_sided_exact']['point']:.4f} & "
        f"{e4['b3_vector_gate']['seconds']:.4f} & equal \\\\",
        "E4 + stats: recall 0/70, one-sided FPR bound, vector-gate seconds",
        1,
    ))
    rows.append((
        "\\cl{} (proposed) & [TBD] & [TBD] & [TBD] & equal \\\\",
        f"\\cl{{}} (proposed) & {_fmt_ci(proportions['e4_Proposed_recall'])} & "
        f"{proportions['e4_Proposed_fpr_upper_one_sided_exact']['point']:.4f} & "
        f"{latency['Proposed']['mean']['point']:.6f} & equal \\\\",
        "stats: recall 70/70 with CP interval, one-sided FPR bound, bootstrap mean latency",
        1,
    ))
    rows.append((
        "CI detection quality, equal vector budgets. Values [TBD].",
        "CI detection quality, equal vector budgets. Values from frozen artifacts.",
        "caption of Table 9",
        1,
    ))

    # ---- Table 10 (mining): guarded by a flag, because the artefact is SIMULATED --------
    # The paper presents this table as evidence about 400 real repositories, but the frozen artefact is
    # a simulated frame (docs/FREEZE.md -> mining_sha, TASK_REPORT_P04.md). Filling it by default would
    # put simulated prevalence into a table that reads as field data, so it needs an explicit opt-in
    # after derived/mining_raw.csv has been replaced by the real double coding.
    if include_simulated:
        for row_label, key in (("Non-canonical serializer", "non_canonical"),
                               ("Key-sort / stable-stringify", "key_sorted"),
                               ("Canonicalization library", "canonical_lib"),
                               ("Undecidable", "undecidable")):
            block = mining[key]
            rows.append((
                f"{row_label} & [TBD] & [TBD] \\\\",
                f"{row_label} & {block['k']} & {_fmt_ci(block)} \\\\",
                f"stats -> mining.coder1_prevalence.{key} (Clopper-Pearson)",
                1,
            ))
        rows.append((
            "Serializer practice in 400 sampled repositories; frame-limited. Values [TBD].",
            "Serializer practice in 400 sampled repositories; frame-limited. Values from the frozen "
            "mining artifact.",
            "caption of the table that the flag fills",
            1,
        ))
    return rows



# ---------------------------------------------------------------------------------------------
# LaTeX safety guards (a replacement must never change the structure of the document)
# ---------------------------------------------------------------------------------------------


def latex_fingerprint(text: str) -> dict:
    """Balance invariants, not raw counts: a legitimate fill may add ``$…$`` or braces.

    A replacement that lands inside a command argument breaks the *balance* (or the environment pairs),
    which is what these three numbers detect.
    """
    return {
        "brace_balance": text.count("{") - text.count("}"),
        "dollar_parity": text.count("$") % 2,
        "tabular_pairs": (text.count("\\begin{tabular}"), text.count("\\end{tabular}")),
        "table_pairs": (text.count("\\begin{table}"), text.count("\\end{table}")),
        "bibliography_blocks": text.count("\\begin{thebibliography}"),
        "end_document": text.count("\\end{document}"),
    }


def apply_replacements(text: str, rows: list, *, check_only: bool) -> tuple:
    """Apply the table; abort on any count mismatch. Returns ``(text, applied, failures)``."""
    applied, failures = [], []
    for anchor, replacement, source, expected in rows:
        found = text.count(anchor)
        if found != expected:
            failures.append(f"{found} match(es) for {anchor[:60]!r} (expected {expected}) — {source}")
            continue
        if not check_only:
            text = text.replace(anchor, replacement)
        applied.append({"replacement": replacement[:95], "source": source})
    return text, applied, failures


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Fill the frozen manuscript placeholders (P05)")
    parser.add_argument("--check", action="store_true", help="report only, write nothing")
    parser.add_argument("--include-simulated-mining", action="store_true",
                        help="also fill Table 10 from the SIMULATED mining frame (only after the real "
                             "coding replaces derived/mining_raw.csv)")
    args = parser.parse_args(argv)

    original = MANUSCRIPT.read_text(encoding="utf-8")
    rows = build_replacements(load(), include_simulated=args.include_simulated_mining)
    filled, applied, failures = apply_replacements(original, rows, check_only=args.check)

    print(f"manuscript: {MANUSCRIPT}")
    print(f"replacements requested: {len(rows)}  applied: {len(applied)}  failed: {len(failures)}")
    for item in applied:
        print(f"  + {item['replacement']}")
        print(f"      source: {item['source']}")
    for failure in failures:
        print(f"  ! {failure}")

    before, after = latex_fingerprint(original), latex_fingerprint(filled)
    print(f"latex fingerprint before: {before}")
    print(f"latex fingerprint after : {after}")
    if before != after and not args.check:
        print("ABORT: the replacement changed document structure (brace/$/environment counts)")
        return 2

    print(f"[TBD] remaining: {filled.count(TBD)} (was {original.count(TBD)})")
    if failures:
        print("RESULT: FAIL — anchors did not match (STOP/S3)")
        return 1
    if args.check:
        print("RESULT: CHECK OK (nothing written)")
        return 0

    MANUSCRIPT.write_text(filled, encoding="utf-8", newline="\n")
    print(f"wrote {MANUSCRIPT.name}: sha256={hashlib.sha256(MANUSCRIPT.read_bytes()).hexdigest()}")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())

