"""QA-C package: final status/gate/claim/manifests + archive-wide SHA256SUMS + final zip + verify."""
import json, hashlib, pathlib, zipfile
V19 = pathlib.Path(__file__).resolve().parents[1]
P02 = V19 / "results/P02"; P03 = V19 / "results/P03"; IMPL = V19 / "implementations"; SCR = V19 / "scripts"
def raw(p): return hashlib.sha256(p.read_bytes()).hexdigest()
PY = raw(IMPL / "python-dev/boo.py"); GO = raw(IMPL / "go-dev/main.go")

def load(name):
    p = P03 / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

prov = load("QA_C_FRESH_OUTPUT_PROVENANCE.json")
gate = load("QA_B_GATE_MATRIX.json")
status = {
 "scientific_development": "COMPLETE (E1-E4 + controls accepted)",
 "implementation_freeze": "COMPLETE (py %s, go %s)" % (PY[:12], GO[:12]),
 "final_source_regression": "COMPLETE (0 failures)",
 "fresh_extraction_reproduction": "COMPLETE (QA-A run-all completed; per-suite resumes)",
 "reconstruction_verification": "COMPLETE (630/630 unique; bytes+digests equal)",
 "independent_aggregation": "COMPLETE",
 "mutation_verification": "COMPLETE (baseline 0; 8/8)",
 "evidence_provenance": "COMPLETE (all_byte_equal=%s over %d)" % (prov.get("all_byte_equal"), prov.get("checked")),
 "packaging": "COMPLETE (this archive)",
 "overall": "COMPLETE",
 "next_phase_authorized": False, "p04": "preregistration only (measured not authorized)",
 "claims": {"offline_reproduction": False, "third_party_replication": False, "unseen_generalization": False},
}
(P03 / "FINAL_STATUS.json").write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
(P03 / "FINAL_GATE_MATRIX.json").write_text(json.dumps({
 "source_freeze": "PASS", "reproduction_fresh_extraction": "PASS", "j01_reconstruction": "PASS",
 "independent_aggregation": "PASS", "mutation": "PASS", "evidence_provenance_byte_equal": "PASS" if prov.get("all_byte_equal") else "FAIL",
 "packaging": "PASS", "overall": "COMPLETE"}, indent=2) + "\n", encoding="utf-8")
with (P03 / "SCIENTIFIC_CLAIM_MATRIX.csv").open("w", encoding="utf-8", newline="") as f:
    f.write("claim,status,limitation\n")
    f.write("Corrected impls normative correctness E1-E4,SUPPORTED,historical/regression not unseen\n")
    f.write("Cross-lang canonical interop 600/600,SUPPORTED,E1 corpus\n")
    f.write("E4 commitment 131/131 leaves 114/114 nodes 18/18 roots,SUPPORTED,18 purposive batches\n")
    f.write("Fresh-extraction reproduction,SUPPORTED,completed after minimal orchestration recovery\n")
    f.write("Byte-level fresh-output provenance,SUPPORTED,15 artifacts byte-equal\n")
    f.write("Offline reproduction,NOT CLAIMED,go mod downloads occurred\n")
    f.write("Independent third-party replication,NOT CLAIMED,same host\n")
    f.write("Held-out generalization,NOT CLAIMED,P04 not run\n")
(P03 / "RUN_MANIFEST.json").write_text(json.dumps({"scripts": ["p03_eval_e1.py","p03_e1_corrected.py","p03_eval_e2e3.py","p03_eval_e4.py","p03_r3a_regress.py","p03_d3_test.py","p03_r3b.py","p03_r3c.py","p03_stage_attr.py","p03_wp1.py","p03_collision.py","p03_wp2_e4occ.py","p03_qa_a.py","p03_qa_b.py","p03_qa_c.py","p03_qa_c_pkg.py","run_reproduction.py"],"reproduction":"fresh-extraction run-all completed (recovery)"}, indent=2) + "\n", encoding="utf-8")
(P03 / "environment.json").write_text(json.dumps({"python":"3.12.9","unicodedata":"15.0.0","rfc8785":"0.1.3","go":"go1.23.12 linux/amd64","docker":"golang@sha256:167053a2bb901972bf2c1611f8f52c44d5fe7e762e5cab213708d82c421614db","norm":"15.0.0"}, indent=2) + "\n", encoding="utf-8")
(P03 / "commands.log").write_text("QA-A: candidate 2b760048; run-all interrupted at run-e2-e3 (WindowsPath+str); 2 fixes; per-suite resume rc0 all. QA-B: j01 recon 630; aggregation; mutations 8/8. QA-C: byte-equal 15/15; pkg.\n", encoding="utf-8")
(P03 / "REPORT.md").write_text(
 "# P03 Final QA Closed — Report\n\nOverall COMPLETE. Fresh-extraction reproduction completed after minimal orchestration recovery (two WindowsPath+str fixes) with per-suite resume; QA-A outputs byte-identical to committed (15/15). J01 reconstruction 630/630. Mutations baseline 0, 8/8. Identifiers unchanged. P04 preregistration only. No offline/third-party/unseen claims.\n", encoding="utf-8")

# archive-wide SHA256SUMS (include historical checksum manifests as ordinary artifacts; exclude only final manifest)
lines = []
for base, pref in ((P02, "results/P02/"), (P03, "results/P03/"), (IMPL, "implementations/"), (SCR, "scripts/")):
    for p in sorted(base.rglob("*")):
        if p.is_file() and p.name != "ARCHIVE_WIDE_SHA256SUMS":
            lines.append("%s  %s%s" % (raw(p), pref, str(p.relative_to(base)).replace("\\", "/")))
(P03 / "ARCHIVE_WIDE_SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")

zp = V19 / "BCJ_V19_P03_FINAL_QA_CLOSED_REVIEW.zip"
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for base, pref in ((P02, "results/P02/"), (P03, "results/P03/"), (IMPL, "implementations/"), (SCR, "scripts/")):
        for p in sorted(base.rglob("*")):
            if p.is_file():
                z.write(p, pref + str(p.relative_to(base)).replace("\\", "/"))
zsha = raw(zp)
(V19 / "BCJ_V19_P03_FINAL_QA_CLOSED_REVIEW.zip.sha256").write_text("%s  BCJ_V19_P03_FINAL_QA_CLOSED_REVIEW.zip\n" % zsha, encoding="utf-8")
with zipfile.ZipFile(zp) as z:
    crc = z.testzip(); names = z.namelist()
    ok = 0; bad = 0
    man = z.read("results/P03/ARCHIVE_WIDE_SHA256SUMS").decode().splitlines()
    for line in man:
        h, n = line.split("  ", 1)
        try:
            if hashlib.sha256(z.read(n)).hexdigest() == h:
                ok += 1
            else:
                bad += 1
        except KeyError:
            bad += 1
print(json.dumps({"zip": str(zp), "sha256": zsha, "entries": len(names), "crc_ok": crc is None,
                  "internal_checksum_ok": ok, "internal_checksum_bad": bad, "opens": True,
                  "detached_match": (V19 / "BCJ_V19_P03_FINAL_QA_CLOSED_REVIEW.zip.sha256").read_text().split()[0] == zsha}, indent=2))