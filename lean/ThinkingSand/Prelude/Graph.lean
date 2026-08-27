import ThinkingSand.Prelude.Core
/-!
`ThinkingSand.Prelude.Graph` — grammars for the graph-shaped artifacts the tools
emit, and the interpretation maps that give them meaning. Concrete artifacts are
postulated as `axiom`s; the interpretation functions (`netlistSem`, `rtlSem`) are
`axiom`s too — their precise algorithms are the content of the corresponding
chapters, stubbed here.
-/
namespace ThinkingSand

/-- The chip's primary inputs and outputs (the pad list), shared by every
    representation. External facts, fixed opaquely. -/
axiom PI : Type
axiom PO : Type

/-- A gate-level netlist — the grammar of the synthesis / P&R output (Verilog/DEF).
    Instances carry a library-master name and a pin→net map; pads name boundary nets. -/
structure Netlist where
  Net    : Type
  Inst   : Type
  master : Inst → String
  conn   : Inst → String → Option Net
  padIn  : PI → Net
  padOut : PO → Net

/-- The standard-cell library (Liberty): whether a master is a flip-flop, and the
    combinational masters' Boolean functions over their input-pin valuations.
    This is the *spec* that L0/celltopo must ground in transistors. -/
structure CellLib where
  isFlop : String → Bool
  func   : String → BoolFun String

/-- A Mealy machine packaged with its (hidden) state index — the result of
    interpreting a graph. Inputs/outputs are the shared pads. -/
structure Sys where
  S : Type
  m : Mealy S PI PO

/-- **S1** — the netlist semantics: compose the library functions along the nets,
    cutting at the flops, into a Mealy machine. Type pinned; algorithm is L3/00. -/
axiom netlistSem : Netlist → CellLib → Sys

/-- A source-level RTL design (grammar placeholder for elaborated FIRRTL / SV). -/
axiom RTLSource : Type

/-- **L4 elaboration** — the RTL semantics as a Mealy machine. -/
axiom rtlSem : RTLSource → Sys
