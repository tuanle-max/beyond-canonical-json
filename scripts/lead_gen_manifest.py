# lead_gen_manifest.py — SUPPLIED BY THE EXPERIMENT LEAD (P00.4), kept verbatim for auditability.
#
# IMPORTANT PROVENANCE NOTE (added by the implementation agent as a separate comment block; the
# code below is byte-identical to what the Lead supplied):
#   This script generates a **SYNTHETIC** manifest: merkle_root = sha256("synthetic_merkle_<j>"),
#   tx_id = "tx_synthetic_<j>" and r_curr is computed with exactly the root_chain formula of
#   P00.4 step 1.1. It is therefore NOT the DR-TEA Cardano mainnet pilot data, and validating
#   against it proves implementation/generator agreement, not agreement with the published chain.
#   See TASK_REPORT_P00_4.md §2 and CR-0005.
import hashlib, json, os
manifest = []
r_prev = "0" * 64
start_block = 13776751
for j in range(1, 31):
    merkle_root = hashlib.sha256(f"synthetic_merkle_{j}".encode()).hexdigest()
    j_bytes = j.to_bytes(8, byteorder='big')
    pre_image = b'\x02' + j_bytes + bytes.fromhex(r_prev) + bytes.fromhex(merkle_root)
    r_curr = hashlib.sha256(pre_image).hexdigest()
    manifest.append({
        "j": j, "r_prev": r_prev, "merkle_root": merkle_root,
        "r_curr": r_curr, "tx_id": f"tx_synthetic_{j:04d}", "block": start_block + j - 1
    })
    r_prev = r_curr
os.makedirs("docs", exist_ok=True)
with open("docs/drtrea_mainnet_manifest.json", "w") as f: json.dump(manifest, f, indent=2)
print("Generated docs/drtrea_mainnet_manifest.json (30 chained batches).")
