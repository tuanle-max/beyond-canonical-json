# Dependency manifest

- `rfc8785==0.1.3` — the single third-party dependency. It is the canonical JSON (RFC 8785) encoder used by the *actual* canonicalization leg (`g2_actual_pipeline.py`, `independent_verifier.py` leaf recomputation). It is pinned because canonicalization must be byte-stable across runs.
- Everything else (`jcommon.py`, the Merkle/verifier code) is Python standard library only (`hashlib`, `json`, `unicodedata`, `datetime`, `decimal`, `collections`, `re`).
The pinned version matches `pins/requirements.in` in the parent repository.
