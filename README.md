# Superorganism loop — SML-1..SML-2

**CAIN-42 is an AGI–RSI research organism on a Byzantine trust fabric.** It doesn't read prompts; it gates actions.

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL**

Sealed evidence on one governed shared memory across superorganism loops: efficiency and capacity per loop.

This repository holds **2 sealed bundles** copied byte-for-byte from CAIN-42's published evidence. Each bundle carries its own signed `MANIFEST`, `MERKLE_ROOT.txt`, preregistration, run report, limitations and standalone offline verifier. Positive, partial and negative results are all here; a negative is labelled, never deleted or upgraded.

Full list: [INDEX.md](INDEX.md) · machine-readable [INDEX.json](INDEX.json) · the seals themselves: [SEAL_INDEX.json](SEAL_INDEX.json)

## Audit it yourself

```bash
git clone --depth 1 https://github.com/cainstudio/cain-42-superorganism-loop-evidence && cd cain-42-superorganism-loop-evidence
pip install cryptography
python3 verify_all.py            # hash every file, check every Merkle root against its OMEGA seal,
                                 # re-run the fast verifiers, then a random sample of slow ones
python3 verify_all.py --full     # re-run every bundle verifier
python3 verify_all.py <name>     # one bundle, full
```

`verify_all.py` is standard-library Python you can read before running. It never modifies the repository: every verifier runs in a temporary copy. It imports no CAIN code.

## Honesty

These are constructed or benchmark microcosms unless a bundle says otherwise. They are **not** AGI, not a certified capability, and not a third-party audit. A seal proves CAIN-42 re-ran the bundle's own verifier and the IP guard at sealing time; it is not proof that a claim about the world is true. External reviewer attestations: **0**.

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL**
