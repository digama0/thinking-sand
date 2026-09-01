import ThinkingSand.Prelude
/-!
# L3/00 — the elaborated RTL object

`⟦RTL⟧` as the denotation of a bit-level RTL netlist (the elaborated FIRRTL / SV),
over the shared pads. External artifact.
-/
namespace ThinkingSand.L3

/-- Number of RTL state bits (register bits). External. -/
axiom nStateR : Nat
/-- The RTL primitives' semantics (and / or / not / mux / …). External. -/
axiom rtlLib : Lib
/-- The elaborated RTL as a bit-level netlist. External. -/
axiom theRTL : Netlist nIn nStateR nOut
/-- `⟦RTL⟧`. -/
noncomputable def rtlM : Mealy (Fin nStateR) (Fin nIn) (Fin nOut) := denote rtlLib theRTL
/-- RTL register-bit index. -/
abbrev R : Type := Fin nStateR
