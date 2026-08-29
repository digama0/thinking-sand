import ThinkingSand.L5.Refinement.Basic
/-!
# The end-to-end theorem — and where the layers fail to connect

The book's thesis is that the layers connect *formally*, so a single theorem should
say the physical die realises the ISA. Here it is, composed through the one part
that is actually proved (the netlist ↔ RTL middle, `trace_refines`), with every
inter-layer connection the book *claims but has not proved* as a named `iface_*`
axiom. `#print axioms chip_realises_isa` is therefore the exact gap list — each
`iface_*` is a gap in the book, the scoreboard, and this proof simultaneously.
-/
namespace ThinkingSand.EndToEnd
open ThinkingSand ThinkingSand.L3 ThinkingSand.L4 ThinkingSand.L5

/-- Observable behaviour: an input pad-trace ↦ the output pad-trace. -/
abbrev Behaviour := List (Val (Fin nIn)) → List (Val (Fin nOut))

/-- The behaviour of a Mealy machine over the pads, from a reset state. -/
def beh {S : Type} (m : Mealy S (Fin nIn) (Fin nOut)) (reset : Val S) : Behaviour :=
  fun inps => m.trace reset inps

noncomputable def netBeh : Behaviour := beh netM resetF
noncomputable def rtlBeh : Behaviour := beh rtlM resetR

/-- **The middle — PROVED** (modulo the L3/L5 open leaves `frontEndCommutes`,
    `reset_corr`): the netlist and RTL have the same pad behaviour. This is the one
    layer boundary the formalisation actually closes. -/
theorem middle : netBeh = rtlBeh := by
  funext inps; exact trace_refines inps

/-! ## The behaviours at the ends, and the intermediate abstractions. -/
axiom dieBeh   : Behaviour   -- L0: the physical die at the pads
axiom timedBeh : Behaviour   -- the die's *discrete* abstraction (post-timing)
axiom archBeh  : Behaviour   -- the microarchitecture's ISA-level behaviour
axiom isaBeh   : Behaviour   -- L6: the ISA reference (spike) + L7 system observables

/-! ## The inter-layer interfaces the book claims — each a GAP until it is a theorem. -/

/-- **GAP — L2 / M5 bridge.** The timed silicon's behaviour reduces to a discrete
    machine's (setup/hold met ⇒ the two-phase model is exact). Book `L2/01`; open
    mathematics (M5). -/
axiom iface_L2_timing : dieBeh = timedBeh
/-- **GAP — L1 extraction/LVS + L0 grounding.** The discrete machine *is* `Mealy(N)`:
    the layout extracts to `theNetlist` (LVS device+connectivity match, `routecheck`
    + `celltopo`), so `timedBeh = netBeh`. Book `L1/02`, `L3/00` (S1 derivation). -/
axiom iface_L1_L0 : timedBeh = netBeh
/-- **GAP — L5 refinement.** The RTL refines the microarchitecture-to-ISA abstraction
    (the inductive invariant; `cosim` is the executable evidence, not the proof).
    Book `L5/01`,`L5/02`; proof-phase. -/
axiom iface_L5 : rtlBeh = archBeh
/-- **GAP — L6 ISA + L7 system.** The microarchitectural behaviour equals the ISA
    reference at the observable boundary (the sail model, the memory map, the boot
    contract). Book `L6`,`L7`; proof-phase / TODO. -/
axiom iface_L6_L7 : archBeh = isaBeh

/-- **The end-to-end theorem: the physical die realises the ISA on every program.**
    Proved by composing the four interfaces around the proven middle. It type-checks
    *because* the layer boundaries line up — the content is entirely in whether the
    `iface_*` axioms are discharged. `#print axioms chip_realises_isa` lists them
    plus the two still-open middle leaves: that is the complete gap ledger. -/
theorem chip_realises_isa : dieBeh = isaBeh := by
  rw [iface_L2_timing, iface_L1_L0, middle, iface_L5, iface_L6_L7]
