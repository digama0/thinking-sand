# L5 — The system specification

> **Node — the top of the tower:** `Sys(F)` and `obs`, the two objects [the overview](../overview.md)'s top-level statement quantifies over ([00](00-sys-and-obs.md)–[05](05-operating-conditions.md)); `Sys(F) = ISA ⊕ memory map ⊕ devices`, with the `ISA ⊕ devices ⟹ Sys` composition — the edge *into* this node from L4 — carried by [03](03-memory-map-devices.md). **No edge up:** this is where the tower ends. **A definition node** — specification authoring, not proof. **Consumes:** `ISA` (L4), device datasheet models (X4).

## Background

This is the first layer of the book and the top of the tower, and it answers a question that sounds administrative but is foundational: what is the end-to-end theorem *about*? Not the ISA — an instruction set has no pins, and no statement about it mentions a physical object. The only interface a chip has with the world is its **pads**, the few dozen metal contacts the package's pins bond to, so the top-level specification must be a set of allowed pad-signal histories, and everything standing between the processor core and the pads becomes spec rather than scenery: the memory map, the boot ROM and the serial TileLink port the program arrives by, the UART the output leaves by, the JTAG debug port, and the power supply's arrivals, sags, and departures.

The chapters build exactly that. [00](00-sys-and-obs.md) defines the two top-level objects; [01](01-boundary.md) decides which physical object the claim is about (core, SoC, or the device you can hold); [02](02-bus-contract.md) writes the promises core and fabric exchange; [03](03-memory-map-devices.md) models the peripherals; [04](04-power-epochs.md) handles power, including brown-out; [05](05-operating-conditions.md) fences off the configurations the theorems don't cover. Each chapter's own Background introduces its protocols and mechanisms from scratch.

## Statement

This layer owns the map from architecture to observable behaviour — `Sys(F) = ISA ⊕ memory map ⊕ serial TileLink ⊕ UART ⊕ debug/boot machinery`, rendered as timed pad traces, and `obs` as the physical observation ([00](00-sys-and-obs.md)). The boundary test with L4: **move the core to an FPGA and L4 survives byte-for-byte while this layer is replaced wholesale** — L5 is *this chip*.

## Subcomponents

| | | status |
|---|---|---|
| [00](00-sys-and-obs.md) | The two definitions; the **physical trace alphabet** (forced by epoch composition) with byte views derived | weeks; everything plugs in here |
| [01](01-boundary.md) | **B1 core → B2 SoC → B3 device** as successive theorems; X4 as a per-level dial | decision + the B3 smoke test |
| [02](02-bus-contract.md) | The bus contract: the TileLink assume-clauses and the load-bearing latency bound `B(config)`; discharged at B2 | days to author |
| [03](03-memory-map-devices.md) | Memory map, IRQ map, UART, boot devices — the generator's sources consolidated, **diffed against the RTL** | months, wide |
| [04](04-power-epochs.md) | Epoch composition: V8, POR, X-elimination, boot promise, F-immutability, brown-out + supervisor | composition: weeks |
| [05](05-operating-conditions.md) | The recommended-operating-conditions clause: register-reachable knobs (clock gating, tile reset, boot select), X-flood semantics of "unspecified" | days; the slot matters |

## Interfaces

**Consumes:** `ISA` (L4), L3's configuration record, the SoC RTL and its generated device tree (as [03](03-memory-map-devices.md)'s raw material), X4's models per B-level. **Exports:** `Sys(F)` and `obs` to the overview; the bus contract and `B` to L3; the configuration objects to the operating-conditions clause; the epoch requirements to the board (supervisor, sequencing).

## Axioms introduced

**X4** (device datasheet models) — a scoping dial, not a monolith: B1 needs none, B2 the on-die batch, B3 all of it, including whatever agent sits across the serial TileLink port; each theorem conditional on exactly its batch ([01](01-boundary.md)).

## The layer's shape

Two definitions and four consequences. [00](00-sys-and-obs.md) fixes the objects, with the alphabet choice forced from below (epochs need prefix closure, which only the physical level has). [01](01-boundary.md) fixes what the claim is about, in three widening rings. The remaining files are the composition's components: the interface half ([02](02-bus-contract.md)), the address-and-device half ([03](03-memory-map-devices.md)), time's outer structure ([04](04-power-epochs.md)), and the domain clause ([05](05-operating-conditions.md)). The recurring find of the layer: **the SoC's small control devices keep receiving their formal jobs here** — the boot-address register (boot promise), the tile-reset setter (epoch structure), the clock gater (operating-conditions knob), the error device (the bus contract's failure clause) — continuing the pattern that nothing in this design is decorative.

## Open problems

1. **Author the bus contract** ([02](02-bus-contract.md)) — gates L3's refinement statement; days.
2. The RTL-vs-generated-metadata diffs ([03](03-memory-map-devices.md)) — drift between RTL, device tree, and register maps is the expected finding.
3. The UART framing-error decision and the rest of [00](00-sys-and-obs.md)'s derivation stack.
4. The F-immutability check and the supervisor inequalities ([04](04-power-epochs.md)).
5. Whether the pad ring and the serial-TileLink far end get behavioural models (B3) or the claim stops at B2 ([01](01-boundary.md)).

## First experiments

- Write the B1 bus contract and check it against the tile's TileLink transactions in simulation ([02](02-bus-contract.md)) — unblocks L3.
- Extract the memory map from the RTL, diff against the generated device tree and register maps ([03](03-memory-map-devices.md)).
- **State B3 for one hello-world image** — *"with F = this image in the boot path, the UART emits 'hello' at the configured baud"* — fully formally, even unproven: it exercises every definition in the layer and will surface each one that is missing ([01](01-boundary.md)).

## Effort

~6 months, definitional. The risk profile matches L4: errors here are invisible to every layer below and produce a true theorem about the wrong system.

## Reading

The TileLink specification — the protocol [02](02-bus-contract.md)'s contract restricts. The RISC-V debug specification (the JTAG port is a pad-visible agent with its own protocol). The generated device tree and register maps — [03](03-memory-map-devices.md)'s provenance table maps them.
