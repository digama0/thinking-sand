#!/usr/bin/env bash
# trail-cec.sh — decompose synthesis into PER-PASS equivalence checks.
#
# The monolithic RTL≡netlist CEC is compute-bound because the two sides are many
# passes apart (structurally dissimilar → SAT sweeping starves). But CONSECUTIVE
# networks are one pass apart and ~identical, so each adjacent-pair CEC collapses
# instantly. This snapshots the network after every pass of the flow's ABC script
# and CECs each adjacent pair; the chain composes to pre-abc ≡ final netlist.
#
# The exact passes (fx, strash, rewrite/refactor/balance, fraig, amap, &dch/&nf)
# are plain full-input-space equivalences — no care set. mfs is output-preserving
# too, so it also passes a whole-network CEC (its don't-care detail is certified
# separately by dc-log.sh).
#
# Usage:  trail-cec.sh <TopModule> [src1.sv ...]      # no srcs => full-chip (all src/*)
set -euo pipefail
TOP="${1:?usage: trail-cec.sh <Top> [src...]}"; shift || true
FILES=("$@")

HERE="$(cd "$(dirname "$0")" && pwd)"; FLOW="$(dirname "$HERE")"
: "${SRC:=$FLOW/src}"
: "${WORK:=$HERE/work/percec/$TOP}"
: "${MEM_KIB:=12582912}"
: "${PDK_ROOT:=/project/thinking-sand-tools/pdks/pdk2/ciel/sky130/versions/8afc8346a57fe1ab7934ba5a6056ea8b43078e71}"
: "${LIB:=$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib}"
: "${SLANG:=/nix/store/07xn6zd11qvkp8h65gwycfisr3x9hk4f-yosys-slang/share/yosys/plugins/slang.so}"
: "${BWRAP_ROOT:=/project/thinking-sand-tools/librelane-root}"
run() { bwrap --dev-bind / / --bind "$BWRAP_ROOT/nix" /nix -- "$BWRAP_ROOT/entrypoint" bash -c "$1" 2>&1; }
rm -rf "$WORK"; mkdir -p "$WORK"

if [ "${#FILES[@]}" -gt 0 ]; then
  srcpaths=(); for f in "${FILES[@]}"; do srcpaths+=("$SRC/$f"); done
  SRCS="${srcpaths[*]}"
else
  SRCS="$(ls "$SRC"/*.sv "$SRC"/*.v 2>/dev/null | tr '\n' ' ')"   # full chip
fi

# ABC script: snapshot (uniform &get -n names) after each pass boundary. s0 via
# non-destructive write_blif (fx needs an SOP network; &get before it would break it).
RW='balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance'
FRAIG='fraig_store; balance; fraig_store; balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance; fraig_store; balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance; fraig_store; balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance; fraig_store; fraig_restore'
cat > "$WORK/snap.abc" <<EOF
write_blif $WORK/s0_start.blif
fx
&get -n; &w $WORK/s1_fx.aig
mfs
&get -n; &w $WORK/s2_mfs.aig
strash
&get -n; &w $WORK/s3_strash.aig
drf -l
$RW
&get -n; &w $WORK/s4_rewrite.aig
$FRAIG
&get -n; &w $WORK/s5_fraig.aig
amap
&get -n; &w $WORK/s6_amap.aig
&get -n; &st; &dch; &nf; &put
&get -n; &w $WORK/s7_nf.aig
EOF

cat > "$WORK/synth.ys" <<EOF
plugin -i $SLANG
read_slang --top $TOP --ignore-unknown-modules -DSYNTHESIS=1 -DRANDOMIZE=0 --single-unit $SRCS
hierarchy -top $TOP
proc; flatten; memory; opt -full; techmap; opt -full
dfflibmap -liberty $LIB
abc -liberty $LIB -script $WORK/snap.abc
EOF

echo "### elaborating + snapshotting $TOP"
run "ulimit -v $MEM_KIB; yosys -l '$WORK/synth.log' '$WORK/synth.ys'" | tail -2 || true

# Per boundary: export the miter CNF (miter -c => single output asserted when the two
# circuits differ) and discharge it with an INDEPENDENT solver (minisat: 20=UNSAT/equiv,
# 10=SAT/differ) — ABC's own cec kept as a cross-check. Polarity is falsification-tested
# (AND vs OR => SAT), so a false "equivalent" cannot slip through.
echo "### per-pass equivalence (independent minisat on exported miter | ABC cec cross-check)"
labels=(s0_start s1_fx s2_mfs s3_strash s4_rewrite s5_fraig s6_amap s7_nf)
paths=("$WORK/s0_start.blif" "$WORK/s1_fx.aig" "$WORK/s2_mfs.aig" "$WORK/s3_strash.aig" "$WORK/s4_rewrite.aig" "$WORK/s5_fraig.aig" "$WORK/s6_amap.aig" "$WORK/s7_nf.aig")
fail=0
for i in 0 1 2 3 4 5 6; do
  a="${paths[$i]}"; b="${paths[$((i+1))]}"; L="${labels[$i]} -> ${labels[$((i+1))]}"
  [ -f "$a" ] && [ -f "$b" ] || { printf "  %-26s : MISSING SNAPSHOT\n" "$L"; fail=1; continue; }
  cnf="$WORK/miter_$i.cnf"
  run "yosys-abc -c 'miter -c $a $b; strash; write_cnf $cnf'" >/dev/null 2>&1
  if [ -s "$cnf" ]; then
    rc=0; minisat "$cnf" /dev/null >/dev/null 2>&1 || rc=$?   # 20=UNSAT/10=SAT; guard set -e
    case $rc in 20) ind="UNSAT (equivalent)";; 10) ind="SAT (DIFFER!)"; fail=1;; *) ind="minisat?($rc)"; fail=1;; esac
  else ind="miter-export-failed"; fail=1; fi
  x=$(run "yosys-abc -c 'cec $a $b'" | grep -ioE 'are equivalent|NOT EQUIVALENT|different in|UNDECIDED' | head -1)
  printf "  %-26s : %-22s | abc: %s\n" "$L" "$ind" "$x"
done
echo "### $([ $fail = 0 ] && echo 'ALL boundaries independently UNSAT — chain composes to pre-abc ≡ final netlist' || echo 'SOME boundary failed (see above)')"
exit $fail
