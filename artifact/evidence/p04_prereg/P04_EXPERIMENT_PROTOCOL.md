# P04 Experimental Protocol (preregistration)

Objective: quantify the incremental scientific benefit of the assurance architecture beyond a typed
semantic-normalization + RFC 8785 canonicalization baseline — NOT another canonicalization-correctness demo.

Arms:
- A0 raw JCS diagnostic baseline (no semantic normalization).
- A1 typed semantic normalization + JCS (matched baseline used by P03).
- A1+PID profile-binding guard.
- A1+CI finite regression guard.
- A2 complete proposed assurance mechanism.
- reject-all methodological control; constant-output methodological control.

Hold constant across A1..A2: parser, semantic contract, transformation, canonicalization, construction,
inputs, runtime. Only the evaluated assurance mechanism(s) differ.

Corpus: 100 units = 60 fault-injected + 40 benign; 4 balanced groups (Wrong semantic profile,
Construction mismatch, Semantic transformation regression, Encoding/batch regression); each group =
15 fault + 10 benign.

Isolation: development, historical-regression, and held-out fixtures kept separate; held-out expected
outcomes never exposed to implementation agents. Fault descriptors + expected outcomes frozen before any
measured execution.  STATUS: MEASURED EXECUTION NOT AUTHORIZED.
