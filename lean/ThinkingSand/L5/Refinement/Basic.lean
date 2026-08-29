import ThinkingSand.L3.EquivalenceCertificates.Basic
/-!
# L5/01 — Refinement (the temporal lift)

L3 proves a *one-step* identity (`Commutes ρ`). This is where it is lifted across
cycles: from matched reset, `Mealy(N)` and `⟦RTL⟧` produce the same output trace on
every input sequence. Because ρ is a value-renaming (no retiming), the state is
*shared*, so the induction is trivial — `trace_corr` below is `sorry`-free; only the
open reset correspondence keeps `trace_refines` conditional.
-/
namespace ThinkingSand.L5
open ThinkingSand ThinkingSand.L3 ThinkingSand.L4

/-- The lift's engine: if corresponded states step to corresponded states and agree
    on outputs (the L3 one-step commutation `h`), then from any corresponded state
    the two machines produce the same trace. Pure induction — no `sorry`. -/
theorem trace_corr (h : Commutes rho) (s : Val F) (inps : List (Val (Fin nIn))) :
    netM.trace s inps = rtlM.trace (Val.rename rho s) inps := by
  induction inps generalizing s with
  | nil => rfl
  | cons i is ih =>
    obtain ⟨hn, ho⟩ := h s i
    show netM.out s i :: netM.trace (netM.next s i) is
       = rtlM.out (Val.rename rho s) i :: rtlM.trace (rtlM.next (Val.rename rho s) i) is
    rw [ho, ih (netM.next s i), hn]

/-- **L5 — the temporal lift.** From matched reset, `Mealy(N)` and `⟦RTL⟧` produce
    the same output trace on every input sequence. Conditional on the L3 goal
    `l3_commutes` (proved) and the reset correspondence `reset_corr` (open). -/
theorem trace_refines (inps : List (Val (Fin nIn))) :
    netM.trace resetF inps = rtlM.trace resetR inps := by
  rw [trace_corr l3_commutes resetF inps, reset_corr]

/-! ## The `cosim` oracle (archetype ④) — the executable α anchor. -/

/-- The RTL execution and the golden ISA model (spike). External. -/
axiom theExec : Cert.Exec
axiom theGolden : Cert.Golden
/-- `cosim`'s certificate: zero PC/writeback/CSR mismatches over the run. External. -/
axiom cosimCert : Cert.OracleTrace theExec theGolden
/-- **The RTL matches the golden ISA on the checked run** — the executable α anchor,
    complementing `trace_refines` (the proof-side statement) with the oracle. -/
theorem cosim_matches : Cert.mismatches theExec theGolden = 0 := cosimCert.checked
