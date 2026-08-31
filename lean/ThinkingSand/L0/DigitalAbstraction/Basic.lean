import ThinkingSand.L0.CellEnclosures.Basic
/-!
# L0/05 — The digital abstraction

The regime decomposition stated as a theorem: within the envelope, a cell's
restoring analog behaviour resolves to a **Boolean function** of its inputs — the
untimed shadow of L0/03's interval arc (`src/L0-device-physics/05-digital-abstraction.md`).
This Boolean shadow is the per-cell function that grounds the netlist library `Lib`
L3 consumes: it is the L0 half of the S1 discharge (S1 = 05's (A) + M5 + LVS).
-/
namespace ThinkingSand.L0.DigitalAbstraction
open ThinkingSand.L0.CellEnclosures ThinkingSand.L0.OperatingEnvelope

/-- The **Boolean shadow** of a cell: the function its restoring analog behaviour
    computes over its input bits — the untimed shadow of the interval arc (05's (A)).
    Same shape as L3's `Lib` (`String → List Bool → Bool`); this is what grounds it. -/
axiom boolShadow : Cell → List Bool → Bool

/-- The cell's true analog output *resolves* to a given logic level (0/1, out of the
    forbidden band) at an operating point on the stated inputs. External — the
    interface to the field-level story. -/
axiom resolvesTo : Cell → OperatingPoint → List Bool → Bool → Prop

/-- **The digital abstraction** (L0/05): within the envelope, every cell's analog
    output resolves to exactly the Boolean value its shadow prescribes. Restoration
    rejects the whole disturbance budget — including the environmental share (07/V10).
    Open; the statement is what the regime decomposition (I)/(P) establishes. -/
theorem digital_abstraction (c : Cell) (p : OperatingPoint) (_ : Envelope p)
    (inp : List Bool) : resolvesTo c p inp (boolShadow c inp) := sorry
