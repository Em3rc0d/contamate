import Std
set_option warningAsError true
namespace ContaMateResearch

-- Formal integer model, not accounting or parser semantics.
def aligned (c : Int) (s k : Nat) : Int := c * (10 : Int) ^ (k - s)

theorem aligned_zero_iff (a b : Int) : a - b = 0 ↔ a = b := by omega
theorem aligned_positive_iff (a b : Int) : 0 < a - b ↔ b < a := by omega
theorem aligned_negative_iff (a b : Int) : a - b < 0 ↔ a < b := by omega
theorem aligned_scale_step (a b : Int) :
    10 * a - 10 * b = 10 * (a - b) := by omega

inductive Presence where
  | present | absent | ambiguous | invalid | unsupported
  deriving DecidableEq

-- Validity, compatibility and coverage are modeled booleans, not runtime validation.
def localPass (a b : Presence) (valid alignedSubject compatible equal : Bool) : Bool :=
  decide (a = .present) && decide (b = .present) && valid && alignedSubject && compatible && equal

theorem localPass_guard (a b : Presence) (v s c e : Bool)
    (h : localPass a b v s c e = true) :
    a = .present ∧ b = .present ∧ v = true ∧ s = true ∧ c = true ∧ e = true := by
  cases a <;> cases b <;> cases v <;> cases s <;> cases c <;> cases e <;> simp_all [localPass]

inductive Result where
  | pass | fail | incomplete | noApplicable
  deriving DecidableEq

def aggregate (config coverage applicable allPass hasFail : Bool) : Result :=
  if config && hasFail then .fail
  else if !config || !coverage then .incomplete
  else if !applicable && allPass then .noApplicable
  else if applicable && allPass then .pass
  else .incomplete

theorem aggregate_pass_guard (v c a p f : Bool)
    (h : aggregate v c a p f = .pass) :
    v = true ∧ c = true ∧ a = true ∧ p = true ∧ f = false := by
  cases v <;> cases c <;> cases a <;> cases p <;> cases f <;> simp_all [aggregate]

theorem aggregate_preserves_fail (c a p : Bool) :
    aggregate true c a p true = .fail := rfl

theorem invalid_config_not_pass (c a p f : Bool) :
    aggregate false c a p f ≠ .pass := by
  simp [aggregate]

inductive Scope where
  | publicNode
  | tenant (id : Nat)

def Allowed : Scope → Scope → Prop
  | .publicNode, .publicNode => True
  | .tenant _, .publicNode => True
  | .tenant a, .tenant b => a = b
  | .publicNode, .tenant _ => False

theorem allowed_refl (x : Scope) : Allowed x x := by
  cases x <;> simp [Allowed]

theorem allowed_trans (x y z : Scope) (h : Allowed x y) (j : Allowed y z) :
    Allowed x z := by
  cases x <;> cases y <;> cases z <;> simp_all [Allowed]

inductive Path : Scope → Scope → Prop where
  | refl (x : Scope) : Path x x
  | step {x y z : Scope} : Allowed x y → Path y z → Path x z

theorem path_allowed {x y : Scope} (p : Path x y) : Allowed x y := by
  induction p with
  | refl x => exact allowed_refl x
  | step h _ ih => exact allowed_trans _ _ _ h ih

theorem no_cross_tenant {a b : Nat} (h : a ≠ b) :
    ¬ Path (.tenant a) (.tenant b) := by
  intro p
  exact h (path_allowed p)

theorem no_public_private {a : Nat} :
    ¬ Path .publicNode (.tenant a) := by
  intro p
  exact path_allowed p

-- Equality of an explicitly supplied key only.
def SameKey {K : Type} (a b : K) : Prop := a = b
theorem same_key_refl {K : Type} (a : K) : SameKey a a := rfl
theorem same_key_symm {K : Type} (a b : K) (h : SameKey a b) :
    SameKey b a := h.symm
theorem same_key_trans {K : Type} (a b c : K) (h : SameKey a b) (j : SameKey b c) :
    SameKey a c := h.trans j

#print axioms aligned_zero_iff
#print axioms aligned_positive_iff
#print axioms aligned_negative_iff
#print axioms aligned_scale_step
#print axioms localPass_guard
#print axioms aggregate_pass_guard
#print axioms aggregate_preserves_fail
#print axioms invalid_config_not_pass
#print axioms allowed_refl
#print axioms allowed_trans
#print axioms path_allowed
#print axioms no_cross_tenant
#print axioms no_public_private
#print axioms same_key_refl
#print axioms same_key_symm
#print axioms same_key_trans
end ContaMateResearch
