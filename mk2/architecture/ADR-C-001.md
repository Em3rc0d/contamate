# ADR-C-001 — Verification tools (research-only provisional selection)

Decision: use exact integer/rational arithmetic and deterministic finite probes immediately; candidate Lean 4 for machine-checked universal/conditional propositions after an isolated toolchain feasibility check. Do not install dependencies or change ContaMate. Python Fraction/int is a candidate independent arithmetic oracle, not an implementation decision. Existing Node BigInt is sufficient for small finite probes. Lean is worthwhile for explicit premises, universal invariants and proof dependency auditing, not for asserting source/legal truth.

Observed Windows: Python 3.14.2, Node v24.11.1; Lean/Elan not found via PATH and expected Elan location. No Lean build, theorem, axiom audit or installation executed. Pin a toolchain only after a reproducible environment is available; prefer core/Std before adding libraries; do not presume Mathlib required. Reject sorry/admit/unapproved axioms; inspect transitive axioms with #print axioms, record compiler/version, prove conditional propositions, run negative mutations and parity checks. Finite tests complement rather than replace proof.

Official references: https://lean-lang.org/theorem_proving_in_lean4/Propositions-and-Proofs/ ; https://lean-lang.org/doc/reference/latest/Axioms ; https://docs.python.org/3/library/fractions.html . No license or production dependency choice implied.

## Bounded-domain evidence
Python Fraction research probes passed; Lean candidate remains blocked, ProofSketch.lean uncompiled. No production dependency or policy selected.

## Portable proof toolchain
Lean 4.24.0 selected for isolated research only, official asset digest verified. FormalModel.lean compiled 16 declarations; no Mathlib. No production dependency selection. See formal validation receipt.
