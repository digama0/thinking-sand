#!/usr/bin/env python3
"""dc-check.py — independently discharge the don't-care SAT obligations that the
patched ABC (mfs) logged.

For each applied mfs resubstitution, patched ABC writes the exact SAT instance it
proved UNSAT to license the reduction: the window CNF (satisfiability + observability
don't-cares baked in as clauses) plus the winning assumption literals, as a
self-contained DIMACS `resub_NNNNNN.cnf`, indexed by `manifest.tsv`. Re-deriving
UNSAT with an *independent* solver re-does ABC's don't-care SAT call and removes
ABC's own solver from the trust base.

Usage:  dc-check.py <dump_dir> [--solver minisat|z3] [--limit N]
Exit 0 iff every obligation is independently UNSAT.
"""
import os, sys, subprocess, glob, shutil

def run_minisat(cnf):
    # minisat: exit 20 = UNSAT, 10 = SAT
    r = subprocess.run(["minisat", cnf, "/dev/null"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return {20: "UNSAT", 10: "SAT"}.get(r.returncode, f"?({r.returncode})")

def run_z3(cnf):
    r = subprocess.run(["z3", "-dimacs", cnf],
                       capture_output=True, text=True)
    out = (r.stdout + r.stderr).lower()
    if "unsat" in out: return "UNSAT"
    if "sat" in out:   return "SAT"
    return "?"

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    d = sys.argv[1]
    solver = "minisat"
    limit = None
    if "--solver" in sys.argv: solver = sys.argv[sys.argv.index("--solver")+1]
    if "--limit"  in sys.argv: limit  = int(sys.argv[sys.argv.index("--limit")+1])
    run = {"minisat": run_minisat, "z3": run_z3}[solver]
    if shutil.which(solver) is None:
        sys.exit(f"solver {solver!r} not on PATH")

    man = os.path.join(d, "manifest.tsv")
    meta = {}
    if os.path.exists(man):
        for line in open(man):
            f = line.rstrip("\n").split("\t")
            if f: meta[f[0]] = f  # keyed by counter

    cnfs = sorted(glob.glob(os.path.join(d, "resub_*.cnf")))
    if limit: cnfs = cnfs[:limit]
    if not cnfs:
        sys.exit(f"no resub_*.cnf in {d}")

    n_unsat = n_sat = n_other = 0
    by_kind = {}
    for cnf in cnfs:
        key = os.path.basename(cnf)[len("resub_"):-len(".cnf")]
        verdict = run(cnf)
        kind = meta.get(key, ["", "?"])[1] if key in meta else "?"
        by_kind.setdefault(kind, {"UNSAT":0,"SAT":0,"?":0})
        by_kind[kind][verdict if verdict in ("UNSAT","SAT") else "?"] += 1
        if verdict == "UNSAT": n_unsat += 1
        elif verdict == "SAT": n_sat += 1
        else:
            n_other += 1
            print(f"  !! {key}: {verdict}  (kind={kind})")

    total = len(cnfs)
    print(f"\n{solver}: {n_unsat}/{total} obligations independently UNSAT"
          f"  (SAT={n_sat}, other={n_other})")
    for kind, c in sorted(by_kind.items()):
        print(f"  kind={kind:8s}  UNSAT={c['UNSAT']}  SAT={c['SAT']}  other={c['?']}")
    # every applied resub MUST be UNSAT; a SAT here would be an ABC soundness bug
    sys.exit(0 if n_sat == 0 and n_other == 0 else 1)

if __name__ == "__main__":
    main()
