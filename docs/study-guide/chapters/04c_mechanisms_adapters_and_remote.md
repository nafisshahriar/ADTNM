# Chapter 4c: Mechanisms 12–16 — Adapters, Backpressure, Overlay & Baselines

> **Series:** Part 3 of 4 (`04a`–`04d`). Covers the `DtnmaManagedRouter` composition contract, the 4 adaptive + 4 static substrate adapters (`L_crit = 6` copy parity), beacon-assisted peer bulk backpressure, optional remote overlay compatibility, and the `CongestionAwareSnWRouter` baseline.

---

## Mechanism 12: `DtnmaManagedRouter` Composition Contract

### 1. Purpose & Problem Solved
Defines the clean Java interface ([`DtnmaManagedRouter.java`](../../../src/routing/DtnmaManagedRouter.java), `31` non-comment LOC) connecting *any* stock ONE router subclass to `DtnmaAgent`. Exposes buffer inspection, message deletion, connection enumeration, energy queries (`getEnergySoc()`), beacon lookups, dynamic knob setters (`setDynamicSprayQuota`, `setIngressMode`, `setBackpressureEnabled`), and a `supportsDynamicControlReconfig()` toggle cleanly separating Level 2 `Static` controls (`false`) from Level 3 `M2-Mob` (`true`).

---

## Mechanism 13: Four Thin Adaptive Adapters + Four Static Controls (`L_crit = 6` Parity)

### 1. Implementation Across All Four Routing Families (`Figure 10`)
ADTNM wraps four distinct opportunistic routing paradigms without modifying their underlying routing calculators:

| Substrate Family | Adaptive Adapter (`M2-Mob`, non-comment LOC) | Level 2 Static Control (`M0_STATIC`, `TIER1`) | Preserved Routing Kernel & Special Invariants |
|---|---|---|---|
| **Binary Spray-and-Wait** | [`ManagedSprayAndWaitRouter`](../../../src/routing/ManagedSprayAndWaitRouter.java) (`233` LOC) | `ManagedSnWStaticRouter` (`20` LOC) | Preserves `binaryMode = true` token splitting; enforces **`L_crit = 6` strict copy parity** so `CRITICAL_FAULT_` alerts keep native 6 copies regardless of bulk quota throttling. |
| **PRoPHETv2** | [`ManagedProphetV2Router`](../../../src/routing/ManagedProphetV2Router.java) (`244` LOC) | `ManagedProphetV2StaticRouter` (`19` LOC) | Preserves native RFC 6693 encounter, transitive, and aging predictability updates (`peerPred >= myPred`); enforces stricter gain margin during `THROTTLE_BULK` (`P1`). |
| **MaxProp** | [`ManagedMaxPropRouter`](../../../src/routing/ManagedMaxPropRouter.java) (`305` LOC) | `ManagedMaxPropStaticRouter` (`19` LOC) | Preserves Dijkstra path cost, `hopCount < threshold` head-start ordering, `sentMessages` tracking, and `MaxPropComparator` eviction order among `BULK_` bundles. |
| **Epidemic** | [`ManagedEpidemicRouter`](../../../src/routing/ManagedEpidemicRouter.java) (`201` LOC) | `ManagedEpidemicStaticRouter` (`19` LOC) | Preserves open flooding under nominal `P3/P4` while applying peer energy/queue backpressure and `hopCount < L` caps during congestion (`P1`). |

![Adapter Composition and Cross-Substrate 24h Gains](../figures/svg/fig10_adapter_composition.svg)

---

## Mechanism 14: Beacon-Assisted Peer Bulk Backpressure (`allowNonDirectBulkForward`)

### 1. Purpose & Problem Solved
Forwarding `BULK_` relays into a neighbor whose buffer is already `95%` full or whose battery is nearly dead (`SoC < 0.20`) wastes TX energy only for the bundle to be dropped or stranded seconds later. Targeted leave-one-out ablation (`F3b`) establishes this mechanism as the **#1 single performance contributor** in ADTNM (`+13.79` alive nodes and `+4.50 pp` bulk delivery on SnW).

### 2. Exact Decision Rules (`DtnmaAgent.java:957-1022`)
Evaluated per connection (`isPeerSelectableForBulk`) and per bundle (`allowNonDirectBulkForward`, always returning `true` for `CRITICAL_` bundles and direct destination deliveries):
1. Returns `true` immediately in `TIER1_PROTECTION_ONLY` (`M0_STATIC`).
2. Blocks all non-direct bulk relays under `P0` (`INGRESS_CRITICAL_ONLY`).
3. If `config.enablePeerBackpressure && peerIsManaged` (using values decoded from `16 B` `DtnmaContactBeacon`):
   - **Hard Peer Safeguard:** Rejects peer if `peerQ >= 0.94 || peerSoc < 0.20` (`config.shieldEnergyMin`).
   - **Gradient Backpressure:** If `backpressureEnabled && peerQ >= 0.72 && peerQ >= myQ + currentBackpressureDelta`, withholds bulk forwarding toward more-congested peers.
4. Under `P1` (`INGRESS_THROTTLE_BULK`), also blocks peers with `peerQ >= 0.85` and enforces substrate-specific throttling (`peerPred >= max(myPred + max(0.05, 0.25/L), 0.12)` for PRoPHETv2, or `hopCount < L` for Hop/Epidemic).

---

## Mechanism 15: Optional Remote Downlink Overlay Hook (`M1_REMOTE_ONLY` Compatibility)

### 1. Purpose & Verification Role
[`DtnmaAgent.applyDownlinkControlBundle()`](../../../src/routing/DtnmaAgent.java#L1028) implements in-band reception of `CTRL_UPDATE_V1` / `CTRL_UPDATE_V2` bundles dispatched by ground managers in centralized control baselines (`DtnmaM1RemoteRouter`).
- In the **Unified 24-Hour Suite (`suite24h`)**, Manager downlink waves are **disabled (`downlink_created = 0`)** so every managed run evaluates pure distributed local autonomy without centralized oracle assistance.
- The hook remains active and unit-tested (`Test12`, `Test15`) for multi-timescale comparison studies (`mob_env1_vdtn_stress.txt`) where centralized remote throttling lags behind `5`-min overload bursts.

---

## Mechanism 16: `CongestionAwareSnWRouter` Utility & Static Energy Baseline

### 1. Purpose & Contrasting Design
[`CongestionAwareSnWRouter.java`](../../../src/routing/CongestionAwareSnWRouter.java) (`135` non-comment LOC) provides an independent non-ADTNM literature comparison combining binary Spray-and-Wait with 5-minute encounter rates, a static peer occupancy cutoff (`0.90`), gradient utility filtering (`0.05` margin), and a hard `SoC < 0.25` relay stop—with **zero** beacon bytes or critical class isolation. While preserving batteries (`126/126` in 12h tests), lacking priority isolation causes severe critical losses (`58.6` evicted, `>92 min` critical latency in 12h Env 1).
