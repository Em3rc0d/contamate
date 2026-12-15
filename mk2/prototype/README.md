# ContaMate MK2-D experimental technical prototype v0.1.1

**Synthetic data only; NOT_CERTIFIED.** This directory is separate from src/contamate. Five checks: Invoice ID, IssueDate, LegalMonetaryTotal, PayableAmount direct occurrences; exact payable comparison for an explicitly mapped synthetic pair. A PASS is only a result of selected checks, not full UBL or accounting compliance.

## Run (Python 3.10+ candidate; actually tested on Windows 3.14.2)

```powershell
cd mk2/prototype
py -3 engine.py demo.json --tenant SYN-T --context SYN-C
py -3 fixture_oracle.py
py -3 verify.py
```

Linux/macOS: use python3 instead of py -3 (not tested). No pip install required. fixture_oracle regenerates evaluation.json and evaluation-seal.json from coordinator-authored fixtures; verify.py verifies seal, runs prototype and source mutants in temporary directory. Expected canonical evaluation SHA-256: 73c15bd06f51857b297c22ca5ba796b31c91882033a2842390881ab592dd4742. Demo should return aggregate FAIL, coverage_complete true, exact difference coefficient 1 scale 3. CLI exit 0 means the report was produced, not the checks passed.

## Limits

No automatic matching: at most two inline UTF-8 synthetic docs with distinct sides and explicit subject mapping. Synthetic flag/tenant/context are caller assertions; not authentication or detection of real data. Do not submit real records. No files read from manifest paths; only explicit CLI manifest file. No network, DB, product integration, or actual SUNAT validation. Input source pin is declared, not proof of document authenticity or whole-schema conformance. Partial parser/resource defenses; OS limits, full report caps, full lexical/security/tenant validation, independent acceptance and stronger proof-to-runtime correspondence remain open. No third-party source archive distributed. No new license grant. Public fixtures are not independent Gold. See run-receipt.json, demo-result.json and the gate decision.

## Operational hardening v0.1.1
Two documents require explicit pair; reject unknown pair keys. Invalid expected tuples and findings cannot produce PASS; strict JSON CLI. The original seal is pinned in verify.py. Run `py -3 verify_operational.py` after `fixture_oracle.py` and `verify.py` (without -O). 45 sealed + 31 adversarial + 7 operational checks, 13 source mutants detected. Historical demo-result.json is v0.1.0; demo-result-v011.json is current. No product changes.

## Local graphical demo (UI v0.1.0)
On Windows with Python/Tkinter installed, open `Abrir-ContaMate.pyw` (file association permitting), or `py -3 demo_ui.py`. The GUI generates only synthetic XML and delegates all verdicts to engine v0.1.1. Eight presets, editable amounts/currencies/structural faults, single or pair mode, coverage, exact delta, selected evidence, generated XML and JSON export. Changes invalidate stale reports. No external dependencies. Run `py -3 verify_ui.py` in an interactive Windows session; 37/37 widget/geometry checks passed. Manual visual/user acceptance remains open; no production or real records. See MK2-D-LOCAL-DEMO-001.

## Reproducible synthetic cases (UI v0.1.1)
Guardar caso reproducible exports JSON containing synthetic parameters, generated XML/manifest, engine report, rule references, runtime fingerprint and payload SHA-256. Abrir caso guardado accepts only this format, regenerates synthetic XML, checks integrity and runtime, reruns engine and compares results. A hash is not a signature. Original plain report exports are not bundles. No real XML upload. Run `py -3 verify_ui.py` and `py -3 verify_bundle.py`: 37/37 and 21/21 on Windows. Engine unchanged. Manual acceptance open.

## Opt-in technical expansion profile v0.2.0
Run `py -3 expansion.py expansion-demo-complete.json --tenant SYN-T --context SYN-C` for 16 document checks, or with `demo.json` for 33 configured checks across a pair. This separate profile preserves engine.py and the original GUI/bundle compatibility. Twelve additional direct QName cardinalities in the pinned expansion_catalog.json. `py -3 verify_expansion.py` runs 106 coordinator-authored checks and seven source mutants. `verify_expansion_sources.py` optionally rechecks the private pinned OASIS archive at the previously recorded Windows research path; original bytes not bundled. No UBL/SUNAT compliance, nested line content or accounting inference. Source references and limits included in findings.

## Nested profile v0.3.0
`py -3 nested.py nested-demo.json --tenant SYN-T --context SYN-C --sum-lines` evaluates the opt-in nested profile and explicit local sum. 26 distinct checks available, 25 without sum; actual findings depend on occurrences. Demo 31/31 findings, PASS, line sum 3, header 3, delta 0. `py -3 verify_nested.py` runs 84 checks and eight source mutants. `verify_nested_sources.py` rechecks private archive (13 declarations and six type links). No whole-schema, accounting or tax validation. Existing engine/UI unchanged; no new Lean proof or independent Gold.

## Unified synthetic laboratory v0.1.0
Open `Abrir-Laboratorio.pyw` on Windows (Python/Tk file association), or `py -3 lab_ui.py`. Select basic, expanded or nested profile and explicitly enable local line sum. Edit up to 32 lines per synthetic document, select controlled faults, filter findings, inspect sources and export/reopen same-runtime bundles. Legacy `Abrir-ContaMate.pyw` and its prior bundle format remain unchanged. `py -3 verify_lab.py` passed 45/45, and previous 331 checks and 28 mutants were replayed successfully on Windows. No actual documents or normative validation. Manual acceptance open.
