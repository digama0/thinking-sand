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
