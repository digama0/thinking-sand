import ThinkingSand.Prelude
/-!
# L4/01 — subset: the construct census (structural census, archetype ⑤)

A finite decidable predicate re-run over the artifact: posedge blocks uniformly non-blocking; zero dark-corner constructs. Trust anchor: the
(small, auditable) predicate itself.
-/
namespace ThinkingSand.L4.Subset
open ThinkingSand ThinkingSand.Cert

axiom DesignCone : Type
/-- The checker's predicate. -/
axiom constructsInSubset : DesignCone → Bool
axiom theDesign : DesignCone
/-- The census result. External. -/
axiom subsetCensus : Census constructsInSubset theDesign
/-- **The obligation holds** — the census passed. -/
theorem subset_ok : constructsInSubset theDesign = true := subsetCensus.checked
