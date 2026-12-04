#!/usr/bin/env python3
"""Standalone clean-room offline verifier for SML-2 (ZERO CAIN imports).

Usage:
  python3 -I verify_sml_2_offline.py [bundle_dir]
"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def canon(o) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_b(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def merkle(files: list[Path]) -> str:
    leaves = sorted(sha256_b(p.read_bytes()) for p in files)
    if not leaves:
        return sha256_b(b"")
    while len(leaves) > 1:
        if len(leaves) % 2 == 1:
            leaves.append(leaves[-1])
        leaves = [sha256_b((leaves[i] + leaves[i + 1]).encode("utf-8")) for i in range(0, len(leaves), 2)]
    return leaves[0]


def main() -> int:
    bdir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    passed = 0
    total = 0

    def check(name: str, ok: bool, detail: str = ""):
        nonlocal passed, total
        total += 1
        if ok:
            passed += 1
            print(f"[PASS] {name}")
        else:
            print(f"[FAIL] {name}: {detail}")

    # 1. Required files exist
    req = [
        "MANIFEST.json",
        "MERKLE_ROOT.txt",
        "PREREGISTRATION.json",
        "SALTS_REVEALED.json",
        "GOVERNED_LEDGER.json",
        "LIMITATIONS.md",
        "SML_2_REPORT.json",
        "SML_2_ROWS.json",
    ]
    for fn in req:
        check(f"exists:{fn}", (bdir / fn).exists(), "missing file")
    if passed != total:
        print(f"{passed}/{total} checks passed")
        return 1

    manifest = json.loads((bdir / "MANIFEST.json").read_text())
    prereg = json.loads((bdir / "PREREGISTRATION.json").read_text())
    salts = json.loads((bdir / "SALTS_REVEALED.json").read_text())
    ledger = json.loads((bdir / "GOVERNED_LEDGER.json").read_text())
    report = json.loads((bdir / "SML_2_REPORT.json").read_text())
    rows = json.loads((bdir / "SML_2_ROWS.json").read_text())

    # 2. Mandatory status line
    check("status_line_present", "AGI: NOT ESTABLISHED" in report.get("status_line", "") and "RSI: EXPERIMENTAL" in report.get("status_line", ""), report.get("status_line", ""))

    # 3. Verify preregistration commitment
    pre_body = {k: v for k, v in prereg.items() if k != "prereg_sha256"}
    check("prereg_sha256_match", sha256_b(canon(pre_body)) == prereg.get("prereg_sha256"), "prereg hash mismatch")

    # 4. Verify salt commitment reveal
    salt_commit = sha256_b(canon(salts.get("salts")))
    check("salt_commitment_match", salt_commit == prereg.get("salt_commitment"), "salt commitment mismatch")

    # 5. Verify report binds to preregistration and rows
    check("report_prereg_binding", report.get("prereg_sha256") == prereg.get("prereg_sha256"), "report prereg mismatch")
    rows_sha = sha256_b((bdir / "SML_2_ROWS.json").read_bytes())
    check("report_rows_binding", report.get("rows_sha256") == rows_sha, "rows sha mismatch")
    check("rows_nonempty", isinstance(rows, (list, dict)) and len(rows) > 0, "empty rows")

    # 6. Verify manifest file hashes
    listed = manifest.get("files", {})
    check("manifest_files_nonempty", len(listed) >= 7, f"only {len(listed)} files")
    all_hashes_ok = True
    for fn, expected in listed.items():
        fp = bdir / fn
        if not fp.exists() or sha256_b(fp.read_bytes()) != expected:
            all_hashes_ok = False
            check(f"file_hash:{fn}", False, "missing or hash mismatch")
    if all_hashes_ok:
        check("all_manifest_file_hashes", True)

    # 7. Verify Merkle root
    hashed_paths = [bdir / fn for fn in sorted(listed.keys()) if (bdir / fn).exists()]
    calc_merkle = merkle(hashed_paths)
    stored_merkle = (bdir / "MERKLE_ROOT.txt").read_text().strip()
    check("merkle_root_match", calc_merkle == stored_merkle and calc_merkle == manifest.get("merkle_root"), f"{calc_merkle} != {stored_merkle}")

    # 8. Verify Ed25519 manifest signature
    try:
        pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(manifest["public_key_hex"]))
        sig = bytes.fromhex(manifest["signature_hex"])
        signed_body = {k: v for k, v in manifest.items() if k != "signature_hex"}
        pub.verify(sig, canon(signed_body))
        check("manifest_ed25519_sig", True)
    except Exception as e:
        check("manifest_ed25519_sig", False, str(e))

    # 9. Verify governed ledger hash chain & Ed25519 signatures
    try:
        lpub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(ledger["public_key_hex"]))
        prev = "0" * 64
        chain_ok = len(ledger.get("entries", [])) > 0 and ledger.get("memory_grants_authority") is False
        for ent in ledger.get("entries", []):
            body = {k: v for k, v in ent.items() if k not in ("entry_hash", "signature_hex")}
            h = sha256_b(canon(body))
            if body.get("prev_hash") != prev or h != ent.get("entry_hash"):
                chain_ok = False
                break
            lpub.verify(bytes.fromhex(ent["signature_hex"]), h.encode("utf-8"))
            prev = h
        chain_ok = chain_ok and (prev == ledger.get("chain_head"))
        check("governed_ledger_chain_and_sigs", chain_ok)
    except Exception as e:
        check("governed_ledger_chain_and_sigs", False, str(e))

    print(f"{passed}/{total} checks passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
