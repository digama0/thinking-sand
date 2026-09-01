import ThinkingSand.Prelude
/-!
# L5/01 — boundary (oracle trace, archetype ④)

`b3-smoke`: the B3 instance — an image is loaded over serial-TL, the core boots from
ROM, runs, the UART emits its message, and `tohost` signals pass. An execution
checked against the expected observable (a golden run), the system-level oracle.
-/
namespace ThinkingSand.L5.Boundary
open ThinkingSand ThinkingSand.Cert

/-- The B3 execution and its expected observable (UART message + tohost). External. -/
axiom b3Exec : Exec
axiom b3Golden : Golden
/-- `b3-smoke`'s certificate: the run matches the expected observable. External. -/
axiom b3Cert : OracleTrace b3Exec b3Golden
/-- **The design boots and produces the expected output** end to end. -/
theorem b3_smoke : mismatches b3Exec b3Golden = 0 := b3Cert.checked
