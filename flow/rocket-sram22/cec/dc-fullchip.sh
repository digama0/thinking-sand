#!/usr/bin/env bash
# dc-fullchip.sh — the full-chip version of dc-instrument.sh: run the flow's ABC
# script (with mfs made verbose) over the whole ChipTop combinational network to
# get the design-wide don't-care footprint. Macros are left as blackboxes
# (--ignore-unknown-modules), exactly as ABC never sees inside them.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; FLOW="$(dirname "$HERE")"
: "${SRC:=$FLOW/src}"; : "${WORK:=$HERE/work/dc-ChipTop}"; : "${MEM_KIB:=8388608}"
: "${PDK_ROOT:=/project/thinking-sand-tools/pdks/pdk2/ciel/sky130/versions/8afc8346a57fe1ab7934ba5a6056ea8b43078e71}"
: "${LIB:=$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib}"
: "${SLANG:=/nix/store/07xn6zd11qvkp8h65gwycfisr3x9hk4f-yosys-slang/share/yosys/plugins/slang.so}"
: "${BWRAP_ROOT:=/project/thinking-sand-tools/librelane-root}"
mkdir -p "$WORK"

# Instrument only the two don't-care passes; leave the rest of AREA_0.abc intact.
# MFS_FLAGS lets the A/B run mfs with -W 0 (satisfiability-DC only, no observability).
: "${MFS_FLAGS:=}"
cat > "$WORK/instrumented.abc" <<ABC
fx
mfs $MFS_FLAGS -v
strash
drf -l
balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance
retime -M 5
scleanup
fraig_store; balance; fraig_store; balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance; fraig_store; balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance; fraig_store; balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance; fraig_store; fraig_restore
amap -m -Q 0.1 -F 20 -A 20 -C 5000
retime
&get -n
&st
&dch
&nf
&put
ABC

SRCS="$(ls "$SRC"/*.sv "$SRC"/*.v 2>/dev/null | tr '\n' ' ')"
cat > "$WORK/synth.ys" <<EOF
plugin -i $SLANG
read_slang --top ChipTop --ignore-unknown-modules -DSYNTHESIS=1 -DRANDOMIZE=0 --single-unit $SRCS
hierarchy -top ChipTop
proc; flatten; memory; opt -full; techmap; opt -full
dfflibmap -liberty $LIB
abc -liberty $LIB -script $WORK/instrumented.abc
setundef -zero; opt_clean -purge
stat
EOF

echo "### full-chip instrumented synthesis of ChipTop (background)"
bwrap --dev-bind / / --bind "$BWRAP_ROOT/nix" /nix -- "$BWRAP_ROOT/entrypoint" \
  bash -c "ulimit -v $MEM_KIB; yosys -l '$WORK/synth.log' '$WORK/synth.ys'" 2>&1 | tail -3 || true
echo "### mfs / lat / node stats:"
grep -iE 'ABC: (Nodes =|Attempts|Reduction|netlist .*lat =)' "$WORK/synth.log" | sed 's/^ABC: //' || true
echo "### log: $WORK/synth.log"
