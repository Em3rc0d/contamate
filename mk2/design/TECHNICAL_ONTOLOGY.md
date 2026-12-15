# Technical ontology v0 — coordinator draft

Scope: MK2-PILOT-TECH-001. Public reference: OASIS UBL 2.1 (04 Nov 2013), https://docs.oasis-open.org/ubl/os-UBL-2.1/UBL-2.1.html . Source package DOC-038. This is a partial structural ontology, NOT SUNAT conformance or a complete UBL schema. Source facts are derived metadata; no schema text or binary redistributed. No software implemented.

## Layers
- Evidence: EvidenceArtifact → Observation (artifact hash, namespace-aware locator, raw lexical value, presence).
- Document: Invoice → PartyRole, MonetaryTotal, InvoiceLine, TaxTotal; PartyRole may contain Party; Party may hold several identifiers. Do not equate role with identified taxpayer. See ontology JSON and selected XSD declarations.
- Local: SyntheticRecord → MatchDecision; distinct from XML validity. An observed invoice is not an authorized accounting entry.
- Knowledge: CandidateAssertion → Finding, with checked conditions, counterexample, evidence, limitations, review and certification status. The schema observation and verdict are distinct.

## Matching
LOCAL-CONTRACT-V0 (proposal): only synthetic records. Exact comparison key = (tenant, declared period, document kind, issuer scheme/value, recipient scheme/value, document ID). Required here does not mean required by generic UBL. No implicit RUC, case-folding, truncation, period inference or scheme substitution. Missing key: UNKNOWN; ambiguous key/multiple nonidentical candidates: REQUIRES_REVIEW; unsupported kind: UNSUPPORTED. Matching compares explicitly comparable fields only (same amount meaning, currency, date semantics); unmatched records are observations, not tax infractions. Preserve duplicate evidence; identical bytes do not prove unique business event. Cross-tenant matching forbidden by contract. No gold labels assigned.

## Money
Preserve original lexical form and exact decimal as coefficient/scale (or rational), not binary float; compare only same currency and amount meaning. Different currency or incompatible semantics: UNSUPPORTED; missing currency/value: UNKNOWN; invalid lexical value: invalid input, not zero. No statutory rates, no rounding, no assumed precision of two decimal places, no tax calculation. Delta = a - b; proposed exact equality invariant. Bounds and accepted date/decimal lexical subset to be designed and tested at MK2-C; no formal proof claimed.

## Boundary
A selected element count is not schema validation; schema validation is not full UBL conformance (standard §4), and neither is SUNAT acceptance. Treat optionality as data availability, not business permission. Full normative track stays held. Rights review remains open; share only source pointers and derived metadata until cleared. Independent review not yet reconciled.
