import ThinkingSand.Prelude
/-!
# L3/00 — the netlist object

`N` is concrete data (`Netlist`); `Mealy(N) = denote theLib theNetlist`. The
library's cell functions are grounded in transistors by celltopo (**S1**). One
universal `Lib` interprets every cell/op name appearing along the trail.
-/
namespace ThinkingSand.L3

/-- Number of netlist flops. External. -/
axiom nStateN : Nat
/-- The standard-cell library (Liberty). External. -/
axiom theLib : Lib
/-- The hardened netlist `N` (parsed `ChipTop.mapped.v` / DEF). External. -/
axiom theNetlist : Netlist nIn nStateN nOut
/-- `Mealy(N)`. -/
noncomputable def netM : Mealy (Fin nStateN) (Fin nIn) (Fin nOut) := denote theLib theNetlist
/-- Flop index. -/
abbrev F : Type := Fin nStateN

/-- The switch-level function of each cell (celltopo's derivation). External. -/
axiom switchFunc : Lib
/-- **S1 grounding (celltopo).** Each cell's Liberty function is the function of its
    transistor switch-network. Leaf; partial: 311/437 masters. -/
theorem s1_celltopo (c : String) : theLib c = switchFunc c := sorry
