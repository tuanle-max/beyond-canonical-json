"""P01.3 pipeline tests: golden vectors, LP-framing fuzz, ``E_cut`` verifier, classifier.

* **P1** — all 200 frozen vectors of ``vectors/golden_v1.json`` recomputed through the adapters.
  The file is read-only for the agent; a single mismatch stops the task (no ``hashing.py`` edits).
* **P2** — length-prefix framing has no ambiguity: seeded fuzz over variable-length fields, plus the
  classic ``("ab","c")`` vs ``("a","bc")`` collision that the v1 concatenation *does* suffer under.
* **P3** — the verifier accepts legacy batches that carry no ``pid`` and rejects v2 batches whose
  ``pid`` does not match the manifest.
* **P4** — no test skips: everything here runs on any host (only stdlib + the pinned ``rfc8785``).
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import random
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "py"))

from canon import hashing, pipeline  # noqa: E402

VECTORS_PATH = REPO_ROOT / "vectors" / "golden_v1.json"
EXPECTED_TYPE_COUNTS = {
    "root_chain": 40,
    "leaf_legacy": 40,
    "internal_node": 40,
    "leaf_v2": 40,
    "s2_leaf_v1": 20,
    "s2_leaf_v2": 20,
}


def load_vectors():
    return json.loads(VECTORS_PATH.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------------- P1: vectors
def test_golden_vectors_are_200_and_all_match():
    vectors = load_vectors()
    assert len(vectors) == 200

    counts: dict[str, int] = {}
    failures: list[str] = []
    for index, vector in enumerate(vectors, start=1):
        kind = vector["type"]
        counts[kind] = counts.get(kind, 0) + 1
        try:
            digest = pipeline.compute_vector(vector).hex()
        except Exception as error:  # noqa: BLE001 - a raising vector is a failure, not an xfail
            failures.append(f"#{index} {kind}: raised {error!r}")
            continue
        if digest != vector["expected_output"]:
            failures.append(f"#{index} {kind}: {digest} != {vector['expected_output']}")

    assert counts == EXPECTED_TYPE_COUNTS, counts
    assert failures == [], "\n".join(failures[:10])


@pytest.mark.parametrize("vector_type", pipeline.VECTOR_TYPES)
def test_each_vector_type_is_exercised(vector_type):
    vectors = [v for v in load_vectors() if v["type"] == vector_type]
    assert len(vectors) == EXPECTED_TYPE_COUNTS[vector_type]
    for vector in vectors:
        assert pipeline.compute_vector(vector).hex() == vector["expected_output"]


def test_vector_pre_images_hash_to_the_expected_output():
    """Independent of the adapters: SHA-256 of the pre-image must equal the expected digest."""
    for index, vector in enumerate(load_vectors(), start=1):
        pre_image = pipeline.vector_pre_image(vector)
        assert hashlib.sha256(pre_image).hexdigest() == vector["expected_output"], index


def test_vector_dispatch_rejects_unknown_type():
    with pytest.raises(ValueError):
        pipeline.compute_vector({"type": "not_a_formula", "input": {}})


# ---------------------------------------------------------------------------------- P2: framing
def test_lp_roundtrip_and_injectivity_fuzz():
    """2000 seeded cases: LP round-trips and distinct field pairs never collide."""
    rng = random.Random(42)
    seen: dict[bytes, tuple[bytes, bytes]] = {}
    for _ in range(2000):
        first = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 9)))
        second = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 9)))
        encoded = pipeline.lp_fields(first, second)
        assert pipeline.lp_decode_fields(encoded, 2) == [first, second]
        previous = seen.setdefault(encoded, (first, second))
        assert previous == (first, second), f"LP framing collided for {first!r}/{second!r}"


def test_lp_resolves_the_classic_boundary_shift():
    """The unframed concatenation collides; the framed one does not."""
    assert b"ab" + b"c" == b"a" + b"bc"
    assert pipeline.lp_fields(b"ab", b"c") != pipeline.lp_fields(b"a", b"bc")
    assert pipeline.lp_decode_fields(pipeline.lp_fields(b"ab", b"c"), 2) == [b"ab", b"c"]


def test_v1_concatenation_is_ambiguous_while_v2_is_not():
    """S2 v1 (no framing) is ambiguous; S2 v2 (LP) separates the same two fields."""
    assert pipeline.s2_leaf_v1("ab", "c") == pipeline.s2_leaf_v1("a", "bc")
    epid = b"\x11" * 32
    assert pipeline.s2_leaf_v2(epid, "ab", "c") != pipeline.s2_leaf_v2(epid, "a", "bc")
    assert pipeline.s2_pre_image_body(b"ab", b"c") != pipeline.s2_pre_image_body(b"a", b"bc")


def test_lp_length_bounds_and_truncation():
    assert pipeline.lp_decode(pipeline.lp_encode(b"")) == (b"", 2)
    assert pipeline.lp_encode(b"x" * pipeline.MAX_LP_PAYLOAD)[:2] == b"\xff\xff"
    with pytest.raises(ValueError):
        pipeline.lp_encode(b"x" * (pipeline.MAX_LP_PAYLOAD + 1))
    with pytest.raises(ValueError):
        pipeline.lp_decode(b"\x00")  # truncated header
    with pytest.raises(ValueError):
        pipeline.lp_decode(b"\x00\x05abc")  # truncated payload
    with pytest.raises(ValueError):
        pipeline.lp_decode_fields(pipeline.lp_encode(b"a") + b"\x00", 1)  # trailing bytes
    with pytest.raises(ValueError):
        pipeline.lp_decode_fields(pipeline.lp_encode(b"a"), 2)  # missing second field



# ---------------------------------------------------------------------------------- P3: verifier
LEGACY_RECORDS = [
    {"seq": 1, "h": "aa" * 32, "r": "bb" * 32, "status": "PROVISIONAL"},
    {"seq": 2, "h": "cc" * 32, "r": "dd" * 32, "status": "DISPUTED"},
    {"seq": 3, "h": "ee" * 32, "r": "ff" * 32, "status": "COUNTERSIGNED"},
]
V2_RECORDS = [
    {"batch": 1, "digest": "11" * 32, "status": "DISPUTED"},
    {"batch": 2, "digest": "22" * 32, "status": "PROVISIONAL"},
]
MANIFEST = {
    "BatchID": "B-0001",
    "OrderingPolicy": "seq-asc",
    "TreeAlgo": "sha256-binary",
    "ContextID": "k12-core",
}
E_CUT = 3


def legacy_root():
    return pipeline.s1_batch_root(LEGACY_RECORDS, pid_32=None)


def v2_root(pid):
    return pipeline.s1_batch_root(V2_RECORDS, pid_32=pid)


def test_expected_format_boundary_is_owned_by_e_cut():
    assert pipeline.expected_format(E_CUT - 1, E_CUT) == pipeline.FORMAT_LEGACY
    assert pipeline.expected_format(E_CUT, E_CUT) == pipeline.FORMAT_V2
    assert pipeline.expected_format(0, 0) == pipeline.FORMAT_V2  # E_cut = 0 ⇒ v2 from the start
    assert pipeline.expected_format(E_CUT - 1, E_CUT, scheme=pipeline.SCHEME_S2) == pipeline.FORMAT_V1
    with pytest.raises(ValueError):
        pipeline.expected_format(-1, E_CUT)
    with pytest.raises(ValueError):
        pipeline.expected_format(0, E_CUT, scheme="s3")


def test_legacy_batch_without_pid_is_accepted():
    verdict = pipeline.verify_batch(
        j=0, batch_root=legacy_root(), records=LEGACY_RECORDS, manifest=MANIFEST, e_cut=E_CUT
    )
    assert verdict == pipeline.Verdict(True, pipeline.VERIFIED)


def test_legacy_batch_ignores_a_supplied_pid():
    """Pre-E_cut batches have no pid; a caller passing one must not change the verdict."""
    verdict = pipeline.verify_batch(
        j=E_CUT - 1,
        batch_root=legacy_root(),
        records=LEGACY_RECORDS,
        manifest=MANIFEST,
        e_cut=E_CUT,
        claimed_pid=b"\x00" * 32,
    )
    assert verdict == pipeline.Verdict(True, pipeline.VERIFIED)


def test_v2_batch_with_the_correct_pid_is_accepted():
    pid = pipeline.compute_pid(MANIFEST)
    verdict = pipeline.verify_batch(
        j=E_CUT,
        batch_root=v2_root(pid),
        records=V2_RECORDS,
        manifest=MANIFEST,
        e_cut=E_CUT,
        claimed_pid=pid,
    )
    assert verdict == pipeline.Verdict(True, pipeline.VERIFIED)


def test_v2_batch_with_a_wrong_pid_is_rejected():
    pid = pipeline.compute_pid(MANIFEST)
    wrong = bytes([pid[0] ^ 0xFF]) + pid[1:]
    verdict = pipeline.verify_batch(
        j=E_CUT,
        batch_root=v2_root(pid),
        records=V2_RECORDS,
        manifest=MANIFEST,
        e_cut=E_CUT,
        claimed_pid=wrong,
    )
    assert verdict == pipeline.Verdict(False, pipeline.PID_MISMATCH)


def test_v2_batch_without_a_pid_is_rejected():
    pid = pipeline.compute_pid(MANIFEST)
    verdict = pipeline.verify_batch(
        j=E_CUT, batch_root=v2_root(pid), records=V2_RECORDS, manifest=MANIFEST, e_cut=E_CUT
    )
    assert verdict == pipeline.Verdict(False, pipeline.PID_MISSING)


def test_root_mismatch_is_rejected():
    verdict = pipeline.verify_batch(
        j=0, batch_root=b"\x00" * 32, records=LEGACY_RECORDS, manifest=MANIFEST, e_cut=E_CUT
    )
    assert verdict == pipeline.Verdict(False, pipeline.ROOT_MISMATCH)


def test_unknown_scheme_and_empty_batches():
    assert pipeline.verify_batch(
        j=0, batch_root=b"\x00" * 32, e_cut=E_CUT, scheme="s9", records=LEGACY_RECORDS
    ) == pipeline.Verdict(False, pipeline.SCHEME_UNKNOWN)
    assert pipeline.verify_batch(
        j=0, batch_root=b"\x00" * 32, e_cut=E_CUT, records=[]
    ) == pipeline.Verdict(False, pipeline.NO_RECORDS)


def test_s2_v1_and_v2_paths_are_selected_by_e_cut():
    credentials = [
        {"cred_id": "cred-1", "status_nonce": "0a" * 32},
        {"cred_id": "cred-2", "status_nonce": "0b" * 32},
    ]
    epid = pipeline.compute_epid(MANIFEST)
    v1_leaves = [pipeline.s2_leaf_v1(c["cred_id"], c["status_nonce"]) for c in credentials]
    v2_leaves = [pipeline.s2_leaf_v2(epid, c["cred_id"], c["status_nonce"]) for c in credentials]

    assert pipeline.verify_batch(
        j=0,
        batch_root=pipeline.merkle_root(v1_leaves),
        credentials=credentials,
        manifest=MANIFEST,
        e_cut=E_CUT,
        scheme=pipeline.SCHEME_S2,
    ) == pipeline.Verdict(True, pipeline.VERIFIED)

    assert pipeline.verify_batch(
        j=E_CUT,
        batch_root=pipeline.merkle_root(v2_leaves),
        credentials=credentials,
        manifest=MANIFEST,
        e_cut=E_CUT,
        scheme=pipeline.SCHEME_S2,
        claimed_pid=epid,
    ) == pipeline.Verdict(True, pipeline.VERIFIED)

    assert pipeline.verify_batch(
        j=E_CUT,
        batch_root=pipeline.merkle_root(v2_leaves),
        credentials=credentials,
        manifest=MANIFEST,
        e_cut=E_CUT,
        scheme=pipeline.SCHEME_S2,
        claimed_pid=b"\x00" * 32,
    ) == pipeline.Verdict(False, pipeline.PID_MISMATCH)



# ------------------------------------------------------------------------------ classifier (step 4)
@pytest.mark.parametrize("key", pipeline.PRECONDITION_KEYS)
def test_any_precondition_difference_is_unknown(key):
    left = dict(MANIFEST)
    right = dict(MANIFEST, **{key: "different"})
    assert pipeline.classify_preconditions(left, right) == pipeline.UNKNOWN
    assert pipeline.differing_preconditions(left, right) == [key]


def test_identical_preconditions_are_same():
    assert pipeline.classify_preconditions(MANIFEST, dict(MANIFEST)) == pipeline.SAME
    assert pipeline.differing_preconditions(MANIFEST, dict(MANIFEST)) == []


def test_missing_preconditions_on_both_sides_compare_equal():
    """Absent on both sides is agreement; absent on one side only is `unknown`."""
    assert pipeline.classify_preconditions({}, {}) == pipeline.SAME
    assert pipeline.classify_preconditions({}, {"TreeAlgo": "sha256-binary"}) == pipeline.UNKNOWN


# --------------------------------------------------------------- identifiers, tree, chain, nonce
def test_pid_is_derived_and_the_manifest_must_not_carry_it():
    pid = pipeline.compute_pid(MANIFEST)
    assert len(pid) == 32
    assert pid == hashlib.sha256(pipeline.canonical_record_bytes(MANIFEST)).digest()
    with pytest.raises(ValueError):
        pipeline.compute_pid(dict(MANIFEST, pid="00" * 32))
    with pytest.raises(ValueError):
        pipeline.compute_epid(dict(MANIFEST, epid="00" * 32))


def test_pid_is_jcs_stable_and_manifest_sensitive():
    reordered = {key: MANIFEST[key] for key in reversed(list(MANIFEST))}
    assert pipeline.compute_pid(reordered) == pipeline.compute_pid(MANIFEST)
    changed = dict(MANIFEST, TreeAlgo="sha256-pairwise-sorted")
    assert pipeline.compute_pid(changed) != pipeline.compute_pid(MANIFEST)


def test_merkle_root_promotes_the_odd_leaf():
    leaves = [hashing.leaf_legacy(i, "aa" * 32, "bb" * 32, "DISPUTED") for i in range(1, 4)]
    expected = hashing.internal_node(hashing.internal_node(leaves[0], leaves[1]), leaves[2])
    assert pipeline.merkle_root(leaves) == expected
    assert pipeline.merkle_root(leaves[:1]) == leaves[0]
    with pytest.raises(ValueError):
        pipeline.merkle_root([])
    with pytest.raises(ValueError):
        pipeline.merkle_root([b"short"])


def test_chain_starts_at_genesis_and_uses_uint64_be_j():
    roots = [b"\x01" * 32, b"\x02" * 32]
    chain = pipeline.s1_chain(roots)
    assert chain[0] == hashing.root_chain(0, pipeline.ZERO32, roots[0])
    assert chain[1] == hashing.root_chain(1, chain[0], roots[1])
    offset_chain = pipeline.s1_chain(roots, start_j=7)
    assert offset_chain[0] == hashing.root_chain(7, pipeline.ZERO32, roots[0])


def test_nonce_evolution_is_hash_of_nonce_and_status_code():
    nonce = b"\x0a" * 32
    assert pipeline.evolve_nonce(nonce, 1) == hashlib.sha256(nonce + b"\x01").digest()
    assert pipeline.evolve_nonce(nonce, b"\x02") == hashlib.sha256(nonce + b"\x02").digest()
    # §2.S: a textual alias is resolved through the registry before hashing
    assert pipeline.evolve_nonce(nonce, "revoked") == hashlib.sha256(nonce + b"\x01").digest()
    assert pipeline.evolve_nonce(nonce, "REINSTATED") == hashlib.sha256(nonce + b"\x03").digest()
    with pytest.raises(ValueError):
        pipeline.evolve_nonce(nonce, 256)

    chain = pipeline.s2_nonce_chain(nonce, [1, 2, 3])
    assert len(chain) == 3
    assert chain[0] == pipeline.evolve_nonce(nonce, 1)
    assert chain[1] == pipeline.evolve_nonce(chain[0], 2)
    assert chain[2] == pipeline.evolve_nonce(chain[1], 3)
    assert chain[0] != chain[1] != chain[2]


# ------------------------------------------------------------------ §2.S StatusCode registry
def test_status_code_registry_values():
    assert pipeline.STATUS_CODE_REGISTRY == {
        "REVOCATION": 0x01,
        "SUSPENSION": 0x02,
        "REINSTATEMENT": 0x03,
    }
    assert pipeline.STATUS_CODE_ALIASES == {
        "revoked": 0x01,
        "suspended": 0x02,
        "reinstated": 0x03,
    }


@pytest.mark.parametrize(
    ("code", "expected_byte"),
    [
        (1, b"\x01"),  # int, raw byte
        (0x03, b"\x03"),
        (0, b"\x00"),  # any int in 0..255 is a legal raw byte
        (255, b"\xff"),
        (b"\x02", b"\x02"),  # exactly one byte
        (bytearray(b"\x01"), b"\x01"),
        ("revoked", b"\x01"),  # case-insensitive aliases
        ("Suspended", b"\x02"),
        ("  REINSTATED  ", b"\x03"),
    ],
)
def test_status_code_accepted_forms(code, expected_byte):
    nonce = b"\x00" * 32
    assert pipeline.evolve_nonce(nonce, code) == hashlib.sha256(nonce + expected_byte).digest()


@pytest.mark.parametrize(
    "code",
    [
        256,  # int outside one byte
        -1,
        True,  # bool is not a status code
        b"",  # empty bytes
        b"\x01\x02",  # two bytes
        "paid",  # text that is not in the registry
        "REVOCATION",  # the *name* is not an alias, only revoked/suspended/reinstated are
        "",
        3.5,  # wrong type
        None,
    ],
)
def test_status_code_outside_the_registry_is_rejected(code):
    with pytest.raises(ValueError):
        pipeline.evolve_nonce(b"\x00" * 32, code)


# ------------------------------------------------------------------ §2.M odd-node promotion
def _leaf(index: int) -> bytes:
    return hashing.leaf_legacy(index, "aa" * 32, "bb" * 32, "DISPUTED")


@pytest.mark.parametrize("count", [1, 2, 3, 5])
def test_merkle_odd_node_rule_for_1_2_3_5_leaves(count):
    """Protocol §2.M: the last node of an odd level is promoted unchanged (never duplicated)."""
    leaves = [_leaf(index) for index in range(count)]
    root = pipeline.merkle_root(leaves)
    if count == 1:
        assert root == leaves[0]
    elif count == 2:
        assert root == hashing.internal_node(leaves[0], leaves[1])
    elif count == 3:
        # level 1: [H(l0,l1), l2] → root = H(H(l0,l1), l2)
        assert root == hashing.internal_node(hashing.internal_node(leaves[0], leaves[1]), leaves[2])
        # promotion, not duplication and not zero-padding
        assert root != hashing.internal_node(
            hashing.internal_node(leaves[0], leaves[1]),
            hashing.internal_node(leaves[2], leaves[2]),
        )
        assert root != hashing.internal_node(
            hashing.internal_node(leaves[0], leaves[1]),
            hashing.internal_node(leaves[2], b"\x00" * 32),
        )
    else:  # count == 5
        level_1 = [
            hashing.internal_node(leaves[0], leaves[1]),
            hashing.internal_node(leaves[2], leaves[3]),
            leaves[4],  # promoted
        ]
        level_2 = [
            hashing.internal_node(level_1[0], level_1[1]),
            level_1[2],  # promoted again
        ]
        assert root == hashing.internal_node(level_2[0], level_2[1])


def test_merkle_root_is_order_sensitive():
    leaves = [_leaf(index) for index in range(3)]
    assert pipeline.merkle_root(leaves) != pipeline.merkle_root(list(reversed(leaves)))


def test_legacy_leaf_requires_the_four_committed_keys():
    with pytest.raises(ValueError):
        pipeline.s1_leaf_for_record({"seq": 1, "h": "aa", "status": "PAID"}, pid_32=None)
    # with a pid the v2 formula applies and any record shape is accepted
    leaf = pipeline.s1_leaf_for_record({"b": 2, "a": 1}, pid_32=b"\x07" * 32)
    assert leaf == pipeline.s1_leaf_v2(b"\x07" * 32, pipeline.canonical_record_bytes({"b": 2, "a": 1}))



# ---------------------------------------------------------------------------------------------
# P03 — salt fixtures (F1 locked / F2 independent) wired into ``E_S``
# ---------------------------------------------------------------------------------------------


def test_salt_fixture_has_eight_hex64_entries():
    salts = pipeline.load_salt_fixtures()
    assert len(salts) == 8
    assert set(salts) == {
        "f1.payer_salt",
        "f1.amount_salt",
        "f2.py.payer_salt",
        "f2.py.amount_salt",
        "f2.js.payer_salt",
        "f2.js.amount_salt",
        "f2.go.payer_salt",
        "f2.go.amount_salt",
    }
    for key, value in salts.items():
        assert len(value) == 64 and value == value.lower(), key


def test_salt_pair_is_regime_and_implementation_dependent():
    fixtures = pipeline.load_salt_fixtures()
    f1_py = pipeline.salt_pair("F1", "py", fixtures=fixtures)
    f1_js = pipeline.salt_pair("F1", "js", fixtures=fixtures)
    f2_py = pipeline.salt_pair("F2", "py", fixtures=fixtures)
    f2_js = pipeline.salt_pair("F2", "js", fixtures=fixtures)
    assert f1_py == f1_js  # the locked regime is implementation independent
    assert f2_py != f2_js  # the independent regime is not
    assert all(len(salt) == 32 for salt in f1_py + f2_py)
    with pytest.raises(ValueError):
        pipeline.salt_pair("F3", "py", fixtures=fixtures)


def test_locked_regime_reproduces_the_same_commitments_on_both_sides():
    rng = random.Random(42)
    from canon.mutators import make_base_event
    from canon.transform import T_S

    typed = T_S(make_base_event(0, "k12", rng))
    fixtures = pipeline.load_salt_fixtures()
    py = pipeline.encode_with_regime(typed, "F1", "py", fixtures=fixtures)
    js = pipeline.encode_with_regime(typed, "F1", "js", fixtures=fixtures)
    assert py == js
    # the locked salts are their own regime: they differ from the dev salt S0 used by the corpus
    assert py["h_payer"] != pipeline.encode_with_regime(typed, "F2", "py", fixtures=fixtures)["h_payer"]


def test_independent_regime_makes_the_commitments_diverge_by_design():
    """SPEC §6: differing ``h_payer``/``h_amount`` is a Neq — salt drift is *observable*, not hidden.

    The P03 prompt expected the oracle to answer ``Eq`` for this pair; it answers ``Neq``, which is
    the specified behaviour. This test pins the real semantics (see ``TASK_REPORT_P03.md``).
    """
    rng = random.Random(42)
    from canon.mutators import make_base_event
    from canon.transform import T_S

    typed = T_S(make_base_event(0, "k12", rng))
    fixtures = pipeline.load_salt_fixtures()
    py = pipeline.encode_with_regime(typed, "F2", "py", fixtures=fixtures)
    js = pipeline.encode_with_regime(typed, "F2", "js", fixtures=fixtures)
    assert py != js
    assert py["h_payer"] != js["h_payer"]
    assert py["h_amount"] != js["h_amount"]
    # every other committed field is untouched: only the salts moved
    assert {key: value for key, value in py.items() if not key.startswith("h_")} == {
        key: value for key, value in js.items() if not key.startswith("h_")
    }


def test_default_encoding_still_uses_the_dev_salt_S0():
    """The salt wiring must not move the frozen artefacts (corpus, golden vectors, canonlint C3)."""
    rng = random.Random(42)
    from canon.mutators import make_base_event
    from canon.transform import E_S, S0, T_S

    typed = T_S(make_base_event(0, "k12", rng))
    assert E_S(typed) == E_S(typed, salt=S0)
    assert pipeline.encode_with_regime(typed, "F1", "py") != E_S(typed)

