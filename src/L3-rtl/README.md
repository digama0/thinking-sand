# L3 — RTL semantics = the microarchitecture

> **Node — RTL semantics, which *is* the microarchitecture:** `⟦RTL⟧`, the word-level transition system of the source text, defined for the synthesisable subset this design actually uses ([00](00-elaborated-object.md)–[04](04-adequacy.md)) and toured as the generated Rocket core it elaborates to ([05](05-microarchitecture.md)–[07](07-interrupts.md)). Used on *both* sides of the tower: L2's CEC compares against it, and this layer's own edge refines from it. **Edge up — the ISA refinement (the genuine abstraction step):** `⟦RTL⟧ ⊑ ISA`, a stuttering simulation `(I, α, m)` — carried by the refinement statement ([08](08-refinement.md)), the invariant ([09](09-invariant.md)), and the per-instruction obligations ([10](10-instruction-obligations.md)). **The node is a definition** (its risk is inverted: a wrong definition yields a true theorem about the wrong object, so its obligations are well-definedness and adequacy, not proof); **the edge up is the tower's one irreducible theorem** — the ← THE WORK arrow no tool produces and no measurement substitutes for.

This layer is the merge of two: defining what the RTL *means*, and proving that what it means *implements the ISA*. They are the same object at two depths of description — a clean synchronous transition system, which when you look at what it computes *is* a five-stage pipeline. The node fixes the object; the edge up is the refinement.

## Background

Before anything can be proved about the RTL, the RTL must *mean* something. Verilog's official semantics is an event-driven simulator with deliberately loose scheduling — unusable as a proof object — so the node defines the design's meaning directly, as a clean synchronous transition system, for exactly the subset of the language this design occupies, with membership mechanically checked rather than assumed ([00](00-elaborated-object.md), [01](01-subset.md)). The two conditions that make combinational logic actually combinational are checked in [02](02-comb-blocks.md); the treatment of unknown values and reset in [03](03-x-and-reset.md); and the question no proof can answer — whether the definition captures what the artifact really means — is made *detectable*, since it cannot be made provable, in [04](04-adequacy.md).

That same transition system, read for its structure rather than its semantics, is the layer a computer-architecture course would recognise: a processor implementing its instruction set. The edge up proves exactly that, and it is the tower's irreducible theorem — the one piece no tool produces. The proof technique is the **simulation**: an abstraction function reads architectural state out of the hardware at commit points, an invariant describes the machine's in-flight state well enough to survive induction, and a measure bounds how long any instruction can take — all introduced from scratch in [08](08-refinement.md)'s Background, with the machine's anatomy toured in [05](05-microarchitecture.md). The invariant ([09](09-invariant.md)) is where the thinking concentrates; the rest is wide, shallow, and largely mechanisable ([10](10-instruction-obligations.md), [06](06-buses-debug.md)–[07](07-interrupts.md)).

## The node: RTL semantics

A semantics for **the synthesisable subset this design actually uses** — not for Verilog: the simple synchronous semantics (two-phase non-blocking commit over an acyclic combinational pass), with the relationship to the LRM's event scheduler isolated as the scheduler-independence claim — probed by adequacy checks, stateable as a theorem. The subset is measured over the emitted design: one level-sensitive block (the clock-gate primitive), one X-idiom (23 memory-read don't-care sites), one initializer idiom, and the worst of the language's categories absent by construction.

Read structurally, that object is the generated [Rocket](https://github.com/chipsalliance/rocket-chip) core: a five-stage in-order pipeline with a 4 KiB instruction cache, a full bypass network, three ratified extensions (M, A, C), and standard machine-mode trap machinery, with its buses and debug port as assume-guarantee interfaces ([05](05-microarchitecture.md)–[07](07-interrupts.md)). Defining the object and touring the microarchitecture are the same act at two granularities — which is exactly why the old "RTL semantics" and "microarchitecture" layers are one node here.

## The edge up: the ISA refinement

`⟦RTL⟧ ⊑ ISA`: a stuttering simulation `(I, α, m)` — invariant, abstraction read at retirement, measure — conditional on the bus contract (L5) and stated over the [configuration record](../tools/config-record.py). Displayed in full in [08](08-refinement.md); inventing the invariant `I` is the one thing in the entire project no tool produces ([09](09-invariant.md)). `⊑` is trace refinement up to stuttering, not equality: the implementation takes many cycles per architectural step, so the obligation is a stuttering simulation with a measure function, not a cycle-accurate correspondence. This is the genuine abstraction step of the tower — unlike the horizontal CEC below it, which is an equivalence between two descriptions of the same machine.

## Subcomponents

| | | status |
|---|---|---|
| [00](00-elaborated-object.md) | `⟦·⟧ : Config → RTL → TransitionSystem`; the simple semantics; **scheduler independence** stated; the shipped configuration as part of the object | weeks |
| [01](01-subset.md) | The construct census of the emitted design; the admissible-subset move (third instance); the enforced boundary | census measured |
| [02](02-comb-blocks.md) | Completeness (latch inference — the check that *changes the circuit* if missed); RTL-level acyclicity; the clock-gate primitive carved out | days |
| [03](03-x-and-reset.md) | The two-valued strengthening, split three ways: X-elimination where the spec claims definiteness, refinement into spec nondeterminism where it doesn't, value-independence for the residue | weeks |
| [04](04-adequacy.md) | Differential simulation; **the CEC cross-check** (disagreement with Yosys is detected, not silent); the FIRRTL anchor | weeks; mostly inherited |
| [05](05-microarchitecture.md) | **What the machine actually is** — the arch-class tour of the generated core: pipeline, I-cache, bypassing, extensions, CSRs, debug; presence *and* absence priced | declared by elaboration; re-measurement pending |
| [06](06-buses-debug.md) | The TileLink ports as assume-guarantee pairs (burst refill on the fetch side, the tile's master port); the debug module and its conditionality | weeks |
| [07](07-interrupts.md) | Traps and interrupts against the standard machine-mode spec; CLINT/PLIC delivery through the fabric as the system half | months |
| [08](08-refinement.md) | The statement: `(I, α, m)`, retirement as the commit point, **the core's trace port as the designer-declared α anchor**, trap steps in the diagram; the measure read quantitatively = **retirement-gap bounds**, hard real time | weeks; do first |
| [09](09-invariant.md) | The invariant: entropy argument, the per-stage clause sketch, IC3 calibration plan | **the heart of the estimate** |
| [10](10-instruction-obligations.md) | Wide-shallow per-instruction lemmas: the generated decoder vs Sail, ALU, the iterative mul/div, load/store/atomics, CSR ops, the trap sweep | months; harness-dominated |

## Interfaces

**Consumes:** the emitted SystemVerilog design cone (~230 modules) and its FIRRTL ancestor; the elaborated [configuration record](../tools/config-record.py); the licence to reason discretely (L1); the bus contract and its latency bound `B` (L5); the Sail import including the machine-mode subset (L4). **Exports:** `⟦RTL⟧` to L2 (the CEC's right-hand side) and back to this layer's own edge; the configuration record to L4 (ISA subset) and L5; the reset/X story to L5's epoch model; and the refinement theorem — the tower's ← THE WORK arrow — plus the retirement-gap bounds (the measure read quantitatively, [08](08-refinement.md)), consumed by L5/04's epilogue sizing.

## Axioms introduced

None. The node is a definition (it once mirrored the netlist-semantics axiom S1, but S1 is now *derived* by the stack below; `⟦RTL⟧` has no such derivation, which is exactly why [04](04-adequacy.md)'s checks matter — the failure mode is *detected* by the CEC cross-check and differential simulation rather than silent). The edge up introduces none of its own either; it is where the others are cashed in, its conditionality explicit: on `B` (L5), on S2/S3's spec fidelity (L4's ledger), on the configuration record, and on **debug-inactive** ([05](05-microarchitecture.md), [06](06-buses-debug.md)).

## The layer's shape

The node is the admissible-subset move plus its receipts. [01](01-subset.md) fixes the boundary and proves the awful constructs absent; [00](00-elaborated-object.md) gives the clean semantics that is *correct for that subset* — with scheduler independence as the honest statement of why the LRM can be ignored; [02](02-comb-blocks.md) checks the two conditions without which the semantics is undefined; [03](03-x-and-reset.md) reconciles the two-valued idealisation with physical power-up; [04](04-adequacy.md) makes definitional error detectable. The node stays small *because* the subset is small — the target-selection decision, and the census is its receipt.

The edge up then rides on the machine's own structure. [05](05-microarchitecture.md) fixes what is being verified; the pipeline's stage structure organises everything: retirement at WriteBack defines the commit points ([08](08-refinement.md)), the inter-stage register banks organise the invariant per stage ([09](09-invariant.md)), and the bypass/interlock discipline is precisely what restores the cross-instruction independence the per-instruction obligations need ([10](10-instruction-obligations.md)). The ports where the world enters are assume-guarantee pairs, the debug port quarantined behind a conditionality ([06](06-buses-debug.md)); the interrupt machinery is checked against the *imported* standard spec, with the small custom residue isolated ([07](07-interrupts.md)).

## Open problems

1. **The invariant** ([09](09-invariant.md)) — irreducible; the IC3 calibration decides how much of it is tedium vs. thought.
2. Prove scheduler independence for the subset ([00](00-elaborated-object.md)) — bounded, genuine, severable from the critical path.
3. The `fence.i` / I-cache agreement story ([05](05-microarchitecture.md), [09](09-invariant.md)) — small state, real content.
4. The register power-up story against the hardened netlist ([03](03-x-and-reset.md)).
5. The residual authored semantics — the custom control CSRs ([L4/01](../L4-isa/01-irq-spec.md)) — decide and record before proving.

## First experiments

For the node:

- Extract and record the elaborated configuration (gates three other layers' scoping — cheapest high-value item in the layer).
- The completeness and RTL SCC checks ([02](02-comb-blocks.md)) — an afternoon each, and both are hard failures the front end should enforce thereafter.
- The differential harness on the design's own testbenches ([04](04-adequacy.md)).

For the edge up:

- **Write the refinement statement and α before any proof** ([08](08-refinement.md)) — against the core's own trace port (the retirement interface the ecosystem's co-simulation uses), checked on simulation traces as a cheap oracle.
- Extract the stall/flush/bypass structure from the emitted RTL and derive the retirement-gap bounds ([05](05-microarchitecture.md), [08](08-refinement.md)).
- The IC3 calibration on the structural clauses ([09](09-invariant.md)) — cheap, and it sizes the layer's real cost.

## Effort

3–6 months for the node — the smallest definitional piece in the tower, unusually well-bounded because the scope was measured rather than assumed; the only cost beyond the subcomponent sum is the elaborator front end, shared with X1's parser work. Then **1.5–3 years** for the edge up: the pipeline, the bypass network, and three live extensions put this machine several rows up the effort-multiplier table from a multicycle core, but the mitigations are real — no data-cache miss machinery (the data side is a scratchpad), no speculation in this configuration, no virtual memory, no FPU, and a designer-declared trace port as a ready-made α anchor. The irreducible content remains plausibly a few hundred lines of clauses plus glue; the rest is the project-wide infrastructure item (symbolic simulation, bitvector automation, the stuttering framework).

## Reading

[Lööw](../bibliography.md#loow-2021)'s HOL4 Verilog semantics — the existing deep embedding, and the reference point for how much of the language one actually needs. The FIRRTL spec — the IR the design actually descends through, and the node's long-term anchor ([04](04-adequacy.md)). The [rocket-chip](https://github.com/chipsalliance/rocket-chip) repository — the generator source is the design intent. [Burch & Dill](../bibliography.md#burch-dill-1994) on flushing, and Manolios on WEB refinement — the two standard α constructions for pipelined machines. Sawada & Hunt on intermediate abstractions. [Fox](../bibliography.md#fox-2003)'s ARM6 verification — a pipelined commercial ISA against a real microarchitecture, the closest existing analogue. [riscv-formal](https://github.com/YosysHQ/riscv-formal)'s RVFI discipline — the retirement-interface prior art α should stay comparable with.
