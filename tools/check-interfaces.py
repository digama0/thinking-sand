#!/usr/bin/env python3
"""check-interfaces — the SEAMS between layers.

The per-layer scoreboards (check-l0..l7) each score a layer's *internal*
obligations. But the book's thesis is that the layers *connect* — that layer N's
conclusion is exactly layer N+1's hypothesis — so a single end-to-end theorem
(`lean/ThinkingSand/EndToEnd.lean`, `chip_realises_isa : dieBeh = isaBeh`) should
compose them. That theorem type-checks; its content is entirely in the interface
lemmas it assumes. Each seam below is one such lemma. Every one is proof-phase
(no program over shipped data discharges an interface *theorem*), so every row is
TODO — but several have an executable *precursor* on a layer board (celltopo,
routecheck, cosim, the x/init-idioms), noted inline.

These rows did not exist before the Lean composition was attempted: making the
seams first-class is the gap that attempt surfaced. `#print axioms
chip_realises_isa` is the machine-checked version of this section.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checklib import Layer

L = Layer("IF", "the seams between layers — what one end-to-end theorem must compose")

# Bottom-up, the order chip_realises_isa composes: die → timed → netlist → RTL → ISA.

L.todo("l2-timing",
       "the timed silicon reduces to a discrete Mealy machine (dieBeh = timedBeh)",
       doc="src/L2-timing/01-bridge-theorem.md",
       note="lean: EndToEnd.iface_L2_timing. The M5 bridge theorem — setup/hold met on "
            "every path (L2 STA, nine-corner PASS) licenses the two-phase synchronous "
            "model as EXACT. Precursor: the whole L2 board bounds the analog margins;",
       blocked_on="M5 (open mathematics) — turning the metric-timing margins into a "
                  "behaviour-preservation statement about the discrete abstraction")

L.todo("l1-l0-extraction",
       "the discrete machine IS denote(theNetlist): extraction + cell grounding (timedBeh = netBeh)",
       doc="src/L3-netlist-equivalence/00-netlist-object.md",
       note="lean: EndToEnd.iface_L1_L0. Composes THREE island certificates that no row "
            "currently joins: celltopo (L0/ccc PASS — cells compute their Liberty function), "
            "routecheck (L1 — the layout's connectivity), and LVS device-match. The pieces "
            "pass; nothing scores their composition into 'the extracted layout denotes netM'.",
       blocked_on="an LVS device+connectivity match against theNetlist, then the lemma "
                  "'extracted = theNetlist ∧ celltopo ⇒ dieBeh_comb = netBeh'")

L.todo("frontend-commute",
       "the RTL front-end preserves cone functions: ⟦RTL⟧ commutes with ρ at the trail head (s0)",
       doc="src/L4-rtl-semantics/00-elaborated-object.md",
       note="lean: L3.frontEndCommutes — the single still-open factor of the proved "
            "l3_commutes. The ABC trail (s0→s7, seven PassCerts) is checked; the yosys "
            "front-end proc/techmap/flatten that PRODUCES s0 from ⟦RTL⟧ is trusted, not "
            "CEC'd. This is the L4↔L3 seam, currently assumed inside the L3 goal.",
       blocked_on="a CEC of ⟦RTL⟧ (the naive-netlist oracle, L4/comb-checks PASS) against ⟦s0⟧")

L.todo("reset-corr",
       "matched reset: the RTL reset state is ρ's image of the netlist reset (the L5 induction base)",
       doc="src/L3-netlist-equivalence/03-register-correspondence.md",
       note="lean: L3.reset_corr — the sorryAx in #print axioms chip_realises_isa, and the "
            "one open leaf of L5's trace_refines. L4/x-idiom + L4/init-idiom (PASS — no flop "
            "carries a power-up value) is the precursor, but the ρ-image equality of the two "
            "reset states is not itself scored. The IBuf residual shows an unreset flop breaks it.",
       blocked_on="reset-state extraction from both sides + the ρ-image check")

L.todo("l5-refine",
       "⟦RTL⟧ refines the microarchitecture→ISA abstraction (rtlBeh = archBeh)",
       doc="src/L5-microarchitecture/02-invariant.md",
       note="lean: EndToEnd.iface_L5. The inductive invariant — L5's irreducible content. "
            "Precursor: L5/cosim PASS (1631 instructions vs spike, zero mismatches) is the "
            "executable oracle; the interface THEOREM (α, the invariant) is proof-phase.",
       blocked_on="proof-phase start (L5/invariant, L5/invariant-alpha)")

L.todo("l6-l7-isa",
       "the microarchitectural behaviour equals the ISA reference at the observable boundary (archBeh = isaBeh)",
       doc="src/L6-isa/00-sail-base.md",
       note="lean: EndToEnd.iface_L6_L7. Bundles the sail-riscv model (L6), the memory map "
            "(L7/memmap PASS), and the boot/observation contract (L7/boundary PASS, "
            "L7/b3-smoke PASS). The observables are scored; their equality to the sail "
            "reference at the pad boundary is not.",
       blocked_on="L6/sail-pin (import the model) + L5-refine + the L7 device models (L7/sys-models)")

# The one trust anchor the CEC seam rests on — a genuine axiom, but dischargeable.
L.extern("miter-faithful",
         "the miter construction faithfully encodes cone-inequivalence (the CEC/trail anchor)",
         doc="src/L3-netlist-equivalence/04-equivalence-certificates.md",
         note="lean: miterCNF_sound. Every PassCert's equiv rests on it, as does l3_commutes. "
              "Currently trusted (polarity was falsification-tested in trail-cec, not proved). "
              "UNLIKE E1/M-series it is dischargeable: a real Tseitin encoding would make it a "
              "theorem, not an axiom — the clearest 'promote an assumption to a proof' target.")

if __name__ == "__main__":
    sys.exit(L.main())
