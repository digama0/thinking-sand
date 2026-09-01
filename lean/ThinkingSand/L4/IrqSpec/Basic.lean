import ThinkingSand.Prelude
/-!
# L4/01 — IRQ spec: the custom surface (structural census, archetype ⑤)

A finite decidable predicate re-run over the artifact: the xrocket custom-CSR decode surface in the emitted core. Trust anchor: the
(small, auditable) predicate itself.
-/
namespace ThinkingSand.L4.IrqSpec
open ThinkingSand ThinkingSand.Cert

axiom CoreRTL : Type
/-- The checker's predicate. -/
axiom customSurface : CoreRTL → Bool
axiom theCore : CoreRTL
/-- The census result. External. -/
axiom surfaceCensus : Census customSurface theCore
/-- **The obligation holds** — the census passed. -/
theorem xrocket_surface_ok : customSurface theCore = true := surfaceCensus.checked
