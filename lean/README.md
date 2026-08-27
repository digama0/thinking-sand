# `lean/` — a typed skeleton of the verification tower

A plain Lean 4 project (no mathlib yet) that states the tower's theorems against
**precisely-typed** objects, with the objects themselves supplied externally. It
is the machine-checkable spine of the book: the *statements* are real Lean, the
*proofs* are `sorry`, and the boundary between "checked" and "assumed" is explicit
and auditable with `#print axioms`.

## Conventions

- **Grammar types** — what a tool *could* emit — are defined as precisely as we
  can (`Netlist`, `CellLib`, `CNF`, `Refutation`, …).
- A **concrete artifact** from a tool run is an `axiom` (its type is pinned, its
  value lives outside Lean): `axiom theNetlist : Netlist`.
- A **checker** and its **soundness** are `axiom`s. A leaf the checker actually
  discharged (tool ran, returned `true`) is then a *real theorem*:

  ```
  theorem trail_perPass (k : Nat) : Unsat (trailMiter k) :=
    checkRefutation_sound _ _ (trail_checked k)     -- no `sorry`
  ```

- An **open** or **not-yet-formalized** obligation is a `theorem … := sorry`.
- `#print axioms <thm>` lists the exact trusted base. E.g. `trail_perPass` depends
  only on `[checkRefutation, checkRefutation_sound, trailMiter, trailRefutation,
  trail_checked]` — no `sorryAx`; `l3_commutes` shows `sorryAx` plus the external
  data it rests on.

## Layout

Mirrors the book: one folder per level, a sub-folder per subchapter.

```
ThinkingSand.lean                          -- root: imports Prelude + L0…L7 only
ThinkingSand/
  Prelude/{Core,Graph,Certificate}.lean   -- the shared vocabulary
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
  worked example: `Definitions` (`Sys`, `Mealy`, `ρ : R → F`, …) and the one-step
  goal `Commutes ρ` (`N_f = δ_r ∘ ρ`). `l3_commutes` is a **real, `sorry`-free
  proof** — it chains `MealyEq` along the trail (`netM ≡ s7 ≡ … ≡ s0`) and
  transports ρ-commutation from `s0`. Its whole trusted base is the leaf axioms:
  `#print axioms l3_commutes` lists the artifacts, the checker + its soundness,
  the eight snapshots `s0…s7`, the seven per-pass certificates `c01…c67` (each a
  `PassCert`: miter + refutation + checker-returned-`true` + capture-soundness),
  the deletion/mapping leaves `reduce_preserves` + `snap7_eq`, and the one
  still-open factor `frontEndCommutes` — **no `sorryAx`**. The seven per-pass
  proofs are all one shape, `PassCert.equiv` (`captures ∘ checkRefutation_sound`);
  `s0_eq_s7` composes them and `netM_eq_snap7` is *derived*
  (`reduce_preserves.trans snap7_eq`). `reset_corr` / `rho_bijective` stay `sorry`
  (they feed the L5 lift, not this step).
- Every other subchapter is an **honest stub**: `axiom Obligation : Prop` plus
  `theorem obligation : Obligation := sorry`, to be made precise as that layer's
  objects are modelled.

## Build

```
cd lean && lake build      # toolchain pinned in lean-toolchain; no mathlib
```

`sorry`/`axiom` produce warnings, not errors; a green build means every *statement*
type-checks against the shared vocabulary.
