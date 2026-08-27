import ThinkingSand.L3.NetlistObject.Basic
/-!
# L3/02 — licensed deletions

Deleting the physical / clock / buffer cells (everything P&R inserts) yields the
reduced netlist `N′` with the *same* machine, each class under its licence:
physical cells drive no logic net; buffer/clock cells are identities (by S1).
-/
namespace ThinkingSand.L3

/-- The reduced netlist `N′`. External (result of the deletion transform). -/
axiom reducedNetlist : Netlist

/-- `Mealy(N′)` — over the *same* flop index `F`, since the deletions remove no
    flop (only physical/clock/buffer cells). External. -/
axiom netM' : Mealy F PI PO

/-- **Step 3.** The deletions preserve the machine: `Mealy(N) ≡ Mealy(N′)`. Leaf:
    per-class certificates (no-logic-fanout for physical; function = identity for
    buffer/clock). -/
axiom reduce_preserves : MealyEq netM.m netM'
