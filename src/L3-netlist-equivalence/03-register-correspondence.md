# L3/03 — The register correspondence ρ (F5)

## Background

To compare the netlist against the RTL at all, you must first say which netlist flop corresponds to which RTL register bit — and synthesis has done its best to obscure the answer. The RTL declares `reg [31:0] reg_op1`; the netlist contains flops named `_04531_`, `_04532_`, … with every trace of the word structure flattened away, the names **mangled** into meaningless serial numbers, and the optimiser having possibly *removed* some flops entirely (one whose input is provably constant needs no storage), *duplicated* others (a heavily-loaded flop cloned so each copy drives half the fanout), or absorbed a nearby inverter so the flop stores the logical *negation* of its RTL bit. The mapping that survives all this — RTL bit to netlist flop, up to those enumerated deviations — is called ρ here, and whether it exists in clean form is this layer's central empirical question.

Why does the whole equivalence effort hang on the *registers* specifically? Because state elements are where a sequential comparison can be *cut*. If every RTL register bit is matched to a netlist flop, then proving the two designs equivalent for all time reduces to proving, once, that between corresponding register boundaries the two compute the same combinational function — a finite, per-cone check ([04](04-equivalence-certificates.md)). Without the matching, the comparison is between two arbitrary state machines whose states don't align, which is a vastly harder problem (equivalence would need its own invariant, L5-style). Commercial equivalence-checking flows depend on this so completely that commercial synthesis tools emit a *hint file* recording exactly what they did to every register; the open-source flow emits nothing, which is why ρ must be recovered.

The recovery strategy here is structural, not archaeological: **the build is ours**. The netlist of record is produced by a flow this repository runs, from pinned sources, and synthesis is essentially deterministic — so ρ need not be reverse-engineered from an artifact at all: re-run the flow with instrumentation, log every register-affecting optimisation as it happens, and the mapping falls out as a byproduct of the run. This is the reproducible-build discipline that software supply-chain security relies on, pointed at a proof obligation — with the advantage over any inherited artifact that there is no provenance gap even in principle: the netlist and its witness are two outputs of one run.

## Statement

Exhibit `ρ`: a mapping between RTL state elements and netlist flops — a bijection up to `opt_dff`-eliminated constants and resizer cloning (1→many) — such that [04](04-equivalence-certificates.md)'s bisimulation can be cut at register boundaries. **Whether ρ exists is F5, the layer's single load-bearing unknown**, and it is decidable by experiment rather than by argument.

## Resolved: ρ is readable straight off the netlist (F5)

The experiment was run, and it did not need the instrumentation the plan below anticipated. The premise "synthesis mangles the names into meaningless serial numbers" is true of the flop **instance** names (`_04531_`) but false of what carries the register's identity: the flop's **Q-net**. yosys anonymises the instance but names the net the flop drives after the RTL hierarchical signal — `\system.tile_prci_domain.…frontend.icache.refillError`, `\buf_pc[3]`, and so on. Measured on the netlist of record, **10,873 of 10,915 flops (99.6 %)** carry the RTL register name on their Q-net. So ρ is not archaeology and not a tool patch: it is a hypothesis *readable from the shipped artifact*, and the 42-flop residue (plus any constant-folded or merged register) is exactly the enumerated-deviation set, settled by the equivalence check that consumes ρ.

And it is not merely readable but *usable*: [04](04-equivalence-certificates.md)'s equivalence run matched RTL to netlist **by name alone, with no hint file**, and the matcher paired cones only where a name on each side corresponds — which is ρ recovered and consumed in one step. This was confirmed at two scales: on a carved-out cone (`IBuf`, where all 53 flops matched by Q-net: `buf_pc`, `buf_data`, `nBufValid`, …) and on the whole chip (`equiv_make` paired 642 cones by name across the 61k-cell design). The check is `rho-recoverable` in `check-l3`.

This downgrades F5 from *the layer's load-bearing unknown* to *settled in the affirmative*. What remains open is not ρ's existence but the equivalence proof that rides on it ([04](04-equivalence-certificates.md)), and the 42-flop residue's per-flop justification. The instrumentation programme below is no longer the primary route — the Q-nets already are the witness — but it survives as the way to certify the 42 anonymous flops and the polarity/constant deviations without leaning on the naming convention.

## Why only registers (and ports) need correspondence

The equivalence needs bit-level correspondence at exactly two places: **ports** (preserved by construction — synthesis cannot rename or drop them) and **state elements**. Internal nets need *none* — internal restructuring is precisely what combinational equivalence checking absorbs, and it is where ABC does all its work. So the entire gap between RTL and netlist reduces to one question: do the flops correspond?

The corollary that saves the project from a research problem: **do not recover buses.** Synthesis flattened every word into unrelated single-bit nets named `_1234_`; bit-level→word-level lifting is genuinely hard and entirely unnecessary — the word structure comes from the RTL side of ρ, and the netlist side stays bits forever.

## What ρ must record

- **The bijection**, modulo the two legal deviations: constants (`opt_dff` removes a flop whose input is provably constant — the RTL bit maps to a constant, and the *proof* that it was constant is part of the certificate) and clones (resizer fanout duplication — one RTL bit, several netlist flops, all provably equal).
- **Per-bit polarity** — [02](02-licensed-deletions.md)'s inverter absorption can leave a netlist flop storing the *negation* of its RTL counterpart.
- **Reset correspondence**: the bisimulation is stated from reset-reachable states, so ρ must map RTL initial states to netlist post-reset states — with deliberately-uninitialised bits on both sides refining the spec's reset nondeterminism ([00](00-netlist-object.md)) rather than demanding equality of X.

## What threatens ρ

Yosys's `opt_dff`/`opt_merge` can remove constant-driven flops and merge duplicated ones, and **Yosys emits no SVF-equivalent** — the commercial flow's hint file recording exactly the register transformations, absent here. The flow's configuration is favourable (retiming off — the one transformation that destroys register boundaries wholesale — and `SYNTH_BUFFERING 0`), but favourable is not known.

## The decision procedure: instrument the synthesis

**Do this before anything else in the project.** Versions are pinned exactly (the toolchain manifest in [findings](../findings.md)); Yosys is single-threaded and essentially deterministic; ABC's seeds are fixed by default. Because the flow is re-runnable at will, the experiment is direct: instrument it to **dump ρ as it runs** — log every `opt_dff`/`opt_merge` action, emit the name mapping before mangling — and the witness is an output of the same run that produces the netlist of record. This is also the first concrete instance of the project's endgame — tools patched to emit certificates — arriving early because it needs only logging, not proof.

The nondeterminism concentrates in P&R (multithreaded routing, placement seeds, hash order, floating point), which is **function-preserving** — a different placement is harmless, and one verifies the layout the flow produced rather than demanding reproducibility of it. Synthesis, the stage that would actually hurt, is the deterministic one. Fortunate, and worth stating as the reason the witness is expected clean.

A determinism check (same run, twice, same netlist) is still worth pinning as a regression: it is what makes "the netlist of record" a well-defined phrase.

## Obligations

1. Run the instrumented synthesis; extract ρ; pin the determinism regression.
2. Define the ρ format (bijection + constants-with-proofs + clone classes + polarity + reset map) as the interface [04](04-equivalence-certificates.md) consumes.
3. If reproduction fails: fall back to *inference* — name-hint matching plus simulation-based candidate pairing, then per-pair verification. Strictly worse (the witness becomes a search result), but the verification step is the same either way.

*Interface (base case).* The reset map recorded in ρ is the [`S-reset`](../seams.md#s-reset--matched-reset) seam: the base case of L5's temporal lift, `rename ρ resetF = resetR` ({{#lean reset_corr}}). It is the one `sorryAx` in the end-to-end theorem's axiom base — the induction anchor without which the two machines could agree step-for-step yet start from unrelated states. [L4/03](../L4-rtl-semantics/03-x-and-reset.md)'s "no flop carries a power-up value" is the necessary precursor, not the ρ-image equality itself.

## Effort

The experiment: days to weeks of flow wrangling. It is the highest information-per-effort action available in the entire project, which is why the repository README's "where to start" lists it first.
