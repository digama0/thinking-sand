import ThinkingSand.Prelude
/-!
# L0/02 — Device models, and the tower's one physical axiom (E1)

The compact device model is **interval-valued**: its job is to *enclose* the true
device's terminal behaviour, not to be exactly correct (`src/L0-device-physics/02-device-models.md`).
`E1` states exactly that containment — the single empirical axiom everything marked
"modulo E1" discharges into (`src/axioms.md`).
-/
namespace ThinkingSand.L0.DeviceModels

/-- A device flavour — a transistor kind (nfet/pfet by threshold class). -/
axiom Device : Type

/-- The compact model's **interval** I–V: at a terminal voltage the current is
    claimed only to lie in `deviceIV d v`. Interval, not point (L0/02). -/
axiom deviceIV : Device → Real → Interval

/-- The true (physical) I–V of a fabricated device. External — the object E1 is
    about; never itself computed. -/
axiom trueIV : Device → Real → Real

/-- **E1 — the tower's one physical axiom.** The interval model encloses the true
    device over the operating box (the box carries the stress coordinate; L0/07).
    Weakened to containment, not correctness: "the true I–V lies in the enclosure." -/
axiom E1 : ∀ (d : Device) (v : Real), (deviceIV d v).mem (trueIV d v)
