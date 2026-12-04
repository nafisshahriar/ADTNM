# Chapter 3: Three-Layer Architecture Overview

> **Key Insight:** **ADTNM preserves the native forwarding logic of existing DTN substrates while introducing an external management layer that governs their resource consumption and forwarding permissions.**

---

## Why Three Layers Instead of Writing a Fifth Routing Protocol?

Designing a brand-new bespoke DTN routing protocol confounds *path discovery* with *resource governance*—making it impossible to tell whether gains came from better next-hop prediction or better buffer/battery discipline. Keeping **Layer 1** adapters untouched beside **Layer 2** invariants and **Layer 3** policy lets ADTNM test all four classical substrates under identical rules, producing an explicit causal chain:

```text
  16 B Peer Health Card + Local Mobility Sensing (<= 0.070% Control Energy)
     -> Vetoes doomed bulk relays into saturated (>=72-94%) or dying (<20% SoC) neighbors
     -> Data-TX radio energy drops -39.1% (SnW) while un-ACKed critical evictions stay at 0.0
     -> Surviving field nodes double (51.95 -> 106.37 / 120), preventing mid-run dead-node stranding
     -> More carried bundles reach sinks (+20.57 pp critical on SnW; +62.49 pp critical on PRoPHETv2)
```

---

## 1. The Three-Layer System Stack (`Figure 01`)

ADTNM separates *forwarding algorithm mechanics*, *safety/coordination primitives*, and *adaptive policy intent* cleanly across three architectural layers wired through [`DtnmaManagedRouter`](file:///n:/R&D/cog/ADTNM/src/routing/DtnmaManagedRouter.java):

| Architectural Layer | Key Java Components | Responsibility & Boundaries |
|---|---|---|
| **Layer 3: Management Policy (`M2-Mob` / `SRL`)** | `DtnmaAgent.evaluateMobilityAwareController()`, `StateBasedRule`, `DtnmaPolicyProfile` (`P0–P7`) | Evaluates `15` local `EDD` observations at `1.0 Hz` and proposes a common management intent profile (`P0–P7`). `M2-Mob` adds closed-form contact-duration, `ICT`, and energy-horizon rules; `M2-SRL` scans priority-sorted text rules. |
| **Layer 2: ADTNM Framework Core** | `DtnmaAgent`, `EddTelemetrySampler` (`trackDeliveryPreds=false`), `DtnmaSafetyShield` (`S1–S4`), `DtnmaContactBeacon` (`16 B`), `4 B` ACK LRU | Enforces hard safety invariants (`P0` unconditionally safe), exchanges compact peer telemetry and delivery receipts, guards incoming byte overshoot, and locks un-ACKed critical alerts against eviction. |
| **Layer 1: Thin Protocol Adapters & Physical Substrate** | `ManagedSprayAndWaitRouter`, `ManagedProphetV2Router`, `ManagedMaxPropRouter`, `ManagedEpidemicRouter`, plus `ActiveRouter` / `EnergyModel` | Keeps each protocol's native forwarding algorithm intact (binary splitting, RFC 6693 predictability, Dijkstra path costs, or flooding) while translating profile intents (`L`, `ing`, `bp`, `Δ`) and enforcing Option E1 energy conservation. |
| **Observability & Audit Stream** | `DtnmaMetricsReport`, `DtnmaAuditReport`, `DtnmaRecoveryTimelineReport`, `DtnmaDecisionReport` | Partitions every message into 6 mutually exclusive terminal fates, verifies `E_init - E_end` physical energy balance, and logs `21`-column deterministic `ARI` provenance. |

![ADTNM Three-Layer Autonomic Management Architecture](../figures/svg/fig01_architecture_overview.svg)

---

## 2. Three Coupled Timescales (`Figure 02`) & Three-Level Decomposition (`Figure 03`)

### Control Timescales Without Stale Downlinks
ADTNM separates reaction speed from long-haul control:
1. **Fast Buffer & Link Protection (`0.5 s` Simulation Tick):** Critical eviction locks, emergency critical creation reclamation, and `4 B` duplicate ACK pruning fire synchronously on every bundle arrival or drop check (`checkReceiving`, `makeRoomForMessage`).
2. **Local Autonomic Policy (`1.0 s` Cadence):** `EddTelemetrySampler` smooths queue drift, battery drain, encounter rate, contact duration, and inter-contact time (`ICT`), driving `M2-Mob` (or `SRL`) and the deterministic Safety Shield (`S1–S4`) locally with zero remote coordination latency.
3. **Optional Remote Manager Overlay (Disabled in `suite24h`):** `DtnmaAgent.applyDownlinkControlBundle()` supports in-band `CTRL_UPDATE_*` waves (`PRIORITY 110`), intentionally disabled (`downlink_created = 0`) throughout the 24-hour campaign to evaluate pure distributed autonomy.

![Control Timescales & 24-Hour Pure Local Coordination](../figures/svg/fig02_three_timescales.svg)

### Controlled Three-Level Experimental Decomposition (`F1b`)
To isolate *buffer protection* gains from *adaptive traffic/energy control* gains without confounding routing edits, ADTNM decomposes every substrate into three clean levels:

- **Level 1 — Stock Forwarding (`*Router`):** Unmodified protocol baseline (`SprayAndWait`, `ProphetV2`, `MaxProp`, `Epidemic`).
- **Level 2 — Static ADTNM (`Managed*StaticRouter`, `M0_STATIC`, `TIER1_PROTECTION_ONLY`):** Enables critical eviction lock, emergency creation reclamation, critical-first transfer priority, and `4 B` delayed ACK pruning—with **zero** dynamic profile switching, copy capping, or peer backpressure (`staticBackpressure = false`). Establishes that Tier 1 alone eliminates critical buffer evictions (`0.0`) yet yields `+0.00` to `+0.11` alive nodes (`ns`).
- **Level 3 — Adaptive ADTNM (`Managed*Router`, `M2_MOBILITY_AWARE`, `TIER3_FULL_WITH_REPLICA_CAPS`):** Adds `1 Hz` `M2-Mob` profile selection (`P0–P5`), `S1–S4` Safety Shielding, `16 B` contact-beacon peer backpressure, and substrate-specific throttling—producing **all** battery survival gains (`51.95 -> 106.37 / 120` alive on SnW).

![Three-Level Architectural & Policy Decomposition](../figures/svg/fig03_intervention_tiers.svg)

---

## 3. Common Intent Profiles (`P0–P7`) -> Substrate-Specific Actuation

Profiles in [`DtnmaPolicyProfile.java`](file:///n:/R&D/cog/ADTNM/src/routing/DtnmaPolicyProfile.java) express **common management intents**, NOT identical protocol knobs. Crucially, `EddTelemetrySampler.trackDeliveryPreds` is `false` on all four adapters so ADTNM never injects hidden predictability routing into non-PRoPHET substrates:

| Profile | Intent ARI & Knobs (`L`, `ing`, `bp`, `Δ`) | `ManagedSprayAndWait` (`L_crit = 6` always) | `ManagedProphetV2` (Native `P(a,b)`) | `ManagedMaxProp` & `ManagedEpidemic` |
|---|---|---|---|---|
| **`P0`** | `SAFE_EMERGENCY_HOLD` (`1`, `CRIT_ONLY`, `true`, `0.05`) | Halts non-direct bulk relays; rejects bulk ingress when `critQ>=0.40`, `Q>0.92`, or `SoC<0.20` | Halts non-direct bulk relays; critical alerts keep `peerPred >= myPred` | Halts non-direct bulk relays; critical alerts keep native ordering |
| **`P1`** | `SAFE_THROTTLE_STRICT` (`2`, `THROTTLE`, `true`, `0.08`) | Caps bulk spray quota `L_bulk = 2`; blocks peer if `peerSoc<0.20`, `peerQ>=0.85`, or `peerQ >= myQ+0.08` (when `peerQ>=0.72`) | Requires `peerPred >= max(myPred+0.125, 0.12)` + peer energy/queue/gradient gate | Requires bulk `hopCount < 2` for non-direct relays + peer energy/queue/gradient gate |
| **`P2`** | `BALANCED_CONSERVATIVE` (`4`, `ACCEPT_ALL`, `true`, `0.10`) | Cuts bulk spray quota `6 -> 4`; blocks `peerSoc<0.20`, `peerQ>=0.94`, and `Δ=0.10` gradient (at `peerQ>=0.72`) | Keeps `peerPred >= myPred`; applies `peerSoc<0.20`, `peerQ>=0.94`, and `Δ=0.10` gate | Keeps native MaxProp/Epidemic forwarding + peer energy/queue/gradient gate |
| **`P3/P4`** | `BALANCED_AGILE` / `STANDARD` (`6`, `ACCEPT_ALL`, `true/false`, `0.12/0.15`) | Native `L_bulk = 6`; `P3` enables `Δ=0.12` + hard peer block; `P4` disables backpressure (`M0_STATIC`) | Native PRoPHETv2 forwarding (`P3` adds peer block; `M0_STATIC` uses `TIER1` open) | Native forwarding (`P3` adds peer block; `M0_STATIC` uses `TIER1` open) |
| **`P5`** | `EXPLORE_AGILE_SPRAY` (`8`, `ACCEPT_ALL`, `true`, `0.15`) | Expands bulk quota to `L_bulk = 8` on sparse long contacts | Same as `P3` with `Δ=0.15` | Same as `P3` with `Δ=0.15` |

---

## 4. Exact Energy Conservation (`Option E1`) & Mutually Exclusive Fate Partitioning

1. **Option E1 Physical Energy Balance (`EnergyModel.java` + `ActiveRouter.getEnergyModel()`):** Every `16 B` contact beacon (`57.6 uJ` at `0.90 W / 250 kB/s`) and `k * 4 B` ACK vector reduces battery energy physically via `reduceControlEnergy()` and is accumulated into `ctrlTxEnergySpent`. Across all `1,862` runs:
   $$|(\text{scan} + \text{discovery} + \text{dataTx} + \text{ctrlTx}) - (E_{\text{init}} - E_{\text{end}})| \le 0.000100\text{ J}$$
2. **Mutually Exclusive 6-Way Fate Conservation (`DtnmaMetricsReport.java`):** Every created critical or bulk message ends in **exactly one** terminal category:
   $$\text{Attempted} = \text{Delivered} + \text{SourceRejected} + \text{BufferEvicted} + \text{TTLExpired} + \text{InBufferAtEnd} + \text{OtherRemoved}$$
   Protection (`Level 2` Static) drives `BufferEvicted -> 0.0`, while survival (`Level 3` `M2-Mob`) cuts battery exhaustion so alerts move out of `InBufferAtEnd` into `Delivered`.
