#!/usr/bin/env node
// JavaScript leg of the cross-language JCS smoke test (P00.2 §5.2).
//
// Wrapper (shim) around the vendored upstream ES6 implementation:
//   upstream node-es6/canonicalize.js @32a48195b9b2… -> vendored at pins/js/canonicalize.js
//
// The vendored file is CommonJS (`module.exports = canonicalize;`), so a plain require() is
// enough — no browser-global/ES-module shim is needed (see pins/js/PROVENANCE.md).
//
// Reads a fixture holding a JSON array of documents, canonicalizes every element and prints one
// canonical serialization per line. All three legs of the smoke test must produce byte-identical
// output for the same fixture.
//
// Usage:
//   node scripts/smoke_js.js scripts/fixtures/smoke_docs.json
'use strict';

const fs = require('fs');
const path = require('path');

// CJS → CJS: resolves relative to this file, i.e. <repo>/pins/js/canonicalize.js
const canonicalize = require('../pins/js/canonicalize.js');

function main(argv) {
    if (argv.length !== 1) {
        console.error('usage: node scripts/smoke_js.js <fixture.json>');
        return 2;
    }
    const fixturePath = path.resolve(argv[0]);
    let docs;
    try {
        docs = JSON.parse(fs.readFileSync(fixturePath, 'utf8'));
    } catch (err) {
        console.error('smoke_js.js: cannot read fixture: ' + err.message);
        return 2;
    }
    if (!Array.isArray(docs)) {
        console.error('smoke_js.js: fixture must be a JSON array');
        return 2;
    }
    const lines = docs.map((doc) => canonicalize(doc));
    // Single write with explicit '\n' — no platform newline translation.
    process.stdout.write(lines.join('\n') + '\n');
    return 0;
}

process.exitCode = main(process.argv.slice(2));
