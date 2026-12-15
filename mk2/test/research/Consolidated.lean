import FormalModel
set_option warningAsError true
namespace ContaMateResearch.Consolidated

def diff (a b : Int) (s t k : Nat) : Int := aligned a s k - aligned b t k
def cross (a b : Int) (s t : Nat) : Int := a * (10 : Int)^t - b * (10 : Int)^s

theorem align_denominator (c : Int) (s k : Nat) (h : s ≤ k) :
    aligned c s k * (10 : Int)^s = c * (10 : Int)^k := by
  unfold aligned
  rw [Int.mul_assoc, ← Int.pow_add]
  have he : k-s+s=k := by omega
  rw [he]

theorem scale_bridge (a b : Int) (s t k : Nat) (hs : s ≤ k) (ht : t ≤ k) :
    diff a b s t k * (10 : Int)^(s+t) = cross a b s t * (10 : Int)^k := by
  unfold diff cross
  rw [Int.sub_mul, Int.sub_mul, Int.pow_add]
  calc
    _ = (aligned a s k * (10 : Int)^s) * (10 : Int)^t -
        (aligned b t k * (10 : Int)^t) * (10 : Int)^s := by ac_rfl
    _ = _ := by
      rw [align_denominator a s k hs, align_denominator b t k ht]
      ac_rfl

theorem decimal_equality (a b : Int) (s t k : Nat) (hs : s ≤ k) (ht : t ≤ k) :
    diff a b s t k = 0 ↔ cross a b s t = 0 := by
  have p : (10 : Int)^(s+t) ≠ 0 := by
    have h : 0 < (10 : Int)^(s+t) := Int.pow_pos (by decide)
    omega
  have q : (10 : Int)^k ≠ 0 := by
    have h : 0 < (10 : Int)^k := Int.pow_pos (by decide)
    omega
  calc
    diff a b s t k = 0 ↔ diff a b s t k * (10 : Int)^(s+t) = 0 := by simp [Int.mul_eq_zero, p]
    _ ↔ cross a b s t * (10 : Int)^k = 0 := by rw [scale_bridge a b s t k hs ht]
    _ ↔ cross a b s t = 0 := by simp [Int.mul_eq_zero, q]

theorem decimal_positive (a b : Int) (s t k : Nat) (hs : s ≤ k) (ht : t ≤ k) :
    0 < diff a b s t k ↔ 0 < cross a b s t := by
  have p : 0 < (10 : Int)^(s+t) := Int.pow_pos (by decide)
  have q : 0 < (10 : Int)^k := Int.pow_pos (by decide)
  calc
    0 < diff a b s t k ↔ 0 < diff a b s t k * (10 : Int)^(s+t) := by
      simpa using (Int.mul_lt_mul_right (b := 0) (c := diff a b s t k) p).symm
    _ ↔ 0 < cross a b s t * (10 : Int)^k := by rw [scale_bridge a b s t k hs ht]
    _ ↔ 0 < cross a b s t := by
      simpa using Int.mul_lt_mul_right (b := 0) (c := cross a b s t) q

theorem decimal_negative (a b : Int) (s t k : Nat) (hs : s ≤ k) (ht : t ≤ k) :
    diff a b s t k < 0 ↔ cross a b s t < 0 := by
  have p : 0 < (10 : Int)^(s+t) := Int.pow_pos (by decide)
  have q : 0 < (10 : Int)^k := Int.pow_pos (by decide)
  calc
    diff a b s t k < 0 ↔ diff a b s t k * (10 : Int)^(s+t) < 0 := by
      simpa using (Int.mul_lt_mul_right (b := diff a b s t k) (c := 0) p).symm
    _ ↔ cross a b s t * (10 : Int)^k < 0 := by rw [scale_bridge a b s t k hs ht]
    _ ↔ cross a b s t < 0 := by
      simpa using Int.mul_lt_mul_right (b := cross a b s t) (c := 0) q

theorem align_next (c : Int) (s k : Nat) (h : s ≤ k) :
    aligned c s (k+1) = 10 * aligned c s k := by
  unfold aligned
  have he : k+1-s=k-s+1 := by omega
  rw [he, Int.pow_succ]
  ac_rfl

theorem diff_next (a b : Int) (s t k : Nat) (hs : s ≤ k) (ht : t ≤ k) :
    diff a b s t (k+1) = 10 * diff a b s t k := by
  unfold diff
  rw [align_next a s k hs, align_next b t k ht]
  exact aligned_scale_step _ _

-- Versioned identifiers are typed synthetic natural numbers. Decoding/lexical validation is outside this model.
structure CheckKey where
  assertion : Nat
  revision : Nat
  subject : Nat
  context : Nat
  deriving DecidableEq, BEq, Repr

inductive Outcome where
  | pass | fail | unknown | unsupported | review | notApplicable | undetermined | malformed
  deriving DecidableEq, BEq, Repr

structure Finding where
  key : CheckKey
  outcome : Outcome
  deriving Repr

def validConfig (keys : List CheckKey) : Bool :=
  !keys.isEmpty && keys.all (fun k => keys.count k == 1)

def validFinding (f : Finding) : Bool := f.outcome != .malformed
def relevant (keys : List CheckKey) (f : Finding) : Bool :=
  keys.contains f.key && validFinding f

def covered (keys : List CheckKey) (fs : List Finding) : Bool :=
  validConfig keys && fs.all (relevant keys) &&
    keys.all (fun k => (fs.filter (fun f => f.key == k)).length == 1)

def hasFailure (keys : List CheckKey) (fs : List Finding) : Bool :=
  fs.any (fun f => relevant keys f && f.outcome == .fail)

def hasApplicable (fs : List Finding) : Bool :=
  fs.any (fun f => f.outcome == .pass || f.outcome == .fail ||
    f.outcome == .unknown || f.outcome == .unsupported || f.outcome == .review)

def allResolvedPass (fs : List Finding) : Bool :=
  fs.all (fun f => f.outcome == .pass || f.outcome == .notApplicable)

def evaluate (keys : List CheckKey) (fs : List Finding) : Result :=
  aggregate (validConfig keys) (covered keys fs) (hasApplicable fs) (allResolvedPass fs) (hasFailure keys fs)

theorem evaluation_pass_guards (keys : List CheckKey) (fs : List Finding)
    (h : evaluate keys fs = .pass) :
    validConfig keys = true ∧ covered keys fs = true ∧ hasApplicable fs = true ∧ allResolvedPass fs = true ∧ hasFailure keys fs = false :=
  aggregate_pass_guard _ _ _ _ _ h

theorem evaluation_preserves_failure (keys : List CheckKey) (fs : List Finding)
    (h : validConfig keys = true) (f : hasFailure keys fs = true) :
    evaluate keys fs = .fail := by
  unfold evaluate
  rw [h, f]
  exact aggregate_preserves_fail _ _ _

theorem empty_config_incomplete (fs : List Finding) :
    evaluate [] fs = .incomplete := by
  simp [evaluate, validConfig, aggregate]

theorem coverage_each_once (keys : List CheckKey) (fs : List Finding)
    (h : covered keys fs = true) (k : CheckKey) (hk : k ∈ keys) :
    (fs.filter (fun f => f.key == k)).length = 1 := by
  have hall : keys.all (fun k => (fs.filter (fun f => f.key == k)).length == 1) = true := by
    unfold covered at h
    simp only [Bool.and_eq_true] at h
    exact h.2
  have hh := List.all_eq_true.mp hall k hk
  simpa using hh

#print axioms align_denominator
#print axioms scale_bridge
#print axioms decimal_equality
#print axioms decimal_positive
#print axioms decimal_negative
#print axioms align_next
#print axioms diff_next
#print axioms evaluation_pass_guards
#print axioms evaluation_preserves_failure
#print axioms empty_config_incomplete
#print axioms coverage_each_once
end ContaMateResearch.Consolidated
