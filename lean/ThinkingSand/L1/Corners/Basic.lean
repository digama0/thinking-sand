import ThinkingSand.Prelude
/-!
# L1/09 — corners (conservative bound, archetype ③)

`nine-corner`: the flow's multi-corner STA verdict — timing met at every PVT corner.
A conservative bound over the characterised (trusted) timing models.
-/
namespace ThinkingSand.L1.Corners
open ThinkingSand ThinkingSand.Cert

/-- The corner-characterised timing model. External. -/
axiom cornerModel : PhysModel
/-- `nine-corner`: the STA number bounds the path delay at every corner. External. -/
axiom nineCorner : ConservativeBound cornerModel
/-- **Timing is met** (spec ≥ delay). -/
theorem timing_met : measured cornerModel ≤ specBound cornerModel := nineCorner.checked
