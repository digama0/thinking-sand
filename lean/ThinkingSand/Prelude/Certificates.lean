import ThinkingSand.Prelude.Core
import ThinkingSand.Prelude.Graph
/-!
`ThinkingSand.Prelude.Certificates` — a characterisation of the certificate
archetypes on the scoreboard. Every checker discharges its obligation by producing
a witness an independent checker re-verifies; what differs is the **trust anchor**.
The CEC archetype lives in `Prelude.Certificate` (miter + refutation); the others:

  1. functional, re-checkable   — celltopo (and CEC): a derivation an independent
                                    check confirms over the full input space.
  2. connectivity witness       — routecheck: re-verify no-opens/no-shorts.
  3. conservative bound         — spicecheck / STA / power-grid M-matrix.
  4. oracle trace               — cosim / b3-smoke: matched against a golden model.
  5. structural census          — W1–W4, memmap, boundary, irq-map, censuses.
  (EXTERN — datasheets / oscillator — is *not* a certificate; it is axiom-register.)
-/
namespace ThinkingSand.Cert

/-- The finite Boolean function a cell computes (over its ordered pin list). -/
abbrev TruthFn : Type := List Bool → Bool

/-! ### 1. Functional, re-checkable — `celltopo` (device → gate)
    Consumes a cell's transistor netlist; derives its switch-level function (CCC +
    PUN/PDN duality) and checks it equals the Liberty function over the **full**
    truth table. Trust anchor: `ttEq_sound` (the truth-table checker is correct). -/
axiom CDL : Type                                   -- a cell's transistor netlist (CDL)
axiom switchFn : CDL → TruthFn                      -- celltopo's switch-level derivation
axiom ttEq : TruthFn → TruthFn → Bool               -- full-truth-table equality (finite)
axiom ttEq_sound : ∀ f g, ttEq f g = true → f = g
/-- A celltopo certificate: this cell's transistors compute `spec`. -/
structure Celltopo (spec : TruthFn) where
  cdl     : CDL
  checked : ttEq (switchFn cdl) spec = true
def Celltopo.holds {spec} (c : Celltopo spec) : switchFn c.cdl = spec :=
  ttEq_sound _ _ c.checked

/-! ### 2. Connectivity witness — `routecheck` (the connectivity content of LVS)
    Consumes the routed layout; re-verifies each net self-connects (union-find over
    segments/vias/crossings) and no two nets' centerlines intersect (sweep-line),
    independent of the router. Trust anchor: `routecheck_sound`. -/
axiom Layout : Type
axiom witnessOpens  : Layout → Bool                 -- every net self-connects
axiom witnessShorts : Layout → Bool                 -- no cross-net centerline intersection
axiom Connected : Layout → Prop                     -- the topology the netlist assumes
axiom routecheck_sound : ∀ L, witnessOpens L = true → witnessShorts L = true → Connected L
structure RouteWitness (L : Layout) where
  noOpens  : witnessOpens L = true
  noShorts : witnessShorts L = true
def RouteWitness.holds {L} (w : RouteWitness L) : Connected L :=
  routecheck_sound _ w.noOpens w.noShorts

/-! ### 3. Conservative bound — `spicecheck` / STA / power-grid M-matrix
    A monotone/interval argument over a **trusted physical model** (BSIM4 SPICE, or
    the grid Laplacian) giving `spec ≥ measured` — worst case attained at a box
    corner (M-matrix monotonicity), so a corner check suffices. Trust anchor: the
    physical model itself, plus the monotonicity that makes the bound sound. -/
axiom PhysModel : Type
axiom measured  : PhysModel → Nat                   -- the model's value (delay / IR-drop)
axiom specBound : PhysModel → Nat                   -- the Liberty/STA number the tools trust
structure ConservativeBound (m : PhysModel) where
  checked : measured m ≤ specBound m                -- verified per screened point / corner

/-! ### 4. Oracle trace — `cosim` / `b3-smoke`
    An RTL execution checked instruction-by-instruction against a golden ISA model
    (spike). Trust anchor: the golden model + the simulator (an oracle, not a
    re-checkable certificate). This is the executable precursor to the L5 refinement. -/
axiom Exec : Type
axiom Golden : Type
axiom mismatches : Exec → Golden → Nat
structure OracleTrace (e : Exec) (g : Golden) where
  checked : mismatches e g = 0                       -- zero PC/writeback/CSR mismatches

/-! ### 5. Structural census — `W1–W4`, `memmap`, `boundary`, `irq-map`, deletion
    classes, construct census. A finite decidable predicate over the artifact, re-run
    from scratch. Trust anchor: the (small, auditable) predicate. -/
structure Census {A : Type} (p : A → Bool) (a : A) where
  checked : p a = true
