# Mathematical model — research draft

## MATH-001 — L2
For c1,c2 ∈ Z, s1,s2 ∈ N, k=max(s1,s2), exact values are equal iff D=c1*10^(k-s1)-c2*10^(k-s2)=0.

Argument: Since 10^k > 0, multiply the difference V1−V2 by 10^k; the result is D. Multiplication by a nonzero rational preserves and reflects zero.

Premises: Both amounts are eligible for comparison; mathematical scales nonnegative.. Negative mutation: Replace aligned coefficients with raw coefficients; (1,0) and (10,1) then compare unequal.. Status: ANALYTICAL_ARGUMENT_NOT_MACHINE_CHECKED.

## MATH-002 — L2
sign(D)=sign(V1−V2) for the same common scale.

Argument: D=10^k*(V1−V2), and the multiplier is positive.

Premises: MATH-001 domain. Negative mutation: Reverse subtraction; 2−1 changes sign.. Status: ANALYTICAL_ARGUMENT_NOT_MACHINE_CHECKED.

## MATH-003 — L2
Increasing the common scale by one multiplies D by 10 and leaves equality and sign unchanged.

Argument: Distributivity and power addition give D(k+1)=10D(k); 10 is positive.

Premises: k≥both input scales. Negative mutation: Increase only one aligned coefficient's scale; equal amounts can differ.. Status: ANALYTICAL_ARGUMENT_NOT_MACHINE_CHECKED.

## MATH-004 — L1/L2
A local monetary PASS implies both observation states PRESENT plus every parsing, alignment, kind, currency and context eligibility condition, and exact equality.

Argument: By specification, only the eligible branch may evaluate equality and return PASS; all earlier guard branches return non-PASS. The finite probe checks only the two-state presence implication, not the whole evaluator.

Premises: Total guard policy, no bypass, validated PRESENT. Negative mutation: Treat ABSENT as numeric zero; two missing amounts incorrectly pass.. Status: CONDITIONAL_DESIGN_ARGUMENT_NOT_MACHINE_CHECKED.

## MATH-005 — L1
Aggregate PASS implies nonempty valid expected configuration, complete unique revision/subject/context coverage, at least one applicable finding and all applicable findings PASS.

Argument: Define PASS as conjunction of those conditions and absence of unresolved/malformed findings. Empty set, missing coverage or abstention makes at least one conjunct false. The finite vector probe omits malformed tuple identity cases; separate obligations remain.

Premises: V1.2 expected configuration, applicability and coverage semantics. Negative mutation: Use all([])=true without nonempty/config guard.. Status: CONDITIONAL_DESIGN_ARGUMENT_NOT_MACHINE_CHECKED.

## MATH-006 — L1
With a valid expected configuration, an applicable FAIL belonging to it implies aggregate FAIL, independently of other abstentions; coverage reported separately.

Argument: The configured FAIL branch precedes incompleteness and PASS. This is a consequence of the declared policy, not a runtime guarantee.

Premises: Valid configured tuple and well-formed applicable FAIL. Negative mutation: Prioritize UNKNOWN over an existing FAIL and conceal failure.. Status: CONDITIONAL_DESIGN_ARGUMENT_NOT_MACHINE_CHECKED.

## MATH-007 — L1
Under the directed tenant-scope graph policy, a path starting in private tenant A cannot reach a private node belonging to B≠A.

Argument: Induction on path length: private-to-private permitted edges preserve tenant. Private-to-public may leave private subgraph, but public-to-private edges are forbidden, so no subsequent private node can be reached. Assumes all traversals enforce typed directed edges, including no implicit reverse indexes.

Premises: All edges satisfy policy; No public reverse exposure or alternate access channel. Negative mutation: Permit public assertion→private Finding reverse edge.. Status: CONDITIONAL_DESIGN_ARGUMENT_NOT_MACHINE_CHECKED.

## MATH-008 — L1
Grouping exact occurrence identities within tenant, side and context defines an equivalence relation; it does not establish identity of a real business event.

Argument: Equality of the full tuple is reflexive, symmetric and transitive. No implication to an external business event follows without a separately justified relation.

Premises: Stable versioned locator; Exact tuple equality; Separate ingestion events. Negative mutation: Remove tenant or context from grouping key; merge distinct scopes.. Status: ANALYTICAL_ARGUMENT_NOT_MACHINE_CHECKED.

No machine-checked proof or production arithmetic policy. See JSON for obligations.
