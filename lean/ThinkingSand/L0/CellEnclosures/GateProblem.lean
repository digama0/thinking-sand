import ThinkingSand.L0.CellEnclosures.Basic
import ThinkingSand.L0.DigitalAbstraction.Basic
/-!
# L0/03 (companion) — the per-gate enclosure problem: what we feed the solver

Suppose a validated DAE solver that returns reachable-set enclosures. This file
pins down its **input** and the theorem it certifies, one gate at a time — the
concrete form of L0's centre of gravity.

The picture (L0/03, L0/05): the inputs perform *any* admissible **dance** inside
their digital enclosure — the regime classes, with bounded slew — while the cell
simultaneously receives bounded **mechanical stress** (V9), bounded **exogenous EM
forcing** (V10), and bounded **neighbour coupling** (the crosstalk / Miller budget,
discharged nonlocally by L1's screening). The solver must show that *every* solution
of the cell's field equations makes the output perform the corresponding dance: it
stays in the right output class and its delay and slew land in the certified arc.
Proved per cell (×~400) and composed by L0/04, this is the bulk of the proof that a
concrete field refines the contract.
-/
namespace ThinkingSand.L0.CellEnclosures
open ThinkingSand.L0.DigitalAbstraction

/-- Time, and a node-voltage waveform over it. `Real` is the external analysis object. -/
abbrev Time := Real
abbrev Signal := Time → Real

/-- A signal whose value stays within an interval at *every* instant — the shape of
    every bounded input below (the disturbance forcings). -/
def Signal.within (i : Interval) (v : Signal) : Prop := ∀ t, i.mem (v t)

/-- The digital bands: the valid-0 ceiling and valid-1 floor, set by the noise
    margins (L0/05). External. -/
axiom bandLo : Real
axiom bandHi : Real

/-- Regime classes on a wire — the "digital enclosure" of a value (L0/05). -/
def held1 : Signal → Prop := fun v => ∀ t, bandHi ≤ v t
def held0 : Signal → Prop := fun v => ∀ t, v t ≤ bandLo
/-- A signal held at a Boolean value. -/
def held : Bool → (Signal → Prop)
  | true  => held1
  | false => held0

/-- The joint **input dance**: a predicate on the whole input tuple — the regime
    classes together with their slew bounds (a "transition" class is one such
    predicate). Kept as a predicate so joint constraints (relative arrival, common
    load) are expressible, not only per-pin ones. -/
abbrev Inputs := List Signal
abbrev InputClass := Inputs → Prop

/-- **The solver's input, per gate.** Everything a validated enclosure integration
    needs: which cell, the admissible input dance, the output load range, and the
    three disturbance budgets it must tolerate — the localised V9/V10 coordinates
    plus the neighbour-coupling share of L0/05's disturbance budget. -/
structure GateProblem where
  cell      : Cell
  inClass   : InputClass    -- the input dance: regime classes + slew (L0/05)
  load      : Interval      -- output capacitive load range
  stressBnd : Interval      -- V9: mechanical stress stays here
  forceBnd  : Interval      -- V10: exogenous EM forcing stays here
  neighBnd  : Interval      -- neighbour coupling / crosstalk budget (L1 screening)

/-- **An admissible scenario**: one concrete choice of the input dance and the three
    disturbance signals, each provably within the problem's bounds. The solver
    quantifies over *all* scenarios. -/
structure Scenario (prob : GateProblem) where
  inputs      : Inputs
  stress      : Signal
  forcing     : Signal
  neighbor    : Signal
  inputs_ok   : prob.inClass inputs
  stress_ok   : stress.within prob.stressBnd
  forcing_ok  : forcing.within prob.forceBnd
  neighbor_ok : neighbor.within prob.neighBnd

/-- `out` is an output trajectory of the cell's field equations under this scenario —
    a solution of the device DAE (existence: Gajewski–Gröger; uniqueness may fail, so
    the theorem quantifies over *all* solutions, L0/00). External — this is the
    physics the solver integrates. -/
axiom IsSolution : (prob : GateProblem) → Scenario prob → Signal → Prop

/-- The 50 %-crossing delay and the output slew of a trajectory — the two numbers a
    Liberty arc records. External. -/
axiom delayOf : Signal → Real
axiom slewOf  : Signal → Real

/-- **What the solver returns for a gate**: the interval arc (timing + slew) and the
    output regime class the trajectory is guaranteed to stay in. -/
structure GateEnclosure where
  arc      : Arc
  outClass : Signal → Prop

/-- A validated DAE-reachability solver, supposed to exist (L0/03 Open Problem 1). -/
axiom solve : (prob : GateProblem) → GateEnclosure

/-- **The per-gate enclosure theorem — the bulk of the L0 proof.** For every
    admissible scenario (input dance + bounded stress, forcing, and neighbour
    coupling) and every solution of the cell's DAE, the output does the corresponding
    dance: it stays in the certified output class and its delay and slew land in the
    certified arc. Open — it is exactly what the supposed solver discharges; stated
    here so the input we would feed it is precise. Composed per cell (×~400) by
    L0/04 into the network refinement. -/
theorem gate_encloses (prob : GateProblem) (scen : Scenario prob)
    (out : Signal) (_ : IsSolution prob scen out) :
    (solve prob).outClass out
      ∧ (solve prob).arc.delay.mem (delayOf out)
      ∧ (solve prob).arc.outSlew.mem (slewOf out) := sorry

/-- **Projection to the untimed shadow** (L0/05). When the solver certifies that a
    held-input gate's output class is the held Boolean shadow, the timed enclosure
    *implies* `digital_abstraction`: every solution settles held at `boolShadow`.
    Proved outright from `gate_encloses` — the trajectory statement is strictly
    stronger than the Boolean one, which is why L0/05 is a corollary of L0/03. -/
theorem encloses_shadow (prob : GateProblem) (b : List Bool)
    (hcls : (solve prob).outClass = held (boolShadow prob.cell b))
    (scen : Scenario prob) (out : Signal) (h : IsSolution prob scen out) :
    held (boolShadow prob.cell b) out := by
  have hout := (gate_encloses prob scen out h).1
  rwa [hcls] at hout
