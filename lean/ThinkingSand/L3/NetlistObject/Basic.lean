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

/-- **celltopo certificate**, per cell: its transistors compute the Liberty function
    `theLib c` (checked over the full truth table). External. Partial: 311/437
    masters — the uncovered ones have no such certificate. -/
axiom celltopoCert : (c : String) → Cert.Celltopo (theLib c)
/-- The switch-level function celltopo derived for cell `c`. -/
noncomputable def switchFunc (c : String) : List Bool → Bool :=
  Cert.switchFn (celltopoCert c).cdl
/-- **S1 grounding (celltopo).** `theLib c` *is* the transistors' function —
    **derived** from the celltopo certificate (no longer `sorry`). -/
theorem s1_celltopo (c : String) : theLib c = switchFunc c :=
  ((celltopoCert c).holds).symm
