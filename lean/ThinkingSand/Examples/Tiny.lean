import ThinkingSand.Prelude
/-!
# A concrete worked circuit: `q' = ¬((a·b)+c)`

Demonstrates that `denote` is real, not a placeholder: the machine is *computed*
from netlist data, and its next-state function is **proved** (not assumed). This is
the tiny circuit the book's L3 figure traces through the layers.
-/
namespace ThinkingSand.Examples
open ThinkingSand

/-- A tiny library — just the cells used below. -/
def lib : Lib := fun name args =>
  match name, args with
  | "AND2", [a, b] => a && b
  | "OR2",  [a, b] => a || b
  | "INV",  [a]    => !a
  | "NOR2", [a, b] => !(a || b)
  | "BUF",  [a]    => a
  | _, _           => false

/-- `q' = ¬((a·b)+c)`. Inputs `a,b,c` = sigs `0,1,2`; flop `q` = sig `3`;
    gates `AND2`→sig `4`, `OR2`→sig `5`, `INV`→sig `6`. Output reads `q`; the flop's
    next value reads sig `6`. -/
def tiny : Netlist 3 1 1 :=
  { gates   := #[⟨"AND2", [0, 1]⟩, ⟨"OR2", [4, 2]⟩, ⟨"INV", [5]⟩]
    outSrc  := #[3]
    nextSrc := #[6] }

/-- The denoted next-state is exactly `¬((a·b)+c)` — computed from the data. -/
theorem tiny_next (st : Fin 1 → Bool) (inp : Fin 3 → Bool) :
    (denote lib tiny).next st inp 0 = !((inp 0 && inp 1) || inp 2) := by
  rfl

/-- The denoted output reads the current flop value `q`. -/
theorem tiny_out (st : Fin 1 → Bool) (inp : Fin 3 → Bool) :
    (denote lib tiny).out st inp 0 = st 0 := by
  rfl

/-- A *restructured* circuit computing the same function: `AND2 ; NOR2 ; BUF`, i.e.
    `q' = BUF(NOR2(a·b, c)) = ¬((a·b)+c)`. Same interface, different gates — a
    one-pass rewrite of `tiny`. -/
def tiny2 : Netlist 3 1 1 :=
  { gates   := #[⟨"AND2", [0, 1]⟩, ⟨"NOR2", [4, 2]⟩, ⟨"BUF", [5]⟩]
    outSrc  := #[3]
    nextSrc := #[6] }

theorem tiny2_next (st : Fin 1 → Bool) (inp : Fin 3 → Bool) :
    (denote lib tiny2).next st inp 0 = !((inp 0 && inp 1) || inp 2) := by rfl
theorem tiny2_out (st : Fin 1 → Bool) (inp : Fin 3 → Bool) :
    (denote lib tiny2).out st inp 0 = st 0 := by rfl

/-- A **real per-pass equivalence**, proved by the kernel (a mini-CEC): the two
    circuits denote the same machine. This is what a `PassCert` asserts — here
    actually verified, with no miter axiom. Each side is reduced by its own fast
    `_next`/`_out` lemma (avoiding a double Array whnf). -/
theorem tiny_eq_tiny2 : MealyEq (denote lib tiny) (denote lib tiny2) := by
  refine ⟨fun s i => funext fun f => ?_, fun s i => funext fun f => ?_⟩
  · match f with
    | ⟨0, _⟩ =>
        show (denote lib tiny).next s i 0 = (denote lib tiny2).next s i 0
        rw [tiny_next, tiny2_next]
    | ⟨v + 1, hv⟩ => exact absurd hv (by omega)
  · match f with
    | ⟨0, _⟩ =>
        show (denote lib tiny).out s i 0 = (denote lib tiny2).out s i 0
        rw [tiny_out, tiny2_out]
    | ⟨v + 1, hv⟩ => exact absurd hv (by omega)

/-- The mini-CEC lifts to behaviour: `tiny` and `tiny2` emit the same output trace
    from any state on any input sequence. -/
theorem tiny_trace_eq (s : Fin 1 → Bool) (inps : List (Fin 3 → Bool)) :
    (denote lib tiny).trace s inps = (denote lib tiny2).trace s inps :=
  tiny_eq_tiny2.trace_eq s inps
