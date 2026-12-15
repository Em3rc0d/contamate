# MK2-C — Research exit assessment

Date: 2026-12-15. Assessed commit: b410b3118aa46e839f0d4c0aeb2aa90c02c4445b. Decision: C_RESEARCH_COMPLETE_BOUNDED_PASS / D_HOLD. The user requested the assessment, not implementation. Close the current internal mathematical research workstream administratively; retain all certification gates and prior authority. No fresh compiler/test runs in this assessment.

## Evidence accepted for research
27 canonical named Lean declarations reconciled against source declarations and prior receipts (16 + 11); standard axiom reports; six positive and six semantically false negative baseline controls. 13,684/13,684 Lean/Python parity rows, including 7,120 arithmetic rows (7,116 distinct) and 6,564 aggregation rows. Earlier finite and bounded probe receipts report 22,362/22,362 and 27,686/27,686 property evaluations respectively; overlapping domains and different metrics, not additive independent validation cases. 29/38 pinned document references; 40 candidate assertions, 0 certified rules; 3 partial independent returns, 0 accepted. Research suffices to establish feasibility, not full contract, statutory correctness or production readiness.

## Gate decision
- C-R01 PASS_RESEARCH: Pinned proof toolchain. Portable verified Lean 4.24.0, not a production dependency.
- C-R02 PASS_RESEARCH: Meaningful machine-checked mathematical properties. 27 canonical declarations, not 27 tax rules; cross-product bridge, typed aggregation and abstract graph.
- C-R03 PASS_RESEARCH: Proof dependency audit and negative controls. Standard reported axioms; 6 positive and 6 negative controls on baseline. Consolidated module not independently replayed or mutation-tested at source level.
- C-R04 PASS_RESEARCH: Finite research parity. 13684 matched rows, 7116 distinct arithmetic inputs among 7120 arithmetic rows; not independent gold or runtime parity.
- C-R05 PASS_RESEARCH: Research scope and failure semantics. Nonnormative typed pilot only; partial formal guards and candidate resource bounds remain.

- G0 PARTIAL: Generic source bytes pinned, source-specific rights open; SUNAT temporal authority not closed.
- G1 HOLD: Three partial Claude returns, zero accepted, second family and accountant missing.
- G2 OPEN: Candidate typed research model; no admitted frozen rule set or independent gold.
- G3 OPEN: Exploratory probes only; certification suite and product mutations not executed.
- G4 PARTIAL: Research proofs audited, full guard/bound model and implementation parity not established.
- G5 PARTIAL: Research receipts and partial reproduction; no full clean independent replay.
- G6 OPEN: Runtime isolation/security, offline integration and MK1 acceptance not verified.
- G7 HOLD: No supervised pilot or commercial authorization.

## Specific baseline integration gaps (static inspection, not new runtime findings)
- INT-01 — src/contamate/documents.py:51: Decimal quantize(Decimal('0.01')). Existing normalization can lose precision before MK2 comparison. No adapter parity with original exact value can be asserted after rounding. Design separate raw-value provenance/exact projection, preserve legacy behavior unless separately approved. Example 100.001 and 100.00 may become equal after normalization.
- INT-02 — src/contamate/documents.py:110–117: XML projection reads DocumentCurrencyCode. Document currency does not establish element-level currencyID or comparable amount meaning. Define source locator for each amount and its own currency; no fallback; retain evidence.
- INT-03 — src/contamate/review.py:26: Key = issuer_ruc, voucher_id, voucher_type (within current query scope). Legacy key is not equivalent to V1.2 synthetic versioned context and scheme-aware key. Specify distinct adapter key and provenance, explicit ambiguity handling; no automatic reinterpretation of historical keys.

## Single readiness package before D
- PRE-D-01 — Accept exact versioned technical source mapping and V1.2 contract with independent returns; two distinct model families where available, unresolved absence explicitly decided, not waived by coordinator. Qualified accountant review of accounting meaning and gold labels under preregistered protocol. Acceptance: Reviewed exact commit/source locators, conditions, counterexamples and reconciliation with no unresolved critical issues; record actual reviewer identities and acceptance. No private bytes transmitted without rights.
- PRE-D-02 — Source-specific lawful use and distribution assessment for admitted generic OASIS artifacts and derived metadata; decide project license and artifact handling for intended scope. Acceptance: Rights decision for each used artifact; if not cleared, exclude it or hold. Normative SUNAT track stays held; do not require all 38 references for a lawful narrower generic pilot but no normative equivalence.
- PRE-D-03 — Freeze typed rule schema, exact admitted rule subset, applicability, output contract, bounds, and blinded evaluation plan. Independent held-out synthetic fixtures and expected labels with hashes, per-rule 3 positive/3 negative plus relevant boundary/unknown/applicability; at least 20 held-out overall, as preregistered. Acceptance: Gold labels and manifest frozen before any implementation benchmark; discovery examples separated; metrics and mutation obligations fixed. No invented accountant acceptance.
- PRE-D-04 — Approve isolated deterministic adapter architecture and specification for lexical projection, exact monetary storage, identifier/currency/amount semantics, resource caps, tenant/context authorization, versioned provenance and failure outcomes. Resolve candidate 38/18 bounds and proof scope; formal resource proof or explicit reviewed alternative justified under applicable gate. Acceptance: Versioned interfaces, data flow and resource/precision policy accepted; adapter cannot derive exact facts from already rounded values. Distinguish pre-build specification from post-build runtime evidence.
- PRE-D-05 — Explicit scoped implementation decision after PRE-D-01–04 and applicable prior gates pass; assess MK0/MK1 dependencies and keep product integration/commercial held until their requirements are satisfied. Acceptance: Signed-off decision references immutable baseline, accepted deliverables and exact scope. No implicit GO from this assessment.

Post-build tests must not be misrepresented as pre-build completed evidence. Freeze their requirements before coding, execute them only after a separate implementation GO. Existing MK0/MK1 gates remain binding at applicable integration/pilot stages; normative track and commercial release remain held. No application source changes. No additional internal proof sprint by default; reopen only on concrete unresolved proof obligations or independent counterexamples. See decision JSON for precise authority.
