import ThinkingSand.Prelude
/-!
# L4/00 — the elaborated RTL object

`⟦RTL⟧` as a Mealy machine — the elaboration of the source design. The source is
an external artifact; `rtlSem` is L4's elaboration semantics.
-/
namespace TS.L4

/-- The source RTL (elaborated FIRRTL / SystemVerilog). External. -/
axiom theRTL : RTLSource

/-- `⟦RTL⟧` — the RTL machine. -/
noncomputable def rtlM : Sys := rtlSem theRTL

/-- RTL register-bit index. -/
abbrev R : Type := rtlM.S

end TS.L4
