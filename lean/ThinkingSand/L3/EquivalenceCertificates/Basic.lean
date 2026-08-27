import ThinkingSand.L3.RegisterCorrespondence.Basic
import ThinkingSand.L3.LicensedDeletions.Basic
/-!
# L3/04 — equivalence by certificate; the L3 goal

The one-step ρ-commutation, established via the per-pass synthesis trail. This is
L3's *entire* obligation: a combinational identity, no induction (that is L5's).
-/
namespace ThinkingSand.L3
open ThinkingSand.L4 (R rtlM)

/-- **Goal.** For every state `s` and input `i`: the netlist's next-state read
    through ρ equals the RTL next-state, and outputs agree. -/
def Commutes (ρ : R → F) : Prop :=
  ∀ (s : Val F) (i : Val PI),
    Val.rename ρ (netM.m.next s i) = rtlM.m.next (Val.rename ρ s) i ∧
    netM.m.out s i = rtlM.m.out (Val.rename ρ s) i

/-- 4.1 leaf — the miter of adjacent trail snapshots `k, k+1`, and its refutation.
    Both are external tool outputs (the CNF and the DRAT/LRAT trace). -/
axiom trailMiter : Nat → CNF
axiom trailRefutation : Nat → Refutation

/-- The checker *ran* on each and returned `true` — the tool-run assertion. -/
axiom trail_checked : ∀ k, checkRefutation (trailMiter k) (trailRefutation k) = true

/-- Hence each adjacent snapshot pair is equivalent: a **proven** leaf,
    `checker-soundness ∘ tool-ran-and-returned-true`. Not a `sorry`. -/
theorem trail_perPass (k : Nat) : Unsat (trailMiter k) :=
  checkRefutation_sound _ _ (trail_checked k)

/-- 4.3 open leaf — the front end `RTL → s0` preserves the cones. No certificate
    yet; this is the single open factor of the inductive step. -/
axiom FrontEndPreserves : Prop
theorem frontEnd_preserves : FrontEndPreserves := sorry

/-- **L3 goal.** Follows from the trail (4.1 by transitivity), the deletions
    (step 3), and ρ (F5); conditional on `frontEnd_preserves` and S1 coverage. -/
theorem l3_commutes : Commutes rho := sorry
