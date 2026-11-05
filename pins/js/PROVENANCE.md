# PROVENANCE — pins/js/canonicalize.js

Vendored copy of the upstream ES6 JSON Canonicalization Scheme (RFC 8785) reference
implementation. **The file is byte-identical to upstream; it has not been edited.**

| field | value |
|---|---|
| repository | https://github.com/cyberphone/json-canonicalization |
| commit (pinned) | `32a48195b9b20fe67b1795e39e4509f14d860b45` |
| commit date | 2026-10-11 17:25:17 +0200 (merge of PR #38, “Reject a surrogate pair that is not a pair, and invalid UTF-8”) |
| upstream path | `node-es6/canonicalize.js` |
| vendored path | `pins/js/canonicalize.js` |
| upstream sha256 | `f9f498b55c99eefe348c99018ddcfe08efa6f7ff96b9ba9dce4b7090b33c4438` |
| vendored sha256 | `f9f498b55c99eefe348c99018ddcfe08efa6f7ff96b9ba9dce4b7090b33c4438` |
| size | 2230 bytes |
| license | Apache License 2.0 (repository `LICENSE`: “Copyright 2018 Anders Rundgren … Licensed under the Apache License, Version 2.0”) |
| fetched on | 2026-11-05T15:26:59Z |
| fetched by | implementation agent, task P00.2 (`agent-P00.2`) |
| rationale | CR-0001 (Lead decision 2026-11-05: Option A — git-commit pin, not npm) and CR-0002 (path correction; see `docs/CHANGE_REQUEST.md`) |

## Export style (required by P00.2 §2.5 / Lead adjustment 1)

The vendored file is a **CommonJS** module — its final statement is:

```js
module.exports = canonicalize;
```

`canonicalize` is a single function `(object) => string` that returns the RFC 8785 canonical
serialization. It has **no** dependencies and does **not** rely on a browser global, therefore
no ES-module or browser-global shim is required.

The smoke wrapper `scripts/smoke_js.js` consumes it as:

```js
const canonicalize = require('../pins/js/canonicalize.js');   // CJS → CJS
```

(`sha256` of that wrapper is recorded in `pins/DIGESTS.json` under `js.sha256_wrapper`.)

## Verification (Lead can recompute)

```bash
# 1. vendored file hash
sha256sum pins/js/canonicalize.js
# expect f9f498b55c99eefe348c99018ddcfe08efa6f7ff96b9ba9dce4b7090b33c4438

# 2. byte-identity against the pinned commit
git clone https://github.com/cyberphone/json-canonicalization /tmp/upstream-jcs
git -C /tmp/upstream-jcs checkout 32a48195b9b20fe67b1795e39e4509f14d860b45
sha256sum /tmp/upstream-jcs/node-es6/canonicalize.js
cmp /tmp/upstream-jcs/node-es6/canonicalize.js pins/js/canonicalize.js && echo IDENTICAL
```

## Scope limits

* This file is **read-only** for the campaign (AGENTS.md R6 applies to pinned artifacts; the
  vendored copy must never be patched — any required change is escalated, not applied).
* Redistribution stays under Apache-2.0; provenance above satisfies the attribution clause.
