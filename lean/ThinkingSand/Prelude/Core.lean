/-
`ThinkingSand.Prelude.Core` — the shared modelling vocabulary.

Conventions used throughout the project:
* **Grammar types** (what a tool *could* emit) are defined as precisely as we can.
* A **concrete artifact** from a tool run is postulated as an `axiom`:
  `axiom theThing : Grammar` — its *type* is pinned, its *value* lives outside Lean.
* A **checker** and its **soundness** are `axiom`s. A leaf that a checker actually
  discharged (the tool ran and returned `true`) is then a *real* theorem, e.g.
  `ThinkingSand.L2.trail_perPass = checkRefutation_sound ∘ trail_checked`. `#print axioms`
  on any result therefore lists its exact trusted base.
* An **open** or **not-yet-formalized** obligation is a `theorem … := sorry`.
-/
namespace ThinkingSand

/-- A valuation of the signal-set `σ` to booleans (a bit-vector indexed by `σ`). -/
abbrev Val (σ : Type) : Type := σ → Bool

/-- Rename/restrict a valuation of `β` along `f : α → β` to a valuation of `α`. -/
def Val.rename {α β : Type} (f : α → β) (v : Val β) : Val α := fun a => v (f a)

/-- A combinational Boolean function of the inputs `ι`. -/
abbrev BoolFun (ι : Type) : Type := Val ι → Bool

/-- A synchronous (Mealy) machine over state index `S`, input `I`, output `O`. -/
structure Mealy (S I O : Type) where
  next : Val S → Val I → Val S
  out  : Val S → Val I → Val O

/-- Two machines over the same indices compute the same next-state and output
    functions. An equivalence relation (below). -/
def MealyEq {S I O : Type} (a b : Mealy S I O) : Prop :=
  (∀ s i, a.next s i = b.next s i) ∧ (∀ s i, a.out s i = b.out s i)

theorem MealyEq.refl {S I O : Type} (a : Mealy S I O) : MealyEq a a :=
  ⟨fun _ _ => rfl, fun _ _ => rfl⟩
theorem MealyEq.symm {S I O : Type} {a b : Mealy S I O} (h : MealyEq a b) : MealyEq b a :=
  ⟨fun s i => (h.1 s i).symm, fun s i => (h.2 s i).symm⟩
theorem MealyEq.trans {S I O : Type} {a b c : Mealy S I O}
    (h₁ : MealyEq a b) (h₂ : MealyEq b c) : MealyEq a c :=
  ⟨fun s i => (h₁.1 s i).trans (h₂.1 s i), fun s i => (h₁.2 s i).trans (h₂.2 s i)⟩

/-- Run a machine from a state on an input sequence, collecting the output at each
    cycle. The behavioural (trace) semantics used by the L3 temporal lift. -/
def Mealy.trace {S I O : Type} (m : Mealy S I O) : Val S → List (Val I) → List (Val O)
  | _, []      => []
  | s, i :: is => m.out s i :: m.trace (m.next s i) is

/-- Equivalent machines produce equal traces from any state (no `sorry`). -/
theorem MealyEq.trace_eq {S I O : Type} {a b : Mealy S I O} (h : MealyEq a b)
    (s : Val S) (inps : List (Val I)) : a.trace s inps = b.trace s inps := by
  induction inps generalizing s with
  | nil => rfl
  | cons i is ih =>
    show a.out s i :: a.trace (a.next s i) is = b.out s i :: b.trace (b.next s i) is
    rw [h.2 s i, h.1 s i, ih (b.next s i)]

/-- Injective / surjective / bijective, self-contained (no mathlib dependency). -/
def Injective {α β : Type} (f : α → β) : Prop := ∀ ⦃a b⦄, f a = f b → a = b
def Surjective {α β : Type} (f : α → β) : Prop := ∀ b, ∃ a, f a = b
def Bijective {α β : Type} (f : α → β) : Prop := Injective f ∧ Surjective f
