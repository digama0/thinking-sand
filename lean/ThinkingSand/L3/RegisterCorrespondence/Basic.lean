import ThinkingSand.L3.NetlistObject.Basic
import ThinkingSand.L4.ElaboratedObject.Basic
/-!
# L3/03 — register correspondence ρ (F5)

A bijection RTL register bits ≅ netlist flops, recovered from Q-net names. Because
there is **no retiming**, ρ is a value-renaming — which is exactly what makes L3 a
single combinational step (the temporal lift is L5's, using the reset base case).
-/
namespace ThinkingSand.L3
open ThinkingSand.L4 (R)

/-- **ρ**, recovered from the flops' Q-net names. External. -/
axiom rho : R → F

/-- **F5** — ρ is a bijection. Leaf: the Q-net name table, checkably injective/onto. -/
theorem rho_bijective : Bijective rho := sorry

/-- Reset states, and the base case the L5 lift consumes. -/
axiom resetR : Val R
axiom resetF : Val F

/-- Reset-bit correspondence `reset_f = reset_r`. Leaf: a finite per-flop check
    (the `IBuf` unreset-register residual is its failure mode). Open. -/
theorem reset_corr : Val.rename rho resetF = resetR := sorry
