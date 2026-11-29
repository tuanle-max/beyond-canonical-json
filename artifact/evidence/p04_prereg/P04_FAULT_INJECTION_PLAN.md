# P04 Fault Injection Plan

Fault injection mutates actual system behavior/configuration, never expected-result files:
- Group 1 (Wrong semantic profile): substitute pid_sem with a same-length digest at leaf-binding scope.
- Group 2 (Construction mismatch): substitute construction_digest / change tree-shape expectation.
- Group 3 (Semantic transformation regression): disable NFC, change rounding, floor->trunc, drop alias.
- Group 4 (Encoding/batch regression): reorder batch, duplicate-multiplicity error, leaf-prefix, empty-root.

Each fault descriptor is frozen (input ids, injected mutation, expected non-admission/alarm, earliest stage)
and placed in the held-out set, opaque to implementation agents. Injections are one-factor; measured
execution requires authorization not yet granted.
