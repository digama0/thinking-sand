import ThinkingSand.Prelude
/-!
# L1/02 — extraction & LVS (the connectivity content)

`routecheck` re-verifies the router's no-opens / no-shorts witness from the routed
DEF, independent of the router (union-find over segments/vias; sweep-line over
centerlines). The certified property is that the layout realises the netlist's
connectivity. Trust anchor: `routecheck_sound` (archetype ②).
-/
namespace ThinkingSand.L1.ExtractionLvs
open ThinkingSand ThinkingSand.Cert

/-- The routed layout. External. -/
axiom theLayout : Layout
/-- `routecheck`'s re-verified witness (no opens, no shorts). External. -/
axiom routeWitness : RouteWitness theLayout
/-- **The layout realises the netlist's connectivity** — derived from the witness. -/
theorem connected : Connected theLayout := routeWitness.holds
