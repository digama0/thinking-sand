import ThinkingSand.L3.NetlistObject.Basic
/-!
# L3/01 — well-formedness (W1–W4)

The preconditions that make `Mealy(N)` well-defined: the combinational graph is
acyclic, every net has a single driver, etc. A finite structural check on `N`.
-/
namespace TS.L3

/-- The conjunction **W1–W4** on a netlist. -/
axiom WellFormed : Netlist → Prop

/-- Leaf: the W1–W4 checker (finite structural checks); the checker is asserted
    correct. Makes each `netM.m.next` cone total. -/
theorem netlist_wellFormed : WellFormed theNetlist := sorry

end TS.L3
