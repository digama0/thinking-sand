import ThinkingSand.L2.NetlistObject.Basic
/-!
# L2/02 — licensed deletions

Removing physical / clock / buffer cells yields the reduced netlist `N′` (same flop
count `nStateN`) with the same machine, each class under its licence.
-/
namespace ThinkingSand.L2

/-- Netlists after removing each deletion class, in order. External. -/
axiom afterPhysical  : Netlist nIn nStateN nOut   -- physical (tap/fill/decap/diode) removed
axiom afterClock     : Netlist nIn nStateN nOut   -- + clock-tree cells collapsed
axiom reducedNetlist : Netlist nIn nStateN nOut   -- + buffers collapsed  (this is `N′`)
/-- `Mealy(N′)`. -/
noncomputable def netM' : Mealy (Fin nStateN) (Fin nIn) (Fin nOut) := denote theLib reducedNetlist

/-- Physical cells drive no logic net, so removing them preserves the machine. Leaf. -/
axiom del_physical : MealyEq netM (denote theLib afterPhysical)
/-- The clock collapses to the global tick, so clock-tree cells preserve it. Leaf. -/
axiom del_clock : MealyEq (denote theLib afterPhysical) (denote theLib afterClock)
/-- Buffer/inverter-pair cells are identities (by S1), so collapsing them preserves it. Leaf. -/
axiom del_buffer : MealyEq (denote theLib afterClock) netM'

/-- **Step 3.** The deletions preserve the machine — **derived** by composing the
    three per-class licences. -/
theorem reduce_preserves : MealyEq netM netM' :=
  del_physical.trans (del_clock.trans del_buffer)
