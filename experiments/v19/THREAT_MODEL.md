# THREAT_MODEL — v19 (DRAFT)

In-scope threats (covered by the evaluated mechanisms): benign model/parsing mistakes, accidental
configuration drift, and individual trace tampering (swapped leaf, truncated/reordered path, wrong
root, wrong profile binding).

Mechanisms and trust boundary:
- V1 structural verifier: inclusion/proof self-consistency against the root in the trace. No external
  authorization.
- V2 trusted-policy guard (new, P05): authenticates an independent expected profile/construction/
  checkpoint via Ed25519; rejects coordinated profile+leaf+proof+root substitution that V1 would accept.
- V3 independent reconstructor (new, P03): derives a root from source records using an independent
  semantic implementation.

Out of scope (explicit): protection against a compromised trusted signing authority, deployed PKI /
blockchain anchoring, and 256-bit security claims from finite mutation tests. Cryptographic security
follows from assumptions, not test counts. The four-byte historical `v_commit` is not a
collision-resistant configuration binding (forward-looking v3 addresses this).