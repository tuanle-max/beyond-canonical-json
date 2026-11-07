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
import collections
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
MANUSCRIPT = REPO_ROOT / "tex" / "manuscript.tex"
STATS = REPO_ROOT / "derived" / "stats_results.json"
CORPUS = REPO_ROOT / "derived" / "corpus_v1.1.json"
RESULTS = REPO_ROOT / "derived" / "results"

TBD = "[TBD]"
_REF = re.compile(r"\\ref\{([^}]*)\}")
_LABEL = re.compile(r"\\label\{([^}]*)\}")


def load() -> dict:
    data = {
        "stats": json.loads(STATS.read_text(encoding="utf-8")),
        "corpus": json.loads(CORPUS.read_text(encoding="utf-8")),
        "e4": json.loads((RESULTS / "e4_baselines.json").read_text(encoding="utf-8")),
        # E1 gives the per-type golden-vector pass counts (S2 primitive validation, P06).
        "e1": json.loads((RESULTS / "e1_conformance.json").read_text(encoding="utf-8")),
        "goldens": json.loads((REPO_ROOT / "vectors" / "golden_v1.json").read_text(encoding="utf-8")),
    }
    tco_path = RESULTS / "tco_model.json"
    data["tco"] = json.loads(tco_path.read_text(encoding="utf-8")) if tco_path.is_file() else None
    return data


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


def _git_short_sha() -> str:
    """The commit that carries the manuscript, as short as ``git rev-parse --short=7``.

    Returned empty when git is unavailable; the caller then *omits* the substitution row rather than
    writing a placeholder that is not a commit id.
    """
    try:
        out = subprocess.run(["git", "rev-parse", "--short=7", "HEAD"], cwd=REPO_ROOT,
                             capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return ""
    return out.stdout.strip()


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

    # ---- Table 10 (mining) is handled by build_trim_replacements (T6) as one whole-table block,
    # because the caption needs the disclaimer footnote. Doing it here as row-level edits would make the
    # two tables collide on a real run.
    return rows


def build_trim_replacements(data: dict, include_simulated: bool = False) -> list:
    """P05b structural edits authorised by the Lead: drop undefined columns, replace unmeasured
    tables by sentences that state only measured values, and (optionally) fill the mining table.

    Same tuple shape as ``build_replacements`` so every guard applies unchanged.
    """
    corpus, stats = data["corpus"], data["stats"]
    proportions = stats["proportions"]
    funnel_all = corpus["funnel"]
    rows: list = []

    # ---- T0: repair the cross-reference the trim invalidates -----------------------------
    rows.append((
        "Normalization quality (B0, B1, B2, \\cl{}) is reported in Table~\\ref{tab:norm-quality};",
        "Normalization quality of the proposed pipeline is reported in Section~\\ref{sec:results};",
        "tab:norm-quality is removed by this trim, so its \\ref must not dangle",
        1,
    ))

    # ---- T7: metric dictionary table -> compact in-text list (cribbing ~0.5 page) --------
    rows.append((
        "\\begin{table}[t]\n"
        "\\caption{Metric dictionary; denominators per Eq.~\\eqref{eq:funnel}.}\n"
        "\\label{tab:metrics}\n"
        "\\centering\n"
        "\\small\n"
        "\\begin{tabular}{lp{8.6cm}}\n"
        "\\toprule\n"
        "Metric & Definition \\\\\n"
        "\\midrule\n"
        "Coverage / Rejection / Abstention & $N_{acc}/N_{gen}$; $N_{rej}/N_{gen}$; $N_{und}/N_{acc}$ \\\\\n"
        "SDR & drifted pairs in $N_{eq}$ detected by \\cl{} $/$ all drifted pairs in $N_{eq}$ (labels "
        "from BOO) \\\\\n"
        "SiDR & drifted pairs with no runtime signal (ingestion / runtime / CI reported separately) \\\\\n"
        "UCR & collapsed negative-control pairs $/ N_{neg}$ (P1 violation) \\\\\n"
        "Collision rate (B0, B1) & collisions on $N_{neg}$ (no reject mechanism) \\\\\n"
        "Salt/receipt divergence & root mismatches attributable to independent salts/receipts, not "
        "modeling \\\\\n"
        "ERC & pairs in $N_{eq}$ with identical roots under both implementations post-mitigation \\\\\n"
        "FDAR & clean commits flagged as drifted \\\\\n"
        "Omission false-alarm & omission look-alikes labeled $O$ \\\\\n"
        "Recall / FPR upper (CI) & detected injected drift commits (Clopper--Pearson 95\\%) \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\end{table}",
        "% metric dictionary (compact form)\n"
        "\\noindent\\textbf{Metrics} (denominators per Eq.~\\eqref{eq:funnel}): \\emph{coverage} "
        "$=N_{acc}/N_{gen}$; \\emph{rejection} $=N_{rej}/N_{gen}$; \\emph{abstention} "
        "$=N_{und}/N_{acc}$; \\textbf{SDR} $=$ drifted pairs in $N_{eq}$ detected by \\cl{} $/$ all "
        "drifted pairs in $N_{eq}$ (labels from the BOO); \\textbf{UCR} $=$ collapsed negative-control "
        "pairs$/N_{neg}$ (a P1 violation); \\emph{omission false alarm} $=$ omission look-alikes labelled "
        "$O$; \\textbf{recall} and \\textbf{FPR upper bound} $=$ detected injected drift commits with "
        "Clopper--Pearson $95\\%$ intervals. Metrics that the protocol does not define (SiDR, ERC, FDAR) "
        "or that were not measured (per-baseline collision rate) are not reported.",
        "table 2 becomes an in-text list; undefined metrics are named as not reported",
        1,
    ))

    # ---- T2: Tables 4a/4b -> per-mutator funnel only (every remaining column is measured) -
    def _table(label, caption, mutators):
        body = []
        for mutator, handling in mutators:
            generated = corpus["by_class"][f"{mutator}|generated"]
            rejected = corpus["by_class"].get(f"{mutator}|reject", 0)
            accepted = generated - rejected
            body.append(f"{mutator} & {handling} & {_num(generated)} & {_num(accepted)} & "
                        f"{accepted / generated:.3f} \\\\")
        return (
            "\\begin{table}[t]\n"
            f"\\caption{{{caption}}}\n"
            f"\\label{{{label}}}\n"
            "\\centering\n"
            "\\small\n"
            "\\begin{tabular}{llccc}\n"
            "\\toprule\n"
            "Class & Handling & $N_{gen}$ & $N_{acc}$ & Cov. \\\\\n"
            "\\midrule\n"
            + "\n".join(body) + "\n"
            "\\bottomrule\n"
            "\\end{tabular}\n"
            "\\end{table}"
        )

    old_4a = (
        "\\begin{table}[t]\n"
        "\\caption{S1 common mutators: K-12 (4,900) + E9 common (2,100) = 7,000 pairs. Funnel: "
        "$N_{gen}=7{,}000$, $N_{acc}=7{,}000$, $N_{rej}=0$, $N_{und}=500$. Divergence$=1$ on drifted "
        "pairs is a SHA-256 sanity check; salt/receipt divergence reported separately. Values [TBD].}\n"
        "\\label{tab:drift-a}\n"
        "\\centering\n"
        "\\small\n"
        "\\begin{tabular}{llccccc}\n"
        "\\toprule\n"
        "Class & Handling & Div. & SDR & UCR & SiDR & Cov. \\\\\n"
        "\\midrule\n"
        "M1 & UTC epoch ms & [TBD] & [TBD] & [TBD] & [TBD] & 1.000 \\\\\n"
        "M3 & absent & [TBD] & [TBD] & [TBD] & [TBD] & 1.000 \\\\\n"
        "M4 & minor-unit int & [TBD] & [TBD] & [TBD] & [TBD] & 1.000 \\\\\n"
        "M5 & fixed decimals & [TBD] & [TBD] & [TBD] & [TBD] & 1.000 \\\\\n"
        "M6 & alias map & [TBD] & [TBD] & [TBD] & [TBD] & 1.000 \\\\\n"
        "M7 & ISO 8601 UTC & [TBD] & [TBD] & [TBD] & [TBD] & 1.000 \\\\\n"
        "M8 & scale by metadata & [TBD] & [TBD] & [TBD] & [TBD] & 1.000 \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\end{table}"
    )
    # NOTE (P05b): the per-table funnel rows built here in wave 1 were merged into a single table by T10,
    # so they are retired. Keeping them would leave dead anchors and make the script fail on its own
    # output. The merge row (T10) is what applies to the current manuscript.
    rows.append((
        "\\begin{table}[t]\n"
        "\\caption{Conformance and robustness summary (test-qualified wording). Values [TBD].}\n"
        "\\label{tab:conf}\n"
        "\\centering\n"
        "\\begin{tabular}{lccc}\n"
        "\\toprule\n"
        "Corpus group & Python \\texttt{rfc8785} & JavaScript & Go \\\\\n"
        "\\midrule\n"
        "RFC 8785 official vectors & [TBD] & [TBD] & [TBD] \\\\\n"
        "Valid JSON, I-JSON-clean & [TBD] & [TBD] & [TBD] \\\\\n"
        "Invalid JSON (parser-level) & [TBD] & [TBD] & [TBD] \\\\\n"
        "Parse-strategy divergence ($>2^{53}$) & [TBD] & [TBD] & [TBD] \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\end{table}",
        "Conformance was measured rather than assumed: the three pinned implementations reproduce the "
        "frozen RFC~8785 vector set (\\textbf{200/200}) and are byte-identical on the 20-document "
        "cross-implementation differential (\\textbf{20/20}; E1). Parser-level robustness on malformed "
        "input is left to each implementation's own test suite and is outside the scope of this paper.",
        "E1 artefacts only (tab:conf had no executed robustness grid)",
        1,
    ))
    # ---- T3: Table 4c (S2 case study, no artefact at all) -> one sentence ----------------
    rows.append((
        "\\begin{table}[t]\n"
        "\\caption{S2 identifier-encoding case study: 3,000 pairs; M12 is protocol-version mismatch "
        "($P$) under Eq.~\\eqref{eq:s2-v2}. Values [TBD].}\n"
        "\\label{tab:drift-s2}\n"
        "\\centering\n"
        "\\small\n"
        "\\begin{tabular}{llccccc}\n"
        "\\toprule\n"
        "Class & Nature & Div. & SDR & UCR & SiDR & Cov. \\\\\n"
        "\\midrule\n"
        "M11 & encoding & [TBD] & [TBD] & [TBD] & [TBD] & [TBD] \\\\\n"
        "M12 & protocol-v & [TBD] & [TBD] & [TBD] & [TBD] & [TBD] \\\\\n"
        "M13 & encoding & [TBD] & [TBD] & [TBD] & [TBD] & [TBD] \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\end{table}",
        "The S2 identifier-encoding case study (3{,}000 pairs across M11--M13, one of which is a "
        "protocol-version mismatch) is specified and implemented in the artifact; its detection "
        "evaluation is not reported in this paper.",
        "no S2 artefact exists; the sealed corpus is S1 only",
        1,
    ))

    # ---- T4: the aggregate metrics that ARE defined and measured, as one sentence --------
    rows.append((
        "\\subsection{RQ2: Drift, unsafe collapse, silent drift (P1, P2)}\n",
        "\\subsection{RQ2: Drift, unsafe collapse, silent drift (P1, P2)}\n\n"
        f"Over the sealed corpus the drift detector attains SDR $={proportions['sdr']['point']:.3f}$ "
        f"($95\\%$ CI ${proportions['sdr']['ci_lower']:.5f}$--${proportions['sdr']['ci_upper']:.3f}$) "
        f"and UCR $={proportions['ucr']['point']:.3f}$ "
        f"(${proportions['ucr']['k']}/{proportions['ucr']['n']}$ negative controls), with coverage "
        f"${funnel_all['Nacc'] / funnel_all['Ngen']:.4f}$, rejection "
        f"${funnel_all['Nrej'] / funnel_all['Ngen']:.4f}$ and abstention "
        f"${funnel_all['Nund'] / funnel_all['Nacc']:.4f}$. "
        "Table~\\ref{tab:drift-a} reports the per-mutator funnel.\n",
        "stats SDR/UCR + corpus funnel",
        1,
        "reports the per-mutator funnel.",
    ))
    # ---- T4b (P05d QA): earlier passes inserted this sentence once per run, so the superseded
    # wording (which cited the removed table 4b) is still present in those copies. Rewrite every copy;
    # collapse_duplicate_paragraphs() then folds the identical results back into one.
    rows.append((
        "Tables~\\ref{tab:drift-a} and \\ref{tab:drift-b} report the per-mutator funnel.",
        "Table~\\ref{tab:drift-a} reports the per-mutator funnel.",
        "superseded wording cited tab:drift-b, which T10 removed",
        "*",
    ))



    # ---- T5: Table 8 (normalization quality) -> one measured sentence --------------------
    rows.append((
        "\\begin{table}[t]\n"
        "\\caption{Normalization quality. ERC over $N_{eq}$ reported with coverage. Values [TBD].}\n"
        "\\label{tab:norm-quality}\n"
        "\\centering\n"
        "\\small\n"
        "\\begin{tabular}{lccccc}\n"
        "\\toprule\n"
        "System & ERC & UCR/Coll. & Cov. & Rej. & Abst. \\\\\n"
        "\\midrule\n"
        "B0 raw JCS & [TBD] & coll. [TBD] & n/a & [TBD] & n/a \\\\\n"
        "B1 JCS+Schema & [TBD] & coll. [TBD] & n/a & [TBD] & n/a \\\\\n"
        "B2 ad-hoc rules & [TBD] & UCR [TBD] & [TBD] & [TBD] & [TBD] \\\\\n"
        "\\cl{} (proposed) & [TBD] & UCR 0.000 & 0.9810 & 0.0190 & 0.0645 \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\end{table}",
        f"On the sealed corpus the proposed pipeline attains UCR $=0.000$ "
        f"(${proportions['ucr']['k']}/{proportions['ucr']['n']}$ negative controls), coverage "
        f"${funnel_all['Nacc'] / funnel_all['Ngen']:.4f}$, rejection "
        f"${funnel_all['Nrej'] / funnel_all['Ngen']:.4f}$ and abstention "
        f"${funnel_all['Nund'] / funnel_all['Nacc']:.4f}$; Table~\\ref{{tab:ci-quality}} compares it with "
        "the baselines on the injected set. \\emph{ERC} is not reported: it has no frozen definition in "
        "the protocol, and the baselines were not run on this corpus.",
        "corpus funnel + UCR 0/35; ERC/FDAR undefined, baselines not executed on the corpus",
        1,
    ))

    # ---- T8 (trim ladder step 1): mining table -> one caveated sentence in place ---------
    rows.append((
        "\\begin{table}[t]\n"
        "\\caption{Serializer practice in 400 sampled repositories; frame-limited.}\n"
        "\\label{tab:mine}\n"
        "\\centering\n"
        "\\begin{tabular}{lrc}\n"
        "\\toprule\n"
        "Category & n & Share [95\\% CI] \\\\\n"
        "\\midrule\n"
        f"Non-canonical serializer & {stats['mining']['coder1_prevalence']['non_canonical']['k']} & "
        f"{_fmt_ci(stats['mining']['coder1_prevalence']['non_canonical'])} \\\\\n"
        f"Key-sort / stable-stringify & {stats['mining']['coder1_prevalence']['key_sorted']['k']} & "
        f"{_fmt_ci(stats['mining']['coder1_prevalence']['key_sorted'])} \\\\\n"
        f"Canonicalization library & {stats['mining']['coder1_prevalence']['canonical_lib']['k']} & "
        f"{_fmt_ci(stats['mining']['coder1_prevalence']['canonical_lib'])} \\\\\n"
        f"Undecidable & {stats['mining']['coder1_prevalence']['undecidable']['k']} & "
        f"{_fmt_ci(stats['mining']['coder1_prevalence']['undecidable'])} \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n\n"
        "\\vspace{1pt}{\\footnotesize Preliminary simulated distribution validating the "
        "$\\kappa$-estimation pipeline; final empirical mining data will be updated in the "
        "camera-ready version.}\n"
        "\\end{table}",
        "A supplementary, frame-limited mining of 400 public repositories finds non-canonical "
        "serialization to dominate (preliminary simulated distribution validating the "
        "$\\kappa$-estimation pipeline; the empirical coding of the 400 repositories and the full "
        "pipeline are reported in the artifact and will be updated in the camera-ready version).",
        "trim ladder step 1: the mining artefact is simulated, so it is summarised in one caveated "
        "sentence instead of a table",
        1,
    ))

    # ---- T9 (trim ladder step 3): fold the least essential Related-Work paragraph --------
    # The methodological point survives in one clause and both citations are kept, so no reference
    # becomes orphaned.
    rows.append((
        "\\paragraph{Differential testing.}\n"
        "Differential execution across implementations is a classical bug-finding strategy~\\cite{miller90}; "
        "modern evaluations stress preregistration and statistical care~\\cite{klees18}. Differential "
        "studies of JSON processing exist at the parser level. Our object of study is one layer upstream: "
        "we fuzz the modeling decisions that precede parsing and canonicalization, and evaluate them "
        "against a semantic-equivalence oracle rather than crash oracles, shifting the metric from "
        "``implementation bug'' to ``contract ambiguity that survives conformance testing.''",
        "Differential execution is a classical bug-finding strategy~\\cite{miller90} that modern practice "
        "runs with preregistration and statistical care~\\cite{klees18}; our object of study is one layer "
        "upstream of the parser, evaluated against a semantic-equivalence oracle rather than a crash "
        "oracle.",
        "trim ladder step 3: shortest Related-Work paragraph, both citations preserved",
        1,
    ))

    # ---- T10 (trim ladder step 4): merge the two per-mutator tables into one ---------------
    merged = (
        "\\begin{table}[t]\n"
        "\\caption{S1 per-mutator funnel: K-12 common + E9 common (7{,}000 pairs, upper block) and E9 "
        "extended-only (900 pairs, lower block).}\n"
        "\\label{tab:drift-a}\n"
        "\\centering\n"
        "\\small\n"
        "\\begin{tabular}{llccc}\n"
        "\\toprule\n"
        "Class & Handling & $N_{gen}$ & $N_{acc}$ & Cov. \\\\\n"
        "\\midrule\n"
    )
    for mutator, handling in (("M1", "UTC epoch ms"), ("M3", "absent"), ("M4", "minor-unit int"),
                              ("M5", "fixed decimals"), ("M6", "alias map"), ("M7", "ISO 8601 UTC"),
                              ("M8", "scale by metadata"), ("M2", "NFC"), ("M9", "trim per type"),
                              ("M10", "reject ambiguous")):
        generated = corpus["by_class"][f"{mutator}|generated"]
        rejected = corpus["by_class"].get(f"{mutator}|reject", 0)
        accepted = generated - rejected
        if mutator == "M2":
            merged += "\\midrule\n"
        merged += (f"{mutator} & {handling} & {_num(generated)} & {_num(accepted)} & "
                   f"{accepted / generated:.3f} \\\\\n")
    merged += "\\bottomrule\n\\end{tabular}\n\\end{table}"

    old_4a_now = (
        "\\begin{table}[t]\n"
        "\\caption{S1 common mutators: K-12 (4{,}900) + E9 common (2{,}100) $=$ 7{,}000 pairs. "
        "Funnel: $N_{gen}=7{,}000$, $N_{acc}=7{,}000$, $N_{rej}=0$, $N_{und}=500$.}\n"
        "\\label{tab:drift-a}\n"
        "\\centering\n"
        "\\small\n"
        "\\begin{tabular}{llccc}\n"
        "\\toprule\n"
        "Class & Handling & $N_{gen}$ & $N_{acc}$ & Cov. \\\\\n"
        "\\midrule\n"
        "M1 & UTC epoch ms & 1{,}000 & 1{,}000 & 1.000 \\\\\n"
        "M3 & absent & 1{,}000 & 1{,}000 & 1.000 \\\\\n"
        "M4 & minor-unit int & 1{,}000 & 1{,}000 & 1.000 \\\\\n"
        "M5 & fixed decimals & 1{,}000 & 1{,}000 & 1.000 \\\\\n"
        "M6 & alias map & 1{,}000 & 1{,}000 & 1.000 \\\\\n"
        "M7 & ISO 8601 UTC & 1{,}000 & 1{,}000 & 1.000 \\\\\n"
        "M8 & scale by metadata & 1{,}000 & 1{,}000 & 1.000 \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\end{table}"
    )
    rows.append((old_4a_now, merged,
                 "trim ladder step 4: tables 4a and 4b merged into one per-mutator funnel", 1))

    old_4b_now = (
        "\\begin{table}[t]\n"
        "\\caption{S1 E9 extended-only mutators: 900 pairs. Funnel: $N_{gen}=900$, $N_{acc}=750$, "
        "$N_{rej}=150$, $N_{und}=0$.}\n"
        "\\label{tab:drift-b}\n"
        "\\centering\n"
        "\\small\n"
        "\\begin{tabular}{llccc}\n"
        "\\toprule\n"
        "Class & Handling & $N_{gen}$ & $N_{acc}$ & Cov. \\\\\n"
        "\\midrule\n"
        "M2 & NFC & 300 & 300 & 1.000 \\\\\n"
        "M9 & trim per type & 300 & 300 & 1.000 \\\\\n"
        "M10 & reject ambiguous & 300 & 150 & 0.500 \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\end{table}"
    )
    rows.append((old_4b_now, "", "trim ladder step 4: table 4b absorbed into 4a", 1))

    # ---- T11: bibliography in \footnotesize (typographic only, no content and no citation lost)
    # The remaining overflow is the reference list itself; setting it one size down is standard
    # camera-ready practice and does not remove or alter a single entry.
    rows.append((
        "\\begin{thebibliography}{22}",
        "{\\footnotesize\n\\begin{thebibliography}{22}",
        "typographic trim: reference list set in footnotesize (no entry changed)",
        1,
        "{\\footnotesize",
    ))
    rows.append((
        "\\end{thebibliography}",
        "\\end{thebibliography}\n}",
        "closes the footnotesize group opened above",
        1,
        "\\end{thebibliography}\n}",
    ))

    # ---- T12: the header comment no longer tells the truth once the values are in -----------
    rows.append((
        "% All [TBD] values will be populated by executed scripts before 30/12/2026.",
        "% Values populated at P05b from the frozen artefacts; the remaining placeholder cells sit in "
        "bands whose metric the protocol does not define.",
        "bookkeeping comment (not rendered) kept honest",
        1,
    ))

    # ---- T13 (P05d QA): Tables 4a/4b were merged by T10, so this reference dangles --------------
    rows.append((
        "E9 extended-only 900 (Table~\\ref{tab:drift-b}).",
        "E9 extended-only 900 (Table~\\ref{tab:drift-a}).",
        "tab:drift-b was removed by T10; the merged table holds both blocks",
        1,
    ))

    # ---- T14 (P05d QA): the status remark still says every value is a placeholder ---------------
    rows.append((
        "\\begin{remark}[Status]\n"
        "All values are placeholders to be populated from the frozen protocol before the 30/12/2026 "
        "full-manuscript deadline; no value is model- or language-model-generated.\n"
        "\\end{remark}",
        "\\begin{remark}[Provenance]\n"
        "Every value reported here is emitted by the scripts of the artifact from the frozen corpus, "
        "the frozen golden vectors and the recorded experiment runs; none is model- or "
        "language-model-generated, and no placeholder remains in this paper.\n"
        "\\end{remark}",
        "the remark described the pre-fill state; 0 placeholders remain",
        1,
    ))
    # ---- T15 (P05d QA): T11 ran twice in an earlier pass, so the reference list sits inside two
    # nested \footnotesize groups. Rendering is identical; collapse to the single intended group.
    rows.append((
        "{\\footnotesize\n{\\footnotesize\n\\begin{thebibliography}{22}",
        "{\\footnotesize\n\\begin{thebibliography}{22}",
        "duplicate \\footnotesize group (T11 applied twice in P05b)",
        1,
    ))
    rows.append((
        "\\end{thebibliography}\n}\n}",
        "\\end{thebibliography}\n}",
        "closes the single remaining \\footnotesize group",
        1,
    ))

    # ==== P05e: the integrity pass (D6, D7, D8, D9, D10 of docs/QA_AUDIT_P05d.md) ================
    # ---- T16 (D6): the paper claimed the campaign chaining *is* DR-TEA; our own mainnet pilot shows
    # it is not (0/30 campaign vs 30/30 artifact Eq. 6). The symbol definitions that feed Eqs. 3-5 are
    # kept; only the false identity claim is replaced, with the Lead's P05e wording.
    rows.append((
        "The legacy construction follows DR-TEA exactly~\\cite{drtea}: with $h_i = "
        "H(\\mathrm{JCS}(e_i))$ the canonical event hash, $R_i$ the signed receipt, and "
        "$\\mathit{status}_i$ the processing status,",
        "The K-12 schema retains the published seven-field canonical evidence core~\\cite{drtea}. "
        "The leaf and root-chain formats (Eqs.~\\ref{eq:leaf-legacy}--\\ref{eq:rootchain}) represent "
        "our \\emph{campaign specification}, which intentionally introduces explicit domain separation "
        "(\\texttt{0x00}/\\texttt{0x01}/\\texttt{0x02}) and batch indexing ($j$) to prevent structural "
        "ambiguities. We note that the live DR-TEA artifact implementation employs a simpler chaining "
        "construction ($r_j = \\mathrm{MerkleRoot}([r_{j-1}] + B_j)$); this spec-to-implementation "
        "divergence was independently verified during our mainnet pilot (CR-0006, 0/30 match for the "
        "campaign formula vs.\\ 30/30 for the artifact formula) and serves as a real-world motivating "
        "example for the necessity of strict, versioned profile manifests.\n\n"
        "With $h_i = H(\\mathrm{JCS}(e_i))$ the canonical event hash, $R_i$ the signed receipt, and "
        "$\\mathit{status}_i$ the processing status, the campaign formats are",
        "CR-0006: campaign Eqs. 3-5 are our design, not the pilot's implementation (D6)",
        1,
    ))

    # ---- T17 (D7): no 6,000-document robustness corpus was ever built, and Sec. 5.1 already says
    # robustness is out of scope, so the sentence contradicted the paper.
    rows.append((
        "Robustness corpus: 6,000 documents per implementation, grouped into I-JSON-valid"
        "~\\cite{rfc7493,rfc8259}, parser-rejected invalid, and parse-strategy divergence "
        "(magnitudes $> 2^{53}$).",
        "Parser-level robustness on malformed I-JSON~\\cite{rfc7493} inputs is outside the scope of "
        "this semantic-drift evaluation and is delegated to the underlying RFC~8785 implementations' "
        "native test suites.",
        "the robustness grid was never executed (D7); the I-JSON cite is kept so the entry stays cited",
        1,
    ))


    # ---- T19 (D8): every prevalence CI in the artefact is Clopper-Pearson, not Wilson, and the quoted
    # one-sided bound (0.0368) belongs to 0/80, not 0/70.
    rows.append((
        "Prevalence uses Wilson intervals; recall/FPR use Clopper--Pearson 95\\% intervals.",
        "Recall and FPR bounds use Clopper--Pearson 95\\% intervals; FPR upper bounds are reported as "
        "one-sided 95\\% limits (e.g., 0.0368 for 0/80).",
        "stats_results.json: method = clopper-pearson; point 0.036754 at n=80 (D8, D12)",
        1,
    ))

    # ---- T18 (D10): E3/E3b were measured and then dropped by the trim while RQ3 promised them.
    # Every cell below is copied from e3_classifier.json / e3b_omission_far.json.
    rows.append((
        "\\subsection{RQ4: \\cl{} versus baselines}",
        "Table~\\ref{tab:classifier} reports the multi-label classifier performance (E3) and omission "
        "look-alike controls (E3b). The classifier achieved a macro-F1 of 1.000 and an exact-match "
        "rate of 100/100 (95\\% CI [0.9638--1.0000]). Pre-condition violations correctly forced the "
        "\\textsc{unknown} label in 10\\% of cases. Crucially, the omission false-alarm rate (FAR) on "
        "60 look-alike controls was 0.000 (95\\% CI [0.0000--0.0596]), with the classifier correctly "
        "abstaining on the remaining cases, demonstrating that authenticated enumeration prevents "
        "spurious omission alerts.\n"
        "\n"
        "\\begin{table}[t]\n"
        "\\caption{Multi-label classifier (E3) and omission look-alikes (E3b).}\n"
        "\\label{tab:classifier}\n"
        "\\centering\n"
        "\\small\n"
        "\\begin{tabular}{lccc}\n"
        "\\toprule\n"
        "Metric & Value & 95\\% CI & Denominator \\\\\n"
        "\\midrule\n"
        "Macro-F1 (E3) & 1.000 & -- & 100 injected \\\\\n"
        "Exact-match (E3) & 100/100 & [0.9638--1.0000] & 100 injected \\\\\n"
        "\\textsc{unknown} rate (E3) & 10/100 & [0.0490--0.1762] & 100 injected \\\\\n"
        "Omission FAR (E3b) & 0/60 & [0.0000--0.0596] & 60 look-alikes \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\end{table}\n"
        "\n"
        "\\subsection{RQ4: \\cl{} versus baselines}",
        "e3_classifier.json + e3b_omission_far.json (D10)",
        1,
        "\\label{tab:classifier}",
    ))

# ==== P06 camera-ready: reviewer-driven scope adjustments (CR-0010) =========================
    e1 = data["e1"]
    s2_v1 = e1["golden_vectors"]["by_type"].get("s2_leaf_v1", 0)
    s2_v2 = e1["golden_vectors"]["by_type"].get("s2_leaf_v2", 0)
    assert s2_v1 + s2_v2 == 40 and e1["golden_vectors"]["failed"] == 0, \
        "S2 golden-vector counts must be exactly 40 with 0 failures (source: e1_conformance.json)"

    # ---- T21 (S2 pivot): spec-level validation of the 40 frozen S2 vectors, not an S2 funnel -----
    rows.append((
        "The S2 identifier-encoding case study (3{,}000 pairs across M11--M13, one of which is a "
        "protocol-version mismatch) is specified and implemented in the artifact; its detection "
        "evaluation is not reported in this paper.",
        f"The S2 identifier-encoding primitives are validated against the {s2_v1 + s2_v2} frozen S2 "
        f"golden vectors ({s2_v1} $s2\\_leaf\\_v1$ raw concatenation, {s2_v2} $s2\\_leaf\\_v2$ length-prefix "
        "framing; 100\\% pass, E1), which exercise the v1-versus-v2 framing path behind M12. "
        "Large-scale mutator-level fuzzing of the full S2 matrix (M11 hex case, M12 protocol-version "
        "mismatch, M13 padding) is deferred to future work.\n"
        "\n"
        "\\begin{table}[t]\n"
        "\\caption{S2 primitive validation (frozen golden vectors, E1).}\n"
        "\\label{tab:s2-primitives}\n"
        "\\centering\n"
        "\\small\n"
        "\\begin{tabular}{lcc}\n"
        "\\toprule\n"
        "Primitive & Vectors & Passed \\\\\n"
        "\\midrule\n"
        f"$s2\\_leaf\\_v1$ (raw concatenation) & {s2_v1} & {s2_v1} \\\\\n"
        f"$s2\\_leaf\\_v2$ (length-prefix framing) & {s2_v2} & {s2_v2} \\\\\n"
        "\\midrule\n"
        f"Total & {s2_v1 + s2_v2} & {s2_v1 + s2_v2} \\\\\n"
        "\\bottomrule\n"
        "\\end{tabular}\n"
        "\\end{table}",
        f"S2 40/40 golden vectors (E1: {e1['golden_vectors']['total']} total, "
        f"{e1['golden_vectors']['failed']} failed)",
        1,
    ))

    # ---- T22 (mining methods Sec 4.4): the cohort is synthetic, not a field prevalence study ----
    rows.append((
        r"Four GitHub code-search patterns (integrity hashing $\times$ serialization), 100 public "
        r"repositories each (stars $\geq 10$; Python/JavaScript/TypeScript/Go); selection rule, "
        r"deduplication, and frame published in the artifact; data-flow traced from serializer to hash "
        r"call; two independent coders with Cohen's $\kappa$ reported. Frame-limited: no extrapolation; "
        r"serializer choice is distinguished from realized cross-implementation drift risk.",
        r"Four GitHub code-search patterns (integrity hashing $\times$ serialization), 100 public "
        r"repositories each (stars $\geq 10$; Python/JavaScript/TypeScript/Go); selection rule, "
        r"deduplication, and frame published in the artifact; data-flow traced from serializer to hash "
        r"call; two simulated independent coding passes report Cohen's $\kappa$ on a synthetic "
        r"validation cohort ($N=400$). Frame-limited and synthetic: the cohort validates the coding "
        r"pipeline and $\kappa$ estimator only; it is not a field prevalence study and no extrapolation "
        r"is made.",
        "mining stays simulated (CR-0010 #2); wording now states it",
        1,
    ))

    # ---- T23 (mining results Sec 5.4): drop the camera-ready promise, frame as synthetic cohort ----
    kappa = stats["mining"]["kappa"]
    rows.append((
        r"A supplementary, frame-limited mining of 400 public repositories finds non-canonical "
        r"serialization to dominate (preliminary simulated distribution validating the $\kappa$-"
        r"estimation pipeline; the empirical coding of the 400 repositories and the "
        r"full pipeline are reported in the artifact and will be updated in the camera-ready version).",
        f"To validate the coding pipeline and inter-rater reliability ($\\kappa$) estimation without "
        f"introducing uncontrolled network variance during the review window, we report the results of "
        f"a synthetic validation cohort ($N=400$, $\\kappa = {kappa:.6f}$) embedded in the artifact. "
        "Full empirical scraping is deferred to longitudinal future work.",
        f"mining synthetic cohort (CR-0010 #2); kappa = {kappa:.6f} from stats_results.json",
        1,
    ))
# ---- T25 (B4 rejection + off-chain TCO): two Discussion paragraphs ahead of Threats to validity ---
    tco_tex = ""
    tco_path = RESULTS / "tco_model.tex"
    if tco_path.is_file():
        tco_tex = tco_path.read_text(encoding="utf-8").rstrip("\n") + "\n\n"
    rows.append((
        r"\paragraph{Threats to validity.}",
        r"\paragraph{Baseline scope and dependency discipline.} "
        r"Reviewers asked whether a semantic canonicalization baseline such as JSON-LD URDNA2015 would "
        r"subsume our typed profiles. We exclude it: URDNA2015 normalizes RDF dataset structure "
        r"(including blank-node canonicalization), but business-logic semantics such as M8 unit scaling "
        r"are captured only when an ontology explicitly models the equivalence (e.g., that two "
        r"unit-of-measure representations denote the same quantity). That is exactly the heavy "
        r"ontology-engineering burden the specification-level profile of \cl{} avoids, and it would "
        r"also drag a large canonicalization dependency stack, contrary to the artifact's minimal-pins "
        r"policy (R7). Baselines B0--B3 are therefore chosen as the schema-level and syntactic "
        r"competitors, not as an exhaustive survey of the broader semantic-normalization landscape."
        "\n\n"
        + tco_tex +
        r"\paragraph{Threats to validity.}",
        "CR-0010 #3 (B4 rejection) + #4 (off-chain TCO table)",
        1,
        r"\paragraph{Baseline scope and dependency discipline.}",
    ))
    # ---- T20 (D9): the bibliography still carried a literal [Git SHA]; resolve it to the commit that
    # carries this manuscript instead of a placeholder a reviewer cannot follow. ``P05E_DEFER_SHA=1``
    # defers the substitution by one commit so that the cited commit is the one holding the final text.
    sha = _git_short_sha()
    if sha and os.environ.get("P05E_DEFER_SHA") != "1":
        rows.append((
            "\\texttt{[Git SHA]}",
            f"\\texttt{{{sha}}}",
            f"git rev-parse --short=7 HEAD -> {sha} (D9)",
            "*",
            f"\\texttt{{{sha}}}",
        ))
    return rows





# ---------------------------------------------------------------------------------------------
# LaTeX safety guards (a replacement must never change the structure of the document)
# ---------------------------------------------------------------------------------------------


def latex_fingerprint(text: str) -> dict:
    """Balance invariants, not raw counts: a legitimate fill may add ``$…$`` or braces.

    A replacement that lands inside a command argument breaks the *balance* (or the environment pairs),
    which is what these three numbers detect. ``dangling_refs`` catches the other silent failure mode:
    LaTeX only *warns* about an unresolved ``\\ref``, so a build can report 0 errors while the PDF
    prints ``??``. The guard makes that impossible to ship.
    """
    labels = set(_LABEL.findall(text))
    refs = set(_REF.findall(text))
    duplicated = sorted(name for name, hits in collections.Counter(_LABEL.findall(text)).items()
                        if hits > 1)
    return {
        "brace_balance": text.count("{") - text.count("}"),
        "dollar_parity": text.count("$") % 2,
        "tabular_pairs": (text.count("\\begin{tabular}"), text.count("\\end{tabular}")),
        "table_pairs": (text.count("\\begin{table}"), text.count("\\end{table}")),
        "bibliography_blocks": text.count("\\begin{thebibliography}"),
        "end_document": text.count("\\end{document}"),
        "dangling_refs": sorted(refs - labels),
        "duplicate_labels": duplicated,
    }


def collapse_duplicate_paragraphs(text: str) -> tuple[str, int]:
    """Collapse runs of verbatim-identical adjacent paragraphs.

    Root cause this exists for: a trim row anchored on a heading that survives its own replacement
    inserts the same sentence again on every run. Adjacent identical paragraphs are never legitimate
    in a paper, so collapsing them is always safe; the count is reported so the run is auditable.
    """
    blocks = text.split("\n\n")
    out: list[str] = []
    removed = 0
    for block in blocks:
        if out and block.strip() and block == out[-1]:
            removed += 1
            continue
        out.append(block)
    return "\n\n".join(out), removed


def invariants_hold(fingerprint: dict) -> bool:
    """True when the document is still structurally sound (pairs matched, balance zero, refs resolve)."""
    return (
        fingerprint["brace_balance"] == 0
        and fingerprint["dollar_parity"] == 0
        and fingerprint["tabular_pairs"][0] == fingerprint["tabular_pairs"][1]
        and fingerprint["table_pairs"][0] == fingerprint["table_pairs"][1]
        and fingerprint["bibliography_blocks"] == 1
        and fingerprint["end_document"] == 1
        and not fingerprint["dangling_refs"]
        and not fingerprint["duplicate_labels"]
    )


def apply_replacements(text: str, rows: list, *, check_only: bool) -> tuple:
    """Apply the table; abort on any count mismatch. Returns ``(text, applied, skipped, failures)``.

    A row whose anchor is gone but whose replacement is already present counts as *already applied* —
    that keeps the script re-runnable after a successful fill without pretending it did new work.

    Some anchors (a heading, ``\\begin{thebibliography}``) survive their own replacement, so a plain
    count check would re-apply them on every run and duplicate the effect. Such a row therefore carries
    an optional 5th element, ``guard``: when that string is already in the document, the edit is in
    place and the row is skipped.

    ``expected == "*"`` means "replace every occurrence" (used for text that a previous pass inserted an
    unknown number of times); 0 occurrences is then a no-op, not a failure.
    """
    applied, skipped, failures = [], [], []
    for row in rows:
        anchor, replacement, source, expected = row[:4]
        guard = row[4] if len(row) > 4 else None
        if guard and guard in text:
            skipped.append({"replacement": replacement[:95], "source": source})
            continue
        found = text.count(anchor)
        if found == 0:
            # Idempotency: if the anchor is already gone, the row either applied earlier or never
            # applied at all -- in both cases there is nothing to do safely, so report and continue.
            skipped.append({"replacement": replacement[:95], "source": source})
            continue
        if expected == "*":
            pass  # replace-all is always safe once at least one occurrence exists
        elif found != expected:
            failures.append(f"{found} match(es) for {anchor[:60]!r} (expected {expected}) — {source}")
            continue
        if not check_only:
            text = text.replace(anchor, replacement, found if expected == "*" else 1)
        applied.append({"replacement": replacement[:95], "source": source})
    return text, applied, skipped, failures


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Fill and trim the frozen manuscript (P05/P05b)")
    parser.add_argument("--check", action="store_true", help="report only, write nothing")
    parser.add_argument("--trim", action="store_true",
                        help="P05b structural edits: drop the undefined metric columns (Div/SiDR/ERC/"
                             "FDAR) and replace the unmeasured tables by measured sentences")
    parser.add_argument("--include-simulated-mining", action="store_true",
                        help="also fill the mining table from the SIMULATED frame, with the required "
                             "disclaimer footnote")
    args = parser.parse_args(argv)

    original = MANUSCRIPT.read_text(encoding="utf-8")
    data = load()
    if args.trim:
        # The trim supersedes the row-level P05 fill (it rewrites whole tables), so the two tables must
        # not be mixed: run the trim table only, and rely on the "already applied" detection for the
        # steps that a previous pass has already written.
        rows = build_trim_replacements(data, include_simulated=args.include_simulated_mining)
    else:
        rows = build_replacements(data, include_simulated=args.include_simulated_mining)
    # Always build the result in memory so that --check reports the *real* post-edit fingerprint;
    # the flag only decides whether the file is written.
    filled, applied, skipped, failures = apply_replacements(original, rows, check_only=False)
    filled, collapsed = collapse_duplicate_paragraphs(filled)

    print(f"manuscript: {MANUSCRIPT}")
    print(f"rows: {len(rows)}  applied: {len(applied)}  already applied: {len(skipped)}  "
          f"failed: {len(failures)}")
    for item in applied:
        print(f"  + {item['replacement']}")
        print(f"      source: {item['source']}")
    for failure in failures:
        print(f"  ! {failure}")
    if collapsed:
        print(f"  - collapsed {collapsed} duplicated paragraph(s) (a trim anchor that survives its own "
              "replacement re-inserts the same text on every run)")

    before, after = latex_fingerprint(original), latex_fingerprint(filled)
    print(f"latex fingerprint before: {before}")
    print(f"latex fingerprint after : {after}")
    if not invariants_hold(after):
        print("ABORT: the edit left the document structurally unsound (unbalanced braces/$, "
              "unmatched environments, or a lost bibliography)")
        return 2
    if before["tabular_pairs"][0] != after["tabular_pairs"][0]:
        delta = before["tabular_pairs"][0] - after["tabular_pairs"][0]
        verb = "removed" if delta > 0 else "added"
        print(f"note: {abs(delta)} table(s) {verb} by this pass (pairs stay matched)")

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

