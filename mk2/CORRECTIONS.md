# Correction ledger

No MK2 defects or corrections recorded yet. Do not interpret as absence of defects. Append-only entries: correction ID, detected date, affected source/rule/version, original claim, counterexample, root cause, corrected claim, regression ID, reviewer, certification impact. Withdraw affected outputs until recertified. PREREG amendments identify affected experiments and timing.

## 2026-12-15 — B-TECH-R1

- **CORR-MK2-001 (BLOCKER)** — Absent or invalid observations can compare equal. Correction: Explicit eligibility and presence matrix; only valid PRESENT/PRESENT eligible, not necessarily PASS. Regression: REG-PRESENCE-001. Status: DOCUMENTED_NOT_REGRESSION_TESTED; no certified outputs affected.
- **CORR-MK2-002 (BLOCKER)** — Hash-based shared tenant graph can expose private records. Correction: Tenant-scoped private nodes/edges and composite artifact identity; shared public standards only as read-only references. Regression: REG-TENANT-001. Status: DOCUMENTED_NOT_REGRESSION_TESTED; no certified outputs affected.
- **CORR-MK2-003 (BLOCKER)** — Matching key treated as unique document identity. Correction: Separate artifact occurrence identity, nonunique key and side-specific duplicate grouping; retain all ingestion events. Regression: REG-IDENTITY-001. Status: DOCUMENTED_NOT_REGRESSION_TESTED; no certified outputs affected.
- **CORR-MK2-004 (BLOCKER)** — Undefined key canonicalization and agency collision. Correction: Exact declared nonempty lexical tokens, explicit scheme authority, no guessing or padding; mismatch not proof of different event. Regression: REG-KEY-001. Status: DOCUMENTED_NOT_REGRESSION_TESTED; no certified outputs affected.
- **CORR-MK2-005 (BLOCKER)** — Same QName can denote different amount semantics. Correction: Path-qualified amount kind, exact element currency, no implicit currency or cross-kind comparisons. Regression: REG-MONEY-001. Status: DOCUMENTED_NOT_REGRESSION_TESTED; no certified outputs affected.
- **CORR-MK2-006 (IMPROVEMENT)** — Scale and lexical rules underspecified. Correction: Exact coefficient times 10^-scale; preserve lexical scale; bounded subset, no exponent; no floating point. Regression: REG-DECIMAL-001. Status: DOCUMENTED_NOT_REGRESSION_TESTED; no certified outputs affected.
- **CORR-MK2-007 (IMPROVEMENT)** — Optional parent/empty test suite can produce vacuous PASS. Correction: Separate applicability from verdict; indexed locators; no applicable checks yields NO_APPLICABLE_CHECKS, not PASS. Regression: REG-APPLICABILITY-001. Status: DOCUMENTED_NOT_REGRESSION_TESTED; no certified outputs affected.
- **CORR-MK2-008 (IMPROVEMENT)** — Dangling entities and loss of failed findings in aggregation. Correction: Typed graph, fact/assertion separation and full outcome vector; FAIL retained even with other abstentions. Regression: REG-GRAPH-001. Status: DOCUMENTED_NOT_REGRESSION_TESTED; no certified outputs affected.

## Acceptance audit — 2026-12-15
- **CORR-MK2-009 (BLOCKER)** — Count-based aggregate can confuse duplicate with missing coverage. Explicit expected rule/subject ID set and exactly one well-formed finding per ID. REG-GRAPH-001; reference-model cases matched; runtime and independent closure open.
- **CORR-MK2-010 (BLOCKER)** — Public definitions linked to tenant observations may expose private reverse edges. Separate public metadata source artifacts/observations; directed private-to-public references only. REG-TENANT-001; reference-model cases matched; runtime and independent closure open.
- **CORR-MK2-011 (IMPROVEMENT)** — Repeated XML locator index not sufficient subject identity; PRESENT may be unvalidated. Explicit subject alignment and valid parse eligibility; fail closed for inconsistent input. REG-MONEY-001; reference-model cases matched; runtime and independent closure open.

## Independent re-review reconciliation
- **CORR-MK2-012** — Exact Unicode token boundaries clarified and tested against format/whitespace/surrogates; no normalization.
- **CORR-MK2-013** — Conflict vs incompatibility precedence explicit; tested in supplemental model.
- **CORR-MK2-014** — Empty expected configuration is incomplete; versioned subject/context keys required; fail and coverage reported separately. Supplemental model probes pass. No independent acceptance or production verification.

## PRE-D technical acceptance preparation
- Stale accountant references in proposed subset corrected per scope decision. Explicit root/version and parent resolution, admission vs findings, selected type overrides and reason codes proposed in PRE-D-SEMANTICS-V1.json. Not independently accepted or regression tested.

## MK2-D operational corrections
Six observed prototype defects corrected in v0.1.1: omitted pair, unknown pair keys, undetermined subject, boolean/stale revision, malformed finding and unhashable expected tuple. Pinned seal, strict JSON and new regression checks. See MK2-D-OPERATIONAL-001. Research only.
