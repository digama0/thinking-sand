import ThinkingSand.Prelude
/-!
# L0/07 — The operating envelope

The side conditions under which every L0/L1 bound holds — the *disturbance bounds*
of L0/05's robust-invariance claim (`src/L0-device-physics/07-operating-envelope.md`).
Each condition is an external analytic or structural fact; the envelope is their
conjunction. The mechanical-**stress** (V9) and EM-**forcing** (V10) coordinates sit
beside the electrical ones — new coordinates of the same box, not new problems.
-/
namespace ThinkingSand.L0.OperatingEnvelope

/-- An operating point: the design+environment state the envelope constrains. -/
structure OperatingPoint where
  supply  : Real
  temp    : Real
  current : Real
  slew    : Real
  stress  : Real   -- V9: mechanical stress
  forcing : Real   -- V10: the bounded exogenous EM disturbance at the boundary

/-- V3: terminal voltages below avalanche. -/
axiom belowAvalanche : OperatingPoint → Prop
/-- V4: junction temperature in range (no thermal runaway). -/
axiom thermalBounded : OperatingPoint → Prop
/-- V6: current density below the electromigration limit. -/
axiom currentBelowEM : OperatingPoint → Prop
/-- V2: transient crowbar current bounded (the slew limit). -/
axiom crowbarBounded : OperatingPoint → Prop
/-- V9: mechanical stress within the characterised / qualified range. -/
axiom stressInRange : OperatingPoint → Prop
/-- V10: the exogenous EM forcing at the boundary within the disturbance budget. -/
axiom forcingBounded : OperatingPoint → Prop

/-- **The operating envelope** (L0/07): the conjunction of side conditions under
    which every L0/L1 bound holds. A real conjunction, not an opaque proposition;
    `stressInRange`/`forcingBounded` are the environmental coordinates V9/V10. -/
def Envelope (p : OperatingPoint) : Prop :=
  belowAvalanche p ∧ thermalBounded p ∧ currentBelowEM p
    ∧ crowbarBounded p ∧ stressInRange p ∧ forcingBounded p
