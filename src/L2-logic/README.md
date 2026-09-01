# L2 — Netlist ↔ RTL equivalence

> **Node — the synchronous machine:** flops plus combinational logic over a Boolean vector, `Mealy(N)` ([00](00-netlist-object.md)), well-defined only under the standing **well-formedness** hypothesis that survives the digital crossing ([01](01-well-formedness.md)). **Edge up — the CEC (a *horizontal* equivalence, not an abstraction step):** `Mealy(N) ≈ρ ⟦RTL⟧` — the netlist machine equals the RTL machine under a register correspondence ρ, via licensed deletions ([02](02-licensed-deletions.md)), ρ ([03](03-register-correspondence.md)), the equivalence certificates ([04](04-equivalence-certificates.md)), and the hard cones ([05](05-hard-cones.md)). Note the proof-order inversion: this edge *consumes* L3's object `⟦RTL⟧`, so it is proved after L3 despite sitting below it in the tower — numbering is artifact altitude, not logical dependency. (The book's top-down reading order happens to agree: L3's chapters precede these.)

## Background

Synthesis compiled the emitted RTL into the netlist the flow hardens: 51,359 standard-cell instances (drawn from 96 cell types) with mangled names and aggressively restructured logic, growing further in place-and-route as clock trees, hold buffers, and physical cells are inserted. This layer proves the compilation preserved meaning — not by trusting the tool, but by checking certificates the tool's run can be made to emit. The route: define the netlist's semantics ([00](00-netlist-object.md)), check it is electrically sane ([01](01-well-formedness.md)), delete the instances that compute nothing under explicitly licensed theorems ([02](02-licensed-deletions.md)), extract the register correspondence from the flow's own run ([03](03-register-correspondence.md)), and prove per-register-boundary equivalence by certificate, with exploratory SAT confined to where no certificate exists ([04](04-equivalence-certificates.md), [05](05-hard-cones.md)).

## Statement

There is a register correspondence `ρ` — a bijection between RTL state elements and netlist flops, up to `opt_dff`-eliminated constants and resizer cloning (its existence is exactly **F5**) — such that, after the three licensed deletions,

```
Mealy(N) / (delete PHYSICAL · collapse clock to the global tick · collapse buffers)
    is bisimilar under ρ to   ⟦RTL⟧,   from matched reset states.
```

Established by **certificates**, with exploratory SAT confined to where no certificate exists. The `N` here is the shared object of [the overview's tower](../overview.md#the-spec-tower): one parse of `ChipTop.mapped.v` (and its post-P&R successor) serves L1's LVS target, L1's STA subject, and this theorem's left-hand side.

## Subcomponents

| | | status |
|---|---|---|
| [00](00-netlist-object.md) | `N` and `Mealy(N)` — ~20-production format, ~30-line semantics, S1 derived not posited | weeks; build first |
| [01](01-well-formedness.md) | **W1–W4** — the semantics' preconditions, measured on the hardened netlist | checker to re-run |
| [02](02-licensed-deletions.md) | The physical/clock/buffer deletions, each with its licence; the SRAM macros as holes with open collateral | weeks |
| [03](03-register-correspondence.md) | ρ and **F5**; reproduce-the-synthesis as the decision procedure | **the project's first experiment** |
| [04](04-equivalence-certificates.md) | CEC by certificate: ABC's trail instrumented, NPN library verified once, LRAT residue | months |
| [05](05-hard-cones.md) | Arithmetic by width-generic template theorems, PAC demoted to trail-loss fallback; the contingency table → certificate-of-absence | template inductions: weeks |

## Interfaces

**Consumes:** the hardened netlist, RTL, `⟦·⟧` (L3), the synthesis flow, per-cell Boolean functions (L0). **Exports:** to L1, `N` with identified registers/clock/reset; to L3, the licence to reason about `⟦RTL⟧` instead of the netlist.

## Axioms introduced

**None surviving.** S1 (netlist semantics) is *derived* — per-cell Boolean shadows (L1/06) + the bridge theorem (M5) + LVS (L1) yield it as a conclusion ([00](00-netlist-object.md)) — and X1 (parser fidelity) is an ordinary verified-parser obligation; both are in [Axioms' Discharged table](../axioms.md#discharged-and-retired). **F5** (does ρ exist?) is the layer's load-bearing unknown, decidable by [03](03-register-correspondence.md)'s experiment.

## The layer's shape

Everything reduces to the register boundary. Only ports and state elements need correspondence — internal restructuring is exactly what CEC absorbs — so the RTL-to-netlist gap *is* the question "do the flops correspond?" (F5), and every other file supports answering or exploiting it: 00–01 make the two sides comparable objects, 02 shrinks the problem 13×, 04 checks the cones between corresponded registers, 05 handles the cones where checking needs a different calculus. The methodological corollary: **never reconstruct word structure from bits** — words live on the RTL side of ρ; and never compare against an independently-written model — structural similarity is what makes any of this tractable.

## The proof, structured

Take one tiny sequential circuit — a flop `q` whose next value is `¬((a·b)+c)` — and follow that *object* down through the layers: a behavioural expression, then a cell netlist, then transistors.

<svg viewBox="0 0 900 252" style="max-width:100%;height:auto;display:block;margin:1.2em 0" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="one tiny circuit through the layers">
  <defs>
    <marker id="a" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L4,3 L0,6 Z" fill="currentColor"/></marker>
    <style>
      .s{stroke:currentColor;stroke-width:1.3;fill:none}
      .f{fill:currentColor;fill-opacity:.06;stroke:currentColor;stroke-width:1.3}
      .w{stroke:currentColor;stroke-width:1.2;fill:none}
      .aw{stroke:currentColor;stroke-width:1.3;fill:none;marker-end:url(#a)}
      .t{fill:currentColor;font:600 12px system-ui,sans-serif;text-anchor:middle}
      .h{fill:currentColor;font:700 12px system-ui,sans-serif}
      .c{fill:currentColor;opacity:.62;font:400 11px system-ui,sans-serif}
      .p{fill:currentColor;font:400 10.5px system-ui,sans-serif}
    </style>
  </defs>
  <!-- ===== Panel A: RTL / behavioural ===== -->
  <text class="h" x="24" y="24">① RTL — behavioural</text>
  <text class="p" x="30" y="97">a</text><text class="p" x="30" y="109">b</text><text class="p" x="30" y="174">c</text>
  <!-- AND -->
  <path class="s" d="M60,86 h12 a13,13 0 0 1 0,26 h-12 z"/><text class="t" x="70" y="103" style="font-size:13px">&amp;</text>
  <path class="w" d="M40,93 H60 M40,105 H60"/>
  <!-- OR -->
  <path class="s" d="M120,120 q12,0 22,13 q-10,13 -22,13 q6,-13 0,-26 z"/><text class="t" x="130" y="137">≥1</text>
  <path class="w" d="M85,99 H108 V126 H122"/>
  <path class="w" d="M40,170 H108 V140 H121"/>
  <!-- NOT -->
  <path class="s" d="M168,121 l20,12 l-20,12 z"/><circle class="s" cx="192" cy="133" r="3.5"/>
  <path class="w" d="M144,133 H168"/>
  <!-- flop -->
  <rect class="f" x="212" y="120" width="30" height="26" rx="4"/><text class="t" x="227" y="138">q</text><path class="s" d="M212,142 l7,-6 v6 z"/>
  <path class="aw" d="M196,133 H212 V132"/>
  <text class="c" x="30" y="238">q′ = ¬( (a·b) + c )   — the next-state function</text>
  <!-- edge A->B -->
  <path class="aw" d="M272,132 H322"/><text class="c" x="297" y="124" text-anchor="middle">synthesize</text><text class="c" x="297" y="150" text-anchor="middle">+ map</text>
  <!-- ===== Panel B: netlist cells ===== -->
  <text class="h" x="336" y="24">② netlist cells</text>
  <text class="p" x="346" y="104">a</text><text class="p" x="346" y="134">b</text><text class="p" x="346" y="164">c</text>
  <rect class="f" x="372" y="92" width="88" height="80" rx="6"/><text class="t" x="416" y="136" style="font-size:13px">AOI21</text>
  <text class="p" x="378" y="106">A1</text><text class="p" x="378" y="136">A2</text><text class="p" x="378" y="166">B1</text><text class="p" x="452" y="136" text-anchor="end">Y</text>
  <path class="w" d="M356,100 H372 M356,130 H372 M356,160 H372"/>
  <rect class="f" x="500" y="112" width="52" height="46" rx="5"/><text class="t" x="526" y="139">DFF</text><path class="s" d="M500,154 l7,-6 v6 z"/>
  <path class="aw" d="M460,132 H500"/>
  <path class="w" d="M552,135 H566"/><text class="p" x="572" y="139">q</text>
  <text class="c" x="336" y="238">AOI21 + DFF   ·   ρ: this flop ≙ register q</text>
  <!-- edge B->C -->
  <path class="aw" d="M596,132 H640"/><text class="c" x="618" y="124" text-anchor="middle">cell =</text><text class="c" x="618" y="150" text-anchor="middle">switch net</text>
  <!-- ===== Panel C: one CMOS cell ===== -->
  <text class="h" x="640" y="24">③ one CMOS cell</text>
  <path class="s" d="M648,56 H852"/><text class="p" x="648" y="50">VDD</text>
  <path class="s" d="M648,200 H852"/><text class="p" x="648" y="213">GND</text>
  <!-- Y output node + rail -->
  <path class="w" d="M707,128 H812"/><circle cx="742" cy="128" r="3" fill="currentColor"/><text class="p" x="816" y="132">Y</text>
  <!-- pull-up (PMOS): (a || b) in series with c, VDD -> Y -->
  <rect class="s" x="694" y="70" width="26" height="14" rx="3"/><text class="t" x="707" y="81" style="font-size:9.5px">a</text>
  <rect class="s" x="726" y="70" width="26" height="14" rx="3"/><text class="t" x="739" y="81" style="font-size:9.5px">b</text>
  <path class="w" d="M707,56 V70 M739,56 V70 M707,84 V96 M739,84 V96 M707,96 H739"/>
  <rect class="s" x="710" y="102" width="26" height="14" rx="3"/><text class="t" x="723" y="113" style="font-size:9.5px">c</text>
  <path class="w" d="M723,96 V102 M723,116 V128"/>
  <text class="p" x="760" y="92">PMOS · closed@0</text>
  <!-- pull-down (NMOS): (a series b) || c, Y -> GND -->
  <rect class="s" x="694" y="140" width="26" height="14" rx="3"/><text class="t" x="707" y="151" style="font-size:9.5px">a</text>
  <rect class="s" x="694" y="162" width="26" height="14" rx="3"/><text class="t" x="707" y="173" style="font-size:9.5px">b</text>
  <path class="w" d="M707,128 V140 M707,154 V162 M707,176 V200"/>
  <rect class="s" x="730" y="150" width="26" height="14" rx="3"/><text class="t" x="743" y="161" style="font-size:9.5px">c</text>
  <path class="w" d="M743,128 V150 M743,164 V200"/>
  <text class="p" x="762" y="162">NMOS · closed@1</text>
  <text class="c" x="640" y="238">static CMOS · dual nets ⇒ Y = ¬((a·b)+c)</text>
</svg>

**Definitions.**

- `R`, `I`, `O` — the RTL register bits, input bits, output bits.
- `⟦RTL⟧` (from L3) — a Mealy machine on states `𝔹^R`: a next-state function `δ_r : 𝔹^R × 𝔹^I → 𝔹` for each `r ∈ R`, and output functions `λ_o`.
- `N` — the hardened netlist; `F` its flip-flops. Each cell instance denotes a Boolean function, its Liberty entry.
- `N_f : 𝔹^F × 𝔹^I → 𝔹` — the function of flop `f`’s combinational fan-in cone (cell functions composed along the nets). These define `Mealy(N)`.
- `ρ : R → F` — a bijection; `ρ(r)` is the flop holding bit `r`. For a netlist state `s ∈ 𝔹^F`, `s∘ρ ∈ 𝔹^R` is the RTL state read off the flops.
- `s0, …, s7` — the intermediate networks at the boundaries of the synthesis (ABC) script, the eight snapshots `cec/trail-cec.sh` records. Flops are mapped (`dfflibmap`) *before* ABC, so every `s_k` is a **combinational** network over the *same* flop boundary `F` — this is the no-retiming fact. `s0` = the front-end output (`proc`/`flatten`/`memory`/`opt`/`techmap`); then `s1` after `fx`, `s2` after `mfs`, `s3` after `strash`, `s4` after the rewrite/refactor/balance block, `s5` after the `fraig` sweep, `s6` after `amap`, `s7` after `&dch`/`&nf`. Each `s_k` thus defines a cone function per flop; `s_k ≡ s_{k+1}` means these agree for every flop.

**Goal.**  for every `r ∈ R` (write `f = ρ(r)`) and all `(s, i) ∈ 𝔹^F × 𝔹^I`:  `N_f(s, i) = δ_r(s∘ρ, i)`  (and `N_o = λ_o` under `ρ`, for outputs). A combinational identity — the one-step `ρ`-commutation; the lift to trace equivalence is L3’s (foot of proof).

Each leaf (▸) is a tool run whose output is a certificate we can independently check, or a checker we assert correct. Status: <span style="color:#1a7f37">●</span> holds · <span style="color:#9a6700">◐</span> partial · <span style="color:#cf222e">○</span> open.

**Proof.**

- **1. `Mealy(N)` is well-defined** — each `N_f` is total. <span style="color:#9a6700">◐</span>
    - **1.1 · [00](00-netlist-object.md)** each cell denotes its Liberty function (this fixes the cone composition; call it **S1**). ▸ `celltopo` derives each library master’s function from its transistor switch-network and asserts equality to Liberty; the derivation *is* the certificate (the conducting-path formula), independently checkable. <span style="color:#1a7f37">●</span> 311/437 masters · <span style="color:#cf222e">○</span> flops, tristate.
    - **1.2 · [01](01-well-formedness.md)** `N`’s combinational graph is acyclic and single-driven (**W1–W4**), so composing 1.1 along the nets terminates in a total `N_f`. ▸ the W1–W4 checker — finite structural checks on `N`; checker asserted correct. <span style="color:#9a6700">◐</span>
- **2. `ρ` is a bijection `R → F`** (**F5**). ▸ **[03](03-register-correspondence.md)** the flop→name table read from the Q-nets; certificate checkable as injective and onto `R`. <span style="color:#1a7f37">●</span> 10,873/10,915. *Figure: `DFF` ≙ register `q`.*
- **3. `N ≡ N′` cone-wise**, where `N′` drops the physical / clock / buffer cells. ▸ **[02](02-licensed-deletions.md)** per class: physical cells drive no logic net; buffer/clock cells have function = identity (by 1.1) — one checkable certificate each. <span style="color:#9a6700">◐</span>
- **4. `N′_f(s, i) = δ_r(s∘ρ, i)`** — via the pass trail. *Figure: the `AOI21` cone computes `¬((a·b)+c)`.*
    - **4.1** adjacent snapshots are cone-equal, `s_k ≡ s_{k+1}`. ▸ **[04](04-equivalence-certificates.md)** their miter as CNF, UNSAT by `minisat` (modules) / ABC `cec` (die); exact passes one miter each, `mfs` **6,172**. The CNF is the certificate; correctness = an independent solver’s UNSAT (miter polarity falsification-tested). <span style="color:#1a7f37">●</span> `s0 … s7`.
    - **4.2** hence `s0 ≡ s7` (4.1, transitivity); and `s7 ≡ N′`, since the trailing `buffer`/`upsize`/`dnsize` are function-preserving and the P&R inserts are exactly step 3’s deletions. <span style="color:#1a7f37">●</span>
    - **4.3** `s0`’s cones equal `δ` (the front end `RTL → s0`: `proc` / `techmap` / `opt`). ▸ no certificate yet. <span style="color:#cf222e">○</span>
    - **⇒** 4.2 gives `N′_f = ` (`s0`-cone); with 4.3, `= δ_r`. Conditional on 4.3.
    - **[05](05-hard-cones.md)** arithmetic cones (mul / div) take the *same* 4.1 equalities via width-generic template theorems, where SAT starves. <span style="color:#9a6700">◐</span>
- **5. Goal.** `N_f =` (by 3) `N′_f =` (by 4) `δ_r(·∘ρ)`; well-defined by (1), quantified over all of `R` by the bijection (2). ∎  Sound modulo the open leaves **4.3** (front end) and the **1.1** master-coverage gap.

**Lift (L3, not here).** With the reset-bit certificate `reset_f = reset_r` (**[03](03-register-correspondence.md)**, <span style="color:#cf222e">○</span>; the `IBuf` unreset residual is its failure mode), the Goal lifts to `Mealy(N) ≈ρ ⟦RTL⟧` by one cycle-induction step in L3 — trivial because `ρ` shares the state.

## Open problems

1. **F5** — run [03](03-register-correspondence.md)'s reproduction; both outcomes are results.
2. The ABC trail patch and checker ([04](04-equivalence-certificates.md)) — the cheapest site anywhere in the project for the congruence-certificate architecture.
3. The mul/div parameter check ([05](05-hard-cones.md)) — confirms the multiplier stays iterative, keeping the hard problem class away.

## First experiments

**Instrument the synthesis** ([03](03-register-correspondence.md)) — the flow is ours to re-run, so ρ is logged, not excavated. Alongside: promote W1–W4 to lemmas ([01](01-well-formedness.md)), and state the SRAM macro contracts ([02](02-licensed-deletions.md)).

## Effort

6–9 months; the most likely place for an early concrete result after L1's SDC work. Cost scales with the certificate *trail length*, not the design size.

## Reading

[Kuehlmann](../bibliography.md#kuehlmann-2002)/[Brand](../bibliography.md#brand-1993) lineage on SAT sweeping; ABC's `rewrite`/`refactor`/`resub`. [Kaufmann & Biere](../bibliography.md#kaufmann-biere-2019) on PAC certificates for multipliers. [CompCert](../bibliography.md#compcert-2009) for the verified-pass vs validated-pass calculus — they *validated* register allocation for exactly the reasons [04](04-equivalence-certificates.md) validates the rewrite trail.
