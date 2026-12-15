# Certification gates (prospective)

G0: source bytes/rights/locators/version/applicability closed for each rule; G1: independent review plus professional signoff for normative semantics; G2: typed rule schema and frozen gold corpus; G3: zero wrong in-scope monetary results and zero unsupported PASS in frozen tests, all critical mutations killed, no unresolved external validator disagreements for comparable checks; G4: formal proof audit if Lean selected, no prohibited shortcuts and runtime/proof parity; G5: reproducibility in clean environment with no skipped required checks, docs-to-artifact parity; G6: data isolation/offline operation, integration security and MK1 runtime tests; G7: supervised pilot and separate commercial decision. These are proposed thresholds for a bounded test set, not evidence of universal correctness. Every gate OPEN. Report missing/blocked/skipped separately from PASS. No tests executed in A0.

## C research probes
MK2-C-FINITE-RESULTS.json records discovery-only finite mathematical checks. These do not close any certification gate; no held-out gold labels or runtime validation.

## Bounded-domain research
bounded_probe.py is discovery-only; isolated mutant witnesses are not production mutation coverage. ProofSketch.lean is UNCOMPILED.
