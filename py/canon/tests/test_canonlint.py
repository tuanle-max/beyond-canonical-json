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
#: Regression locks owned by the test itself (the linter holds its own copies).
EXPECTED_PID_V1_LITERAL = "5bc0233dbd4c954163d43d4b2dd356bf244d4b613a1b2bc4c92eff12efaca932"
EXPECTED_PID_V2_LITERAL = "c8028de1ae1953c8633ba8df2f34583a569fd24de0a353802756c89bcd93fb4e"


def test_profile_v1_is_frozen_and_still_reproduces_its_pid():
    profile = canonlint.load_profile(REPO_ROOT / canonlint.PROFILES["v1"])
    assert profile["protocol_version"] == 1
    assert len(profile["pins"]) == 7
    assert canonlint.profile_pid(profile) == EXPECTED_PID_V1_LITERAL
    assert canonlint.EXPECTED_PID_V1 == EXPECTED_PID_V1_LITERAL


def test_profile_v2_pins_the_rust_digests_and_reproduces_its_pid():
    v1 = canonlint.load_profile(REPO_ROOT / canonlint.PROFILES["v1"])
    v2 = canonlint.load_profile(REPO_ROOT / canonlint.PROFILES["v2"])
    assert v2["protocol_version"] == 2
    assert v2["rules"] == v1["rules"], "v2 must not change the rule set"
    assert len(v2["pins"]) == 9, v2["pins"]
    assert "rust.cargo_toml_sha256" in v2["pins"]
    assert "rust.cargo_lock_sha256" in v2["pins"]
    assert canonlint.profile_pid(v2) == EXPECTED_PID_V2_LITERAL
    assert canonlint.EXPECTED_PID_V2 == EXPECTED_PID_V2_LITERAL
    assert canonlint.DEFAULT_PROFILE == "v2"


def test_profile_does_not_contain_its_own_pid():
    """L4 — circularity guard: the id is derived, never stored inside the hashed document."""
    for name in canonlint.PROFILES:
        profile = canonlint.load_profile(REPO_ROOT / canonlint.PROFILES[name])
        assert "pid" not in profile, name
        with pytest.raises(canonlint.LintError):
            canonlint.profile_pid(dict(profile, pid="00" * 32))


def test_container_name_is_configurable(monkeypatch):
    assert canonlint._container_name() == "p005"
    monkeypatch.setenv("LINT_CONTAINER", "ci-runner")
    assert canonlint._container_name() == "ci-runner"


def test_profile_loader_rejects_unsupported_yaml():
    scratch = SCRATCH_ROOT / "yaml"
    scratch.mkdir(parents=True, exist_ok=True)
    bad = scratch / "bad.yaml"
    bad.write_text("section:\n  nested:\n    deeper: 1\n", encoding="utf-8", newline="\n")
    with pytest.raises(canonlint.LintError):
        canonlint.load_profile(bad)


# ------------------------------------------------------------------ six checks on the real tree (L1)
@pytest.mark.parametrize("profile", ["v1", "v2"])
def test_all_six_checks_pass_on_the_repository(profile):
    started = time.perf_counter()
    results = canonlint.run_checks(REPO_ROOT, keep_going=True, profile=profile)
    elapsed = time.perf_counter() - started
    summary = {result["check"]: result["status"] for result in results}
    assert summary == {
        "C1": "PASS",
        "C2": "PASS",
        "C3": "PASS",
        "C4": "PASS",
        "C5": "PASS",
        "C6": "PASS",
    }, results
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
    *,
    rule_edit: bool = False,
    value_edit: bool = False,
    tamper_js_leg: bool = False,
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

    profile_text = (REPO_ROOT / canonlint.PROFILES["v2"]).read_text(encoding="utf-8")
    if rule_edit:
        profile_text = profile_text.replace("- alias.status", "- alias.status_v2", 1)
    if value_edit:
        # non-structural edit: the rule set stays intact, so only the derived pid can catch it
        profile_text = profile_text.replace("rust.toolchain: rustc", "rust.toolchain: rustc-nightly", 1)
    target = SCRATCH_ROOT / canonlint.PROFILES["v2"]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(profile_text, encoding="utf-8", newline="\n")
    # the frozen v1 profile travels with the tree unchanged (regression control)
    _copy(canonlint.PROFILES["v1"], SCRATCH_ROOT)

    if tamper_js_leg:
        # A fixture edit is NOT a differential fault: all three legs receive the changed document and
        # would still agree. What C4 must catch is a *leg* that disagrees, so the scratch copy of the
        # JavaScript canonicaliser is replaced by a stub that emits a fixed wrong string.
        (SCRATCH_ROOT / "pins/js/canonicalize.js").write_text(
            "// tampered leg (fault injection): always returns a fixed wrong canonicalisation\n"
            "module.exports = function canonicalize() { return '{\"tampered\":true}'; };\n",
            encoding="utf-8",
            newline="\n",
        )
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


def test_fault_injection_tampered_leg_fails_c4():
    """Fault (ii): a leg that disagrees must fail the differential.

    A *fixture* edit cannot do this — all three legs receive the changed document and still agree —
    so the demo tampers one leg instead (the scratch copy of the JavaScript canonicaliser).
    """
    root = build_scratch(tamper_js_leg=True)
    results = canonlint.run_checks(root, only={"C4"}, keep_going=True)
    assert results[0]["check"] == "C4"
    assert results[0]["status"] == "FAIL"


def _run_c4_once(root: pathlib.Path) -> dict:
    results = canonlint.run_checks(root, only={"C4"}, keep_going=True)
    return results[0]


def test_clean_scratch_passes_c1_and_c4():
    root = build_scratch()
    c1 = canonlint.run_checks(root, only={"C1"}, keep_going=True)[0]
    assert c1["status"] == "PASS", c1

    # C4 spawns node and (on a host without Go) a containerised Go leg. A transient container
    # hiccup must not be mistaken for a product defect, so the check is retried once — the guard
    # itself stays fail-closed (canonlint has no retry), this is only the test's tolerance.
    result = _run_c4_once(root)
    if result["status"] != "PASS" and "go leg" in result["detail"]:
        result = _run_c4_once(root)
    assert result["status"] == "PASS", result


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
