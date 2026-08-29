import ThinkingSand.Prelude
/-!
# L5/00 — microarchitecture: the config record (structural census, archetype ⑤)

A finite decidable predicate re-run over the artifact: the elaboration-declared configuration, confirmed structurally from the emitted RTL. Trust anchor: the
(small, auditable) predicate itself.
-/
namespace ThinkingSand.L5.Microarchitecture
open ThinkingSand ThinkingSand.Cert

axiom ConfigRecord : Type
/-- The checker's predicate. -/
axiom configAsDeclared : ConfigRecord → Bool
axiom theConfig : ConfigRecord
/-- The census result. External. -/
axiom configCensus : Census configAsDeclared theConfig
/-- **The obligation holds** — the census passed. -/
theorem config_ok : configAsDeclared theConfig = true := configCensus.checked
