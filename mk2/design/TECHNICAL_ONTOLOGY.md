# Technical ontology v1 — revised draft

Scope MK2-PILOT-TECH-001; generic OASIS UBL 2.1 and synthetic local definitions only. Revision 0 preserved at commit 28fabdfea28f72a03f85680ee1c09bb3d19f5b99. See TECHNICAL_ONTOLOGY.json, LOCAL_CONTRACT_V1.json and correction ledger. All eight reviewer findings addressed in specifications; none accepted as regression-closed. No product implementation.

## Matching
Private graph tenant-bound; separate immutable artifact occurrence, ingestion event and nonunique reconciliation key. Scheme authority is explicit; do not guess RUC or normalize tokens to force a match. Group duplicate bytes only within side/context and retain events. Distinct bytes with same key on a side require review. The declared synthetic period is not an inferred tax period. No counterpart means unknown, not an infraction.

## Money
Value is exact coefficient × 10^-scale; raw lexical retained. Compare only eligible values with aligned path-qualified amount meaning, currency and context. Missing not zero; different currency not comparable; no rounding or tax computation. No inferred currency from header. Date/decimal bounds to be frozen during formal design.

## Applicability and findings
Presence and applicability are separate. A comparison with two PRESENT observations is eligible, not automatically PASS. No applicable findings cannot imply PASS. Keep all failures and abstentions visible. Each Finding references the versioned assertion and observations/facts back to hash and indexed locator. Schema validity, full UBL conformance, synthetic reconciliation and SUNAT compliance remain distinct. No normative claims.

## Revision 2 — acceptance draft
LOCAL_CONTRACT_V1_1.json clarifies scope, coverage and alignment. PublicSourceArtifact/PublicSourceObservation separate from private tenant evidence. Typed directed edges are authoritative for the research model; no reverse public-to-private traversal. All findings remain draft; no runtime or formal certification.

## Revision 3 — acceptance reconciliation
LOCAL_CONTRACT_V1_2.json adds explicit comparison-context and locator versioning, exact Unicode policy, metadata conflict precedence and versioned expected-coverage semantics. Empty configuration is INCOMPLETE. Report coverage separately even when FAIL. The V1.2 supplemental research probe reproduced 34/34; independent acceptance remains open.
