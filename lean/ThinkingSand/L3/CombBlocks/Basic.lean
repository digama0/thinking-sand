import ThinkingSand.Prelude
/-!
# L3/02 — combinational blocks (structural census)

`comb-checks` (yosys over the ~230-module cone): exactly one inferred latch (the
EICG clock-gate primitive) and zero combinational cycles — so the naive-netlist
oracle L2 shares is well-defined. A finite census (archetype ⑤).
-/
namespace ThinkingSand.L3.CombBlocks
open ThinkingSand ThinkingSand.Cert

axiom RTLCone : Type
/-- The predicate: no unintended latch, no combinational SCC over the cone. -/
axiom combSane : RTLCone → Bool
axiom theCone : RTLCone
axiom combCensus : Census combSane theCone
/-- **The RTL cone is combinationally well-formed** — the census passed. -/
theorem comb_ok : combSane theCone = true := combCensus.checked
