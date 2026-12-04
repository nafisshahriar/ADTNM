# Chapter 4a: Mechanisms 01–06 — Telemetry, Beacons, Buffers & Profiles

> **Series:** Part 1 of 4 (`04a`–`04d`). Covers Layer 2/3 foundations: Agent–Adapter split, `15` EDD telemetry indicators, `16 B` quantized contact beacons, `5`-tier buffer eviction & critical eviction locks, incoming byte-budget reservation, and `P0–P7` management profiles.

---

## Mechanism 01: Autonomic Agent & Substrate-Adapter Split

### 1. Purpose & Problem Solved
Decouples *management semantics* (`DtnmaAgent`) from *protocol-specific bundle forwarding* (`Managed*Router`). A single bug fix, policy rule update, or reporting enhancement applies instantaneously across Spray-and-Wait, PRoPHETv2, MaxProp, and Epidemic without duplicating safety or energy code inside four routing classes.

### 2. Design & Execution Lifecycle
- **Per-Host Ownership:** Every managed router instance owns one private `DtnmaAgent` (`DtnmaAgent.java`, `1,046` non-comment LOC) paired with an `EddTelemetrySampler` (`365` LOC) and `DtnmaSafetyShield` (`211` LOC).
- **Zero Duplicate Routing Tables:** Inside all four `Managed*Router` adapters, `eddSampler.setTrackDeliveryPreds(false)` disables ADTNM's internal PRoPHET table so Layer 2 never builds covert routing heuristics behind Layer 1's back.
- **Tick Execution (`DtnmaAgent.evaluate()`):** Synchronized at `1.0 s` intervals (`EVAL_INTERVAL = 1.0`). Evaluates either `M2_MOBILITY_AWARE` closed-form rules, `M2_AUTONOMIC_SRL` priority-scanned text rules, or `M1_REMOTE_ONLY` overlay tracking, then enforces the `S1–S4` Safety Shield bitmask and updates `DtnmaAuditReport` metrics.

### 3. Code Anchors & Verification
- [`src/routing/DtnmaAgent.java`](../../../src/routing/DtnmaAgent.java) | [`src/routing/DtnmaManagedRouter.java`](../../../src/routing/DtnmaManagedRouter.java)
- Unit tests: `Test8`, `Test13`, `Test26` in [`tests/DtnmaUnitTests.java`](../../../tests/DtnmaUnitTests.java).

---

## Mechanism 02: Strongly-Typed `15`-Feature EDD Telemetry Vector

### 1. Purpose & Problem Solved
Standard reactive routers see only instantaneous buffer occupancy. [`EddTelemetrySampler.java`](../../../src/routing/EddTelemetrySampler.java) samples and EWMA-smooths **15 standardized Externally Defined Data (`EDD`)** indicators across buffer, energy, neighbor, and contact-lifecycle subsystems (`0.5 s` minimum stride).

### 2. Complete `15`-EDD Catalog & Exact Equations

| # | EDD Constant (`EddTelemetrySampler`) | Meaning & Exact Computation |
|---|---|---|
| 1 | `EDD_QUEUE_RATIO` ($Q$) | Instantaneous buffer fill ratio: `(B_max - B_free) / B_max` in `[0, 1]`. |
| 2 | `EDD_CRIT_QUEUE_RATIO` ($Q_{\text{crit}}$) | Cached $O(1)$ occupancy of un-ACKed `CRITICAL_` / `CTRL_` bytes over `B_max` (`getCachedCriticalOccupancyRatio()`). |
| 3 | `EDD_QUEUE_DRIFT` ($\dot{Q}$) | EWMA queue velocity (`ALPHA_DRIFT = 0.30`): `(Q_t - Q_{t-dt}) / dt` clamped to `[-0.25, +0.25] s^-1`. |
| 4 | `EDD_NODE_DENSITY` | Distinct peer count seen over active links plus `5`-min (`300 s`) sliding encounter window. |
| 5 | `EDD_ACTIVE_CONNECTIONS` | Live up-link count (`host.getConnections().size()`). |
| 6 | `EDD_NODE_SPEED` ($v$) | EWMA universal kinematic speed (`ALPHA_SPEED = 0.25`) from 2D location deltas. |
| 7 | `EDD_ENERGY_SOC` ($\text{SoC}$) | Normalized battery reserve `E_curr / E_init` in `[0, 1]`. |
| 8 | `EDD_ENERGY_DRAIN` ($\dot{E}$) | EWMA non-negative discharge rate (`ALPHA_DRAIN = 0.20`) in `SoC/s`. |
| 9 | `EDD_NEIGHBOR_MIN_QUEUE` | Lowest advertised queue occupancy across connected managed peers (from `16 B` beacons). |
| 10 | `EDD_NEIGHBOR_QUEUE_GRAD` | Local queue minus `EDD_NEIGHBOR_MIN_QUEUE`. |
| 11 | `EDD_DEST_PROB` | Peer/destination encounter predictability (used only by standalone `DtnmaRouter`; disabled in `Managed*` adapters). |
| 12 | `EDD_ENCOUNTER_RATE` | EWMA sliding encounter arrival rate (`contacts/min` over `300 s` window, `ALPHA_MOBILITY = 0.30`). |
| 13 | `EDD_CONTACT_DURATION_MEAN` | EWMA completed link duration (`max(0.5 s, t_down - t_up)`, default `20.0 s` cold-start). |
| 14 | `EDD_INTER_CONTACT_TIME` (`ictEff`) | $\max(\text{ICT}_{\text{EWMA}}, t_{\text{now}} - t_{\text{last}})$ while disconnected (default `60.0 s` cold-start). |
| 15 | `EDD_ENERGY_TTD_RATIO` | $\text{clamp}\big((\text{SoC}/\dot{E}) / H_{\text{rem}},\ 0,\ 2\big)$, where $H_{\text{rem}} = \text{mobHorizonSec}$ if $>0$, else $\max(600, t_{\text{end}}-t)$. |

![Closed-Loop Control Pipeline (15 EDDs to Profile)](../figures/svg/fig04_edd_to_profile_pipeline.svg)

---

## Mechanism 03: Quantized `16 B` Contact Beacons & Density-Adaptive Refresh

### 1. Purpose & Problem Solved
In real DTNs, a node cannot peek directly into a neighbor's private Java memory fields. Whenever two managed nodes establish a radio connection, [`DtnmaContactBeacon.java`](../../../src/routing/DtnmaContactBeacon.java) serializes only compact local health into an explicit `16`-byte control beacon.

### 2. Wire Layout (`16` Bytes Exact)
- `hostId` (`2 B` uint16) + `timestamp` (`4 B` uint32) + `queueRatio` (`2 B` quantized `q_u16`) + `queueDrift` (`2 B` int16) + `energySoc` (`2 B` uint16) + `nodeSpeed` (`2 B` uint16) + `mobilityClass` (`1 B` `0=ped, 1=veh, 2=tram`) + `activeDegree` (`1 B`) = **`16 B` (`WIRE_BYTES = 16`)**.
- **Overhead Accounting & Physical TX Debit:** Emitted at contact open (rate-guarded `>= 1.0 s` per peer) and refreshed at density-adaptive intervals (`5.0 s * (1.0 + 0.1 * max(0, deg - 2))` up to `20.0 s` when `densityAdaptiveBeacons = true`). Each emission debits real simulator radio energy (`16 B / (250 kB/s) * P_tx = 57.6 uJ` at `0.90 W`) via `EnergyModel.reduceControlEnergy()`.

---

## Mechanism 04: `5`-Tier Buffer Eviction & Critical Eviction Lock

### 1. Purpose & Problem Solved
Stock DTN FIFO or drop-oldest eviction deletes un-ACKed `CRITICAL_FAULT_` messages whenever large `BULK_` bursts arrive. ADTNM enforces both `4`-tier forwarding ordering and a `5`-tier critical-safe eviction hierarchy (`DtnmaAgent.selectNextMessageToRemove()`).

### 2. Exact Priority & Eviction Rules (`Figure 05`)
- **Forwarding (`4` Tiers via `DtnmaRouter.sortCriticalFirst()`):**
  `Bucket 0`: `CRIT_/CTRL_` ($L > 1$) -> `Bucket 1`: `CRIT_/CTRL_` ($L \le 1$) -> `Bucket 2`: `BULK_` ($L > 1$) -> `Bucket 3`: `BULK_` ($L \le 1$).
- **Eviction Hierarchy (`DtnmaAgent.selectNextMessageToRemove()`):**
  1. Redundant replicas of **already ACK-confirmed** critical/bulk messages (`isAcked(m)`) are always evicted first (`critical_buffer_dropped_acked`).
  2. Un-ACKed `BULK_` bundles (selected via tie-breaker comparator such as `MaxPropComparator` or oldest arrival).
  3. **Critical Eviction Lock:** Whenever `enablePriorityProtection == true`, un-ACKed live `CRITICAL_FAULT_` bundles are skipped (`unique_critical_lost == 0.0` across all `684` managed `3x3` runs).
  4. Only if an entire buffer holds un-ACKed live criticals and safety lock is disabled would the oldest critical be eligible (`Test7` verifies full-buffer overshoot prevention).

![4-Tier Forwarding & Eviction Hierarchy](../figures/svg/fig05_priority_queue_and_eviction.svg)

---

## Mechanism 05: Incoming Byte-Budget Reservation Guard

### 1. Purpose & Problem Solved
Fixes a subtle concurrency leak in The ONE where multiple simultaneous incoming transfers check `getFreeBufferSize()` concurrently and collectively overflow physical buffer memory (`max_buffer_occupancy > 1.0`).

### 2. Exact Computation (`DtnmaRouter.computeReservedIncomingBytes`)
Before accepting any new created or incoming message (`prepareRoomForNewMessage()`, `canAcceptIncomingMessage()`), ADTNM sums remaining un-received bytes across all active incoming connections (`receiving`) plus in-flight local creations, adding `reservedBytes` to `msg.getSize()`. If `needed > B_max` and critical reclamation cannot free bulk/ACKed space, bulk creation or transfer is rejected cleanly (`max_buffer_occupancy <= 1.0000` verified in `Test7`).

---

## Mechanism 06: Eight Discrete Management Intent Profiles (`P0–P7`)

### 1. Purpose & Problem Solved
Maps continuous multi-dimensional congestion and energy conditions onto an `8`-element discrete catalog ([`DtnmaPolicyProfile.java`](../../../src/routing/DtnmaPolicyProfile.java)), enabling $O(8)$ bitmask safety verification and concise human-readable `ARI` logs.

### 2. Profile Catalog (`NUM_ACTIONS = 8`)

| Index | Constant ARI & Name | Bulk Spray `L` | Backpressure `Δ` (`bp`) | Focus Min / Margin | Ingress Mode |
|---|---|---:|---:|---|---|
| **`P0`** | `ARI://DTNMA/ACT/SAFE_EMERGENCY_HOLD` (`SAFE_EMERGENCY_HOLD`) | `1` | `0.05` (`true`) | `0.60 / 0.35` | `2` (`CRITICAL_ONLY`) |
| **`P1`** | `ARI://DTNMA/ACT/SAFE_THROTTLE_STRICT` (`SAFE_THROTTLE_STRICT`) | `2` | `0.08` (`true`) | `0.55 / 0.30` | `1` (`THROTTLE_BULK`) |
| **`P2`** | `ARI://DTNMA/ACT/BALANCED_CONSERVATIVE` (`BALANCED_CONSERVATIVE`) | `4` | `0.10` (`true`) | `0.50 / 0.28` | `0` (`ACCEPT_ALL`) |
| **`P3`** | `ARI://DTNMA/ACT/BALANCED_AGILE_FOCUS` (`BALANCED_AGILE_FOCUS`) | `6` | `0.12` (`true`) | `0.45 / 0.25` | `0` (`ACCEPT_ALL`) |
| **`P4`** | `ARI://DTNMA/ACT/STANDARD_SPRAY_FOCUS` (`STANDARD_SPRAY_FOCUS`) | `6` | `0.15` (`false`) | `0.45 / 0.25` | `0` (`ACCEPT_ALL`) |
| **`P5`** | `ARI://DTNMA/ACT/EXPLORE_AGILE_SPRAY` (`EXPLORE_AGILE_SPRAY`) | `8` | `0.15` (`true`) | `0.40 / 0.20` | `0` (`ACCEPT_ALL`) |
| **`P6`** | `ARI://DTNMA/ACT/HIGH_SPRAY_BACKPRESSURE` | `10` | `0.15` (`true`) | `0.45 / 0.25` | `0` (`ACCEPT_ALL`) |
| **`P7`** | `ARI://DTNMA/ACT/HIGH_SPRAY_OPEN` | `12` | `0.30` (`false`) | `0.40 / 0.20` | `0` (`ACCEPT_ALL`) |

Note: `P6` and `P7` are defined in the action table for completeness and unit-tested against Shield `S3`, but `M2-Mob` never proposes `P6` or `P7` in `suite24h`.
