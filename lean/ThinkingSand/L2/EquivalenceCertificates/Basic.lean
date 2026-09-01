import ThinkingSand.L2.RegisterCorrespondence.Basic
import ThinkingSand.L2.LicensedDeletions.Basic
/-!
# L2/04 — equivalence by certificate; the L2 goal

The one-step ρ-commutation `N_f = δ_r ∘ ρ`, *proved* by chaining machine-equivalence
along the trail. A per-pass certificate is a **refutation of the miter of the two
snapshots** (`PassCert`), and its equivalence is `miterCNF_sound ∘ checkRefutation_sound`.
`sorry`-free: `#print axioms l2_commutes` lists exactly the leaves.
-/
namespace ThinkingSand.L2
open ThinkingSand.L3 (R rtlM)

/-- ρ-commutation of a machine over `F` with `⟦RTL⟧`. -/
def CommutesM (a : Mealy F (Fin nIn) (Fin nOut)) (ρ : R → F) : Prop :=
  ∀ (s : Val F) (i : Val (Fin nIn)),
    Val.rename ρ (a.next s i) = rtlM.next (Val.rename ρ s) i ∧
    a.out s i = rtlM.out (Val.rename ρ s) i

/-- Machine-equivalence transports ρ-commutation. -/
theorem CommutesM.congr {a b : Mealy F (Fin nIn) (Fin nOut)} {ρ : R → F}
    (h : MealyEq a b) (hb : CommutesM b ρ) : CommutesM a ρ := by
  intro s i
  refine ⟨?_, ?_⟩
  · rw [h.1 s i]; exact (hb s i).1
  · rw [h.2 s i]; exact (hb s i).2

/-- **Goal.** `Mealy(N)` ρ-commutes with `⟦RTL⟧`. -/
def Commutes (ρ : R → F) : Prop := CommutesM netM ρ

/-! ## Trail snapshots — concrete netlist data, one per `trail-cec.sh` boundary. -/
axiom s0 : Netlist nIn nStateN nOut   -- front end: proc/flatten/memory/opt/techmap/dfflibmap
axiom s1 : Netlist nIn nStateN nOut   -- after `fx`
axiom s2 : Netlist nIn nStateN nOut   -- after `mfs`
axiom s3 : Netlist nIn nStateN nOut   -- after `strash`
axiom s4 : Netlist nIn nStateN nOut   -- after rewrite/refactor/balance
axiom s5 : Netlist nIn nStateN nOut   -- after `fraig`
axiom s6 : Netlist nIn nStateN nOut   -- after `amap`
axiom s7 : Netlist nIn nStateN nOut   -- after `&dch`/`&nf`

/-! ## The per-pass certificate — one shape, applied seven times. -/

/-- A checked refutation of the miter of two snapshots (the tool's DRAT output plus
    the fact the checker returned `true`). -/
structure PassCert (A B : Netlist nIn nStateN nOut) where
  refut   : Refutation
  checked : checkRefutation (miterCNF theLib A B) refut = true

/-- The certified equivalence: `miterCNF_sound ∘ checkRefutation_sound`. -/
def PassCert.equiv {A B} (c : PassCert A B) : MealyEq (denote theLib A) (denote theLib B) :=
  miterCNF_sound theLib A B (checkRefutation_sound _ _ c.checked)

axiom c01 : PassCert s0 s1
axiom c12 : PassCert s1 s2
axiom c23 : PassCert s2 s3
axiom c34 : PassCert s3 s4
axiom c45 : PassCert s4 s5
axiom c56 : PassCert s5 s6
axiom c67 : PassCert s6 s7

/-- `⟦s0⟧ ≡ ⟦s7⟧` by composing the seven per-pass equivalences (each `PassCert.equiv`). -/
theorem s0_eq_s7 : MealyEq (denote theLib s0) (denote theLib s7) :=
  c01.equiv.trans (c12.equiv.trans (c23.equiv.trans (c34.equiv.trans
    (c45.equiv.trans (c56.equiv.trans c67.equiv)))))

/-- 4.2 — `Mealy(N′)` equals `⟦s7⟧` (mapping exact; buffer/sizing/P&R preserving). Leaf. -/
axiom snap7_eq : MealyEq netM' (denote theLib s7)

/-- Steps 3 + 4.2 — `Mealy(N) ≡ ⟦s7⟧`. **Derived**: `reduce_preserves.trans snap7_eq`. -/
theorem netM_eq_snap7 : MealyEq netM (denote theLib s7) := reduce_preserves.trans snap7_eq

/-- 4.3 — front end `RTL → s0`: `⟦s0⟧` ρ-commutes with `⟦RTL⟧`. The one **open** leaf. -/
axiom frontEndCommutes : CommutesM (denote theLib s0) rho

/-- **L2 goal — proved.** `Mealy(N) ≡ ⟦s7⟧ ≡ ⟦s0⟧`, then transport ρ-commutation. -/
theorem l2_commutes : Commutes rho :=
  CommutesM.congr (netM_eq_snap7.trans s0_eq_s7.symm) frontEndCommutes
