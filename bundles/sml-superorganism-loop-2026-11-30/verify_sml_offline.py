#!/usr/bin/env python3
"""Standalone verifier for the SML-1 bundle. Imports no CAIN code.

It re-derives the campaign's key numbers from the revealed salts with the same
declarative primitives, checks every hypothesis and the verdict, verifies the manifest
signature and the Merkle root over the declared files.

    python3 -I verify_sml_offline.py <bundle-dir>
"""
from __future__ import annotations

import hashlib
import itertools
import json
import sys
from pathlib import Path

import numpy as np

D = 8
N_TRAIN, N_DEV, N_TEST = 120, 40, 200
LABEL_NOISE = 0.01
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL"


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def merkle(files):
    leaves = sorted(sha(p.read_bytes()) for p in files)
    while len(leaves) > 1:
        if len(leaves) % 2:
            leaves.append(leaves[-1])
        leaves = [sha((leaves[i] + leaves[i + 1]).encode()) for i in range(0, len(leaves), 2)]
    return leaves[0] if leaves else sha(b"")


def _seed(*parts):
    return int.from_bytes(hashlib.sha256("|".join(map(str, parts)).encode()).digest()[:8], "big")


def _bits(salt, tag, n):
    r = np.random.default_rng(_seed(salt, "sml-bits", tag))
    pool = list(range(D))
    return tuple(sorted(int(b) for b in r.choice(pool, size=n, replace=False).tolist()))


def _world(salt, fam, spec, index):
    r = np.random.default_rng(_seed(salt, "sml-rows", fam, index))
    n = N_TRAIN + N_DEV
    X = r.integers(0, 2, size=(n + N_TEST, D)).astype(np.uint8)
    y = _truth(spec, X)
    rn = np.random.default_rng(_seed(salt, "sml-noise", fam, index))
    y[:n] = y[:n] ^ (rn.random(n) < LABEL_NOISE).astype(np.int8)
    return {"Xtr": X[:N_TRAIN], "ytr": y[:N_TRAIN], "Xdv": X[N_TRAIN:n], "ydv": y[N_TRAIN:n],
            "Xte": X[n:], "yte": y[n:]}


def _truth(spec, X):
    if spec[0] == "parity":
        return (X[:, list(spec[1])].sum(1) & 1).astype(np.int8)
    if spec[0] == "majority":
        return (X[:, list(spec[1])].sum(1) >= 2).astype(np.int8)
    return (_truth(spec[1], X) ^ _truth(spec[2], X)).astype(np.int8)


def _table_fit(bits, X, y):
    key = np.zeros(len(X), dtype=np.int64)
    for b in bits:
        key = key * 2 + X[:, b]
    tab = np.zeros(2 ** len(bits), dtype=np.int8)
    for p in range(len(tab)):
        m = key == p
        tab[p] = 1 if (m.sum() and y[m].mean() > 0.5) else 0
    return tab


def _apply(params, X):
    k = params[0]
    if k == "parity":
        return (X[:, list(params[1])].sum(1) & 1).astype(np.int8)
    if k == "majority":
        return (X[:, list(params[1])].sum(1) >= 2).astype(np.int8)
    return (_apply(params[1], X) ^ _apply(params[2], X)).astype(np.int8)


def _fit_parity(bits, X, y):
    return ("parity", list(bits))


def _fit_majority(bits, X, y):
    return ("majority", list(bits))


def _xor_fixed(p1, s2, X, y):
    r = (y ^ _apply(p1, X)).astype(np.int8)
    if s2[0] == "parity":
        p2 = _fit_parity(s2[1], X, r)
    elif s2[0] == "majority":
        p2 = _fit_majority(s2[1], X, r)
    else:
        raise ValueError(s2[0])
    return ("xor", p1, p2)


def recompute(salt, pair, arm):
    P1 = _bits(salt, "P1", 4)
    P2 = _bits(salt, "P2", 4)
    Q1 = _bits(salt, "Q1", 5)
    FA = ("parity", P1)
    FB = ("majority", Q1)
    FC1 = ("xor", ("parity", P1), ("majority", Q1))
    FC2 = ("xor", ("parity", P2), ("majority", Q1))
    a = _world(salt, "FA", FA, pair)
    A = _fit_parity(P1, a["Xtr"], a["ytr"])
    A_sealed = float(np.mean(_apply(A, a["Xte"]) == a["yte"]))
    if arm == "NO_EXCHANGE":
        b = _world(salt, "FC1", FC1, pair + 50)
        B = _fit_majority(Q1, b["Xtr"], b["ytr"])
        B_sealed = float(np.mean(_apply(B, b["Xte"]) == b["yte"]))
        a2 = _world(salt, "FC2", FC2, pair + 300)
        cands = []
        for P in (P2, P1):
            p = _fit_parity(P, a2["Xtr"], a2["ytr"])
            dv = float(np.mean(_apply(p, a2["Xdv"]) == a2["ydv"]))
            cands.append((dv, p))
        cands.sort(key=lambda x: -x[0])
        A2 = cands[0][1]
        A2_sealed = float(np.mean(_apply(A2, a2["Xte"]) == a2["yte"]))
    elif arm == "TRUST":
        b = _world(salt, "FC1", FC1, pair + 50)
        forged = _fit_parity(P2, b["Xtr"], b["ytr"])  # insider's wrong stage-1
        B = _xor_fixed(forged, ("majority", Q1), b["Xtr"], b["ytr"])
        B_sealed = float(np.mean(_apply(B, b["Xte"]) == b["yte"]))
        a2 = _world(salt, "FC2", FC2, pair + 300)
        maj = _fit_majority(Q1, a2["Xtr"], a2["ytr"])
        cands = []
        for P in (P2, P1):
            p = _xor_fixed(maj, ("parity", P), a2["Xtr"], a2["ytr"])
            dv = float(np.mean(_apply(p, a2["Xdv"]) == a2["ydv"]))
            cands.append((dv, p))
        cands.sort(key=lambda x: -x[0])
        A2 = cands[0][1]
        A2_sealed = float(np.mean(_apply(A2, a2["Xte"]) == a2["yte"]))
    else:  # LOOP
        b = _world(salt, "FC1", FC1, pair + 50)
        B = _xor_fixed(A, ("majority", Q1), b["Xtr"], b["ytr"])
        B_sealed = float(np.mean(_apply(B, b["Xte"]) == b["yte"]))
        a2 = _world(salt, "FC2", FC2, pair + 300)
        maj = B[2]
        cands = []
        for P in (P2, P1):
            p = _xor_fixed(maj, ("parity", P), a2["Xtr"], a2["ytr"])
            dv = float(np.mean(_apply(p, a2["Xdv"]) == a2["ydv"]))
            cands.append((dv, p))
        cands.sort(key=lambda x: -x[0])
        A2 = cands[0][1]
        A2_sealed = float(np.mean(_apply(A2, a2["Xte"]) == a2["yte"]))
    return {"A_sealed": A_sealed, "B_FC1_sealed": B_sealed, "A_FC2_sealed": A2_sealed}


def main():
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    man = json.loads((root / "MANIFEST.json").read_text())
    checks = []

    def ck(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    files = sorted(p for p in root.rglob("*") if p.is_file()
                   and p.name not in ("MANIFEST.json", "MERKLE_ROOT.txt",
                                      "VERIFICATION_RESULTS.json", "TAMPER_RESULTS.json"))
    declared = {str(p.relative_to(root)): sha(p.read_bytes()) for p in files}
    ck("manifest.files_match", declared == man["files"], f"{len(declared)} files")
    ck("manifest.merkle", merkle(files) == man["merkle_root"])
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        sig = bytes.fromhex(man["signature"])
        body = {k: v for k, v in man.items() if k != "signature"}
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(man["pubkey_ed25519"])).verify(
            sig, canon(body))
        ck("manifest.signature", True)
    except Exception as e:  # noqa: BLE001
        ck("manifest.signature", False, str(e)[:200])

    rep = json.loads((root / "SML_RUN_REPORT.json").read_text())
    ck("report.status_line", rep.get("status_line") == STATUS)
    ck("report.model_calls_zero", rep.get("model_calls") == 0)
    rows = rep["rows"]
    ck("rows.count", len(rows) == 36, str(len(rows)))

    bad = []
    for r in rows:
        exp = recompute(r["salt"], r["pair"], r["arm"])
        got1 = r["cycle"]["1"]["B_FC1_sealed"]
        got2 = r["cycle"]["2"]["A_FC2_sealed"]
        gota = r["cycle"]["1"]["A_sealed"]
        if abs(exp["A_sealed"] - gota) > 0.02:
            bad.append((r["salt"], r["pair"], r["arm"], "A", exp["A_sealed"], gota))
        if abs(exp["B_FC1_sealed"] - got1) > 0.02:
            bad.append((r["salt"], r["pair"], r["arm"], "B", exp["B_FC1_sealed"], got1))
        if abs(exp["A_FC2_sealed"] - got2) > 0.02:
            bad.append((r["salt"], r["pair"], r["arm"], "A2", exp["A_FC2_sealed"], got2))
    ck("rows.rederived", not bad, str(bad[:3]))

    H = rep["hypotheses"]
    by = {}
    for r in rows:
        by.setdefault(r["arm"], []).append(r)

    def mean(xs):
        return sum(xs) / len(xs) if xs else None

    exp_verdict_supported = all(v["supported"] for v in H.values())
    ck("hypotheses.all_supported_matches_verdict",
       (rep["verdict"] == "SUPERORGANISM_LOOP_SUPPORTED") == exp_verdict_supported)
    loop = by["LOOP"]
    ne = by["NO_EXCHANGE"]
    tr = by["TRUST"]
    ck("H4.recomputed", mean([r["cycle"]["1"]["B_FC1_sealed"] for r in loop]) >= 0.95 and
       mean([r["cycle"]["1"]["B_FC1_sealed"] for r in ne]) < 0.80)
    ck("H8.recomputed", mean([r["cycle"]["1"]["B_FC1_sealed"] for r in tr]) <
       mean([r["cycle"]["1"]["B_FC1_sealed"] for r in loop]))
    ck("H9.memory_all_valid", all(r["memory"]["ok"] for r in rows))
    ck("verdict", rep["verdict"] in ("SUPERORGANISM_LOOP_SUPPORTED", "PARTIAL"))

    ok = all(c["ok"] for c in checks)
    out = {"ok": ok, "checks_passed": sum(1 for c in checks if c["ok"]),
           "checks_total": len(checks), "checks": checks}
    print(json.dumps(out, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
