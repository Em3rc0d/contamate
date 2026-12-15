import FormalModel
set_option warningAsError true
open ContaMateResearch
example : (1 : Int) = 10 := by decide
example : localPass Presence.absent Presence.absent true true true true = true := by decide
example : aggregate false true false true false = Result.pass := by decide
example : aggregate true false false false true = Result.incomplete := by decide
example : Path (Scope.tenant 1) (Scope.tenant 2) := by
  apply Path.step (y := Scope.tenant 2)
  · change (1 : Nat) = 2
    decide
  · exact Path.refl _
example : Path Scope.publicNode (Scope.tenant 1) := by
  apply Path.step (y := Scope.tenant 1)
  · change False
    decide
  · exact Path.refl _
