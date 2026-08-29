import ThinkingSand.L3.NetlistObject.Basic
/-!
# L3/01 — well-formedness (W1–W4)

The structural preconditions on `N` (acyclic combinational graph, single driver, …).
In this model `denote` is total regardless (out-of-range fanin defaults to `false`),
so `WellFormed` is documentary rather than a hypothesis of `denote`.
-/
namespace ThinkingSand.L3

/-- The conjunction **W1–W4** on a netlist (finite structural check). -/
axiom WellFormed : Netlist nIn nStateN nOut → Prop
/-- Leaf: the W1–W4 checker, asserted correct. -/
theorem netlist_wellFormed : WellFormed theNetlist := sorry
