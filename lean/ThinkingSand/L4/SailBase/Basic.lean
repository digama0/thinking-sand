import ThinkingSand.Prelude
/-!
# L4/00 — the sail base (structural census)

`isa-scope`: the elaboration's ISA string (`rv32imac…_xrocket`) fixes the partition
scope — the import cut and both sweep widths follow from it. A finite census over
the emitted configuration (archetype ⑤).
-/
namespace ThinkingSand.L4.SailBase
open ThinkingSand ThinkingSand.Cert

axiom Elaboration : Type
/-- The predicate: the elaboration declares the expected ISA string. -/
axiom isaScopeOk : Elaboration → Bool
axiom theElab : Elaboration
axiom isaScopeCensus : Census isaScopeOk theElab
/-- **The ISA scope is as declared** — the census passed. -/
theorem isa_scope_ok : isaScopeOk theElab = true := isaScopeCensus.checked
