import ThinkingSand.Prelude.Core
/-!
`ThinkingSand.Prelude.Analog` — the analog vocabulary for L0.

Plain Lean has no `ℝ`, and the validated-numerics / PDE content that actually
inhabits L0 (interval DAE integration, the field problem) lives *outside* this
skeleton. So `Real` is an external type and its order is postulated: the honest
statement of the bottom layer is that its analytic objects are axioms, and
`#print axioms` on any L0 result shows exactly that. The one structure the
statements need is the closed **interval** — the currency of validated numerics.
-/
namespace ThinkingSand

/-- The reals, as an external analysis object. Only the order is used here. -/
axiom Real : Type
/-- The order on `Real` (defined externally; postulated so `≤` typechecks). -/
axiom Real.instLE : LE Real
attribute [instance] Real.instLE

/-- A closed interval `[lo, hi]` — what a validated computation returns in place of
    a point value (L0/03): a bound together with the guarantee the truth is inside. -/
structure Interval where
  lo : Real
  hi : Real

/-- `x` lies in the interval `[lo, hi]`. -/
def Interval.mem (i : Interval) (x : Real) : Prop := i.lo ≤ x ∧ x ≤ i.hi
