import ThinkingSand.Prelude.Core
/-!
`ThinkingSand.Prelude.Graph` — the **concrete netlist data type** that both RTL
elaboration and DEF parsing produce, and its Mealy semantics.

A `Netlist` is a combinational gate graph with `nState` flip-flops over the shared
`nIn`/`nOut` pads. Signals are indices: `0..nIn-1` are primary inputs, the next
`nState` are the current-state (flop `Q`) bits, and each gate defines one more, in
order. `outSrc`/`nextSrc` name the signal driving each primary output / flop `D`.

The machine is not primitive: `denote lib nl` *interprets* this data into a `Mealy`
machine, given a library `lib` (each cell's Boolean function). RTL and DEF are both
`Netlist` values; their equivalence (L3) is a statement about this data.
-/
namespace ThinkingSand

/-- Primary-input / primary-output widths (the pad interface), shared by every
    representation. External facts. -/
axiom nIn : Nat
axiom nOut : Nat

/-- A signal, referenced by index. -/
abbrev Sig : Type := Nat

/-- A gate: a library cell applied to (earlier) signals, in pin order. -/
structure Gate where
  cell  : String
  fanin : List Sig

/-- A combinational netlist with `nState` flops over the shared pads. -/
structure Netlist (nState : Nat) where
  gates   : Array Gate
  outSrc  : Array Sig     -- driver of each primary output (length `nOut`)
  nextSrc : Array Sig     -- driver of each flop's `D`     (length `nState`)

/-- A cell library: each cell name's Boolean function of its ordered inputs. -/
abbrev Lib : Type := String → List Bool → Bool

/-- Evaluate every signal, given input and current-state valuations. Gates are
    read in order, each looking its fanin up in the values computed so far. -/
noncomputable def Netlist.sig {nState : Nat} (lib : Lib) (nl : Netlist nState)
    (inp : Fin nIn → Bool) (st : Fin nState → Bool) : Array Bool :=
  let base : Array Bool := Array.ofFn inp ++ Array.ofFn st
  nl.gates.foldl
    (fun acc g => acc.push (lib g.cell (g.fanin.map (fun s => acc.getD s false)))) base

/-- The Mealy machine denoted by a netlist under a library. -/
noncomputable def denote {nState : Nat} (lib : Lib) (nl : Netlist nState) :
    Mealy (Fin nState) (Fin nIn) (Fin nOut) :=
  { next := fun st inp f => (nl.sig lib inp st).getD (nl.nextSrc.getD f.val 0) false
    out  := fun st inp o => (nl.sig lib inp st).getD (nl.outSrc.getD o.val 0) false }
