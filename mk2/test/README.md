# Certification gates (prospective)

G0: source bytes/rights/locators/version/applicability closed for each rule; G1: independent review plus professional signoff for normative semantics; G2: typed rule schema and frozen gold corpus; G3: zero wrong in-scope monetary results and zero unsupported PASS in frozen tests, all critical mutations killed, no unresolved external validator disagreements for comparable checks; G4: formal proof audit if Lean selected, no prohibited shortcuts and runtime/proof parity; G5: reproducibility in clean environment with no skipped required checks, docs-to-artifact parity; G6: data isolation/offline operation, integration security and MK1 runtime tests; G7: supervised pilot and separate commercial decision. These are proposed thresholds for a bounded test set, not evidence of universal correctness. Every gate OPEN. Report missing/blocked/skipped separately from PASS. No tests executed in A0.

## C research probes
MK2-C-FINITE-RESULTS.json records discovery-only finite mathematical checks. These do not close any certification gate; no held-out gold labels or runtime validation.

## Bounded-domain research
bounded_probe.py is discovery-only; isolated mutant witnesses are not production mutation coverage. ProofSketch.lean is UNCOMPILED.

## Formal validation
Use pinned portable Lean 4.24.0, compile `lean -DwarningAsError=true -o FormalModel.olean FormalModel.lean` in isolated research directory; set LEAN_PATH to that directory for positive/negative imports. `MutationWitnesses.lean` must succeed, `negative/FalseClaims.lean` must fail with six false-proposition diagnostics. Negative fixture must not be included in successful build. No CI enabled. See MK2-C-FORMAL-VALIDATION.json.

## Consolidation
In isolated portable research directory, compile FormalModel.lean then Consolidated.lean with `-DwarningAsError=true -o <module>.olean`; set LEAN_PATH to directory. Run `py -3 consolidation_parity.py` with Parity.lean and the pinned portable compiler layout. Receipt: MK2-C-CONSOLIDATION.json. Research parity only.
