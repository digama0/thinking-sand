# `lean/` — a typed skeleton of the verification tower

A plain Lean 4 project (no mathlib yet) that states the tower's theorems against
**precisely-typed** objects, with the objects themselves supplied externally. It
is the machine-checkable spine of the book: the *statements* are real Lean, the
*proofs* are `sorry`, and the boundary between "checked" and "assumed" is explicit
and auditable with `#print axioms`.

## The data model

Machines are **not primitive functions** — they are the *denotation of concrete
netlist data*, the same data type RTL and DEF parse into:

- `Netlist nState` — a combinational gate graph: an `Array Gate` (each a cell name
  + fanin signal indices), plus `outSrc`/`nextSrc` naming the driver of each
  primary output / flop `D`, over the shared pads `nIn`/`nOut`.
- `Lib := String → List Bool → Bool` — each cell's Boolean function (grounded in
  transistors by L0/celltopo).
- `denote lib nl : Mealy (Fin nState) (Fin nIn) (Fin nOut)` — the semantics
  (evaluate the gates in order, read the outputs / next-state). `⟦RTL⟧` and
  `Mealy(N)` are both `denote _ _`.

A **certificate** is fully described data too: `miterCNF lib A B : CNF` is the
miter of two netlists, `Refutation` is a DRAT trace, and a `PassCert A B` bundles a
refutation with the fact `checkRefutation (miterCNF theLib A B) refut = true`. Its
`equiv` is `miterCNF_sound ∘ checkRefutation_sound` — a real proof, no `sorry`.

## Conventions

- A **concrete artifact** from a tool run is an `axiom` (type pinned, value external):
  `axiom theNetlist : Netlist nStateN`, `axiom s0 : Netlist nStateN`, ….
- The only **trusted lines** are two soundness `axiom`s: `checkRefutation_sound`
  (the proof checker) and `miterCNF_sound` (the miter faithfully encodes
  equivalence). Everything a certificate needs derives from them.
- An **open** or **not-yet-formalized** obligation is a `theorem … := sorry`.
- `#print axioms <thm>` lists the exact trusted base.

## Certificate archetypes (`Prelude/Certificate` + `Prelude/Certificates`)

The scoreboard's ~25 executable checkers collapse to **five archetypes**, ordered by
trust-anchor strength (distance to a self-checking proof):

| # | archetype | tools | anchor | wired leaf |
|---|---|---|---|---|
| ① | functional, re-checkable | celltopo, CEC/trail | `ttEq_sound` / `checkRefutation_sound`+`miterCNF_sound` | `L3.s1_celltopo`, `L3.l3_commutes` |
| ② | connectivity witness | routecheck | `routecheck_sound` | `L1.ExtractionLvs.connected` |
| ③ | conservative bound | spicecheck, STA, power-grid | a trusted physical model + monotonicity | `L2.VerifiedSta.liberty_conservative` |
| ④ | oracle trace | cosim, b3-smoke | a golden model (spike) | `L5.cosim_matches` |
| ⑤ | structural census | W1–W4, memmap, boundary, comb-checks, isa-scope, … | the (small) re-runnable predicate | `L3.netlist_wellFormed`, `L4…`, `L6…`, `L7…` |

(EXTERN — datasheets/oscillator/open-mathematics — is *not* a certificate; it is
axiom-register.) Every layer L0–L7 now carries at least one `sorry`-free,
certificate-backed leaf, each of which shows its archetype's anchor in `#print axioms`.

## Layout

Mirrors the book: one folder per level, a sub-folder per subchapter.

```
ThinkingSand.lean                          -- root: imports Prelude + L0…L7 only
ThinkingSand/
  Prelude/{Core,Graph,Certificate,Certificates}.lean  -- vocabulary + certificate archetypes
  L0.lean … L7.lean                        -- per-level aggregators (import their subchapters)
  L0/CellEnclosures.lean                   -- per-subchapter aggregator (imports its Basic + extras)
  L0/CellEnclosures/Basic.lean             -- the content
  L3/{NetlistObject,WellFormedness,LicensedDeletions,
      RegisterCorrespondence,EquivalenceCertificates,HardCones}/Basic.lean
  L4/ElaboratedObject/Basic.lean … (rest stubs)
```

Imports are layered: the root imports only the eight level aggregators (no
cross-level reach); `ThinkingSand.L{n}` imports its subchapters; each
`ThinkingSand.L{n}.{Sub}` imports its `Basic` (plus any additional files).

## Status

- **L3** (netlist ↔ RTL) and **L4/00** (the RTL object) are fleshed out as the
  worked example. The one-step goal `Commutes ρ` (`N_f = δ_r ∘ ρ`) is a **real,
  `sorry`-free proof** — it chains `MealyEq` along the trail
  (`⟦N⟧ ≡ ⟦s7⟧ ≡ … ≡ ⟦s0⟧`) and transports ρ-commutation from `⟦s0⟧`. The eight
  snapshots `s0…s7` are `Netlist` **data**; each per-pass step is a `PassCert`
  (a refutation of `miterCNF theLib sₖ sₖ₊₁`), and all seven share one form,
  `PassCert.equiv = miterCNF_sound ∘ checkRefutation_sound`; `s0_eq_s7` composes
  them; `netM_eq_snap7` and `reduce_preserves` are *derived*
  (the latter from three per-class licences `del_physical`/`del_clock`/`del_buffer`).
  `#print axioms l3_commutes` lists exactly: the two soundness axioms, the netlist
  artifacts + `c01…c67`, the deletion leaves `del_physical/clock/buffer` + `snap7_eq`,
  and the one still-open factor `frontEndCommutes` — **no `sorryAx`**. `reset_corr` /
  `rho_bijective` stay `sorry` (they feed the L5 lift, not this step).
- **`Examples/Tiny.lean`** shows the model is not vacuous: the book's tiny circuit
  `q' = ¬((a·b)+c)` is an actual `Netlist 3 1 1` value over a concrete library, and
  `tiny_next` / `tiny_out` are proved by `rfl` — the machine is *computed* from the
  data, not assumed. `tiny_eq_tiny2` then proves a **real per-pass equivalence** (a
  mini-CEC): a restructured circuit `AND2;NOR2;BUF` denotes the same machine as
  `AND2;OR2;INV`, kernel-verified with *no* miter axiom — what a `PassCert` asserts,
  here actually checked.
- **L5/01 (`trace_refines`)** lifts the one-step L3 goal across cycles: from matched
  reset the two machines produce the same output trace on every input sequence. The
  induction engine `trace_corr` is **`sorry`-free** (the state is shared, so it is a
  trivial induction over the L3 one-step hypothesis); `trace_refines` composes it
  with `l3_commutes` (proved) and `reset_corr`, so it is conditional on exactly that
  one open reset leaf.
- **`EndToEnd.lean`** composes the whole tower: `chip_realises_isa : dieBeh = isaBeh`
  (the physical die and the ISA reference agree on every pad-trace) type-checks by
  chaining the proved netlist↔RTL middle (`trace_refines`) between four named
  **interface axioms** — the seams still owned by proof-phase layers. `#print axioms
  chip_realises_isa` is the exact gap ledger: the four `iface_*`, the open leaves
  `frontEndCommutes`/`reset_corr` (the latter as `sorryAx`), and the trust anchors.
  These seams are scored on the book scoreboard as the new `IF/*` section
  (`tools/check-interfaces.py`) — the connective tissue the per-layer boards omit.
- **L0 (the physics spine)** is now typed rather than opaque. `Prelude/Analog`
  introduces the external `Real` (plain Lean has no `ℝ`; L0's analysis lives
  outside) and the validated-numerics `Interval`. **E1** is a real statement —
  `∀ d v, (deviceIV d v).mem (trueIV d v)` (L0/02) — the **operating envelope** is
  a genuine conjunction of its V-conditions including the stress/forcing coordinates
  V9/V10 (L0/07), and `cell_enclosed` (L0/03) and `digital_abstraction` (L0/05) are
  typed obligations *resting on `Envelope p`*, the latter producing the Boolean
  shadow that grounds L3's `Lib` — **wired**: `L3.theLib := boolShadow`, so `theLib`
  carries no axiom of its own and `#print axioms l3_commutes` now shows the L0
  grounding (`L0.DigitalAbstraction.boolShadow`) in its place; celltopo's
  `s1_celltopo` independently checks the transistors compute that shadow. Proofs are
  `sorry` (the analysis is external), but
  `#print axioms` now shows real structure — the envelope conditions and `Real` —
  not an opaque `Obligation`. The remaining L0 chapters (field problem, quasistatic
  reduction, lumping, error model, quantum floor, cut discipline) stay stubs.
- Every other subchapter — the proof-phase obligations the scoreboard marks TODO —
  is an **honest stub**: `axiom Obligation : Prop` plus
  `theorem obligation : Obligation := sorry`, to be made precise as that layer's
  objects are modelled.

## Build

```
cd lean && lake build      # toolchain pinned in lean-toolchain; no mathlib
```

`sorry`/`axiom` produce warnings, not errors; a green build means every *statement*
type-checks against the shared vocabulary.
