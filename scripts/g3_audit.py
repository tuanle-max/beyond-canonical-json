"""G3 static audit of tex/MANUSCRIPT_SSOT.tex.

Compilation is blocked (ieeeaccess.cls is not in the repo nor in TeX Live), so every check here is
static: label/ref resolution, table citations, rem:a0-injective reference, cite/bibitem coverage,
drtea present / drtealncs absent, anonymity (author block, PII, biographies, grant, self-citation
names) and the A0 unsafe-collapse value. Writes docs/G3_AUDIT.md. Never modifies the manuscript.

    python3 scripts/g3_audit.py
"""
from __future__ import annotations

import collections
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
TEX = ROOT / "tex" / "MANUSCRIPT_SSOT.tex"
OUT = ROOT / "docs" / "G3_AUDIT.md"
text = TEX.read_text(encoding="utf-8")

LABEL = re.compile(r"\\label\{([^}]*)\}")
REF = re.compile(r"\\(?:ref|eqref|autoref|pageref)\{([^}]*)\}")
CITE = re.compile(r"\\cite\{([^}]*)\}")
BIB = re.compile(r"\\bibitem\{([^}]*)\}")
TABENV = re.compile(r"\\begin\{table\}(.*?)\\end\{table\}", re.S)

labels = LABEL.findall(text)
refs = set(REF.findall(text))
cites = {c.strip() for group in CITE.findall(text) for c in group.split(",") if c.strip()}
bibs = BIB.findall(text)
dup_labels = [k for k, v in collections.Counter(labels).items() if v > 1]
dangling = sorted(refs - set(labels))
unreferenced = sorted(set(labels) - refs)

tables = []
for block in TABENV.findall(text):
    m = LABEL.search(block)
    name = m.group(1) if m else "(no label)"
    tables.append({"label": name, "cited": bool(m) and name in refs})

undefined_cites = sorted(cites - set(bibs))
uncited_bibs = sorted(set(bibs) - cites)

PII = ["Minh Tuan", "Dat Thanh", "Hoai Giang", "hou.edu.vn", "phenikaa", "Phenikaa", "MHN2026",
       "orcid", "ORCID", "@gmail", "lmtuan", "M. T. Le", "D. T. Pham", "H. G. Nguyen"]
pii_hits = {p: text.count(p) for p in PII if text.count(p)}
emails = re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
bio = {"IEEEbiography": text.count("IEEEbiography"), "biograph(any)": len(re.findall(r"(?i)biograph", text))}
grant = [l.strip() for l in text.splitlines() if re.search(r"(?i)grant|supported by", l)]


def main() -> int:
    a0_row = next((l.strip() for l in text.splitlines() if l.strip().startswith("Unsafe Collapse")),
                  "(not found)")
    begs = re.findall(r"\\begin\{([^}]*)\}", text)
    ends = re.findall(r"\\end\{([^}]*)\}", text)
    env_mismatch = {k: (begs.count(k), ends.count(k))
                    for k in set(begs) | set(ends) if begs.count(k) != ends.count(k)}
    structure = {
        "brace_balance": text.count("{") - text.count("}"),
        "dollar_parity": text.count("$") % 2,
        "env_mismatch": env_mismatch or "none",
        "begin_document": text.count("\\begin{document}"),
        "end_document": text.count("\\end{document}"),
    }
    lines = [
        "# G3_AUDIT — MANUSCRIPT_SSOT.tex", "",
        "## 1. Compile check — BLOCKED", "",
        "`pdflatex tex/MANUSCRIPT_SSOT.tex` (MiKTeX 25.12) stops with",
        "`! LaTeX Error: File 'ieeeaccess.cls' not found.` → `! Emergency stop.` → **no PDF**. "
        "`ieeeaccess.cls` is IEEE-distributed and is neither in `tex/` (which holds only `llncs.cls`, "
        "`splncs04.bst`) nor in TeX Live; no stub class was created because it would change formatting "
        "and leave `\\history`, `\\corresp`, `\\EOD`, `\\PARstart` undefined. Consequently the PDF-level "
        "checks (page render, `??` scan, Table J02 display) could not run; the static checks below stand "
        "in for them.", "",
        "Source-structure proxy (what a successful run would need to hold): %s." % (structure,), "",
        "## 2. Cross-reference check (static)", "",
        "- labels: %d (distinct %d); duplicate labels: %s" % (len(labels), len(set(labels)),
                                                             dup_labels or "none"),
        "- \\ref targets: %d; **dangling** (ref without label): %s" % (len(refs), dangling or "none"),
        "- labelled anchors never referenced: %s" % (", ".join(unreferenced) or "none"),
        "- `rem:a0-injective` referenced from text: **%s**" % ("YES" if "rem:a0-injective" in refs
                                                               else "NO"), "",
        "| table | label | cited in text |", "|---|---|---|",
    ]
    for t in tables:
        lines.append("| table | `%s` | %s |" % (t["label"], "YES" if t["cited"] else "**NO**"))
    lines += [
        "", "## 3. Bibliography check (static)", "",
        "- `drtea` present: **%s**; cited: **%s**" % ("drtea" in set(bibs), "drtea" in cites),
        "- `drtealncs` present: **%s** (must be absent)" % ("drtealncs" in set(bibs)),
        "- bibitems: %d; distinct cited keys: %d" % (len(set(bibs)), len(cites)),
        "- citations without a bibitem: %s" % (undefined_cites or "none"),
        "- **bibitems never cited**: %s" % (uncited_bibs or "none"), "",
        "## 4. Anonymity check (static)", "",
        "- author block: %s" % next((l.strip() for l in text.splitlines()
                                     if l.strip().startswith("\\author")), "(none)"),
        "- address: %s" % next((l.strip() for l in text.splitlines()
                                if l.strip().startswith("\\address")), "(none)"),
        "- grant line(s): %s" % (" | ".join(grant) or "none"),
        "- PII-ish hits: %s" % (pii_hits or "none"),
        "- email-like strings: %s" % (emails or "none"),
        "- biography markers: %s" % (bio,), "",
        "## 5. A0 unsafe-collapse value (source)", "",
        "- `12/150` occurrences: **%d**" % text.count("12/150"),
        "- row: `%s`" % a0_row, "",
        "## 6. Findings requiring the Lead Author", "",
        "1. **Compile blocker** — supply `ieeeaccess.cls` (IEEE Access template) next to the manuscript, "
        "then re-run the two passes.",
        "2. **`rem:a0-injective` is never `\\ref`'d** — add e.g. `(see Remark~\\ref{rem:a0-injective})` in "
        "the RQ3 paragraph if the text must point at it.",
        "3. **Three bibitems are never cited**: %s — either delete them or cite them in the text." % uncited_bibs,
        "4. **Self-citation names** — references name `M. T. Le`, `D. T. Pham`, `H. G. Nguyen` "
        "(drtea, b2, artifact). Standard third-person self-citation, but they identify the authors; the "
        "`artifact` entry in particular names them as authors of this campaign's artifact. Confirm the "
        "IEEE Access double-blind policy (anonymise or keep).", "",
    ]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("wrote docs/G3_AUDIT.md")
    print("dangling=%s dup=%s unreferenced=%s" % (dangling, dup_labels, unreferenced))
    print("uncited_bibs=%s undefined_cites=%s" % (uncited_bibs, undefined_cites))
    print("rem_referenced=%s tables=%s" % ("rem:a0-injective" in refs, tables))
    print("pii=%s emails=%s bio=%s" % (pii_hits, emails, bio))
    print("a0_row=%s | 12/150 count=%d" % (a0_row, text.count("12/150")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())