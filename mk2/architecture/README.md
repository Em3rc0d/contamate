# Architecture hypotheses

Public-source acquisition -> immutable/versioned corpus (rights permitting) -> extraction + independent review -> canonical rule catalog -> deterministic runtime + optional Lean proof generation -> certification artifacts -> local ContaMate read-only adapter. Private company documents stay local, isolated by RUC. No SaaS, emission, SOL or external transmission. Preserve existing documents.py/review.py/knowledge.py and use an adapter only after approval. Source package should be versioned independently from runtime; offline verification and reproducible snapshots are required for supported rules. If redistribution is prohibited, retain permitted metadata and controlled acquisition instructions; unavailable historical bytes remain a reproducibility blocker. Lean vs Python property tests decision open; compare proof usefulness, parity, tooling and maintenance in a later architecture gate.

## C research choice
See ADR-C-001.md for provisional exact arithmetic and Lean evaluation. No production dependency selected.

## Pre-D compatibility observations
MK2-C-EXIT-001 records legacy amount quantization, document currency projection and key semantics as explicit adapter design gaps. No code changed or adapter approved. Preserve exact original values separately from legacy normalized records.

## PRE-D candidate architecture
See PRE-D-ADAPTER.json. Proposed isolated adapter and resource caps, not approved or implemented.
