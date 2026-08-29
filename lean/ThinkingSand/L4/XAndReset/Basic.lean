import ThinkingSand.Prelude
/-!
# L4/03 — X & reset (structural census, archetype ⑤)

A finite decidable predicate re-run over the artifact: every 'bx is the disabled-read idiom; every initial block is simulation-only. Trust anchor: the
(small, auditable) predicate itself.
-/
namespace ThinkingSand.L4.XAndReset
open ThinkingSand ThinkingSand.Cert

axiom RTLSource2 : Type
/-- The checker's predicate. -/
axiom xAndInitIdiom : RTLSource2 → Bool
axiom theSrc : RTLSource2
/-- The census result. External. -/
axiom xCensus : Census xAndInitIdiom theSrc
/-- **The obligation holds** — the census passed. -/
theorem x_reset_ok : xAndInitIdiom theSrc = true := xCensus.checked
