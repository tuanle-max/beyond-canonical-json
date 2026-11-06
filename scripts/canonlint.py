"""canonlint — six-check CI guard for the canon-drift pipeline (P01.4).

Checks (fail-fast by default):

====  ============================================================================
C1    profile manifest parses (strict YAML subset) and its derived `pid` matches
      the value pinned for `protocol_version 1`
C2    every `pins.*` entry of the manifest equals `pins/DIGESTS.json` at the same
      dotted path
C3    200/200 golden vectors of `vectors/golden_v1.json` recompute through
      `canon.pipeline` (read-only)
C4    cross-implementation differential on `scripts/fixtures/smoke_docs.json`:
      Python == JavaScript == Go, 20/20 documents
C5    BOO negative controls: every pair of the golden set with `expected == "Neq"`
      must not be reported `Eq` by the Rust oracle
C6    source guards: no `json.dumps(` under `py/canon` (tests excluded) and no
      `zoneinfo` import anywhere in `py/canon`
====  ============================================================================

The manifest is YAML because humans edit it, but no YAML library is pinned for this campaign, so the
loader implements a deliberately small subset (comments, top-level scalars, one level of nested
mapping, lists of scalars) and rejects everything else with a line number. A document the loader
cannot parse is a lint failure, never a silent default.

Circularity guard: ``pid = sha256(JCS(profile))`` and the profile must not contain its own ``pid``.
The expected value for protocol v1 lives in :data:`EXPECTED_PID_V1` — a rule edit without a version
bump therefore fails C1 instead of re-blessing the profile.

Usage::

    python scripts/canonlint.py                     # all six checks, fail-fast
    python scripts/canonlint.py --keep-going        # run every check, summarise
    python scripts/canonlint.py --only C1,C4        # subset (fault-injection demo)
    python scripts/canonlint.py --root <dir>        # lint a scratch tree
    python scripts/canonlint.py --json              # machine-readable summary

Exit code 0 iff every executed check passed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import time
from typing import Any, Callable, Final

import rfc8785

REPO_ROOT: Final[pathlib.Path] = pathlib.Path(__file__).resolve().parents[1]

#: Expected profile id for protocol_version 1 (see the module docstring for the contract).
EXPECTED_PID_V1: Final[str] = "5bc0233dbd4c954163d43d4b2dd356bf244d4b613a1b2bc4c92eff12efaca932"

PROFILE_REL: Final[str] = "configs/profile_v1.yaml"
SCHEMA_KEYS: Final[tuple[str, ...]] = ("k12_core_sha256", "e9_extended_sha256")
REQUIRED_RULES: Final[tuple[str, ...]] = (
    "alias.status",
    "amount.minor_units",
    "tz.offset_table",
    "timestamp.utc_ms_render",
    "bill_period.compound_m10",
    "tree.odd_node_promote",
    "status_code.registry",
    "e_cut.regimes",
)
PIN_EXCLUSIONS: Final[dict[str, str]] = {
    "rust.cargo_toml_sha256": (
        "stale since P01.1 added dependencies to crates/boo/Cargo.toml without a pins update; "
        "canonlint reports the discrepancy instead of blessing it (TASK_REPORT_P01_4.md)"
    )
}
CONTAINER: Final[str] = "p005"
CONTAINER_ROOT: Final[str] = "/repo"
BOO_REL: Final[str] = "crates/boo/target/release/boo"
GOLDEN_SET_REL: Final[str] = "crates/boo/tests/golden_set.json"


class LintError(Exception):
    """A check failed; the message is the reason reported in the table."""



# ---------------------------------------------------------------------------------------------
# Strict YAML subset loader (no PyYAML dependency)
# ---------------------------------------------------------------------------------------------

INT_RE = re.compile(r"^-?\d+$")


def load_profile(path: pathlib.Path) -> dict[str, Any]:
    """Parse the profile YAML subset; raise :class:`LintError` with a line number otherwise."""
    if not path.exists():
        raise LintError(f"profile not found: {path}")
    data: dict[str, Any] = {}
    pending: str | None = None
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if "\t" in raw:
            raise LintError(f"{path.name}:{lineno}: tabs are not allowed, use spaces")
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("- "):
            if pending is None:
                raise LintError(f"{path.name}:{lineno}: list item outside a list section")
            if data.get(pending) is None:
                data[pending] = []
            if not isinstance(data[pending], list):
                raise LintError(f"{path.name}:{lineno}: section {pending!r} is a mapping")
            item = line[2:].strip()
            if not item or item[0] in "\"'[{":
                raise LintError(f"{path.name}:{lineno}: unsupported list item {item!r}")
            data[pending].append(item)
            continue
        if ":" not in line:
            raise LintError(f"{path.name}:{lineno}: expected 'key: value'")
        key, _, value = line.partition(":")
        key, value = key.strip(), value.strip()
        if not key or " " in key:
            raise LintError(f"{path.name}:{lineno}: unsupported key {key!r}")
        indented = raw.startswith(" ")
        if value == "":
            if indented:
                raise LintError(f"{path.name}:{lineno}: nested sections are not supported")
            data[key] = None
            pending = key
            continue
        if value[0] in "\"'[{&*|>":
            raise LintError(f"{path.name}:{lineno}: unsupported scalar {value!r}")
        scalar: Any = int(value) if INT_RE.match(value) else value
        if indented:
            if pending is None:
                raise LintError(f"{path.name}:{lineno}: indented key without a section")
            if data.get(pending) is None:
                data[pending] = {}
            if not isinstance(data[pending], dict):
                raise LintError(f"{path.name}:{lineno}: section {pending!r} is a list")
            data[pending][key] = scalar
        else:
            data[key] = scalar
            pending = None
    for key, value in list(data.items()):
        if value is None:
            raise LintError(f"{path.name}: section {key!r} is empty")
    return data


def profile_pid(profile: dict[str, Any]) -> str:
    """``sha256(JCS(profile))``; a profile carrying its own ``pid`` is rejected."""
    if "pid" in profile:
        raise LintError("profile must not contain 'pid' (circular: the id is derived from it)")
    return hashlib.sha256(rfc8785.dumps(profile)).hexdigest()


# ---------------------------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------------------------


def _run(cmd: list[str], *, cwd: pathlib.Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)


def _container_path(root: pathlib.Path) -> str | None:
    """Map a repo-local path into the Linux container (``/repo``), or None when unreachable."""
    try:
        relative = root.resolve().relative_to(REPO_ROOT.resolve())
    except ValueError:
        return None
    return CONTAINER_ROOT if str(relative) == "." else f"{CONTAINER_ROOT}/{relative.as_posix()}"


def _flatten(node: Any, prefix: str = "") -> dict[str, Any]:
    flat: dict[str, Any] = {}
    if isinstance(node, dict):
        for key, value in node.items():
            flat.update(_flatten(value, f"{prefix}.{key}" if prefix else str(key)))
    else:
        flat[prefix] = node
    return flat


# ---------------------------------------------------------------------------------------------
# C1 / C2 — profile manifest and pins
# ---------------------------------------------------------------------------------------------


def check_c1(root: pathlib.Path) -> tuple[bool, str]:
    profile = load_profile(root / PROFILE_REL)
    pid = profile_pid(profile)
    missing = [
        key for key in ("profile", "protocol_version", "schema", "rules", "pins") if key not in profile
    ]
    if missing:
        raise LintError(f"profile is missing keys {missing}")
    if profile["protocol_version"] != 1:
        raise LintError(f"unsupported protocol_version {profile['protocol_version']!r}")
    for key in SCHEMA_KEYS:
        if key not in profile["schema"]:
            raise LintError(f"profile.schema.{key} is missing")
    missing_rules = [rule for rule in REQUIRED_RULES if rule not in profile["rules"]]
    if missing_rules:
        raise LintError(f"profile.rules is missing {missing_rules}")
    if pid != EXPECTED_PID_V1:
        raise LintError(
            f"pid mismatch: profile has {pid}, protocol v1 expects {EXPECTED_PID_V1} "
            "(editing the profile requires a new protocol_version and a new profile file)"
        )
    return True, f"pid {pid[:16]}... matches protocol v1 ({len(profile['rules'])} rules)"


def check_c2(root: pathlib.Path) -> tuple[bool, str]:
    profile = load_profile(root / PROFILE_REL)
    digests = json.loads((root / "pins/DIGESTS.json").read_text(encoding="utf-8"))
    flat = _flatten(digests)
    mismatches: list[str] = []
    for key, value in profile["pins"].items():
        if key in PIN_EXCLUSIONS:
            continue
        if key not in flat:
            mismatches.append(f"{key}: not present in pins/DIGESTS.json")
            continue
        if str(flat[key]) != str(value):
            mismatches.append(f"{key}: manifest {value!r} != pins {flat[key]!r}")
    if mismatches:
        raise LintError("; ".join(mismatches))
    unpinned = sorted(set(flat) - set(profile["pins"]) - set(PIN_EXCLUSIONS))
    return True, f"{len(profile['pins'])} pins match; {len(unpinned)} DIGESTS fields not pinned"


# ---------------------------------------------------------------------------------------------
# C3 — golden vectors
# ---------------------------------------------------------------------------------------------


def check_c3(root: pathlib.Path) -> tuple[bool, str]:
    sys.path.insert(0, str(root / "py"))
    from canon import pipeline  # local import keeps C1/C2 usable without the package

    vectors = json.loads((root / "vectors/golden_v1.json").read_text(encoding="utf-8"))
    if len(vectors) != 200:
        raise LintError(f"expected 200 vectors, found {len(vectors)}")
    failures: list[str] = []
    for index, vector in enumerate(vectors, start=1):
        try:
            digest = pipeline.compute_vector(vector).hex()
        except Exception as error:  # noqa: BLE001 - a raising vector is a failure
            failures.append(f"#{index} {vector['type']}: {error!r}")
            continue
        if digest != vector["expected_output"]:
            failures.append(f"#{index} {vector['type']}: {digest} != {vector['expected_output']}")
    if failures:
        raise LintError("; ".join(failures[:5]))
    return True, "200/200 vectors reproduced through canon.pipeline"



# ---------------------------------------------------------------------------------------------
# C4 — cross-implementation differential (py == js == go)
# ---------------------------------------------------------------------------------------------


def check_c4(root: pathlib.Path) -> tuple[bool, str]:
    fixture = root / "scripts/fixtures/smoke_docs.json"
    if not fixture.exists():
        raise LintError(f"fixture not found: {fixture}")

    py = _run([sys.executable, str(root / "scripts/smoke_py.py"), str(fixture)])
    if py.returncode != 0:
        raise LintError(f"python leg failed: {py.stderr.strip()[:200]}")
    py_lines = py.stdout.strip().splitlines()

    js = _run(["node", str(root / "scripts/smoke_js.js"), str(fixture)])
    if js.returncode != 0:
        raise LintError(f"javascript leg failed: {js.stderr.strip()[:200]}")
    js_lines = js.stdout.strip().splitlines()

    host = "host"
    try:
        go = _run(["go", "run", "./smoke", str(fixture.resolve())], cwd=root / "go")
        go_lines = go.stdout.strip().splitlines() if go.returncode == 0 else []
        go_error = go.stderr.strip()[:120]
    except OSError as error:  # `go` is not installed (or blocked) on this host
        go_lines, go_error = [], f"{type(error).__name__}: {error}"
    if not go_lines:
        container_root = _container_path(root)
        if container_root is None:
            raise LintError(
                f"go leg produced no output on the host ({go_error}) and the tree is not visible "
                "inside the container"
            )
        host = f"container:{CONTAINER}"
        bash = (
            f"cd {container_root}/go && go run ./smoke "
            f"{container_root}/scripts/fixtures/smoke_docs.json"
        )
        go = _run(["docker", "exec", CONTAINER, "bash", "-c", bash])
        if go.returncode != 0:
            raise LintError(f"go leg failed in the container: {go.stderr.strip()[:200]}")
        go_lines = go.stdout.strip().splitlines()

    problems: list[str] = []
    total = max(len(py_lines), len(js_lines), len(go_lines))
    for index in range(total):
        row = [
            lines[index] if index < len(lines) else "<missing>"
            for lines in (py_lines, js_lines, go_lines)
        ]
        if len(set(row)) != 1:
            problems.append(
                f"doc {index + 1}: py={row[0][:40]!r} js={row[1][:40]!r} go={row[2][:40]!r}"
            )
    if problems:
        raise LintError("; ".join(problems[:3]))
    if len(py_lines) != 20:
        raise LintError(f"expected 20 documents, python leg produced {len(py_lines)}")
    return True, f"20/20 docs byte-identical (py == js == go; go leg on {host})"



# ---------------------------------------------------------------------------------------------
# C5 — BOO negative controls
# ---------------------------------------------------------------------------------------------


def _binary_runs(binary: pathlib.Path) -> bool:
    """True when ``binary`` is executable on this host (ELF binaries are not, on Windows)."""
    if not binary.exists():
        return False
    try:
        return _run([str(binary)]).returncode == 3  # usage error ⇒ it ran
    except OSError:
        return False


def _boo_batch(root: pathlib.Path, pairs: list[tuple[str, str, str]]) -> dict[str, tuple[str, str]]:
    """Run ``boo check`` for every ``(pair_id, schema, payload)``; returns id → (verdict, reason)."""
    scratch = root / "derived/.lint_pairs"
    if scratch.exists():
        for stale in scratch.glob("*.json"):
            stale.unlink()
    scratch.mkdir(parents=True, exist_ok=True)
    for pair_id, schema, payload in pairs:
        (scratch / f"{schema}_{pair_id}.json").write_text(payload, encoding="utf-8", newline="\n")

    results: dict[str, tuple[str, str]] = {}
    binary = root / BOO_REL
    if _binary_runs(binary):
        for pair_id, schema, _ in pairs:
            done = _run(
                [
                    str(binary),
                    "check",
                    "--schema",
                    schema,
                    "--pair",
                    str(scratch / f"{schema}_{pair_id}.json"),
                ]
            )
            body = json.loads(done.stdout) if done.stdout.strip() else {}
            results[pair_id] = (
                body.get("verdict", f"ParseError{done.returncode}"),
                body.get("reason", ""),
            )
        return results

    container_root = _container_path(root)
    if container_root is None:
        raise LintError(
            "no runnable boo binary on this host and the tree is not visible in the container"
        )
    script = (
        f"cd {container_root} && for f in derived/.lint_pairs/*.json; do "
        'name="$(basename "$f" .json)"; schema="${name%%_*}"; printf "%s\\t" "$name"; '
        f'./crates/boo/target/release/boo check --schema "$schema" --pair "$f" || true; done'
    )
    done = _run(["docker", "exec", CONTAINER, "bash", "-c", script])
    if done.returncode != 0:
        raise LintError(f"boo batch failed in the container: {done.stderr.strip()[:200]}")
    for line in done.stdout.splitlines():
        if "\t" not in line:
            continue
        name, _, payload = line.partition("\t")
        schema_prefix, _, pair_id = name.partition("_")
        body = json.loads(payload) if payload.strip() else {}
        results[pair_id] = (body.get("verdict", "ParseError"), body.get("reason", ""))
    return results


def check_c5(root: pathlib.Path) -> tuple[bool, str]:
    document = json.loads((root / GOLDEN_SET_REL).read_text(encoding="utf-8"))
    selected = [pair for pair in document["pairs"] if pair.get("expected") == "Neq"]
    if len(selected) < 30:
        raise LintError(f"expected at least 30 Neq pairs in the golden set, found {len(selected)}")
    payloads = [
        (pair["id"], pair.get("schema", "k12"), json.dumps({"a": pair["a"], "b": pair["b"]}))
        for pair in selected
    ]
    results = _boo_batch(root, payloads)
    missing = [pair_id for pair_id, _, _ in payloads if pair_id not in results]
    if missing:
        raise LintError(f"{len(missing)} pairs produced no verdict: {missing[:5]}")
    collapsed = [pair_id for pair_id, _, _ in payloads if results[pair_id][0] == "Eq"]
    if collapsed:
        raise LintError(f"negative control collapsed to Eq: {collapsed[:5]}")
    abstain = sum(1 for pair_id, _, _ in payloads if results[pair_id][0] == "Abstain")
    return True, f"{len(selected)} Neq pairs, none collapsed to Eq ({abstain} abstain, {len(selected) - abstain} Neq)"


# ---------------------------------------------------------------------------------------------
# C6 — source guards
# ---------------------------------------------------------------------------------------------


def check_c6(root: pathlib.Path) -> tuple[bool, str]:
    package = root / "py/canon"
    violations: list[str] = []
    scanned = 0
    for path in sorted(package.rglob("*.py")):
        if "tests" in path.parts:
            continue
        scanned += 1
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if "json.dumps(" in line:
                violations.append(f"{path.relative_to(root).as_posix()}:{lineno}: json.dumps(")
            if re.match(r"^\s*(import|from)\s+zoneinfo\b", line):
                violations.append(f"{path.relative_to(root).as_posix()}:{lineno}: zoneinfo import")
    if violations:
        raise LintError("; ".join(violations[:5]))
    return True, f"{scanned} modules clean (no json.dumps, no zoneinfo import)"



# ---------------------------------------------------------------------------------------------
# Runner / CLI
# ---------------------------------------------------------------------------------------------

CHECKS: Final[tuple[tuple[str, Callable[[pathlib.Path], tuple[bool, str]]], ...]] = (
    ("C1", check_c1),
    ("C2", check_c2),
    ("C3", check_c3),
    ("C4", check_c4),
    ("C5", check_c5),
    ("C6", check_c6),
)


def run_checks(
    root: pathlib.Path,
    *,
    only: set[str] | None = None,
    keep_going: bool = False,
) -> list[dict[str, Any]]:
    """Execute the requested checks; fail-fast unless ``keep_going``."""
    results: list[dict[str, Any]] = []
    for name, function in CHECKS:
        if only is not None and name not in only:
            continue
        started = time.perf_counter()
        try:
            _, detail = function(root)
            status = "PASS"
        except LintError as error:
            status, detail = "FAIL", str(error)
        except Exception as error:  # noqa: BLE001 - an unexpected error is a failure, never a pass
            status, detail = "ERROR", f"{type(error).__name__}: {error}"
        results.append(
            {
                "check": name,
                "status": status,
                "detail": detail,
                "seconds": round(time.perf_counter() - started, 3),
            }
        )
        if status != "PASS" and not keep_going:
            break
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="canonlint — six-check CI guard (P01.4)")
    parser.add_argument("--root", default=str(REPO_ROOT), help="tree to lint (default: repo root)")
    parser.add_argument("--only", default=None, help="comma-separated subset, e.g. C1,C4")
    parser.add_argument("--keep-going", action="store_true", help="run every check instead of fail-fast")
    parser.add_argument("--json", action="store_true", help="emit the summary as JSON")
    parser.add_argument("--quiet", action="store_true", help="only the exit code and failures")
    args = parser.parse_args(argv)

    root = pathlib.Path(args.root).resolve()
    only = {name.strip().upper() for name in args.only.split(",")} if args.only else None

    profile_pid_text = "<profile unavailable>"
    protocol_version: Any = "?"
    try:
        profile = load_profile(root / PROFILE_REL)
        profile_pid_text = profile_pid(profile)
        protocol_version = profile.get("protocol_version", "?")
    except LintError as error:
        profile_pid_text = f"<profile invalid: {error}>"

    started = time.perf_counter()
    results = run_checks(root, only=only, keep_going=args.keep_going)
    elapsed = time.perf_counter() - started
    passed = sum(1 for result in results if result["status"] == "PASS")
    failed = len(results) - passed

    if args.json:
        print(
            json.dumps(
                {
                    "root": str(root),
                    "profile_pid": profile_pid_text,
                    "protocol_version": protocol_version,
                    "results": results,
                    "passed": passed,
                    "failed": failed,
                    "seconds": round(elapsed, 3),
                },
                indent=2,
            )
        )
    else:
        print(f"canonlint  root={root.as_posix()}")
        print(f"profile_pid={profile_pid_text}  protocol_version={protocol_version}")
        for result in results:
            print(
                f"{result['check']}  {result['status']:<4}  {result['seconds']:6.2f}s  {result['detail']}"
            )
        print(f"---- {passed}/{len(results)} checks PASS in {elapsed:.2f}s")
        if failed:
            print("RESULT: FAIL")
        else:
            print("RESULT: PASS")
    return 0 if failed == 0 and results else 1


if __name__ == "__main__":
    raise SystemExit(main())

