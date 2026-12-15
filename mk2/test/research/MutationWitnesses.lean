import FormalModel
set_option warningAsError true
open ContaMateResearch
example : aligned 1 0 1 = aligned 10 1 1 := by decide
example : localPass Presence.absent Presence.absent true true true true = false := by decide
example : aggregate false true false true false = Result.incomplete := by decide
example : aggregate true false false false true = Result.fail := by decide
example : ¬ Path (Scope.tenant 1) (Scope.tenant 2) := no_cross_tenant (by decide)
example : ¬ Path Scope.publicNode (Scope.tenant 1) := no_public_private
