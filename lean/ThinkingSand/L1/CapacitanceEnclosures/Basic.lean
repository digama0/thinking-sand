import ThinkingSand.Prelude
/-!
# L1/03 — capacitance & antenna enclosures (conservative bound, archetype ③)

`g3-antenna`: after diode repair, every net's accumulated gate charge (antenna ratio)
is within the process limit. A conservative bound over the (trusted) charge model.
-/
namespace ThinkingSand.L1.CapacitanceEnclosures
open ThinkingSand ThinkingSand.Cert

/-- The antenna charge model (accumulated gate charge per net, post-repair). External. -/
axiom antennaModel : PhysModel
/-- `g3-antenna`: the process antenna limit bounds the accumulated charge. External. -/
axiom antennaBound : ConservativeBound antennaModel
/-- **Antenna ratios are within the limit**. -/
theorem antenna_ok : measured antennaModel ≤ specBound antennaModel := antennaBound.checked
