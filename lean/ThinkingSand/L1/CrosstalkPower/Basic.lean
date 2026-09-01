import ThinkingSand.Prelude
/-!
# L1/05 — crosstalk & power (conservative bound, archetype ③)

The power-grid droop check collapses to a **box-corner** evaluation because the grid
Laplacian is an M-matrix (monotone in the injected currents): the worst case is all
cells at max, so a single corner bounds every operating point. A combinatorial
certificate over the (trusted) grid model.
-/
namespace ThinkingSand.L1.CrosstalkPower
open ThinkingSand ThinkingSand.Cert

/-- The power-grid Laplacian (an M-matrix). External. -/
axiom grid : PhysModel
/-- Worst-case IR-drop attained at the box corner bounds the spec margin. External. -/
axiom droopBound : ConservativeBound grid
/-- **IR-drop is within budget** at the worst corner (hence everywhere). -/
theorem droop_bounded : measured grid ≤ specBound grid := droopBound.checked
