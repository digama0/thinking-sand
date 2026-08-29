import ThinkingSand.Prelude
/-!
# L2/00 — the timed model (structural census, archetype ⑤)

`domain-census`: every sequential clock pin traces to a declared clock (F3's table).
A finite census over the netlist's clocking.
-/
namespace ThinkingSand.L2.TimedModel
open ThinkingSand ThinkingSand.Cert

axiom ClockDomains : Type
/-- The predicate: every sequential clock pin traces to a declared clock. -/
axiom domainsTraced : ClockDomains → Bool
axiom theDomains : ClockDomains
axiom domainCensus : Census domainsTraced theDomains
/-- **Every clock pin is in a declared domain** — the census passed. -/
theorem domains_ok : domainsTraced theDomains = true := domainCensus.checked
