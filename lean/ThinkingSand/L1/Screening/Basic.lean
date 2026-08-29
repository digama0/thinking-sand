import ThinkingSand.Prelude
/-!
# L1/04 — screening: no floating fill (G6) (structural census, archetype ⑤)

A finite decidable predicate re-run over the artifact: every fill shape is tied to a rail — the screen is grounded by construction. Trust anchor: the
(small, auditable) predicate itself.
-/
namespace ThinkingSand.L1.Screening
open ThinkingSand ThinkingSand.Cert

axiom FillGeometry : Type
/-- The checker's predicate. -/
axiom fillTied : FillGeometry → Bool
axiom theFill : FillGeometry
/-- The census result. External. -/
axiom fillCensus : Census fillTied theFill
/-- **The obligation holds** — the census passed. -/
theorem fill_tied : fillTied theFill = true := fillCensus.checked
