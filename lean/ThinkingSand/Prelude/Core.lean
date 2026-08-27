/-
`ThinkingSand.Prelude.Core` — the shared modelling vocabulary.

Conventions used throughout the project:
* **Grammar types** (what a tool *could* emit) are defined as precisely as we can.
* A **concrete artifact** from a tool run is postulated as an `axiom`:
  `axiom theThing : Grammar` — its *type* is pinned, its *value* lives outside Lean.
* A **checker** and its **soundness** are `axiom`s. A leaf that a checker actually
  discharged (the tool ran and returned `true`) is then a *real* theorem, e.g.
  `ThinkingSand.L3.trail_perPass = checkRefutation_sound ∘ trail_checked`. `#print axioms`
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

/-- Injective / surjective / bijective, self-contained (no mathlib dependency). -/
def Injective {α β : Type} (f : α → β) : Prop := ∀ ⦃a b⦄, f a = f b → a = b
def Surjective {α β : Type} (f : α → β) : Prop := ∀ b, ∃ a, f a = b
def Bijective {α β : Type} (f : α → β) : Prop := Injective f ∧ Surjective f
