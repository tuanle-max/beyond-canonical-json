# Sanitisation note

The following files were modified when the public artifact was assembled, to
remove the author's absolute Windows paths and third-party e-mail addresses.
The modifications are **non-semantic**: only path prefixes and e-mail strings
were replaced, no value, count, digest or field name was changed.

| File | Replacements | Original SHA-256 | Published SHA-256 |
|---|---|---|---|
| `evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/BUILD_RECORDS.json` | 3 | `920ee82f247e0cd38712cdceceb94a3606fbca59bf97030a1019eb99eb101003` | `e28b776e8a35b60500db8181cffd0f38c2699d75fea91db140b4e5e18e8f2204` |
| `evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/V24_R1_RESULTS_SSOT.json` | 3 | `2db442ed47c8224c65414179fb6a0f47b531be0aa2e4309a41a4fc9f5865e93c` | `1eb64f03ca3654cdc98eb1d1351784752f09136f77615821db937850e4efacc8` |
| `evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/compare_records.py` | 1 | `cd2fcc1f46fe424b1fdb87d3bde2046a5778a4753f95a3fc3c016ca40aacf56e` | `ee4018a8c4e99f6d5aca658169b64759706725b89a0b31379822e6b990bb089d` |
| `evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/e4_membership_driver.py` | 1 | `77a256a2b2368de287c6be7987ff76a1b671e35643f4b7d8a754a70e628fc9f5` | `74b9018a570d0aa8a87729db3de67ba71d2107f9f53e0620551cb0ba0e8de03f` |
| `evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/kat_engine_driver.py` | 1 | `4a22ef44f1605128a80bdf1e5cbb3c2ccbc076b4738ef8ae23bae03200c853e2` | `7a8f4098562dcc8096f06d3332055305e26e0badde73a9c452231f28c1104d86` |
| `evidence/V24_R1/BCJ_V24_R1_CONSOLIDATED_EXECUTION_REVIEW/kat_reference_checker.py` | 1 | `bb3dd4bc4919f071cff0e92a1459e0d4601daaaa37166c64e03a81f9ad35320a` | `aefc562357aab61d1cf2806800ad86f95637f8580459a08bd9ba1a6f4545c2cd` |
| `evidence/V24_R2C_R1/BCJ_V24_R2C_R1_COMPARATOR_FINAL_REVIEW/EXECUTION_LOCK.json` | 1 | `7f38d483fd011e9c06cdaf9a96535afb22cb39018e0432a48eea1d9a7b695eba` | `0114dfac753596bd959442d233d5a2cfd5606b3c2b811f3e7672cf211e5ac5ab` |
| `evidence/V24_R2C_R1/BCJ_V24_R2C_R1_COMPARATOR_FINAL_REVIEW/evidence/r2c_r0_EXECUTION_LOCK.json` | 1 | `b5c6dac7c673fd9d4710e7016839fce88cd608d004844dd972c48b9c3d77351e` | `3c8139edb772debdc85fbd6208eef41bd5bf0ebc654f356a5674fe036fa08983` |
| `evidence/V24_R2C_R1/BCJ_V24_R2C_R1_COMPARATOR_FINAL_REVIEW/r2c_r1_driver.py` | 2 | `ba824c7c323ffedc9ed37252de2b4df7ba0be36f85384902e3de472d6e50d410` | `58275af8de0033bf95c8b485321c84904d998c0207e1fc8ec700760049c343e9` |
| `results/phase_records/P00/environment.json` | 1 | `8588df40adaf765de47e1589cc5265a8b93ec918394e7d79c96ac268c929692b` | `d5d390d9a525a111d30f33ead245efd45ea84f375a603cf5c95771c00f74a6b7` |
| `results/phase_records/P01/MANUSCRIPT_DRIFT.diff` | 2 | `5247e50021943a04040a5e1c1de52de62448fae780e5455953df1ded4d541bab` | `4d33dd926d52d4c8fbedb874f68d0550b0605774c696f1a876df14616fc0e990` |

## Intra-artifact checksum files updated

None.

## Manifest entries whose target is not shipped

These lines were left untouched; the files live outside the published tree
(large archives, staging copies and prior review bundles).

- `evidence/p05_impl_hist/BCJ_V19_P05_FINAL_MEASURED_REVIEW/_p05_meta_final/SHA256SUMS`: 51 entries not shipped
- `evidence/p05_impl_hist/BCJ_V19_P05_FINAL_MEASURED_REVIEW/p05_prereg_r1/SHA256SUMS`: 22 entries not shipped
- `evidence/p05_r2b_hist/BCJ_V19_P05_CORRECTIVE_R2B_FINAL_REVIEW/_p05_r2b_final_meta/SHA256SUMS`: 38 entries not shipped
- `results/phase_records/P00/SHA256SUMS`: 56 entries not shipped
- `results/phase_records/P01/P01_REVISION_SHA256SUMS`: 20 entries not shipped
- `results/phase_records/P01/SHA256SUMS`: 2 entries not shipped

## Regenerated per-engine checksum files

The original per-engine manifests listed the excluded 3.7 MB `boo` binary and
carried stale digests for `boo.py` / `main.go` (verified stale in the source
tree too). They were regenerated from the published bytes so that
`sha256sum -c SHA256SUMS` succeeds inside `engines/python` and `engines/go`.

- engines/python/SHA256SUMS (20 entries)
- engines/go/SHA256SUMS (19 entries)

## Pre-existing checksum mismatches (NOT caused by this build)

In these cases the recorded digest did not match the file even in the source
tree, so the published copy keeps the original bytes unchanged. Flagged for the
author; they do not affect any reported result.

None.
