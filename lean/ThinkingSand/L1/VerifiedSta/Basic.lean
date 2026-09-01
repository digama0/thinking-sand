import ThinkingSand.Prelude
/-!
# L1/08 — verified STA (the conservative-bound archetype)

`spicecheck` screens each cell's Liberty delay against an ngspice/BSIM4 simulation
and certifies Liberty is conservative (`measured ≤ specBound`); the nine-corner STA
and the power-grid M-matrix cert share this shape. Trust anchor: the physical model
plus monotonicity (archetype ③) — not an independent re-check.
-/
namespace ThinkingSand.L1.VerifiedSta
open ThinkingSand ThinkingSand.Cert

/-- A cell's physical model (BSIM4 SPICE deck). External. -/
axiom cellModel : PhysModel
/-- `spicecheck`'s screen: the Liberty number bounds the SPICE measurement. External. -/
axiom spiceBound : ConservativeBound cellModel
/-- **Liberty is conservative** for this cell. -/
theorem liberty_conservative : measured cellModel ≤ specBound cellModel := spiceBound.checked
