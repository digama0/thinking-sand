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

/-- Two machines over the same flop index `F` compute the same next-state and
    output functions. An equivalence relation. -/
def MealyEq (a b : Mealy F PI PO) : Prop :=
  (∀ s i, a.next s i = b.next s i) ∧ (∀ s i, a.out s i = b.out s i)

theorem MealyEq.refl (a : Mealy F PI PO) : MealyEq a a :=
  ⟨fun _ _ => rfl, fun _ _ => rfl⟩
theorem MealyEq.symm {a b : Mealy F PI PO} (h : MealyEq a b) : MealyEq b a :=
  ⟨fun s i => (h.1 s i).symm, fun s i => (h.2 s i).symm⟩
theorem MealyEq.trans {a b c : Mealy F PI PO} (h₁ : MealyEq a b) (h₂ : MealyEq b c) :
    MealyEq a c :=
  ⟨fun s i => (h₁.1 s i).trans (h₂.1 s i), fun s i => (h₁.2 s i).trans (h₂.2 s i)⟩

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

/-! ## Leaves -/

/-- The eight trail snapshots `s0 … s7` as machines over the fixed flop index `F`
    (no retiming). External artifacts. -/
axiom snap : Nat → Mealy F PI PO

/-- 4.1 — the miter CNF at pass boundary `k`, and its refutation (tool outputs). -/
axiom trailMiter : Nat → CNF
axiom trailRefutation : Nat → Refutation
/-- The checker *ran* on each and returned `true` (tool-run assertion). -/
axiom trail_checked : ∀ k, checkRefutation (trailMiter k) (trailRefutation k) = true
/-- Each miter is UNSAT — a **proven** leaf: `soundness ∘ tool-ran`. -/
theorem trail_perPass (k : Nat) : Unsat (trailMiter k) :=
  checkRefutation_sound _ _ (trail_checked k)
/-- The miter faithfully encodes cone-inequivalence (construction, polarity
    falsification-tested): its UNSAT entails the two snapshots are equivalent. -/
axiom miterCapturesEquiv : ∀ k, Unsat (trailMiter k) → MealyEq (snap k) (snap (k + 1))
/-- Hence each adjacent snapshot pair is equivalent (proven from the two leaves). -/
theorem trailEq (k : Nat) : MealyEq (snap k) (snap (k + 1)) :=
  miterCapturesEquiv k (trail_perPass k)

/-- Steps 3 + 4.2 — `Mealy(N)` equals the last snapshot `s7` (the licensed
    deletions are function-preserving, as is the trailing buffer/sizing/P&R). -/
axiom netM_eq_snap7 : MealyEq netM.m (snap 7)

/-- 4.3 — the front end `RTL → s0` preserves the cones: `s0` ρ-commutes with
    `⟦RTL⟧`. The single **open** factor; here an explicit leaf axiom. -/
axiom frontEndCommutes : CommutesM (snap 0) rho

/-! ## The theorem -/

/-- `s0 ≡ sₙ` for every `n`, by folding the per-pass equivalences. -/
theorem snap_eq (n : Nat) : MealyEq (snap 0) (snap n) := by
  induction n with
  | zero => exact MealyEq.refl _
  | succ k ih => exact ih.trans (trailEq k)

/-- **L3 goal — proved.** `Mealy(N) ≡ s7 ≡ … ≡ s0`, and `s0` ρ-commutes with
    `⟦RTL⟧`; transport commutation back along the chain. `sorry`-free: its trusted
    base is exactly the leaf axioms (`#print axioms l3_commutes`). -/
theorem l3_commutes : Commutes rho :=
  CommutesM.congr (netM_eq_snap7.trans (snap_eq 7).symm) frontEndCommutes
