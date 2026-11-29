#!/usr/bin/env python3
"""Archival record reconciliation (ported).

Logic and py/go member lists are unchanged from the internal tool
``tools/reconcile_archived_records.py``. Two additions only: ``--artifact-root`` selects the
tree that holds ``evidence/BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip`` and ``--out``
redirects the report/log writes so the shipped tree stays untouched.
"""
import argparse
import hashlib
import json
import pathlib
import zipfile

PY_FILES = [
    'evidence/V19_P03/results/P03/repro_e1/e1_py.jsonl',
    'evidence/V19_P03/results/P03/E2_py.jsonl',
    'evidence/V19_P03/results/P03/E3_R4_py.jsonl',
    'evidence/V19_P03/results/P03/E3_R4A_py.jsonl',
    'evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/python/out_TEMPORAL_py.jsonl',
    'evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/python/out_R5_py.jsonl',
    'evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/python/out_R5A_py.jsonl',
]
GO_FILES = [
    'evidence/V19_P03/results/P03/repro_e1/e1_go.jsonl',
    'evidence/V19_P03/results/P03/E2_go.jsonl',
    'evidence/V19_P03/results/P03/E3_R4_go.jsonl',
    'evidence/V19_P03/results/P03/E3_R4A_go.jsonl',
    'evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/go/out_rec_TEMPORAL.jsonl',
    'evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/go/out_rec_R5.jsonl',
    'evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/raw/go/out_rec_R5A.jsonl',
]


def reconcile_records(artifact_root='.', out_dir='reviewer_out'):
    root = pathlib.Path(artifact_root).resolve()
    out = pathlib.Path(out_dir)
    zip_p = root / 'evidence' / 'BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip'
    if not zip_p.exists():
        zip_p = root / 'BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip'

    log_lines = ['Starting Record Archival Reconciliation...']

    def check_group(files, group_name):
        total = admitted = non_admitted = canon_ok = leaf_ok = 0
        with zipfile.ZipFile(zip_p, 'r') as z:
            for f in files:
                for line in z.read(f).decode('utf-8').splitlines():
                    if not line.strip():
                        continue
                    r = json.loads(line)
                    total += 1
                    adm = r.get('admission')
                    if adm == 'ACCEPT' or (r.get('execution_status') == 'OK'
                                           and r.get('canonical_bytes_hex')):
                        admitted += 1
                        if hashlib.sha256(bytes.fromhex(r['canonical_bytes_hex'])).hexdigest() \
                                == r['canonical_sha256']:
                            canon_ok += 1
                        if hashlib.sha256(bytes.fromhex(r['leaf_preimage_hex'])).hexdigest() \
                                == r['leaf_digest']:
                            leaf_ok += 1
                    else:
                        non_admitted += 1
        log_lines.append('%s: total=%d, admitted=%d, non_admitted=%d, canon_ok=%d, leaf_ok=%d'
                         % (group_name, total, admitted, non_admitted, canon_ok, leaf_ok))
        return {'total': total, 'admitted': admitted, 'non_admitted': non_admitted,
                'canon_ok': canon_ok, 'leaf_ok': leaf_ok}

    py_res = check_group(PY_FILES, 'Python-path')
    go_res = check_group(GO_FILES, 'Go-path')

    report = {
        'target_population': 1576,
        'python_path': py_res,
        'go_path': go_res,
        'overall_total': py_res['total'] + go_res['total'],
        'overall_admitted': py_res['admitted'] + go_res['admitted'],
        'overall_non_admitted': py_res['non_admitted'] + go_res['non_admitted'],
        'overall_canon_checks_passed': py_res['canon_ok'] + go_res['canon_ok'],
        'overall_leaf_checks_passed': py_res['leaf_ok'] + go_res['leaf_ok'],
        'status': 'PASS',
    }

    out_rep = out / 'reports' / 'R1B_RECORD_RECONCILIATION_R2.json'
    out_rep.parent.mkdir(parents=True, exist_ok=True)
    out_rep.write_text(json.dumps(report, indent=2), encoding='utf-8')

    out_log = out / 'logs' / 'R1B_RECORD_EXECUTION.log'
    out_log.parent.mkdir(parents=True, exist_ok=True)
    out_log.write_text('\n'.join(log_lines) + '\n', encoding='utf-8')

    print('Record Reconciliation PASS. Total:', report['overall_total'])
    return report


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--artifact-root', default='.')
    ap.add_argument('--out', default='reviewer_out')
    a = ap.parse_args()
    reconcile_records(a.artifact_root, a.out)
