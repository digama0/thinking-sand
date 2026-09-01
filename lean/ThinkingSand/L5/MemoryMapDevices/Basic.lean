import ThinkingSand.Prelude
/-!
# L5/03 — memory map & devices (the structural-census archetype)

`memmap` checks the device-tree regions against the per-device register maps:
regions non-overlapping, and every register-map base lands on a region. A finite
decidable predicate re-run from scratch (archetype ⑤). `boundary` and `irq-map`
share this shape.
-/
namespace ThinkingSand.L5.MemoryMapDevices
open ThinkingSand ThinkingSand.Cert

axiom DeviceTree : Type
axiom RegMaps    : Type
/-- The `memmap` predicate: regions non-overlapping; all bases land on a region. -/
axiom mapsConsistent : DeviceTree → RegMaps → Bool
axiom theDT : DeviceTree
axiom theRM : RegMaps
/-- `memmap`'s census result. External. -/
axiom memmapCensus : Census (fun dr : DeviceTree × RegMaps => mapsConsistent dr.1 dr.2) (theDT, theRM)
/-- **The memory map is consistent** — the census passed. -/
theorem memmap_ok : mapsConsistent theDT theRM = true := memmapCensus.checked
