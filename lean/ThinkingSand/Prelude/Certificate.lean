import ThinkingSand.Prelude.Graph
/-!
`ThinkingSand.Prelude.Certificate` — the full description of an equivalence
certificate: a **refutation of the miter of two concrete netlists**, checked
outside the tool that produced it.

Two trusted lines only, both precise: the proof `checkRefutation` is sound
(`checkRefutation_sound`), and the miter faithfully encodes equivalence
(`miterCNF_sound`). Everything a `PassCert` needs is then derivable.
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

/-- A DRAT refutation: the clause-addition/deletion trace a SAT solver emits and
    `drat-trim` / `lrat-check` replays. -/
inductive DratStep
  | add (c : Clause)
  | del (c : Clause)
abbrev Refutation := List DratStep

/-- The independent proof checker (drat-trim / lrat-check). -/
axiom checkRefutation : CNF → Refutation → Bool
/-- The checker is asserted correct: a `true` verdict entails unsatisfiability. -/
axiom checkRefutation_sound : ∀ φ π, checkRefutation φ π = true → Unsat φ

/-- The **miter** of two netlists under a library: the Tseitin CNF of "`A` and `B`,
    on shared inputs and current state, differ on some output or next-state bit".
    A construction (`abc miter -c; strash; write_cnf`); pinned by type here. -/
axiom miterCNF {nIn nState nOut : Nat} :
    Lib → Netlist nIn nState nOut → Netlist nIn nState nOut → CNF
/-- The miter faithfully encodes equivalence: an UNSAT miter means the two netlists
    denote the *same* machine. (Tseitin-encoding soundness; polarity
    falsification-tested — see `cec/trail-cec.sh`.) -/
axiom miterCNF_sound {nIn nState nOut : Nat} (lib : Lib) (A B : Netlist nIn nState nOut) :
    Unsat (miterCNF lib A B) → MealyEq (denote lib A) (denote lib B)
