"""Tests for the canonlint CI guard (P01.4).

Covers the six checks, the profile contract (no self-referential ``pid``), and the fault-injection
demo the Lead requires: a rule edit must fail C1, a one-byte fixture change must fail C4, and the
clean tree must pass. The scratch trees live under ``derived/`` (git-ignored) so the Linux container
can see them too — the Go leg of C4 runs there, because the Windows host has no Go toolchain.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib
import shutil
import sys
import time

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
SCRATCH_ROOT = REPO_ROOT / "derived" / ".lint_scratch_test"

spec = importlib.util.spec_from_file_location("canonlint", REPO_ROOT / "scripts" / "canonlint.py")
assert spec and spec.loader
canonlint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(canonlint)


# ------------------------------------------------------------------ profile contract (L4)
def test_profile_parses_and_matches_the_pinned_pid():
    profile = canonlint.load_profile(REPO_ROOT / canonlint.PROFILE_REL)
    assert profile["profile"] == "canon-drift"
    assert profile["protocol_version"] == 1
    assert tuple(profile["rules"]) == canonlint.REQUIRED_RULES
    assert canonlint.profile_pid(profile) == canonlint.EXPECTED_PID_V1


def test_profile_does_not_contain_its_own_pid():
    """L4 — circularity guard: the id is derived, never stored inside the hashed document."""
    profile = canonlint.load_profile(REPO_ROOT / canonlint.PROFILE_REL)
    assert "pid" not in profile
    with pytest.raises(canonlint.LintError):
        canonlint.profile_pid(dict(profile, pid="00" * 32))


def test_profile_loader_rejects_unsupported_yaml():
    scratch = SCRATCH_ROOT / "yaml"
    scratch.mkdir(parents=True, exist_ok=True)
    bad = scratch / "bad.yaml"
    bad.write_text("section:\n  nested:\n    deeper: 1\n", encoding="utf-8", newline="\n")
    with pytest.raises(canonlint.LintError):
        canonlint.load_profile(bad)


# ------------------------------------------------------------------ six checks on the real tree (L1)
def test_all_six_checks_pass_on_the_repository():
    started = time.perf_counter()
    results = canonlint.run_checks(REPO_ROOT, keep_going=True)
    elapsed = time.perf_counter() - started
    summary = {result["check"]: result["status"] for result in results}
    assert summary == {"C1": "PASS", "C2": "PASS", "C3": "PASS", "C4": "PASS", "C5": "PASS", "C6": "PASS"}
    assert elapsed < 30.0, f"full lint took {elapsed:.1f}s (L3 budget is 30s)"


def test_exit_code_is_zero_iff_all_pass(capsys):
    assert canonlint.main(["--keep-going", "--quiet"]) == 0
    capsys.readouterr()
    assert canonlint.main(["--only", "C9"]) == 1  # nothing selected ⇒ not a pass


# ------------------------------------------------------------------ fault injection demo (L2)
def _copy(source: str, target_root: pathlib.Path) -> None:
    source_path = REPO_ROOT / source
    target = target_root / source
    target.parent.mkdir(parents=True, exist_ok=True)
    if source_path.is_dir():
        shutil.copytree(source_path, target, dirs_exist_ok=True)
    else:
        shutil.copy2(source_path, target)


def build_scratch(
    *, rule_edit: bool = False, value_edit: bool = False, fixture_flip: bool = False
) -> pathlib.Path:
    """Minimal tree that C1 and C4 can run against."""
    if SCRATCH_ROOT.exists():
        shutil.rmtree(SCRATCH_ROOT)
    SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    for source in (
        "scripts/smoke_py.py",
        "scripts/smoke_js.js",
        "scripts/fixtures/smoke_docs.json",
        "pins/js/canonicalize.js",
        "pins/DIGESTS.json",
        "go",
    ):
        _copy(source, SCRATCH_ROOT)

    profile_text = (REPO_ROOT / canonlint.PROFILE_REL).read_text(encoding="utf-8")
    if rule_edit:
        profile_text = profile_text.replace("- alias.status", "- alias.status_v2", 1)
    if value_edit:
        # non-structural edit: the rule set stays intact, so only the derived pid can catch it
        profile_text = profile_text.replace("rust.toolchain: rustc", "rust.toolchain: rustc-nightly", 1)
    target = SCRATCH_ROOT / canonlint.PROFILE_REL
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(profile_text, encoding="utf-8", newline="\n")

    if fixture_flip:
        fixture = SCRATCH_ROOT / "scripts/fixtures/smoke_docs.json"
        data = bytearray(fixture.read_bytes())
        # flip one byte inside the first document's text, keeping the file valid UTF-8/JSON
        for index, value in enumerate(data):
            if value == ord("a"):
                data[index] = ord("b")
                break
        fixture.write_bytes(bytes(data))
    return SCRATCH_ROOT


def test_fault_injection_rule_edit_fails_c1():
    """Fault (i): renaming a rule id without a protocol bump must fail the lint."""
    root = build_scratch(rule_edit=True)
    results = canonlint.run_checks(root, only={"C1"}, keep_going=True)
    assert results[0]["check"] == "C1"
    assert results[0]["status"] == "FAIL"
    assert "profile.rules is missing" in results[0]["detail"]


def test_fault_injection_silent_value_edit_fails_c1_on_the_pid():
    """The rule set can be intact and the profile still be a different contract — the pid catches it."""
    root = build_scratch(value_edit=True)
    results = canonlint.run_checks(root, only={"C1"}, keep_going=True)
    assert results[0]["status"] == "FAIL"
    assert "pid mismatch" in results[0]["detail"]


def test_fault_injection_fixture_byte_flip_fails_c4():
    root = build_scratch(fixture_flip=True)
    results = canonlint.run_checks(root, only={"C4"}, keep_going=True)
    assert results[0]["check"] == "C4"
    assert results[0]["status"] == "FAIL"


def test_clean_scratch_passes_c1_and_c4():
    root = build_scratch()
    results = canonlint.run_checks(root, only={"C1", "C4"}, keep_going=True)
    summary = {result["check"]: result["status"] for result in results}
    assert summary == {"C1": "PASS", "C4": "PASS"}, results


# ------------------------------------------------------------------ guard checks (C6)
def test_c6_detects_json_dumps_and_zoneinfo(tmp_path):
    package = tmp_path / "py/canon"
    package.mkdir(parents=True)
    (package / "bad_json.py").write_text("import json\nx = json.dumps({'a': 1})\n", encoding="utf-8")
    (package / "bad_zone.py").write_text("import zoneinfo\n", encoding="utf-8")
    with pytest.raises(canonlint.LintError) as error:
        canonlint.check_c6(tmp_path)
    assert "json.dumps(" in str(error.value)
    assert "zoneinfo import" in str(error.value)
