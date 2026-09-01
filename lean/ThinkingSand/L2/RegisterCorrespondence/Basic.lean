import ThinkingSand.L2.NetlistObject.Basic
import ThinkingSand.L3.ElaboratedObject.Basic
/-!
# L2/03 — register correspondence ρ (F5)

A bijection RTL register bits ≅ netlist flops, recovered from Q-net names. Because
there is no retiming it is a value-renaming — which is what makes L2 a single
combinational step.
-/
namespace ThinkingSand.L2
open ThinkingSand.L3 (R)

/-- **ρ**, recovered from the flops' Q-net names. External. -/
axiom rho : R → F
/-- **F5** — ρ is a bijection. Leaf: the Q-net name table, checkably injective/onto. -/
theorem rho_bijective : Bijective rho := sorry

/-- Reset states, and the base case the L3 lift consumes. -/
axiom resetR : Val R
axiom resetF : Val F
/-- Reset-bit correspondence. Leaf (open; the `IBuf` unreset residual). -/
theorem reset_corr : Val.rename rho resetF = resetR := sorry
