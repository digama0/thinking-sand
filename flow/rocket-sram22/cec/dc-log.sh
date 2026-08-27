#!/usr/bin/env bash
# dc-log.sh — run mfs via the PATCHED ABC so every applied don't-care resubstitution
# dumps the exact SAT obligation it discharged (window CNF + winning assumptions) as
# a DIMACS, then independently re-derive UNSAT for each with an off-the-shelf solver.
#
# This closes the loop the L3/04 certificate needs at its cheapest site: ABC's own
# don't-care SAT calls, re-checked by a solver outside ABC's trust base.
#
# Usage:  dc-log.sh <TopModule> <src1.sv> [src2.sv ...]
#   env: ABC_EXE (patched abc binary), SOLVER (minisat|z3), DUMP (output dir)
set -euo pipefail
TOP="${1:?usage: dc-log.sh <TopModule> <src.sv>...}"; shift
FILES=("$@"); [ "${#FILES[@]}" -gt 0 ] || { echo "no source files"; exit 2; }

HERE="$(cd "$(dirname "$0")" && pwd)"; FLOW="$(dirname "$HERE")"
: "${SRC:=$FLOW/src}"
: "${ABC_EXE:=/tmp/claude-1000/-project/29454db7-e940-4ae2-b1e4-98213a73a735/scratchpad/abc/abc}"
: "${DUMP:=$HERE/work/dc-obligations/$TOP}"
: "${SOLVER:=minisat}"
: "${MEM_KIB:=8388608}"
: "${PDK_ROOT:=/project/thinking-sand-tools/pdks/pdk2/ciel/sky130/versions/8afc8346a57fe1ab7934ba5a6056ea8b43078e71}"
: "${LIB:=$PDK_ROOT/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib}"
: "${SLANG:=/nix/store/07xn6zd11qvkp8h65gwycfisr3x9hk4f-yosys-slang/share/yosys/plugins/slang.so}"
: "${BWRAP_ROOT:=/project/thinking-sand-tools/librelane-root}"

[ -x "$ABC_EXE" ] || { echo "patched abc not found/executable: $ABC_EXE"; exit 3; }
rm -rf "$DUMP"; mkdir -p "$DUMP"
srcpaths=(); for f in "${FILES[@]}"; do srcpaths+=("$SRC/$f"); done

# fVeryVerbose (-v) is irrelevant to the dump; keep just fx; mfs to isolate mfs.
echo "fx"        > "$DUMP/abc.script"
echo "mfs"      >> "$DUMP/abc.script"

cat > "$DUMP/synth.ys" <<EOF
plugin -i $SLANG
read_slang --top $TOP --ignore-unknown-modules -DSYNTHESIS=1 -DRANDOMIZE=0 --single-unit ${srcpaths[*]}
hierarchy -top $TOP
proc; flatten; memory; opt -full; techmap; opt -full
dfflibmap -liberty $LIB
abc -liberty $LIB -exe $ABC_EXE -script $DUMP/abc.script
setundef -zero; opt_clean -purge
EOF

echo "### running mfs via patched ABC ($ABC_EXE), dumping obligations to $DUMP"
# MFS_DUMP_DIR is read by the patched abc child; yosys passes the environment through.
MFS_DUMP_DIR="$DUMP" bwrap --dev-bind / / --bind "$BWRAP_ROOT/nix" /nix -- "$BWRAP_ROOT/entrypoint" \
  bash -c "ulimit -v $MEM_KIB; MFS_DUMP_DIR='$DUMP' yosys -l '$DUMP/synth.log' '$DUMP/synth.ys'" 2>&1 | tail -3 || true

N=$(ls "$DUMP"/resub_*.cnf 2>/dev/null | wc -l)
echo "### dumped $N obligations"
[ "$N" -gt 0 ] || { echo "no obligations dumped (mfs found no resubs, or -exe/env not wired)"; exit 1; }
# Sto_ManDumpClauses writes ABC's interpolation header "p V C R A"; make it standard DIMACS.
for f in "$DUMP"/resub_*.cnf; do
  sed -i '1s/^p \([0-9][0-9]*\) \([0-9][0-9]*\).*/p cnf \1 \2/' "$f"
done
echo "### independently discharging with $SOLVER"
python3 "$HERE/dc-check.py" "$DUMP" --solver "$SOLVER"
