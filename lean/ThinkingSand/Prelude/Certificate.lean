import ThinkingSand.Prelude.Core
/-!
`ThinkingSand.Prelude.Certificate` — the certificate vocabulary: a claim we can
check *without* trusting the tool that produced it. A leaf of a proof is then
`(checker asserted correct) applied to (tool ran and returned true)`.
-/
namespace ThinkingSand

/-- A CNF in DIMACS shape: clauses of literals (`Int`; sign = polarity, |·| = var). -/
abbrev Clause := List Int
abbrev CNF := List Clause
abbrev Assign := Nat → Bool

def litHolds (a : Assign) (l : Int) : Bool :=
  if l < 0 then ! a l.natAbs else a l.natAbs
def clauseHolds (a : Assign) (c : Clause) : Bool := c.any (litHolds a)
def cnfHolds (a : Assign) (φ : CNF) : Bool := φ.all (clauseHolds a)

/-- `φ` is unsatisfiable. -/
def Unsat (φ : CNF) : Prop := ∀ a, cnfHolds a φ = false

/-- A refutation trace (DRAT/LRAT); grammar pinned, checker below. -/
axiom Refutation : Type
/-- An independent proof checker (drat-trim / lrat-check). -/
axiom checkRefutation : CNF → Refutation → Bool
/-- The checker is asserted correct: a `true` verdict entails unsatisfiability.
    (This is the one trusted line behind every SAT-shaped leaf.) -/
axiom checkRefutation_sound : ∀ φ π, checkRefutation φ π = true → Unsat φ
