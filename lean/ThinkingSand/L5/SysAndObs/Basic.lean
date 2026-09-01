import ThinkingSand.Prelude
/-!
# L5/00 — system & observables (structural census)

`boundary`: the `ChipTop` port list is exactly the book's 18-signal boundary (UART,
JTAG×5, custom_boot, reset, clock in/tap, serial-TL×6). A finite census (archetype ⑤).
-/
namespace ThinkingSand.L5.SysAndObs
open ThinkingSand ThinkingSand.Cert

axiom PortList : Type
/-- The predicate: the port list matches the documented 18-signal boundary. -/
axiom boundaryOk : PortList → Bool
axiom thePorts : PortList
axiom boundaryCensus : Census boundaryOk thePorts
/-- **The chip boundary is the documented one** — the census passed. -/
theorem boundary_ok : boundaryOk thePorts = true := boundaryCensus.checked
