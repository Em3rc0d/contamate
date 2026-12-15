import Consolidated
open ContaMateResearch ContaMateResearch.Consolidated

def keyA : CheckKey := ⟨1, 2, 1, 1⟩
def keyB : CheckKey := ⟨2, 2, 1, 1⟩
def keyStale : CheckKey := ⟨1, 1, 1, 1⟩
def keyWrongSubject : CheckKey := ⟨1, 2, 2, 1⟩
def keyWrongContext : CheckKey := ⟨1, 2, 1, 2⟩
def keys : List (List CheckKey) := [[], [keyA], [keyA,keyB], [keyA,keyA]]
def outcomes : List Outcome := [.pass,.fail,.unknown,.unsupported,.review,.notApplicable,.undetermined,.malformed]
def findings : List Finding :=
  [keyA,keyB,keyStale,keyWrongSubject,keyWrongContext].flatMap (fun k => outcomes.map (fun o => ⟨k,o⟩))
def code (r : Result) : String :=
  match r with
  | .pass => "PASS"
  | .fail => "FAIL"
  | .incomplete => "INCOMPLETE"
  | .noApplicable => "NO_APPLICABLE_CHECKS"
def main : IO Unit := do
  let values : List (Int × Nat) := (List.range 21).flatMap (fun i => (List.range 4).map (fun s => (Int.ofNat i - 10,s)))
  let n : Int := 10^38 - 1
  let boundary : List (Int × Nat) := [(0,0),(0,18),(1,0),(10^18,18),(n,0),(-n,0),(n,18),(-n,18)]
  for (a,s) in values do
    for (b,t) in values do
      let k := max s t
      IO.println s!"D,{a},{s},{b},{t},{diff a b s t k}"
  for (a,s) in boundary do
    for (b,t) in boundary do
      let k := max s t
      IO.println s!"D,{a},{s},{b},{t},{diff a b s t k}"
  let vectors : List (List Finding) := [[]] ++ findings.map (fun f => [f]) ++ findings.flatMap (fun f => findings.map (fun g => [f,g]))
  for i in List.range keys.length do
    for j in List.range vectors.length do
      let ks := keys[i]!
      let fs := vectors[j]!
      IO.println s!"A,{i},{j},{code (evaluate ks fs)},{covered ks fs}"
