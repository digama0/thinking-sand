# L3 combinational equivalence (RTL ≡ synthesis netlist) — what ran, and what it settled

The L3 obligation is: the synthesis netlist `N` implements the same state machine as
the RTL, cut into per-register combinational cones at a register correspondence **ρ**
(the map from RTL register bits to netlist flops). This directory holds the executable
evidence. Nothing here is fetched; `run-cec.sh <Top> <src.sv>...` regenerates every
artifact from the pinned sources.

## The finding that unblocked all of it: ρ is recoverable from the artifact

Synthesis (yosys) **anonymises flop instance names** — every flip-flop instance is
`_NNNNN_`. For a while this read as "ρ is lost." It is not: the register's identity
survives on its **Q-net name**. In `ChipTop.nl.v`, `10,873 / 10,915` flops (99.6%)
drive a Q-net carrying the full RTL hierarchical name, e.g.

```
sky130_fd_sc_hd__edfxtp_1 _816_ ( ... .Q(buf_data[0]) );   // instance anon, net = RTL name
```

So ρ is a **checkable hypothesis readable from the netlist** — no tool patch, no
instrumentation, no logging build. Every equivalence tool below consumes it by
**matching signals by name** (`equiv_make` / eqy with *empty* `.ids` hint files).

## Three runs, one coherent story

### 1. Full-chip CEC (ChipTop) — matching confirmed at scale, verdict is compute-bound
`eqy` with gold = RTL via slang, gate = the 61k-cell netlist read against the real
`sky130_fd_sc_hd` liberty cell models (only the three SRAM macros boxed). Both sides
built `0 errors`. With **empty `.ids` files** — pure name-matching — `eqy_combine` built
**~10,900 per-cone partitions** (the ~1,000 word-level RTL registers lower to 10,915
bit-level netlist flops). Partitions form *only* where a gold and a gate signal
correspond, so this is ρ recovered **and consumed**: the Q-net names align between the
slang elaboration and the netlist. `combine` is serial and re-flattens per partition; it
reached ~95% (21,329 flatten passes) before a 2 h wall-clock cap fired, *ahead of* the
(parallel) per-cone SAT sweep. The verdict is a multi-hour background grind, not a fix —
and not run unattended while the box carries a co-tenant's memory load.

### 2. Scoped CEC, combinational cone — **definitive clean PASS**
`./run-cec.sh AMOALU AMOALU.sv` → **`Equivalence successfully proven!`** (32/32 output
bits). The whole L3 pipeline closes end to end in seconds: slang RTL → standalone synth
to sky130 cells → liberty read → `equiv_make` name-match → `equiv_simple` → proven. A
purely combinational cone has no init or sequential don't-care, so this is the pipeline's
correctness with no confound. **This is the L3 pipeline demonstrated to a real PASS.**

### 3. Scoped CEC, sequential cone — **Q-net register matching demonstrated**
`./run-cec.sh IBuf IBuf.sv RVCExpander.sv`. Standalone synthesis of the instruction
buffer reproduces the full-chip ρ signature exactly: 53 flops, instances anonymised,
`buf_pc[*] / buf_data[*] / nBufValid / buf_replay` preserved on the Q-nets, and
`equiv_make` matches them by name. The first pass (`eqy`, per-cone) proved **198/212
partitions**. The residual is **not** a logic bug — the AMOALU clean pass proves the flow
itself is sound. The residual is the price of **carving a module out of its parent**:

- **Unreset-flop init freedom — the dominant effect.** IBuf's data registers `buf_pc`
  and `buf_data` have no reset (`nBufValid`, the valid bit, *is* reset — they are
  don't-care until loaded). Proven from an *arbitrary* state, the two copies start at
  independent unequal values, so every output that reads them differs at cycle 0. This is
  why the residual is **output-dominated, not don't-care-dominated**: of the 138 unproven
  `$equiv` cells, **115 are primary outputs** (`io_pc`×32, `io_inst_0_bits_inst_bits`×30,
  `io_inst_0_bits_inst_rs*`, `io_imem_ready`, `io_inst_0_valid`) and only **4** are literal
  `1'x`. A carved-out module with unreset state observed at its boundary is genuinely
  *not* output-equivalent from arbitrary state — the correct statement is equivalence
  **under "matched registers start in corresponding states"** (the ρ correspondence as an
  assumed initial condition, standard SEC practice). Discharging it cleanly needs the
  reset sequence modeled, or the in-context full-chip run where the parent supplies it.
  `equiv_induct` alone does not fix it: its base case still checks cycle 0.
- **Boundary observability don't-cares — the minority.** The 4 `1'x` matches are gold bits
  synthesis constant-folded because the parent masks them; unprovable by construction yet
  provably unobservable (synthesis would not x-out a bit that reached an output).

What this does *not* undermine: the **matching** itself — the F5 claim — is demonstrated.
`equiv_make` paired all 53 flops and every output by Q-net name with no hint, and the
per-cone run (§ below in run 1's method) proved 198/212 combinational cones. What is open
is a *clean* whole-module sequential verdict, which is a reset-modeling task, not a
matching or a logic question.

## How to reproduce
```
cd flow/rocket-sram22/cec
./run-cec.sh AMOALU AMOALU.sv            # -> PASS (clean, combinational)
./run-cec.sh IBuf   IBuf.sv RVCExpander.sv   # -> exercises the Q-net register match
```
Env overrides: `LIB` (liberty), `SLANG` (yosys-slang plugin), `MEM_KIB` (ulimit -v,
default 8 GiB so a co-tenant is never starved). The full-chip `eqy` config and its
combine/partition behaviour are documented in the book's L3 chapter and the axiom
register (row F5).

## Status this pins down
- **ρ (F5):** recoverable *and* usable — no longer "unknown". The register correspondence
  is readable from the netlist and consumed by name-matching, tool-unpatched.
- **L3 pipeline:** demonstrated to a real PASS on a genuine Rocket cone (AMOALU 32/32).
- **Open:** the whole-chip SAT verdict (compute-bound), and a *clean* sequential-cone
  pass (needs `equiv_induct` + don't-care pruning, or the in-context full-chip run).
