import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile

CHECKER_SHA = '60c821da6e238e49ecde4bd7db447ba48acc2933be142a932a39956b86553b6a'
REPORT_SHA = '4e4484271a2769203135c2c458cfb53bd9e627b78d22ca54128077e372a3f9f4'
GATE_SHA = 'c2d612348a21b88fdec587a32c424836cf834e20c4e3a5112fa9ac28054347c8'

def verify_commitment_closure(artifact_root, output=None):
    root = pathlib.Path(artifact_root).resolve()
    closure_py = root / 'closure' / 'BCJ_commitment_closure.py'
    closure_json = root / 'closure' / 'BCJ_commitment_closure.json'
    gate_zip = root / 'evidence' / 'BCJ_V24_R2E_GATE05A_EVIDENCE_PACKAGING_REVIEW.zip'

    if not closure_py.exists(): raise FileNotFoundError('Missing closure_py')
    if not closure_json.exists(): raise FileNotFoundError('Missing closure_json')
    if not gate_zip.exists(): raise FileNotFoundError('Missing gate_zip')

    act_py_sha = hashlib.sha256(closure_py.read_bytes()).hexdigest()
    if act_py_sha != CHECKER_SHA:
        raise ValueError('closure.py SHA mismatch')

    act_json_sha = hashlib.sha256(closure_json.read_bytes()).hexdigest()
    if act_json_sha != REPORT_SHA:
        raise ValueError('closure.json SHA mismatch')

    act_gate_sha = hashlib.sha256(gate_zip.read_bytes()).hexdigest()
    if act_gate_sha != GATE_SHA:
        raise ValueError('Gate 05A archive SHA mismatch')

    with tempfile.TemporaryDirectory() as tmpdir:
        out_json_p = pathlib.Path(tmpdir) / 'recomputed_closure.json'
        env = os.environ.copy()
        env.pop('PYTHONOPTIMIZE', None)

        cmd = [sys.executable, str(closure_py), str(gate_zip), str(out_json_p)]
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=tmpdir, timeout=120)

        if proc.returncode != 0:
            raise RuntimeError('Original closure checker failed')

        if not out_json_p.exists():
            raise FileNotFoundError('Original closure checker failed to produce output report JSON')

        recomputed_bytes = out_json_p.read_bytes()
        actual_recomputed_sha = hashlib.sha256(recomputed_bytes).hexdigest()

        gen_data = json.loads(recomputed_bytes.decode('utf-8'))
        exp_data = json.loads(closure_json.read_bytes().decode('utf-8'))

        if gen_data != exp_data:
            raise ValueError('Recomputed closure JSON content does not match expected original report JSON content')

        original = closure_json.read_bytes()
        if output is not None: pathlib.Path(output).write_bytes(recomputed_bytes)
        return {
            "json_semantic_equal": True,
            "raw_bytes_equal": recomputed_bytes == original,
            "serialization_difference": "NONE" if recomputed_bytes == original else ("CRLF_LF_ONLY" if recomputed_bytes.replace(b"\r\n",b"\n") == original.replace(b"\r\n",b"\n") else "OTHER"),
            "original_checker_sha256": act_py_sha,
            "original_report_sha256": act_json_sha,
            "gate_archive_sha256": act_gate_sha,
            "command": cmd,
            'status': 'PASS',
            'exit_code': proc.returncode,
            'recomputed_sha256': actual_recomputed_sha,
            'expected_sha256': REPORT_SHA,
            'stdout': proc.stdout,
            'stderr': proc.stderr
        }

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--artifact-root', default='.')
    args = parser.parse_args()
    res = verify_commitment_closure(args.artifact_root)
    print('Commitment closure PASS:', res['recomputed_sha256'])
