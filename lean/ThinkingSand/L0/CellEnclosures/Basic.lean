import ThinkingSand.L0.DeviceModels.Basic
import ThinkingSand.L0.OperatingEnvelope.Basic
/-!
# L0/03 — Per-cell field bounds → terminal behaviour

The layer's centre of gravity: per standard cell, a validated interval DAE
integration turns E1's interval device model into an **interval-valued Liberty arc**
(`src/L0-device-physics/03-cell-enclosures.md`). Because the operating point carries
the exogenous-forcing coordinate (L0/07), the enclosure is a *disturbance-reachability*
tube, not a quasi-static one — the same integrator, harder (Open Problem 1).
-/
namespace ThinkingSand.L0.CellEnclosures
open ThinkingSand.L0.DeviceModels ThinkingSand.L0.OperatingEnvelope

/-- A standard cell's identity (library name). -/
abbrev Cell := String

/-- An **interval Liberty arc**: the cell's (delay, output slew, output level) at an
    operating point, each enclosed in an interval. The shipped `.lib` is this object
    with *point* values; L0/03's is interval-valued and derived. -/
structure Arc where
  delay    : Interval
  outSlew  : Interval
  outLevel : Interval

/-- The derived enclosure: per cell and operating point, the arc a validated DAE
    integration produces from E1's interval model. External (the integrator is
    Open Problem 1, generalised to bounded forcing). -/
axiom enclose : Cell → OperatingPoint → Arc

/-- The true (physical) terminal delay of a fabricated cell at an operating point. -/
axiom trueDelay : Cell → OperatingPoint → Real

/-- **The cell-enclosure obligation** (L0/03): within the envelope, the derived arc
    contains the true terminal behaviour — a disturbance-reachability tube resting on
    E1. Open (the integrator is unbuilt); the statement is what E1 buys once it is. -/
theorem cell_enclosed (c : Cell) (p : OperatingPoint) (_ : Envelope p) :
    (enclose c p).delay.mem (trueDelay c p) := sorry
