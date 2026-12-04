# ADTNM Architecture, Management Policy, and Causal Mechanism Specification (24-Hour Campaign Baseline)

> **Document Purpose:** Technical reference specifying what has been engineered in **ADTNM (Autonomic Delay-Tolerant Network Management)**, how the management layer interacts with existing DTN forwarding substrates, how the 24-hour experimental campaign establishes its results, and where current boundaries and open mechanism-isolation gaps lie.
>
> **Core Architectural Framing:**
> **ADTNM preserves the native forwarding logic of existing DTN substrates while introducing an external management layer that governs their resource consumption and forwarding permissions.**

---

## 1. Central Systems Contribution & Scope Discipline

Rather than introducing yet another specialized DTN routing protocol, this work frames a **systems contribution**: decoupling distributed resource and traffic management from forwarding algorithm logic.

| Technical Contribution Element | What It Establishes |
|---|---|
| **Management architecture** | Separates distributed autonomic management (`DtnmaAgent`, `DtnmaManagedRouter`) from native DTN forwarding logic across heterogeneous substrates via thin composition adapters. |
| **Mobility-aware policy (`M2-Mob`)** | Maps local queue, battery, and contact observations onto eight discrete operating profiles (`P0`–`P7`) expressing common management intents with substrate-specific actuation. |
| **Safety and coordination mechanisms** | Protects critical traffic and curbs wasteful bulk forwarding through deterministic local safety invariants (`DtnmaSafetyShield`), critical eviction locks, 4-byte delayed ACK pruning, and 16-byte contact beacons. |
| **Cross-substrate & SOTA evaluation** | Quantifies static-integration gains vs. adaptive policy gains, storage-lifetime interactions ($3 \times 3$ Buffer $\times$ TTL), five-axis resource overhead, scalability (`N = 60..500`), Kalman-filtered congestion baselines (`KFCong`), and honest failure boundaries over an extended 24-hour urban VDTN deployment. |

### Explicitly Excluded Scope
- **No online machine learning, bandits, or neural controllers** (evaluation focuses purely on deterministic closed-form coordination, declarative rules, and safety invariants).
- **Unified Urban VDTN Principal Evaluation:** The principal evaluation is the unified 24-hour Helsinki Urban VDTN campaign (`suite24h`), strictly separated from earlier 12-hour exploratory/mobility campaigns that used different battery budgets (`2,650–3,650 J`), a different energy lookahead (`mobHorizonSec = 0.0`, i.e., remaining simulation time), legacy `DtnmaRouter` plumbing, and Manager downlink control waves. The two campaigns are **never pooled**.

### Standards Positioning & Bounded Modeling Disclaimers
1. **RFC Positioning (Inspired By, Not Wire-Format Identical):** ADTNM's naming and structure (`DtnmaAgent`, `EddTelemetrySampler`, `StateBasedRule`, ARI identifiers, safety masking) are **conceptually inspired by RFC 9675 (DTNMA) and RFC 7575 (Autonomic Networking)**. This work does **not** claim formal RFC 9675 CBOR wire-format interoperability, ADM schema validation, or cross-vendor management protocol conformance.
2. **Bounded Safety Scope (Protection $\neq$ End-to-End Delivery Guarantee):** Critical eviction locks and emergency buffer reclamation prevent local buffer-eviction drops of buffered critical alerts (`0.0` unique critical buffer evictions across all managed `suite24h` runs). They do **not** guarantee end-to-end delivery: critical bundles can still expire via TTL or remain stranded inside battery-depleted nodes (`InBufferAtEnd`).
3. **Simulation Modeling Scope (Energy & CPU Accounting):** Physical radio energy debits for 16-byte beacons and 4-byte ACKs in `EnergyModel.java` provide **exact simulator energy conservation** (`scan + discovery + dataTx + ctrlTx == E_init - E_end` within $\le 10^{-4}\text{ J}$), **not** hardware power validation on physical IoT/V2X radios. Similarly, microsecond-scale CPU timings measure JVM execution cost on the simulation host rather than guaranteed WCET on an embedded microcontroller.

---

## 2. Three-Layer System Architecture

ADTNM cleanly separates forwarding, management, and policy into three layers connected through the [`DtnmaManagedRouter`](file:///n:/R&D/cog/ADTNM/src/routing/DtnmaManagedRouter.java) composition contract:

```text
+-----------------------------------------------------------------------------+
|  Layer 3: M2-Mob Policy (1 Hz closed-form evaluation in DtnmaAgent)         |
|  Local inputs: (q, critQ, dq, SoC, density, encRate, durMean, ictEff, TTD)  |
|  Outputs: Proposed common management intent profile P0..P7                  |
+--------------------------------------+--------------------------------------+
                                       | proposed profile index
                                       v
+-----------------------------------------------------------------------------+
|  Layer 2: ADTNM Framework (DtnmaAgent + DtnmaSafetyShield + Beacons/ACKs)   |
|  * Hard Safety Shield (S1-S4): computes admissible mask A_safe(s_t); P0 safe|
|  * Peer Control Plane: 16-B DtnmaContactBeacon + 4-B/ID Delayed ACK Pruning |
|  * Local Buffer Plane: Critical Eviction Lock + Critical-First Scheduling   |
+--------------------------------------+--------------------------------------+
                                       | substrate-specific actuation
                                       v
+-----------------------------------------------------------------------------+
|  Layer 1: Thin Protocol Adapters (Preserve Native Routing Algorithms)       |
|  ManagedSprayAndWait | ManagedProphetV2 | ManagedMaxProp | ManagedEpidemic  |
+-----------------------------------------------------------------------------+
```

### Layer 1: Thin Protocol Adapters (What Each Preserves vs. What ADTNM Governs)
Each adapter extends its unmodified stock ONE router subclass and owns a per-host [`DtnmaAgent`](file:///n:/R&D/cog/ADTNM/src/routing/DtnmaAgent.java). Inside [`EddTelemetrySampler`](file:///n:/R&D/cog/ADTNM/src/routing/EddTelemetrySampler.java), ADTNM's internal PRoPHET table (`trackDeliveryPreds`) is **disabled (`false`)** for all four adapters so the management layer never duplicates routing tables or injects hidden routing heuristics.

| Adapter Class | Preserved Native Forwarding Principle | What ADTNM Deliberately Governs |
|---|---|---|
| [`ManagedSprayAndWaitRouter`](file:///n:/R&D/cog/ADTNM/src/routing/ManagedSprayAndWaitRouter.java) | Binary Spray-and-Wait copy splitting (`binaryMode = true`, `nrofCopies = 6`, direct Wait-phase delivery). Enforces strict copy-quota parity for critical alerts ($L_{\text{crit}} = 6$). | Bulk copy quota $L_{\text{bulk}} \in \{1, 2, 4, 6, 8\}$, ingress admission, peer bulk forwarding backpressure, critical eviction lock, critical-first transfer priority, ACK pruning. |
| [`ManagedProphetV2Router`](file:///n:/R&D/cog/ADTNM/src/routing/ManagedProphetV2Router.java) | Native PRoPHETv2 encounter, transitive, and aging predictability updates (`secondsInTimeUnit = 30`), requiring `peerPred >= myPred` and sorting transfers by highest peer predictability. | Critical eviction lock, critical-first partitioning ahead of bulk tuples, ACK pruning, peer queue/energy gating, and stricter predictability margins under `THROTTLE_BULK`. |
| [`ManagedMaxPropRouter`](file:///n:/R&D/cog/ADTNM/src/routing/ManagedMaxPropRouter.java) | Native MaxProp Dijkstra path-cost computation, `hopCount < threshold` head-start ordering, `sentMessages` tracking, and `MaxPropComparator` eviction ordering among bulk messages. | Critical eviction lock, critical-first transfer priority, ACK pruning, peer queue/energy gating, and bulk hop-count capping under `THROTTLE_BULK`. |
| [`ManagedEpidemicRouter`](file:///n:/R&D/cog/ADTNM/src/routing/ManagedEpidemicRouter.java) | Native unrestricted peer dissemination under nominal conditions. | Critical eviction lock, critical-first transfer priority, ACK pruning, peer queue/energy gating, and bulk hop-count capping / halt under stress. |

### Layer 2: ADTNM Framework Mechanisms
1. **Local Telemetry Sampling ([`EddTelemetrySampler`](file:///n:/R&D/cog/ADTNM/src/routing/EddTelemetrySampler.java)):** Samples queue ratio ($q$), cached $O(1)$ critical occupancy ($q_{\text{crit}}$), EWMA queue drift ($\Delta q$), normalized battery state of charge ($\text{SoC} = E_{\text{curr}} / E_{\text{init}}$), 5-minute neighbor density, encounter rate, mean contact duration ($\text{durMean}$), effective inter-contact time ($\text{ictEff}$), and energy time-to-depletion ratio ($\text{TTD ratio}$).
2. **16-Byte Contact Beacons ([`DtnmaContactBeacon`](file:///n:/R&D/cog/ADTNM/src/routing/DtnmaContactBeacon.java)):** Quantized 16-byte payload (`hostId [2B]`, `timestamp [4B]`, `qRatio [2B]`, `qDrift [2B]`, `energySoc [2B]`, `speed [2B]`, `mobilityClass [1B]`, `activeDegree [1B]`) exchanged between managed peers on contact setup (rate-guarded $\ge 1.0\text{ s}$) and refreshed over active links using density-adaptive intervals (`5.0 s` base).
3. **4-Byte Delayed Delivery Receipts (ACK Pruning):** Bounded LRU cache (`ackCacheSize = 512` IDs; `ackMaxPerContact = 32` IDs $\times 4\text{ B} = 128\text{ B max/contact}$). When a peer learns a message ID has already reached its destination, buffered local copies are pruned immediately (`deleteManagedMessage(id, false)`) and future duplicates are rejected as `DENIED_OLD`.
4. **Static Buffer & Transfer Protection (`enablePriorityProtection = true`):**
   - *Emergency Creation Reclamation:* `prepareRoomForNewMessage()` reclaims ACKed or bulk space if a node is full when originating a local critical alert.
   - *Critical Eviction Lock:* `selectNextMessageToRemove()` evicts ACKed copies first, then bulk messages (FIFO or `MaxPropComparator`), skipping un-ACKed critical messages whenever safety lock is active.
   - *Critical-First Transfer Ordering:* Critical bundles are always evaluated and scheduled ahead of bulk bundles on ready connections.
5. **Hard Deterministic Safety Shield ([`DtnmaSafetyShield`](file:///n:/R&D/cog/ADTNM/src/routing/DtnmaSafetyShield.java)):** Computes admissible profile bitmask $A_{\text{safe}}(s_t)$ at 1 Hz:
   - `S1` (Buffer & Surge): If $q_{\text{crit}} \ge 0.50$ or ($q \ge 0.94 \land \Delta q \ge 0.015$), restrict to `{P0}` only. If $q_{\text{crit}} \ge 0.35$ or ($q \ge 0.82 \land \Delta q > 0.015$), restrict to `{P0, P1, P2}`.
   - `S2` (Energy Survival Failsafe): If $\text{SoC} < 0.20$, restrict to `{P0, P1}`.
   - `S3` (Dense Storm Guard): If $q \ge 0.78 \land \text{density} \ge 5.0$, forbid `{P6, P7}`.
   - `S4` (Declarative Rules): Enforce any triggered `Priority >= 100` rule bounds.
   - **Liveness Guarantee:** `P0` (`SAFE_EMERGENCY_HOLD`) is unconditionally admissible.

### Layer 3: Common Management Intents (`P0`–`P7`) & Substrate-Specific Actuation Mapping
The eight profiles in [`DtnmaPolicyProfile.java`](file:///n:/R&D/cog/ADTNM/src/routing/DtnmaPolicyProfile.java) define **common management intents**, NOT identical protocol actions. Each adapter translates the selected profile's fields (`sprayQuota` $L$, `ingressMode`, `backpressureEnabled`, `backpressureDelta` $\Delta$) into substrate-native controls inside [`DtnmaAgent.allowNonDirectBulkForward()`](file:///n:/R&D/cog/ADTNM/src/routing/DtnmaAgent.java) and each adapter's queue/transfer hooks:

| Profile | Intent Name | Core Parameters (`L`, `ing`, `bp`, $\Delta$) | Actuation in `ManagedSprayAndWait` | Actuation in `ManagedProphetV2` | Actuation in `ManagedMaxProp` & `ManagedEpidemic` |
|---|---|---|---|---|---|
| **`P0`** | `SAFE_EMERGENCY_HOLD` | `L=1`, `CRITICAL_ONLY (2)`, `bp=true`, `Δ=0.05` | Halts non-direct bulk relays (`quota <= 1` and `critOnly`); rejects bulk ingress if `critQ >= 0.40`, `occ > 0.92`, or `SoC < 0.20`. | Halts all non-direct bulk forwarding (`critOnly`); critical messages still use `peerPred >= myPred`. Same ingress filter. | Halts all non-direct bulk forwarding (`critOnly`); critical messages keep native ordering. Same ingress filter. |
| **`P1`** | `SAFE_THROTTLE_STRICT` | `L=2`, `THROTTLE_BULK (1)`, `bp=true`, `Δ=0.08` | Caps bulk copies to $L=2$; blocks peer if `peerSoc < 0.20`, `peerQ >= 0.85`, or `peerQ >= 0.72` & `peerQ >= myQ + 0.08`; rejects strict stale bulk ingress. | Keeps `peerPred >= myPred` **plus** requires `peerPred >= myPred + 0.125` (`max(0.05, 0.25/L)`) and `peerPred >= 0.12`; blocks `peerQ >= 0.85`, `peerSoc < 0.20`, or `peerQ >= myQ + 0.08` (at `peerQ >= 0.72`). | Requires `m.getHopCount() < 2` for non-direct bulk relays; blocks `peerQ >= 0.85`, `peerSoc < 0.20`, or `peerQ >= myQ + 0.08` (at `peerQ >= 0.72`). |
| **`P2`** | `BALANCED_CONSERVATIVE` | `L=4`, `ACCEPT_ALL (0)`, `bp=true`, `Δ=0.10` | Cuts bulk Spray copies from `6` to `4`; blocks peer if `peerSoc < 0.20`, `peerQ >= 0.94`, or (`peerQ >= 0.72` & `peerQ >= myQ + 0.10`). | Preserves native `peerPred >= myPred`; applies hard peer energy/queue block (`peerSoc < 0.20` or `peerQ >= 0.94`) & `Δ=0.10` backpressure. | Preserves native forwarding (MaxProp threshold/Dijkstra or Epidemic); applies hard peer energy/queue block (`peerSoc < 0.20` or `peerQ >= 0.94`) & `Δ=0.10` backpressure. |
| **`P3` / `P4`** | `BALANCED_AGILE` / `STANDARD_SPRAY` | `L=6`, `ACCEPT_ALL (0)`, `bp=true/false`, `Δ=0.12/0.15` | Native bulk copy quota `L=6`; `P3` enables `Δ=0.12` + hard peer block; `P4` disables backpressure (`M0_STATIC`). | Native predictability forwarding; `P3` enables `Δ=0.12` + hard peer block. (`M0_STATIC` uses `TIER1` with no bulk gating). | Native MaxProp/Epidemic forwarding; `P3` enables `Δ=0.12` + hard peer block. (`M0_STATIC` uses `TIER1` with no bulk gating). |
| **`P5`** | `EXPLORE_AGILE_SPRAY` | `L=8`, `ACCEPT_ALL (0)`, `bp=true`, `Δ=0.15` | Expands bulk copies to `L=8` (clamped on transfer/receive via `agent.getEffectiveBulkSprayQuota`) under sparse long contacts. | Same as `P3` with slightly looser backpressure `Δ=0.15`. | Same as `P3` with slightly looser backpressure `Δ=0.15`. |
| **`P6`–`P7`** | `HIGH_SPRAY_*` | `L=10..12`, `ACCEPT_ALL (0)` | Defined in profile table; never proposed by `M2-Mob` and masked by Storm Guard `S3` under load. | Not proposed by `M2-Mob`. | Not proposed by `M2-Mob`. |

---

## 3. Unified 24-Hour Experimental Design & Integrity Guarantees

### Scenario & Physics Configuration (`suite24h`)
- **Topology & Duration:** Helsinki map (`4500 × 3400 m`), `86,400 s` (24 hours), `0.5 s` tick, `1,000 s` warmup, **19 matched prime mobility seeds** (`8101..8269`).
- **Node Fleet (`N = 126` Center):** `120` field nodes (`40` pedestrians `0.5–1.5 m/s`, `40` cars `2.7–13.9 m/s`, `34` vehicles `2.5–11.5 m/s`, `6` trams `7–10 m/s` with `3×` buffers and `10M/1000m` secondary interface) + `6` wall-powered stationary/slow manager sinks (`mgr`, excluded from field survival/energy denominators). All Stock and Managed runs use `SprayAndWaitRouter.nrofCopies = 6`, `binaryMode = true`.
- **24-Hour Energy Budget:** `initialEnergy = 5,300–7,300 J`, `scanEnergy = 0.05 J/s` (`4,320 J` 24-h scan floor), `scanResponseEnergy = 0.02 J`, `transmitEnergy = 0.90 J/s` (`250 kB/s` BT link $\rightarrow 3.6\text{ \mu J/byte}$). Purely distributed local management (**zero Manager downlink waves**).
- **Non-Stationary Traffic & Shocks:** Baseline bulk (`400–700 KB / 14–20 s`), routine uplink (`32–64 KB / 30–45 s`), uplink critical faults (`16–32 KB / 90–140 s`, `755.0` alerts/run), plus three overload events: **Event A** (`7,200–7,800 s`, `500–900 KB / 1–2 s`), **Event B** (`21,600–25,200 s`, `500–900 KB / 2–3 s`), **Event C** (`43,200–54,000 s`, `500–800 KB / 5–8 s`).

### Mutually Exclusive Message-Fate Accounting & Campaign Status
Every unique created message is partitioned into strictly disjoint terminal fates in [`DtnmaMetricsReport.java`](file:///n:/R&D/cog/ADTNM/src/report/DtnmaMetricsReport.java):
$$\text{Attempted} = \text{Delivered} + \text{SourceRejected} + \text{BufferEvicted} + \text{TTLExpired} + \text{InBufferAtEnd} + \text{OtherRemoved}$$

- **Current Completion Status (`suite24h`):** **`1,862 / 1,862` runs complete (`100%`)**, **`0` fate-conservation errors (`crit_fate_err == 0.0`, `bulk_fate_err == 0.0`), `0` energy-conservation errors ($\max|\Delta E| = 0.000100\text{ J}$), `0` primary KPI NaNs**:
  - **Slice 1 (`1,368/1,368` complete):** `3 × 3` Buffer (`5M/10M/20M` field; `15M/30M/60M` tram) $\times$ TTL (`120/300/720 min`) $\times$ 4 Stock/Managed pairs $\times$ 19 seeds (`N=126`).
  - **Slice 2 (`152/152` complete):** Control ladder & policy variants (`M0_STATIC` across all 4 substrates + `SRL`, `EnergyOnly`, `BufferOnly`, `ReplicaOnly` on SnW) at center `(10M/30M, 300m, N=126)` $\times$ 19 seeds.
  - **Slice 2b (`76/76` complete):** 4-arm targeted leave-one-out mechanism ablations (`NoShortContactCap`, `NoDenseClusterCap`, `NoPeerBackpressure`, `NoEnergyFloor`) on SnW at center `(10M/30M, 300m, N=126)` $\times$ 19 seeds.
  - **Slice 3 (`228/228` complete):** Scalability at `(10M/30M, 300m)` for SnW (`Stock`, `Static`, `SRL`, `M2-Mob`): `N=60` (`76/76`), `N=126` (from Slices 1–2), `N=250` (`76/76`), `N=500` (`76/76`).
  - **Slice 5 (`38/38` complete):** Kalman-filtered local congestion & utility baseline (`KFCongSnWRouter`, `KFCongProphetV2Router`, single-class without priority isolation or beacons) at center `(10M/30M, 300m, N=126)` $\times$ 19 seeds.
- **Predeclared Statistical Protocol (`CLAIMS_LEDGER.md`):** **`202` predeclared two-sided paired tests** with Holm–Bonferroni correction inside seven families (`F1 [16]`, `F1b [24]`, `F2 [96]`, `F3 [12]`, `F3b [12]`, `F4 [36]`, `F5 [6]`). All primary delivery ratios use `attempted` as common denominator (`755` critical, `11,788` bulk) so creation-stage source rejections are never obscured.

---

## 4. Controlled Three-Level Architectural & Policy Decomposition

We organize the primary causal narrative as a **controlled architectural and policy decomposition** across three configuration levels:

- **Level 1 — Stock Forwarding:** Unmodified stock router baseline.
- **Level 2 — Static ADTNM Integration (`M0_STATIC`, `TIER1_PROTECTION_ONLY`):** Critical eviction lock, emergency reclamation, critical-first transfer scheduling, and 4-byte delayed ACK pruning active; *zero* dynamic profile switching or peer backpressure.
- **Level 3 — Adaptive ADTNM (`M2-Mob`, `TIER3_FULL_WITH_REPLICA_CAPS`):** Adds 1 Hz mobility-aware profile selection (`P0`–`P5`), Safety Shield invariants (`S1`–`S4`), and beacon-assisted peer bulk backpressure.

### Center Operating Point Results (`N = 126`, `B = 10M/30M`, `TTL = 300 min`, `n = 19`)

| Substrate | Level | Field Alive (`/120`) | Critical Delivery (`%`) | Bulk Delivery (`%`) | Uniq Crit Evicted | Uniq Crit `InBufAtEnd` | Overhead (`copies-tx / deliv`) |
|---|---|---:|---:|---:|---:|---:|---:|
| **SprayAndWait** | Stock | `51.95` | `76.35%` | `72.92%` | `96.1` (all-tier lost `117.3`) | `70.4` | `6.3` |
| | Static (`Static − Stock`) | `51.95` (`+0.00 ns`) | `91.45%` (`+15.10 pp ***`) | `75.18%` (`+2.26 pp ***`) | `0.0` | `64.4` | `6.0` |
| | **M2-Mob** (`M2 − Static`) | **`106.37`** (`+54.42 ***`) | **`96.92%`** (`+5.47 pp ***`) | **`76.34%`** (`+1.15 pp ***`) | **`0.0`** | **`22.9`** | **`3.6`** |
| **PRoPHETv2** | Stock | `0.05` | `21.86%` | `21.44%` | `249.2` | `277.2` | `66.0` |
| | Static (`Static − Stock`) | `0.16` (`+0.11 ns`) | `49.30%` (`+27.44 pp ***`) | `25.30%` (`+3.86 pp ***`) | `0.0` | `382.6` | `60.5` |
| | **M2-Mob** (`M2 − Static`) | **`24.89`** (`+24.74 ***`) | **`84.35%`** (`+35.05 pp ***`) | **`43.55%`** (`+18.25 pp ***`) | **`0.0`** | **`118.2`** | **`30.6`** |
| **MaxProp** | Stock | `0.00` | `39.10%` | `41.05%` | `249.6` | `169.6` | `36.6` |
| | Static (`Static − Stock`) | `0.00` (`+0.00 ns`) | `42.73%` (`+3.63 pp ***`) | `41.66%` (`+0.61 pp ***`) | `0.0` | `432.3` | `37.0` |
| | **M2-Mob** (`M2 − Static`) | **`0.21`** (`+0.21 ns`) | **`63.37%`** (`+20.64 pp ***`) | `39.48%` (`-2.18 pp ***`) | **`0.0`** | **`276.5`** | **`32.4`** |
| **Epidemic** | Stock | `0.00` | `22.29%` | `17.68%` | `242.5` | `276.9` | `189.2` |
| | Static (`Static − Stock`) | `0.00` (`+0.00 ns`) | `45.24%` (`+22.94 pp ***`) | `22.08%` (`+4.40 pp ***`) | `0.0` | `413.5` | `151.0` |
| | **M2-Mob** (`M2 − Static`) | **`5.74`** (`+5.74 ***`) | **`73.29%`** (`+28.05 pp ***`) | **`31.18%`** (`+9.09 pp ***`) | **`0.0`** | **`201.7`** | **`66.2`** |

*(Significance shown for paired family `F1b` with Holm–Bonferroni adjustment, $m=24$, `***` $p_{\text{Holm}} < 0.001$; `ns` not significant. On SnW Stock, `96.1` unique criticals were evicted in buffer-evicted fate vs `117.3` pooled unique critical loss report metric.)*

### Causal Chain Verified by the Data
1. **Why Stock Fails:** Unmodified stock protocols suffer compounded failure: (i) during congestion shocks, bulk traffic evicts critical alerts; (ii) unthrottled multi-copy bulk transmissions exhaust `5,300–7,300 J` batteries (`57%` dead on SnW; `99.9–100%` dead on PRoPHETv2/MaxProp/Epidemic). Once a node's energy hits `0 J`, `ActiveRouter.update()` halts, stranding buffered alerts in **`InBufferAtEnd`** until hour 24.
2. **What Static Integration Fixes (and Its Limit):** `M0_STATIC` immediately eliminates critical buffer evictions (`0.0` everywhere) and removes stale delivered copies via 4-byte ACKs, raising critical delivery `+3.63` to `+27.44 pp`. **However, Static integration yields zero survival improvement (`+0.00` to `+0.11` nodes, all `ns`)** because forwarding volume is never reduced—leaving `64.4–432.3` critical alerts stranded on dead nodes.
3. **What Adaptive `M2-Mob` Adds:** Adaptive throttling, bulk copy capping, `SoC < 0.20` bulk shedding, and beacon backpressure supply the battery survival gains: on Spray-and-Wait, data-TX energy falls **`-39.1%`** (`1,880 -> 1,145 J/node`), field energy falls `5,942 -> 5,471 J/node`, surviving nodes double (`51.95 -> 106.37`, $g_z = +23.76$), dead-node stranding drops `64.4 -> 22.9`, and critical delivery reaches `96.92%`. Even on PRoPHETv2 and Epidemic, extending mid-run lifetime cuts dead-node stranding by more than half (`382.6 -> 118.2` and `413.5 -> 201.7`), producing `+35.05 pp` and `+28.05 pp` extra critical delivery beyond Static.
4. **Why `M2-Mob` Outperforms Rule-Based `M2-SRL` (`F3`, SnW):** Declarative `rules_vdtn.txt` gates its dense-cluster rule (`VDTN_TRAFFIC_JAM`) on strict low-speed nodes (`EDD_NODE_SPEED < 2.0 m/s`), missing congested moving vehicular traffic and short encounters. Keying directly on contact duration and queue/density lets `M2-Mob` beat `M2-SRL` across all 19 seeds (`+11.21` alive `19/0/0`, `+0.52 pp` CritDel `17/0/2`, `+3.66 pp` BulkDel `19/0/0`, with **lower** switching churn `14.53` vs `20.66/node-h`).

### Comparison Against Kalman-Filter Congestion Control (`F5`, `s5_sota_baseline`, `n = 19`)
Evaluating [`KFCongSnWRouter`](file:///n:/R&D/cog/ADTNM/src/routing/KFCongSnWRouter.java) and [`KFCongProphetV2Router`](file:///n:/R&D/cog/ADTNM/src/routing/KFCongProphetV2Router.java) (1-D scalar Kalman congestion filter + per-contact transfer cap + remaining-TTL/hop marginal utility scheduler/dropper without class-separation or beacons) at the center configuration:

| Substrate | Comparison (`M2-Mob` vs `KFCong`) | Endpoint | `M2-Mob` Mean | `KFCong` Mean | Paired $\Delta \pm 95\%$ CI | Hedges' $g_z$ | W/L/T | $p_{\text{Holm}}$ |
|---|---|---|---|---:|---:|---:|---:|---:|
| **SnW** | `M2-Mob` vs `KFCongSnW` | `field_alive_end` | `106.37` | `58.00` | **`+48.37 ± 1.43`** | `+15.62` | `19/0/0` | `8.35e-23` |
| | | `crit_deliv_pct` | `96.92%` | `77.53%` | **`+19.39 ± 0.90 pp`** | `+9.97` | `19/0/0` | `1.14e-19` |
| | | `bulk_deliv_pct` | `76.34%` | `78.35%` | `-2.01 ± 0.18 pp` | `-5.05` | `0/19/0` | `8.51e-15` |
| **PRoPHETv2** | `M2-Mob` vs `KFCongProphetV2` | `field_alive_end` | `24.89` | `0.58` | **`+24.32 ± 0.90`** | `+12.54` | `19/0/0` | `3.41e-21` |
| | | `crit_deliv_pct` | `84.35%` | `33.63%` | **`+50.72 ± 0.66 pp`** | `+35.42` | `19/0/0` | `4.05e-29` |
| | | `bulk_deliv_pct` | `43.55%` | `37.91%` | **`+5.64 ± 0.26 pp`** | `+10.14` | `19/0/0` | `1.14e-19` |

`KFCongSnW` sustains `+2.01 pp` higher bulk delivery than `M2-Mob` by continuing unthrottled single-class bulk relaying (`16.7%` node exhaustion vs `M2-Mob`'s `88.6%` survival) while evicting `93.7` unique critical bundles under queue contention; under aggressive predictability forwarding (`PRoPHETv2`), `KFCongProphetV2` collapses to `0.58/120` alive nodes (`156.2` critical evictions) and trails `M2-Mob` across all three endpoints.

### Storage $\times$ Lifetime Robustness (`3 × 3` Factorial, `1,368` Runs) & Honest Failure Boundaries
- **Invariant Across All 36 Cells (`684` Managed Runs):** `0.0` unique critical buffer evictions everywhere; Critical Delivery (normalized by common `attempted = 755` denominator) increases by **`+11.45` to `+67.80 pp`** (`19/0/0`, $p_{\text{Holm}} < 10^{-12}$).
- **Honest Substrate & Operating Boundaries:**
  1. **MaxProp Energy Exhaustion & Bulk Trade-off:** Because MaxProp aggressively forwards low-hop bundles (`hopCount < threshold`) to every peer regardless of path cost, adaptive management cannot save end-of-day survival (`0.16–0.63/120` alive, `ns` in `8/9` cells). Protecting critical alerts via `SoC < 0.20` emergency hold (`+20.42` to `+30.76 pp` CritDel) trades `-1.57` to `-4.75 pp` BulkDel in `10–20 MB` regimes (`+0.50` to `+0.99 pp` at `5 MB`).
  2. **Low Absolute Survival on Epidemic & PRoPHETv2:** Management dramatically rescues mid-run delivery (`+51.00 pp` / `+62.49 pp` CritDel at center), but late-day node depletion keeps 24-hour survival lower (`5.74/120` Epidemic, `24.89/120` PRoPHETv2 vs `106.37/120` SnW).
  3. **Extreme Small Buffer + Long TTL (`5 MB, 720 min`) Source Rejections:** Under heavy 12-hour critical accumulation in `5 MB` buffers, `ManagedEpidemic` and `ManagedProphetV2` reject new creations at source when un-ACKed critical messages saturate buffer capacity. Even with these source rejections counted in the `attempted` denominator, `M2-Mob` outperforms Stock (`59.87% vs 20.93%` CritDel on Epidemic; `75.50% vs 20.40%` on PRoPHETv2).
  4. **SnW `(20 MB, 120 min)` Tight-TTL Bulk Dip:** With ample storage and short 2-hour TTL, conservative capping (`L = 4`) slows bulk spreading slightly (`83.19% -> 81.98% ***`, `-1.21 pp`) in exchange for `+45.16` surviving nodes and `+11.45 pp` critical delivery (`8/9` SnW cells improve all three KPIs simultaneously).

---

## 5. Management-Policy Variants & Targeted Leave-One-Out Mechanism Isolation

### Management-Policy Variants (Slice 2, SnW at Center, `n = 19`)
In Slice 2 (`s2_control_ablation`, SnW at center, `n = 19`), four `M2_MOBILITY_AWARE` configurations share the autonomous local core (hard `soc < 0.20 -> P0`, surge queue throttle, dense-cluster cap, and beacon peer backpressure) and toggle only optional clauses:

| Variant (`mobAblationMode`) | Field Alive (`/120`) | Critical Delivery (`%`) | Bulk Delivery (`%`) |
|---|---:|---:|---:|
| **`M0_STATIC` (Control)** | `51.95` | `91.45%` | `75.18%` |
| **`BufferOnly`** (`useBuf=true`) | `102.89` | `96.82%` | `75.23%` |
| **`EnergyOnly`** (`useEnergy=true`) | `103.53` | `96.82%` | `75.35%` |
| **`ReplicaOnly`** (`useRep=true`) | `106.00` | `96.94%` | `76.24%` |
| **Full `M2-Mob`** (`JOINT`) | **`106.37`** | **`96.92%`** | **`76.34%`** |

Note that under [`mobHorizonSec = 600.0`](file:///n:/R&D/cog/ADTNM/scenarios/dtnma_params_default.txt) and 24-hour `5,300–7,300 J` batteries, any node above `SoC = 0.20` retains $\ge 1,060\text{ J}$, so time-to-depletion remains $\ge 1,115\text{ s}$ ($\text{ttdRatio} \ge 1.86 > 1.10$ `mobTtdWarnRatio`); hence the graduated `ENERGY_HORIZON_*` clauses remain dormant in 24-hour sizing (`Full M2-Mob` and `ReplicaOnly` are statistically indistinguishable, $p_{\text{Holm}} = 0.903$).

### Completed 4-Arm Leave-One-Out Mechanism Ablation (Slice 2b, `76` Runs, Family `F3b`)
To isolate each active rule cleanly on top of the common `Static` framework (`M0_STATIC`), four targeted leave-one-out arms disable **only one** mechanism at the center configuration (`ManagedSprayAndWaitRouter`, `n=19`, Holm–Bonferroni $m=12$):

| Leave-One-Out Arm | Disabled Mechanism | Field Alive (`/120`) | Full M2-Mob $\Delta$ Alive | CritDel (`%`, $\Delta$ pp) | BulkDel (`%`, $\Delta$ pp) | Verified Causal Role |
|---|---|---:|---:|---:|---:|---|
| **Full `M2-Mob` (`JOINT`)** | *None (reference)* | **`106.37`** | — | `96.92%` | `76.34%` | Joint active policy (`P0, P2, P3, P5`, peer gating). |
| **Arm 1: `NoShortContactCap`** | `useRep` (`SHORT_CONTACT_CAP` + `P5` boost) | `102.89` | **`+3.47 ± 1.14 ***`** | `96.82%` (`+0.10*`) | `75.23%` (**`+1.10 ± 0.16 ***`**) | Matches `BufferOnly` exactly; isolates contact-duration cap benefit. |
| **Arm 2: `NoDenseClusterCap`** | Dense congestion branch (`q >= 0.75 && dens >= 5.0`) | `104.11` | **`+2.26 ± 0.80 ***`** | `96.77%` (`+0.15**`) | `75.18%` (**`+1.16 ± 0.15 ***`**) | Proactive `P2` capping before `S1`/`S3` surge cliffs. |
| **Arm 3: `NoPeerBackpressure`** | Beacon peer energy/queue/gradient gating | **`92.58`** | **`+13.79 ± 1.15 ***`** | `96.30%` (**`+0.62 ***`**) | `71.84%` (**`+4.50 ± 0.19 ***`**) | **Largest single mechanism contributor** across all three endpoints. |
| **Arm 4: `NoEnergyFloor`** | `SoC < 0.20 -> P0` & Shield `S2`/Rule0 energy guard | `102.26` | **`+4.11 ± 0.86 ***`** | `96.81%` (`+0.11*`) | `81.82%` (**`-5.49 ± 0.08 ***`**) | **Explicit energy-vs-bulk trade-off:** protects survival (`+4.11` nodes) & critical alerts by shedding late-day bulk forwarding below 20% SoC. |

---

## 6. Five-Axis Management Overhead & Network Scalability (`N = 60..500`)

All five resource axes are tracked separately from `N = 60` to `N = 500` (`ManagedSprayAndWaitRouter` vs. Stock at `10M/30M, 300 min`, and across all four substrates at `N = 126`):

| Configuration | Field Alive (Stock $\rightarrow$ Managed) | Crit / Bulk Del (Managed) | Decision CPU Mean / p95 / p99 (`us`) | Per-Node RAM State | Control Traffic (% Deliv. Payload) | Simulator Control TX Energy (% Field E) | Adaptation Churn & Shield Overrides |
|---|---|---|---|---|---|---|---|
| **`N=126` 4 Substrates** (`n=19`) | `0.0–51.9` $\rightarrow$ `0.2–106.4 / 120` | Crit `63.4–96.9%` / Bulk `31.2–76.3%` | `14.3–24.4` / `24.2–42.9` / `34.7–59.2` | `18.6–18.8 KB` | `20.0–34.0 MB` (`0.81–1.45%`) | `73.1–124.2 J` (`0.010–0.019%`) | `14.5–28.7 sw/node-h`; `0.07–0.51%` overrides |
| **SnW `N=60`** (`n=19`) | `36.1` $\rightarrow$ `54.1 / 57` | `97.08%` / `79.60%` | `14.8` / `29.4` / `43.0` | `15.6 KB` | `10.6 MB` (`0.51%`) | `39.1 J` (`0.013%`) | `13.1 sw/node-h`; `0.05%` overrides |
| **SnW `N=126`** (`n=19`) | `51.9` $\rightarrow$ `106.4 / 120` | `96.92%` / `76.34%` | `14.3` / `24.2` / `34.7` | `18.8 KB` | `34.0 MB` (`0.81%`) | `124.2 J` (`0.019%`) | `14.5 sw/node-h`; `0.07%` overrides |
| **SnW `N=250`** (`n=19`) | `109.6` $\rightarrow$ `210.0 / 238` | `97.32%` / `76.81%` | `16.8` / `29.0` / `41.6` | `24.8 KB` | `123.6 MB` (`1.54%`) | `450.7 J` (`0.035%`) | `13.6 sw/node-h`; `0.07%` overrides |
| **SnW `N=500`** (`n=19`) | `311.8` $\rightarrow$ `461.3 / 476` | `97.84%` / `84.03%` | `21.5` / `38.6` / `58.3` | `37.0 KB` | `487.5 MB` (`3.47%`) | `1,778.1 J` (`0.070%`) | `11.7 sw/node-h`; `0.06%` overrides |
