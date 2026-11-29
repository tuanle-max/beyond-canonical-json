# Third-party notices

This artifact bundles or depends on the following third-party components. Each keeps its own
license; nothing here relicenses them.

| Component | Version | Used by | License |
|---|---|---|---|
| Python | 3.12.9 | Python engine runtime | PSF License 2.0 |
| `rfc8785` (Python) | 0.1.3 | reference JCS serializer used for canonical-bytes comparison | MIT |
| `golang.org/x/text` | v0.19.0 | Unicode normalization in the Go engine | BSD-3-Clause |
| `github.com/gowebpki/jcs` | v1.0.1 | JCS in the Go engine | MIT |
| Go toolchain | 1.23.12 | Go engine build (pinned image `golang@sha256:167053a2…14db`) | BSD-3-Clause |
| `golang.org/x/crypto` (indirect) | as resolved in `engines/go/go.sum` | transitive dependency of the module graph | BSD-3-Clause |

Full license texts are available from the upstream projects:

- `rfc8785` — https://pypi.org/project/rfc8785/
- `golang.org/x/text` — https://pkg.go.dev/golang.org/x/text
- `github.com/gowebpki/jcs` — https://github.com/gowebpki/jcs
- Go — https://go.dev/LICENSE
- CPython — https://docs.python.org/3/license.html

## Datasets and external standards

No third-party dataset is redistributed. The evaluation corpora were generated for this study
from the paper's own contract rules. Unicode conformance expectations follow the published
Unicode 15.0.0 normalization test data
(https://www.unicode.org/Public/15.0.0/ucd/NormalizationTest.txt), which is redistributed only
by reference.

