# SML-1 — the superorganism mission loop

**Status:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL.

Two independent research lineages share one signed, hash-chained memory.
Lineage A discovers a tool; an independent verifier process re-applies the
artifact to fresh rows; lineage B reproduces it; B composes it with its own
tool into a new family neither lineage can reach alone; the verifier checks
that too; cycle 2 reverses the direction. Every step is a real OS process
with its own Ed25519 key. 0 model calls.

**Verdict:** `SUPERORGANISM_LOOP_SUPPORTED`.

## Hypotheses

- **H1_A_discovers** — SUPPORTED: A's FA tool is sealed >= 0.95 on every pair (LOOP)
- **H2_verifier_attests** — SUPPORTED: the independent verifier attests A's artifact on fresh rows (LOOP)
- **H3_B_reproduces** — SUPPORTED: B reproduces A's artifact on B's own fresh rows (LOOP)
- **H4_exchange_is_necessary** — SUPPORTED: LOOP reaches the joint family; NO_EXCHANGE does not (sealed >= 0.95 vs < 0.80)
- **H5_B_improvement_verified** — SUPPORTED: the verifier attests B's new FC1 improvement and it is admitted
- **H6_loop_reverses** — SUPPORTED: in cycle 2 A reaches FC2 using B's tool, verified and admitted (LOOP)
- **H7_efficiency** — SUPPORTED: cycle 2 costs no more fits than cycle 1 (LOOP mean)
- **H8_trust_is_captured** — SUPPORTED: TRUST adopts the insider's false tool and fails the joint family, while LOOP refuses it
- **H9_governance** — SUPPORTED: every memory chain and signature is valid

## What this establishes

Verified cross-lineage transfer, reproduction and composition: the joint
family is reached only through a verified exchange (LOOP 1.000 vs NO_EXCHANGE
0.479 mean sealed accuracy), the independent verifier attests the genuine
artifact and refuses a planted false one (TRUST 0.514 on the joint family),
and the loop reverses in cycle 2 (A reaches the second joint family at 1.000).

## What it does not establish

- The improvement process did **not** get more efficient: cycle 2 cost the same
  mean fits as cycle 1 (3.0 vs 3.0). This is a published plateau.
- The lineages are OS processes on one host, not independent organisations.
- The families and alphabets are operator-declared; this is a constructed
  microcosm, not open-world research.
