## Linux Smoke Confirmation

- **Windows run:** 2026-11-05T15:36Z, digest `a7654a536e791c761bb43ccabce3e5a735f66c6c192ff7bb9623586759589985`, 20/20 byte-identical
- **Linux run:** 2026-11-05T18:19:58Z, digest `a7654a536e791c761bb43ccabce3e5a735f66c6c192ff7bb9623586759589985`, 20/20 byte-identical
- **Verdict:** Cross-platform consistency confirmed; Windows App Control caveat resolved.
- **Go binary:** freshly built on Linux, no execution policy block.

---

### Evidence

| item | value |
|---|---|
| Linux run id | `20261105T181958Z_P00.5-smoke` |
| run log | `runs/20261105T181958Z_P00.5-smoke/run.log` (exit_code=0, finished 18:20:05Z) |
| digest file | `runs/20261105T181958Z_P00.5-smoke/output_sha256.txt` |
| manifest row | `20261105T181958Z_P00.5-smoke,…,"make smoke VENV_BIN=/tmp/venv/bin",…,"94fe40c45cc1aed1f476365a806293965bbfa108a3b44e3f1e58f2547d0c8993"` (last column = sha256 of `run.log`) |
| host | Ubuntu 24.04 container (Docker, Linux/amd64) |
| toolchain | python 3.12.3 · node v20.20.2 · npm 10.8.2 · go 1.22.2 · rustc/cargo 1.75.0 · TeX Live 2023 · GNU Make 4.3 · git 2.43.0 |
| python env | `/tmp/venv` built from `pins/requirements.in` (rfc8785 0.1.3, jsonschema 4.26.0) — `make smoke VENV_BIN=/tmp/venv/bin`, so the Windows `.venv` was never touched |
| per-leg digests | `py.raw`, `js.raw`, `go.raw` all `a7654a53…89985` (20 lines each) |

### How to reproduce

```bash
# on a Linux host with docker (or directly on Linux with the same toolchain)
docker run -d --name p005 -v "$PWD:/repo" -w /repo ubuntu:24.04 sleep infinity
docker exec p005 bash -lc 'apt-get update && apt-get install -y make git python3.12 python3-venv golang-go nodejs npm'
docker exec p005 bash -lc 'cd /repo && python3.12 -m venv /tmp/venv && /tmp/venv/bin/pip install -r pins/requirements.in'
docker exec p005 bash -lc 'cd /repo && bash scripts/new_run.sh P00.5-smoke make smoke VENV_BIN=/tmp/venv/bin'
docker exec p005 bash -lc 'cd /repo && sha256sum logs/smoke/*.raw'   # expect a7654a53…89985 on all three
```

### Notes

* The Go leg built and ran **on Linux** (`go build -o ../logs/smoke/go-smoke.exe ./smoke`), so no
  Device Guard / App Control policy is involved. On Windows the same binary is still blocked by
  policy (`cmd` reports: *“blocked by your organization's Device Guard policy”*), which is why this
  re-run had to happen off-Windows.
* Cross-platform equality is the scientifically interesting part: three independent implementations
  (Python `rfc8785`, vendored JS ES6, Go module) produce the **same 20 canonical lines** on both
  operating systems, byte-for-byte.
