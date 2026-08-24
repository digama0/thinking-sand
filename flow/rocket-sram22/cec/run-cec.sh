#!/usr/bin/env bash
# run-cec.sh — scoped combinational-equivalence check (RTL ≡ synthesis netlist)
# for a single design cone, demonstrating the L3 equivalence pipeline end to end:
#   slang(RTL) -> standalone synth to sky130 cells -> read against the liberty
#   cell models -> equiv_make matches registers/outputs BY NAME (this is ρ, the
#   Q-net register correspondence) -> equiv_simple/equiv_induct -> proven.
#
# Usage:  run-cec.sh <TopModule> <src1.sv> [src2.sv ...]
#   e.g.  run-cec.sh AMOALU AMOALU.sv
#         run-cec.sh IBuf   IBuf.sv RVCExpander.sv
#
# The point is NOT to CEC the whole chip here (that is combine-bound: ~10,900
# per-flop partitions, a multi-hour grind — see CEC-NOTES.md). It is to close the
# pipeline on a real Rocket cone fast, and to exhibit the Q-net matching working
# on genuine synthesised flops. Env overrides: LIB, SLANG, SRC, WORK, MEM_KIB.
set -euo pipefail

TOP="${1:?usage: run-cec.sh <TopModule> <src.sv>...}"; shift
FILES=("$@"); [ "${#FILES[@]}" -gt 0 ] || { echo "no source files given"; exit 2; }

HERE="$(cd "$(dirname "$0")" && pwd)"
FLOW="$(dirname "$HERE")"
: "${SRC:=$FLOW/src}"
: "${WORK:=$HERE/work/$TOP}"
: "${MEM_KIB:=8388608}"                       # ulimit -v: never starve a co-tenant
# Persistent PDK root (the pinned open_pdks build). /tmp copies are wiped on
# sandbox restart, so resolve from the persistent tree; env LIB overrides.
: "${PDK_ROOT:=/project/thinking-sand-tools/pdks/pdk2/ciel/sky130/versions/8afc8346a57fe1ab7934ba5a6056ea8b43078e71}"
: "${LIB:=$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib}"
: "${SLANG:=/nix/store/07xn6zd11qvkp8h65gwycfisr3x9hk4f-yosys-slang/share/yosys/plugins/slang.so}"
: "${BWRAP_ROOT:=/project/thinking-sand-tools/librelane-root}"

srcpaths=(); for f in "${FILES[@]}"; do srcpaths+=("$SRC/$f"); done
mkdir -p "$WORK"
NL="$WORK/$TOP.nl.v"

cat > "$WORK/synth.ys" <<EOF
plugin -i $SLANG
read_slang --top $TOP --ignore-unknown-modules -DSYNTHESIS=1 -DRANDOMIZE=0 --single-unit ${srcpaths[*]}
hierarchy -top $TOP
proc; flatten; memory; opt -full; techmap; opt -full
dfflibmap -liberty $LIB
abc -liberty $LIB
setundef -zero; opt_clean -purge
write_verilog -noattr $NL
EOF

# equiv_make matches gold/gate wires by NAME; equiv_induct assumes matched
# registers equal and proves they stay equal (immune to the unreset-flop init
# freedom that trips a naive sequential BMC). A purely combinational cone needs
# only equiv_simple; a sequential one exercises the Q-net register match.
cat > "$WORK/equiv.ys" <<EOF
plugin -i $SLANG
read_slang --top $TOP --ignore-unknown-modules -DSYNTHESIS=1 -DRANDOMIZE=0 --single-unit ${srcpaths[*]}
hierarchy -top $TOP; proc; flatten; memory; opt -full
design -stash gold
read_liberty -ignore_miss_func -ignore_miss_data_latch $LIB
read_verilog $NL
hierarchy -top $TOP; flatten; opt -full
design -stash gate
design -copy-from gold -as gold $TOP
design -copy-from gate -as gate $TOP
equiv_make gold gate equiv
hierarchy -top equiv; opt -full
equiv_simple -seq 5
equiv_induct -seq 20
equiv_status -assert
EOF

run() { bwrap --dev-bind / / --bind "$BWRAP_ROOT/nix" /nix -- "$BWRAP_ROOT/entrypoint" \
        bash -c "ulimit -v $MEM_KIB; yosys -ql '$2' '$1' 2>&1"; }

echo "### synthesising $TOP standalone -> $NL"
run "$WORK/synth.ys" "$WORK/synth.log" | tail -2
echo "### flops in netlist: $(grep -cE 'sky130_fd_sc_hd__[a-z]*df' "$NL" || true) (anonymised instances; RTL names on Q-nets = ρ)"
echo "### equivalence check $TOP (RTL ≡ netlist)"
run "$WORK/equiv.ys" "$WORK/equiv.log" >/dev/null || true   # equiv_status -assert exits nonzero on residual; verdict is read from the log
if grep -qi "Equivalence successfully proven" "$WORK/equiv.log"; then
  echo "PASS: $TOP RTL ≡ synthesis netlist (equiv_status proven)"; exit 0
else
  echo "NOT-CLEAN: $(grep -iE 'unproven|proven' "$WORK/equiv.log" | tail -1)"
  echo "  (a residual on a carved-out cone is typically boundary don't-cares /"
  echo "   unreset-flop init freedom, not a logic bug — see CEC-NOTES.md)"; exit 1
fi
