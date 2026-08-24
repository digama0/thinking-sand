# Thinking Sand

### How to verify a computer down to physics

**📖 Read the book: [digama0.github.io/thinking-sand](https://digama0.github.io/thinking-sand/)**

**🔬 Explore the die: [the interactive die explorer](https://digama0.github.io/thinking-sand/explorer.html)** — pan and zoom the target chip's actual routed layout, from the 3.6 mm die down to individual transistors, rendered from `ChipTop.def` and the cell GDS.

> *We tricked sand into thinking. This repository is the audit of the trick.*

**What this is.** Between "my program ran correctly" and "electrons obey Maxwell's equations" stands a tower of trust: the instruction set means what its manual says; the processor implements the instruction set; the netlist computes what the RTL describes; the digital story the netlist tells is what the analog circuit actually settles to; the circuit is what the geometry realises; the geometry is what the fab printed; and the transistors do what the device models claim. Industrial practice verifies one or two storeys of this tower and takes the rest on faith — reasonably, but the faith is unaudited. This repository is a scoping study for auditing *all of it*: what it would take to produce a machine-checked proof that one specific, physical, purchasable chip runs its programs correctly, starting from field equations over the silicon and ending at the instruction set, with every claim that cannot be a theorem recorded, classified, and priced in an explicit ledger.

**What it is not**: the proof itself. Carrying it out is a decade-scale project; the deliverable here is the map — for each of eight layers, what the theorem is, how it would be proved, what it rests on, and what is genuinely unknown. Paper-length per layer, book-length overall. The organising principle: with unbounded proof capacity, everything merely hard collapses to time, and what remains — the assumptions no proof can reach — *is* the result. That ledger is [Axioms](src/axioms.md). The study is grounded throughout in the artifacts the open flow produces for a real design — regenerated from pinned sources rather than inherited, for a core that has itself been fabricated dozens of times; the numbers measured off them, including a few genuine gaps found, are in [Findings](src/findings.md).

**Where to read**: the [introduction](src/introduction.md) — history, context, the target, and the layer tour — is the front page of the rendered book; [overview.md](src/overview.md) is the mathematical content, the top-level statement and how the eight layers compose into it. This file covers project structure and tooling. Unfamiliar terms are in the [glossary](src/glossary.md).

The framing throughout is **validation of an existing design**, not design of a new one. We assume the designers applied best practices that produce the error bounds needed to push the argument through; the job is to check that assumption, not to re-engineer the artifact. In practice, we may find that the original designers cut corners and so we may need to make minor modifications to get the theorem to hold. But we would like to lean on the wisdom of the elders whenever possible.

## Target

**[Chipyard](https://github.com/ucb-bar/chipyard)'s `TinyRocketConfig` on [SKY130](https://github.com/google/skywater-pdk), hardened by the flow in this repository.**

The processor is [**Rocket**](https://github.com/chipsalliance/rocket-chip) — the original RISC-V implementation, begun at Berkeley alongside the ISA itself, and the lineage core of the ecosystem (commercial RISC-V cores descend from it; it has been fabricated dozens of times). The `TinyRocketConfig` is a single 5-stage in-order **RV32IMAC** core with machine and user modes and physical memory protection, a 4 KiB instruction cache, a 16 KiB tightly-integrated data memory, a [**TileLink**](https://github.com/chipsalliance/tilelink) interconnect, a standard RISC-V debug module reached over JTAG, CLINT and PLIC interrupt controllers, and a UART — with off-chip access carried by a serialised TileLink port at the pads and the clock supplied by the board (no on-die PLL). Chosen because the full chain is open and *regenerable* — Chisel RTL through FIRRTL, synthesis, place-and-route, GDS, timing and constraints — on an open PDK, for a realistic core rather than a toy. **Simplicity is not the goal, realism is**: the costs are recorded where they bite (machine-emitted SystemVerilog from a three-stage compiler pipeline; a pipeline and a cache in the L5 refinement proof; generators whose semantics live in their implementation) and priced rather than designed away.

The design side is the open stack the hardware-research community has consolidated around: [**Chisel**](https://www.chisel-lang.org/) (a Scala-embedded HDL) elaborates to [**FIRRTL**](https://github.com/chipsalliance/firrtl-spec), which [**CIRCT**](https://github.com/llvm/circt)'s `firtool` lowers to SystemVerilog; [**Hammer**](https://github.com/ucb-bar/hammer) drives [**Yosys**](https://github.com/YosysHQ/yosys) for synthesis and [**OpenROAD**](https://github.com/The-OpenROAD-Project/OpenROAD) for place-and-route, with [**Magic**](http://opencircuitdesign.com/magic/), [**KLayout**](https://www.klayout.de/) and [**Netgen**](http://opencircuitdesign.com/netgen/) for the geometric and connectivity signoff, and on-chip memories from the open [**SRAM22**](https://github.com/rahulk29/sram22) generator. Two hardening runs are kept: one on OpenRAM-style macros through librelane, and `rocket-sram22` — the SRAM22 build that is the flow of record. Every input is pinned by commit and checksum; every artifact this study measures (RTL, netlist, GDS geometry, timing reports, constraint files) is regenerated by the flow — see [Data provenance](src/data-provenance.md).

## Repository map

| | |
|---|---|
| [introduction.md](src/introduction.md) | the setup: the tower of trust, history and practice, the target, the layers in prose |
| **[overview.md](src/overview.md)** | the statement, the dispatch, how the layers compose |
| [axioms.md](src/axioms.md) | what the result would rest on — plus M1–M8, the open mathematics, kept separate |
| [findings.md](src/findings.md) | every number measured off the real artifacts, with provenance |
| [bibliography.md](src/bibliography.md) | one reference list; author mentions in the text link to per-entry anchors |
| [src/data-provenance.md](src/data-provenance.md) | what gets fetched, from which pinned commits |

Layers, bottom-up:

| | | effort |
|---|---|---|
| **L0** [device physics](src/L0-device-physics/README.md) | transistor network ⟹ Boolean function; the error model | 1–3 yr |
| **L1** [geometry](src/L1-geometry/README.md) | GDS ⟹ netlist + RC enclosures; DRC as theorem hypotheses | 2–4 yr |
| **L2** [timing](src/L2-timing/README.md) | timing closure ⟹ the synchronous abstraction is sound | 1–1.5 yr |
| **L3** [netlist equivalence](src/L3-netlist-equivalence/README.md) | shipped netlist ≡ RTL, by certificate not search | 6–9 mo |
| **L4** [RTL semantics](src/L4-rtl-semantics/README.md) | the synthesisable subset this design actually uses | 3–6 mo |
| **L5** [microarchitecture](src/L5-microarchitecture/README.md) | RTL refines the ISA — the irreducible content | 1–2 yr |
| **L6** [ISA](src/L6-isa/README.md) | what the specification *is*, including the parts that exist only as prose | 6–9 mo |
| **L7** [system](src/L7-system/README.md) | `Sys(F)` and `obs` — the pad-trace spec the top statement quantifies over | ~6 mo |

Effort figures are for one competent person and are the sums of the per-subcomponent estimates (the pre-decomposition guesses ran ~2× higher; the decomposition revised them). Shared infrastructure — the proof framework, automation, checker integrations — is priced separately in the overview at 1–2 yr; sequential total ≈ 8–15 person-years. All eight layers are decomposed into numbered subcomponent files, one per major proof obligation. Each layer README opens with a **spec block** — spec below, spec above, theorem or definition — keyed to [the overview's spec tower](src/overview.md#the-spec-tower).

## Tooling

The extractors and scoreboards run from the repository root with no dependencies beyond Python 3, `tclsh`, `curl`, and (for the reflow tool) `python-markdown`. The obligations still stubbed need real EDA tools; [`tools/install-toolchain.sh`](tools/install-toolchain.sh) installs those.

### Install the EDA toolchain — [`tools/install-toolchain.sh`](tools/install-toolchain.sh)

```sh
tools/install-toolchain.sh --list        # what each tool unblocks, and why
tools/install-toolchain.sh --no-root     # everything except OpenSTA
tools/install-toolchain.sh --only sta    # just OpenSTA (apt + source build)
```

Installs yosys/verilator/iverilog/SymbiYosys (OSS CAD Suite), `riscv-none-elf-gcc`, `sbt`, `mdbook` and OpenSTA into `~/.local/thinking-sand` (override with `--prefix`), then `source <prefix>/env.sh`. **Versions are pinned and sha256-verified** for the same reason the data SHAs are: a Findings number produced by a floating tool is a number nobody can reproduce. Four of the five groups are upstream prebuilt tarballs and need no root; only OpenSTA is built from source, mirroring its own `Dockerfile.ubuntu24.04`. Installing a tool removes a precondition — it does not discharge an obligation, and the scoreboard rows stay `TODO` until a checker uses it.

### Generate the design artifacts — [`tools/build-rocket.sh`](tools/build-rocket.sh)

```sh
tools/build-rocket.sh          # elaborate TinyRocketConfig: Chisel → FIRRTL → SystemVerilog
```

**Nothing is fetched that can be generated.** `build-rocket.sh` elaborates the RTL cone; the physical run under [`flow/rocket-sram22/`](flow/rocket-sram22) hardens it through synthesis, place-and-route, and signoff to GDS. Every input is a pinned commit or checksum — [Data provenance](src/data-provenance.md) enumerates them (Chipyard, `firtool` 1.75.0, SRAM22, Hammer, the SKY130 PDK via ciel, riscv-opcodes). **Refs are pinned SHAs, not branches** — Findings quotes exact instance counts, census numbers and Liberty values off the generated artifacts, so a floating pin would silently invalidate them. If you bump a pin: re-run the flow, re-run the checkers, **and re-derive Findings** — never one without the other.

### The layer scoreboards — `tools/check-l0.py` … `check-l7.py`

```sh
tools/check-all.py           # every layer, L7 down to L0
tools/check-l2.py            # one layer
tools/check-all.py --list    # the obligation census without running anything
tools/check-all.py --md      # the scoreboard as a book page
```

**The executable table of contents of each layer's obligations.** Every obligation the book states appears in its layer's checker exactly once: as a running check (`PASS`), a check confirming a recorded adverse finding (`FINDING` — expected, e.g. the failing signoff corners), a documented stub (`TODO`, with what it is blocked on named), or an axiom-register entry no program can reach (`EXTERN`). `FAIL` means the shipped data contradicts something recorded — the checkers are also regression tests on Findings itself, and have already corrected it twice (the L4 construct census, the macro count). This is the working surface of the current phase: checkers, not proofs. **The rendered book embeds the live verdicts**: `build-book.sh` runs the suite over the generated flow artifacts and writes `tools/check-all.py --md` into the book's [Scoreboard appendix](src/SUMMARY.md), so the published page reports the checker results of the same commit it was built from.

### Structural checks on the netlist — [`tools/netgraph.py`](tools/netgraph.py)

```sh
tools/netgraph.py flow/rocket-sram22/runs/gds3/06-yosys-synthesis/ChipTop.nl.v
```

Runs W1 (one driver per net), W2 (no floating reads), W3 (acyclicity), W4 (physical-cell inertness) — L3's well-formedness obligations — over the 61,360-cell synthesis netlist (and the 203,027-cell post-route netlist, where two-thirds is physical fill). Driven by `check-l3.py`; the new `routecheck.py` re-verifies the router's no-opens/no-shorts witness from the routed DEF.

**It exits non-zero on a pin name it does not recognise rather than guessing a direction.** A misclassified output silently turns real contention into a clean bill of health, so the pin-direction table (`sky130_fd_sc_hd` cells plus the SRAM22 macro pins) is declared, not inferred. Re-pointing it at a different cell library is a deliberate act.

### GDS inspection — [`tools/gdsdump.py`](tools/gdsdump.py), [`tools/bbox.py`](tools/bbox.py)

```sh
tools/gdsdump.py <file>.gds     # record census, layers, elements, UNITS
tools/bbox.py    <file>.gds     # per-layer bounding boxes in µm
```

Pure-Python GDSII record parsers — the format is simple enough that a dependency isn't worth it, and reading the bytes directly is how several Findings entries were established. For the cell-level geometry behind the [die explorer](src/explorer.md), `tools/extract-cells.py` pulls per-master polygons from the PDK GDS with `gdstk`.

### Build the book — [`tools/build-book.sh`](tools/build-book.sh)

```sh
tools/build-book.sh          # needs mdbook; renders to book/index.html
```

The book's sources live in [`src/`](src/overview.md) (the conventional mdBook layout), with [SUMMARY.md](src/SUMMARY.md) as the table of contents and **the introduction as the front page** — this README stays at the root as the GitHub landing page and is not a chapter. The script checks SUMMARY and the chapter set agree in both directions (mdBook rewrites `.md` links to `.html` unconditionally, so a present-but-unlisted file would 404), builds, and copies `tools/` into the output so the raw-file links above resolve on Pages; `data/` stays outside `src/` because mdBook copies everything under its source directory into the output. [A GitHub Actions workflow](.github/workflows/book.yml) builds and deploys to GitHub Pages on every push to `master`; enable Pages with source "GitHub Actions" in the repository settings once a remote exists.

## Where to start work

**The current working phase is checkers, not proofs.** The near-term deliverables are correct programs that go over the shipped artifacts and validate what the designers (and our theorem statements) claim — each checker the executable form of a future proof obligation. Proof-kernel integration and the choice of proof language are deliberately deferred; nothing below requires them.

Several of the cheapest experiments are now done and live in the scoreboard: the flow is reproduced (it *is* the flow of record, so the register correspondence F5 is settled — recoverable straight from the netlist's Q-nets); `celltopo.py` certifies every combinational cell's transistors compute its Liberty function; `spicecheck.py` screens the Liberty delays against SPICE; the scoped CEC closes RTL≡netlist on a real cone; and `routecheck.py` re-verifies the router's no-opens/no-shorts witness. What remains, cheap first:

1. **The decoder partition** (L6). Diff the generated Rocket decoder's legal instruction set against the standard's machine-readable encodings ([riscv-opcodes](https://github.com/riscv/riscv-opcodes)), both widths — where implementation and spec agree, and where the unspecified-behaviour "choice register" lives.

2. **The memory-map diff** (L7). The RTL's actual address decode against the generated device tree and per-device register maps — a three-way agreement check on where each device answers.

3. **The cell-master LVS** (L1). celltopo has the device→function half; the remaining half is extracting each of the ~125 masters' polygons from the GDS and checking them against the CDL — a finite, amortised obligation that composes with the routing witness to close L1's connectivity story.

Larger, if you want the irreducible content: the **L5 inductive invariant** — the one thing no tool produces and no lattice argument shortcuts — is where the refinement proof actually lives. And within L1, [L1/01](src/L1-geometry/01-topology-preservation.md) (the sandwich theorem — self-contained computational geometry) and [L1/05](src/L1-geometry/05-geometric-checks.md) (G1–G6, near-linear checks) stay cheap.


## Conventions

- Each layer directory has a `README.md` with the same sections: statement, interfaces, axioms introduced, established, open problems, first experiments, effort, reading.
- Layers decompose into numbered subcomponents (`00-…md`, `01-…md`), one per major proof obligation, indexed from the layer README.
- Every chapter — the overview, each layer README, and every subcomponent — opens with a **Background** section explaining, for a reader from outside the chapter's field, the concepts and techniques it uses (layer-level ones are brief orientations; subcomponent ones do the real teaching). The book's required expertise intersection is empty; the Backgrounds are what make it readable anyway.
- Prose is **unwrapped** — one source line per paragraph. (The reflow tool that enforced this was retired; keep the convention by hand.)
- Numbers taken from real artifacts are marked as such in Findings and should be re-derived rather than trusted when they matter.
- Author citations link into Bibliography by anchor.
- Findings that *contradict* the scoping are kept, labelled, and promoted — F1–F5 in Axioms exist because the shipped design does not satisfy assumptions the documents had been making.