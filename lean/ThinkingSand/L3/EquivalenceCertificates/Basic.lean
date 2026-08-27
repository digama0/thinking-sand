import ThinkingSand.L3.RegisterCorrespondence.Basic
import ThinkingSand.L3.LicensedDeletions.Basic
/-!
# L3/04 — equivalence by certificate; the L3 goal

L3's whole obligation is a combinational identity — the one-step ρ-commutation
`N_f = δ_r ∘ ρ` (no induction; that lift is L5's). Here it is *proved* by chaining
machine-equivalence along the synthesis trail, from a handful of leaf axioms. The
proof is `sorry`-free: `#print axioms l3_commutes` lists exactly the leaves.

Modelling note: `netlistSem`/`rtlSem` return *total* `Mealy` machines, so
well-definedness (L3/01, W1–W4) is folded into their totality rather than tracked
as a separate hypothesis of this step.
-/
namespace ThinkingSand.L3
open ThinkingSand.L4 (R rtlM)

/-- ρ-commutation of *any* machine over `F` with the RTL machine: read through ρ,
    next-state and output match `⟦RTL⟧`. -/
def CommutesM (a : Mealy F PI PO) (ρ : R → F) : Prop :=
  ∀ (s : Val F) (i : Val PI),
    Val.rename ρ (a.next s i) = rtlM.m.next (Val.rename ρ s) i ∧
    a.out s i = rtlM.m.out (Val.rename ρ s) i

/-- Machine-equivalence transports ρ-commutation. -/
theorem CommutesM.congr {a b : Mealy F PI PO} {ρ : R → F}
    (h : MealyEq a b) (hb : CommutesM b ρ) : CommutesM a ρ := by
  intro s i
  refine ⟨?_, ?_⟩
  · rw [h.1 s i]; exact (hb s i).1
  · rw [h.2 s i]; exact (hb s i).2

/-- **Goal.** `Mealy(N)` ρ-commutes with `⟦RTL⟧`: `N_f(s,i) = δ_r(s∘ρ, i)`. -/
def Commutes (ρ : R → F) : Prop := CommutesM netM.m ρ

/-! ## The trail snapshots — one named machine per pass boundary (`trail-cec.sh`).
    All over the same flop index `F` (no retiming). -/

axiom s0 : Mealy F PI PO   -- front end: proc / flatten / memory / opt / techmap / dfflibmap
axiom s1 : Mealy F PI PO   -- after `fx`
axiom s2 : Mealy F PI PO   -- after `mfs`
axiom s3 : Mealy F PI PO   -- after `strash`
axiom s4 : Mealy F PI PO   -- after the rewrite / refactor / balance block
axiom s5 : Mealy F PI PO   -- after the `fraig` sweep
axiom s6 : Mealy F PI PO   -- after `amap`
axiom s7 : Mealy F PI PO   -- after `&dch` / `&nf`  (the mapped netlist)

/-! ## The per-pass certificate — one shape, applied seven times. -/

/-- A checked miter witnessing that two snapshots compute the same cones: the CNF
    and its refutation (tool outputs), the fact the checker returned `true`, and
    that an UNSAT miter captures machine-equivalence (construction soundness). -/
structure PassCert (a b : Mealy F PI PO) where
  miter    : CNF
  refut    : Refutation
  checked  : checkRefutation miter refut = true
  captures : Unsat miter → MealyEq a b

/-- The miter is UNSAT — `checker-soundness ∘ tool-ran`. -/
def PassCert.unsat {a b} (c : PassCert a b) : Unsat c.miter :=
  checkRefutation_sound _ _ c.checked

/-- …hence the two snapshots are equivalent. This is the single form all seven
    per-pass proofs share. -/
def PassCert.equiv {a b} (c : PassCert a b) : MealyEq a b := c.captures c.unsat

/-- The seven per-pass certificates (tool outputs). -/
axiom c01 : PassCert s0 s1
axiom c12 : PassCert s1 s2
axiom c23 : PassCert s2 s3
axiom c34 : PassCert s3 s4
axiom c45 : PassCert s4 s5
axiom c56 : PassCert s5 s6
axiom c67 : PassCert s6 s7

/-- `s0 ≡ s7` by composing the seven per-pass equivalences — each `PassCert.equiv`. -/
theorem s0_eq_s7 : MealyEq s0 s7 :=
  c01.equiv.trans (c12.equiv.trans (c23.equiv.trans (c34.equiv.trans
    (c45.equiv.trans (c56.equiv.trans c67.equiv)))))

/-! ## Endpoints and the theorem. -/

/-- 4.2 — `Mealy(N′)` equals the final snapshot `s7` (technology mapping is exact;
    the trailing buffer/sizing/P&R is function-preserving). Leaf. -/
axiom snap7_eq : MealyEq netM' s7

/-- Steps 3 (deletions) + 4.2 (mapping) — `Mealy(N) ≡ s7`. **Derived**, not a leaf:
    `reduce_preserves.trans snap7_eq`. -/
theorem netM_eq_snap7 : MealyEq netM.m s7 := reduce_preserves.trans snap7_eq

/-- 4.3 — the front end `RTL → s0` preserves the cones: `s0` ρ-commutes with
    `⟦RTL⟧`. The single **open** factor; here an explicit leaf axiom. -/
axiom frontEndCommutes : CommutesM s0 rho

/-- **L3 goal — proved.** `Mealy(N) ≡ s7 ≡ s0`, and `s0` ρ-commutes with `⟦RTL⟧`;
    transport commutation back along the chain. `sorry`-free — its trusted base is
    exactly the leaf axioms (`#print axioms l3_commutes`). -/
theorem l3_commutes : Commutes rho :=
  CommutesM.congr (netM_eq_snap7.trans s0_eq_s7.symm) frontEndCommutes
