import ThinkingSand.Prelude
/-!
# L3/00 — the netlist object

`N` and `Mealy(N)`, built from the per-cell Boolean functions (**S1**). The netlist
and the library are external artifacts; `netlistSem` is S1. Grounding S1 in
transistors is `celltopo` (leaf below).
-/
namespace TS.L3

/-- The hardened netlist `N` (parsed `ChipTop.mapped.v` / DEF). External. -/
axiom theNetlist : Netlist

/-- The standard-cell library (Liberty). External. -/
axiom theLib : CellLib

/-- `Mealy(N)` — the netlist machine (S1 on the artifact). -/
noncomputable def netM : Sys := netlistSem theNetlist theLib

/-- Flop index of the netlist machine. -/
abbrev F : Type := netM.S

/-- The Boolean function of a master's transistor switch-network (celltopo's
    derivation). External output of the tool run. -/
axiom switchFunc : String → BoolFun String

/-- **S1 grounding (celltopo).** Each combinational master's Liberty function *is*
    the function of its switch-network. Leaf: `celltopo` emits the conducting-path
    formula (a certificate) and asserts this equality. Partial: 311/437 masters. -/
theorem s1_celltopo (m : String) : theLib.func m = switchFunc m := sorry

end TS.L3
