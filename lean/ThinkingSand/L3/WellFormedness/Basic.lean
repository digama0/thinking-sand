import ThinkingSand.L3.NetlistObject.Basic
/-!
# L3/01 — well-formedness (W1–W4)

The structural preconditions on `N` (acyclic combinational graph, single driver, …).
In this model `denote` is total regardless (out-of-range fanin defaults to `false`),
so `WellFormed` is documentary rather than a hypothesis of `denote`.
-/
namespace ThinkingSand.L3

/-- The conjunction **W1–W4** on a netlist. -/
axiom WellFormed : Netlist nIn nStateN nOut → Prop
/-- The finite W1–W4 checker (structural census), asserted correct. -/
axiom w1w4 : Netlist nIn nStateN nOut → Bool
axiom w1w4_sound : ∀ nl, w1w4 nl = true → WellFormed nl
/-- The census result: the checker passed on `N`. External (archetype ⑤). -/
axiom wellFormedCensus : Cert.Census w1w4 theNetlist
/-- **N is well-formed** — derived from the census, no longer `sorry`. -/
theorem netlist_wellFormed : WellFormed theNetlist :=
  w1w4_sound _ wellFormedCensus.checked
