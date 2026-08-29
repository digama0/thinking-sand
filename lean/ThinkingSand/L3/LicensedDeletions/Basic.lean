import ThinkingSand.L3.NetlistObject.Basic
/-!
# L3/02 — licensed deletions

Removing physical / clock / buffer cells yields the reduced netlist `N′` (same flop
count `nStateN`) with the same machine, each class under its licence.
-/
namespace ThinkingSand.L3

/-- The reduced netlist `N′`. External. -/
axiom reducedNetlist : Netlist nIn nStateN nOut
/-- `Mealy(N′)`. -/
noncomputable def netM' : Mealy (Fin nStateN) (Fin nIn) (Fin nOut) := denote theLib reducedNetlist
/-- **Step 3.** The deletions preserve the machine. Leaf: per-class certificates. -/
axiom reduce_preserves : MealyEq netM netM'
