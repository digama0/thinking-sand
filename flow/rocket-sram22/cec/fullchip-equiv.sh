#!/usr/bin/env bash
# fullchip-equiv.sh — whole-ChipTop combinational equivalence (RTL ≡ synthesis
# netlist) by yosys-native equiv_make/equiv_simple/equiv_induct.
#
# Why native equiv and not eqy here: eqy partitions per flop and re-flattens the
# whole design per partition — ~10,900 partitions, a serial multi-hour combine
# before any SAT. equiv_make builds ONE miter, matching registers/outputs BY NAME
# (this is ρ: the Q-net register correspondence), so the cost profile is a single
# global problem rather than a partition explosion. equiv_simple proves each cone's
# next-state / output FUNCTION equal given equal current state (the L3 Mealy-machine
# obligation); equiv_induct then closes the sequential step.
#
# Two preprocessing steps are load-bearing:
#   async2sync  — the netlist has async-reset flops ($_DFF_PP0_); equiv's SAT has no
#                 model for async FFs and errors without this (or clk2fflogic).
#   blackbox SRAMs — the three SRAM22 macros are matched as identical black boxes on
#                 both sides (their contracts are the separate macro obligation).
#
# The unreset data registers mean equiv_induct's base case cannot prove equivalence
# from ARBITRARY state (see CEC-NOTES.md, IBuf); the meaningful full-chip number is
# equiv_simple's coverage — how many cone functions are proven identical. Runs long
# (opt -full on 61k cells twice, then SAT over the cones); background it.
#
# Usage: fullchip-equiv.sh        (env overrides: PDK_ROOT, LIB, SLANG, NL, WORK, MEM_KIB)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; FLOW="$(dirname "$HERE")"
: "${SRC:=$FLOW/src}"
: "${NL:=$FLOW/runs/gds3/06-yosys-synthesis/ChipTop.nl.v}"
: "${WORK:=$HERE/work/fullchip}"
: "${MEM_KIB:=20971520}"
: "${PDK_ROOT:=/project/thinking-sand-tools/pdks/pdk2/ciel/sky130/versions/8afc8346a57fe1ab7934ba5a6056ea8b43078e71}"
: "${LIB:=$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib}"
: "${SLANG:=/nix/store/07xn6zd11qvkp8h65gwycfisr3x9hk4f-yosys-slang/share/yosys/plugins/slang.so}"
: "${BWRAP_ROOT:=/project/thinking-sand-tools/librelane-root}"
mkdir -p "$WORK"

cat > "$WORK/equiv.ys" <<EOF
plugin -i $SLANG
read_slang --top ChipTop --ignore-unknown-modules -DSYNTHESIS=1 -DRANDOMIZE=0 --single-unit $SRC/*.sv $SRC/*.v
blackbox sram22_2048x32m8w8 sram22_512x32m4w8 sram22_64x32m4w8
hierarchy -top ChipTop
flatten; memory; async2sync; opt -full
design -stash gold
read_liberty -ignore_miss_func -ignore_miss_data_latch $LIB
read_verilog $NL
blackbox sram22_2048x32m8w8 sram22_512x32m4w8 sram22_64x32m4w8
hierarchy -top ChipTop
flatten; async2sync; opt -full
design -stash gate
design -copy-from gold -as gold ChipTop
design -copy-from gate -as gate ChipTop
equiv_make gold gate equiv
hierarchy -top equiv
tee -o $WORK/make.stat select -count t:\$equiv
opt -full
equiv_simple -seq 5
tee -o $WORK/simple.status equiv_status
equiv_induct -seq 20
tee -o $WORK/equiv.status equiv_status
EOF

echo "### full-chip equiv (RTL ≡ netlist); long run, background it. log: $WORK/equiv.log"
bwrap --dev-bind / / --bind "$BWRAP_ROOT/nix" /nix -- "$BWRAP_ROOT/entrypoint" \
  bash -c "ulimit -v $MEM_KIB; yosys -ql '$WORK/equiv.log' '$WORK/equiv.ys' 2>&1" | grep -vE '_gold|Changing input' | tail -8
echo "### equiv_simple coverage (the L3 combinational number):"
grep -E "Found .* \$equiv cells" "$WORK/simple.status" 2>/dev/null | tail -1 || echo "  (did not reach equiv_simple — see log)"
