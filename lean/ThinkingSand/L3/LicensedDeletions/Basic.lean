import ThinkingSand.L3.NetlistObject.Basic
/-!
# L3/02 — licensed deletions

Deleting the physical / clock / buffer cells (everything P&R inserts) yields the
reduced netlist `N′` with the *same* machine, each class under its licence:
physical cells drive no logic net; buffer/clock cells are identities (by S1).
-/
namespace TS.L3

/-- The reduced netlist `N′`. External (result of the deletion transform). -/
axiom reducedNetlist : Netlist

/-- `Mealy(N′)`. -/
noncomputable def netM' : Sys := netlistSem reducedNetlist theLib

/-- **Step 3.** The deletions preserve the machine. Leaf: per-class certificates
    (no-logic-fanout for physical; function = identity for buffer/clock). -/
theorem reduce_preserves : netM' = netM := sorry

end TS.L3
