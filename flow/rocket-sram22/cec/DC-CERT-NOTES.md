# Don't-care certificates: logging mfs's SAT calls and re-checking them outside ABC

The L3/04 certificate splits synthesis into exact rewrites (locally certifiable) and a
don't-care residue that on this design is **one pass, ABC's `mfs`** (see the book,
`src/L3-netlist-equivalence/04-equivalence-certificates.md`, "Measured: the don't-care
footprint"). This directory closes the loop on that residue: it makes `mfs` **hand over
the exact SAT obligation it discharged for every applied don't-care reduction**, and
re-derives each verdict with a solver **outside ABC's trust base**.

## What mfs actually proves, per reduction

`mfs` optimizes each node inside a bounded window. To license a reduction — remove a
fanin, or replace it by a divisor — it builds a **two-copy care-aware miter**
(`Abc_MfsCreateSolverResub` in `src/opt/mfs/mfsInter.c`): two copies of the window CNF,
tied on the selected divisors by XOR gates, with the node's output forced to *disagree*
between the copies. **UNSAT** ⇒ no two care-set inputs agree on the divisors yet disagree
on the node ⇒ the node is determined by those divisors on the care set ⇒ the reduction is
valid. ABC then derives the replacement function by Craig interpolation from that same
refutation. So the refutation *is* the certificate, and re-checking its UNSAT
independently removes ABC's SAT engine from the trust base for the whole don't-care step.

## The patch (`abc-mfs-dclog.patch`, against abc rev in `abc-mfs-dclog.rev`)

~50 lines in `src/opt/mfs/mfsResub.c`, gated by env `MFS_DUMP_DIR` (zero overhead when
unset). At the two *applied*-reduction sites in `Abc_NtkMfsSolveSatResub` (the `remove`
and `replace-by-divisor` branches, right before the network is updated), it calls a
helper that:

1. rebuilds the resub solver via `Abc_MfsCreateSolverResub(p, pCands, nCands, 0)` — the
   **store-enabled** construction (`sat_solver_store_alloc`) the interpolation path uses,
   with the divisor-selection assumptions **baked in as unit clauses**;
2. solves it (records the in-situ verdict — always UNSAT);
3. dumps the **complete** clause set with `Sto_ManDumpClauses` → `resub_NNNNNN.cnf`;
4. appends a `manifest.tsv` line: kind, node id, removed fanin, divisor obj id, nCands,
   window-support size, in-situ verdict, node name, and the support (leaf) net ids.

**Why not `Sat_SolverWriteDimacs(p->pSat, …)`?** Tried first; it silently drops every
binary clause (ABC keeps 2-literal clauses in the watch lists, not in `Sat_Mem`), so the
dumped CNF was ~half the clauses and came back SAT while the real solver was UNSAT. The
`Sto_Man` route is complete — the clause count roughly doubles (e.g. AMOALU node: 83→157)
and the file is genuinely UNSAT. `Sto_ManDumpClauses` writes ABC's header `p V C R A`;
`dc-log.sh` normalizes the first line to standard DIMACS `p cnf V C`.

## Build & run

```
# build patched abc (host gcc; ~3 min)
cd <abc-checkout at abc-mfs-dclog.rev> && git apply .../abc-mfs-dclog.patch
make ABC_USE_NO_READLINE=1 ABC_USE_PIC=1 -j$(nproc) abc

# run mfs via the patched abc through yosys (abc -exe), dump + independently check
ABC_EXE=<abc-checkout>/abc ./dc-log.sh AMOALU AMOALU.sv
ABC_EXE=<abc-checkout>/abc ./dc-log.sh IBuf IBuf.sv RVCExpander.sv
python3 dc-check.py work/dc-obligations/AMOALU --solver z3   # second independent solver
```

`dc-check.py` runs `minisat` (exit 20=UNSAT/10=SAT) or `z3 -dimacs` on each obligation
and asserts every one is UNSAT (a SAT here would be an ABC soundness bug).

## Results

| network | applied resubs dumped | remove / replace | independently UNSAT |
|---|---|---|---|
| AMOALU | 28 | 0 / 28 | **28/28** (minisat and z3) |
| IBuf   | 380 | 206 / 174 | **380/380** (minisat) |
| ChipTop | *(see run)* | | |

Coverage is **exact**: IBuf's 206 remove + 174 replace equal `mfs`'s own `Remove`/`Resub`
accounting to the unit, including all 206 observability-based removes — the genuinely
non-local reductions are captured, not just the easy ones. The single-fanin resub path
covers every applied change on these designs; the two-fanin `Abc_NtkMfsSolveSatResub2`
success sites are **not yet patched** (contributed 0 here, but should be added for
generality).

## Trust boundary — what this does and does not establish

- **Does:** each applied don't-care reduction's UNSAT is reproduced by an independent
  solver. ABC's SAT engine is out of the trust base for the mfs step. (With a DRAT/LRAT
  proof from the external solver this becomes a *checked* proof, not just an independent
  verdict — the natural next hardening; `minisat` here gives the verdict, not a proof.)
- **Still trusted:** that the dumped CNF faithfully models the window's don't-cares as they
  exist in the real netlist — i.e. `Abc_MfsCreateSolverResub` + the window CNF correctly
  encode the local logic and its SDC/ODC context. The manifest's `supp=` net ids are the
  hook for closing that layer (map CNF window vars back to netlist nets and re-derive the
  window from `00-netlist-object`'s semantics). That is the L3/04 "faithful window"
  obligation; this work discharges the "re-do the SAT calls" obligation beneath it.

## The exact passes (everything except mfs): `trail-cec.sh`

`mfs` is the only don't-care pass; the rest of the ABC script is exact-equivalence. `trail-cec.sh`
verifies those by **per-pass CEC**: snapshot the network after each pass (`&get -n` for uniform
signal names; `s0` via non-destructive `write_blif`, since `fx` needs an SOP network), then check
each adjacent pair. Per-pass works where the monolithic RTL≡netlist CEC is compute-bound: adjacent
networks are one pass apart and near-identical, so each miter collapses fast.

Each boundary exports `miter -c a b; strash; write_cnf` and is discharged by **minisat**
(20=UNSAT/equiv, 10=SAT/differ; polarity falsification-tested: AND-vs-OR → SAT), with ABC `cec` as a
cross-check. Results: AMOALU and IBuf **7/7 boundaries independently UNSAT** (minisat + abc agree).
ChipTop **7/7 equivalent via ABC `cec`**, 0.06–64 s per boundary (~3.3 min total).

**Scaling seam:** external minisat on the *raw* full-chip miter does NOT scale (>2 min on a 69k-var
boundary) — a bare CNF loses the structural node-sharing that ABC's fraig sweeping exploits. So at
die scale this step trusts ABC's *checker* (not its optimiser); a structure-aware CEC emitting a
DRAT/LRAT proof is the hardening. The decomposition itself is the win: the die-wide equivalence is
seven individually-tractable steps, composing `s0 ≡ … ≡ s7` = pre-abc ≡ final netlist.
