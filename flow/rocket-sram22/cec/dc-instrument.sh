#!/usr/bin/env bash
# dc-instrument.sh — measure the "don't-care fraction" of synthesis for one module.
#
# The thesis (see L3/04): RTL≡netlist factors into (a) LOCAL, exact per-cut
# equivalences that compose — technology mapping + full-input-space rewrites —
# and (b) a non-local residue that is only equivalent *modulo don't-cares* and
# therefore cannot be certified by local pin-projection alone. This script
# measures how big (b) is, by running the EXACT ABC script the flow uses
# (runs/*/06-yosys-synthesis/AREA_0.abc) one pass at a time, with the two
# don't-care passes made verbose, and reporting AIG-node churn per pass.
#
# Structural fact this leans on: yosys runs dfflibmap BEFORE abc, so ABC gets a
# purely COMBINATIONAL network (lat = 0). retime/scleanup/&get -n are no-ops;
# flop boundaries ρ are fixed before ABC. The only DC-based passes that do work
# are `mfs` (SDC/ODC-based resubstitution) and `&dch` (don't-care-based choicing).
#
# Usage:  dc-instrument.sh <TopModule> <src1.sv> [src2.sv ...]
set -euo pipefail

TOP="${1:?usage: dc-instrument.sh <TopModule> <src.sv>...}"; shift
FILES=("$@"); [ "${#FILES[@]}" -gt 0 ] || { echo "no source files"; exit 2; }

HERE="$(cd "$(dirname "$0")" && pwd)"
FLOW="$(dirname "$HERE")"
: "${SRC:=$FLOW/src}"
: "${WORK:=$HERE/work/dc-$TOP}"
: "${MEM_KIB:=8388608}"
: "${PDK_ROOT:=/project/thinking-sand-tools/pdks/pdk2/ciel/sky130/versions/8afc8346a57fe1ab7934ba5a6056ea8b43078e71}"
: "${LIB:=$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib}"
: "${SLANG:=/nix/store/07xn6zd11qvkp8h65gwycfisr3x9hk4f-yosys-slang/share/yosys/plugins/slang.so}"
: "${BWRAP_ROOT:=/project/thinking-sand-tools/librelane-root}"

srcpaths=(); for f in "${FILES[@]}"; do srcpaths+=("$SRC/$f"); done
mkdir -p "$WORK"

# Instrumented copy of AREA_0.abc: print_stats after every pass, verbose on the
# two don't-care passes (mfs, &dch). print_stats reports `nd` = AIG node count;
# the delta across a pass is that pass's churn. mfs -v additionally reports how
# many nodes it resubstituted using don't-cares (the direct bin-(b) count).
cat > "$WORK/instrumented.abc" <<'ABC'
print_stats                               ;# MARK start
fx
print_stats                               ;# MARK fx
mfs -v
print_stats                               ;# MARK mfs
strash
print_stats                               ;# MARK strash
drf -l
balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance
print_stats                               ;# MARK rewrite-balance-1
retime -M 5
scleanup
print_stats                               ;# MARK retime-scleanup
fraig_store; balance; fraig_store; balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance; fraig_store; balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance; fraig_store; balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance; fraig_store; fraig_restore
print_stats                               ;# MARK fraig-sweep
amap -m -Q 0.1 -F 20 -A 20 -C 5000
print_stats                               ;# MARK amap
retime
&get -n
&st
&dch -v
&nf
&put
print_stats                               ;# MARK dch-nf
ABC

cat > "$WORK/synth.ys" <<EOF
plugin -i $SLANG
read_slang --top $TOP --ignore-unknown-modules -DSYNTHESIS=1 -DRANDOMIZE=0 --single-unit ${srcpaths[*]}
hierarchy -top $TOP
proc; flatten; memory; opt -full; techmap; opt -full
dfflibmap -liberty $LIB
abc -liberty $LIB -script $WORK/instrumented.abc
setundef -zero; opt_clean -purge
write_verilog -noattr $WORK/$TOP.nl.v
EOF

run() { bwrap --dev-bind / / --bind "$BWRAP_ROOT/nix" /nix -- "$BWRAP_ROOT/entrypoint" \
        bash -c "ulimit -v $MEM_KIB; yosys -ql '$WORK/synth.log' '$WORK/synth.ys' 2>&1"; }

echo "### instrumenting ABC synthesis of $TOP"
run >/dev/null || true
echo "### per-pass AIG node counts (nd) and don't-care churn:"
grep -E 'ABC:.*(MARK|nd =|Total number|Number of|resub|choic|Latches|lat =)' "$WORK/synth.log" \
  | sed 's/^ABC: //' || true
echo
echo "### full ABC log slice saved: $WORK/synth.log"
