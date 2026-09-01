import ThinkingSand.Prelude
/-!
# L1/04 — SDC: the constraint file (structural census, archetype ⑤)

A finite decidable predicate re-run over the artifact: declared clocks present and the (absent) timing exceptions accounted for. Trust anchor: the
(small, auditable) predicate itself.
-/
namespace ThinkingSand.L1.SdcExceptions
open ThinkingSand ThinkingSand.Cert

axiom SdcFile : Type
/-- The checker's predicate. -/
axiom sdcConsistent : SdcFile → Bool
axiom theSdc : SdcFile
/-- The census result. External. -/
axiom sdcCensus : Census sdcConsistent theSdc
/-- **The obligation holds** — the census passed. -/
theorem sdc_ok : sdcConsistent theSdc = true := sdcCensus.checked
