# Appendix C: Authoritative Technical Reference Tables

---

## 1. All `30` `DtnmaConfig.java` Keys, Defaults & Precedence

Configuration loads in four ascending precedence tiers: *(1) Built-in Java defaults -> (2) `configFile` (`scenarios/dtnma_params_default.txt`) -> (3) `DtnmaRouter.<key>` -> (4) `Group.<key>`.*

| Category | Key (`DtnmaConfig`) | Type | Default Value | Clamp / Domain | Purpose |
|---|---|---|---|---|---|
| **Mode & Tiers** | `managementMode` | `ManagementMode` | `M2_MOBILITY_AWARE` | `M0_STATIC`, `M1_REMOTE_ONLY`, `M2_AUTONOMIC_SRL`, `M2_MOBILITY_AWARE` | Selects controller mode |
| | `interventionTier` | `InterventionTier` | `TIER3_FULL_WITH_REPLICA_CAPS` | `TIER1..TIER3` | Isolates static protection vs full control |
| | `staticQuota` | `int` | `6` | `[1, 16]` | Static Spray quota when in `M0` |
| | `staticIngressMode` | `int` | `0` | `{0, 1, 2}` | Static ingress filter (`0=ALL, 1=THROTTLE, 2=CRIT`) |
| | `staticBackpressure` | `boolean` | `true` | `true/false` (`false` in `M0_STATIC`) | Static peer backpressure gate |
| | `enablePriorityProtection` | `boolean` | `true` | `true/false` | Enables eviction lock & emergency reclaim |
| | `densityAdaptiveBeacons` | `boolean` | `true` | `true/false` | Scales beacon refresh interval with node degree |
| | `ackFeedbackEnabled` | `boolean` | `true` | `true/false` | Enables `4 B` delayed ACK exchange & pruning |
| **Control Plane** | `beaconRefreshInterval` | `double` | `5.0` s | `[1.0, 60.0]` | Base periodic beacon TX cadence |
| | `ackCacheSize` | `int` | `512` | `>= 1` | Bounded LRU ACK receipt cache size |
| | `ackMaxPerContact` | `int` | `32` | `>= 1` | Max `4 B` ACK IDs synced per contact (`<= 128 B`) |
| **Safety Shield** | `shieldCriticalQueue` | `double` | `0.94` | `[0.50, 1.00]` | `S1` hard surge cutoff (`Q >= 0.94 && dQ >= surgeDrift`) |
| | `shieldCongestionQueue` | `double` | `0.90` | `[0.50, 1.00]` | General high-congestion threshold |
| | `shieldCriticalCritQueue` | `double` | `0.50` | `[0.10, 1.00]` | `S1` critical saturation -> `{P0}` |
| | `shieldWarnCritQueue` | `double` | `0.35` | `[0.05, 0.90]` | `S1` critical warning -> `{P0, P1, P2}` |
| | `shieldSurgeQueue` | `double` | `0.82` | `[0.50, 1.00]` | `S1` early surge threshold (`&& dQ > surgeDrift`) |
| | `shieldSurgeDrift` | `double` | `0.015` s^-1 | `[0.001, 0.25]` | Positive queue velocity trigger |
| | `shieldStormQueue` | `double` | `0.78` | `[0.40, 1.00]` | `S3` dense storm occupancy trigger |
| | `shieldStormDensity` | `double` | `5.0` | `>= 1.0` | `S3` minimum peer count for dense storm |
| | `shieldEnergyMin` | `double` | `0.20` | `<= 1.0` (`-1.0` in `NoEnergyFloor`) | `S2` low-battery SoC survival cutoff |
| **M2-Mob & Ablation** | `mobHorizonSec` | `double` | `0.0` (`600.0` in `dtnma_params_default.txt`) | `>= 0.0` | TTD horizon (`0.0` = remaining mission time) |
| | `mobTtdWarnRatio` | `double` | `1.10` | `> 0.0` | Graduated `ENERGY_HORIZON_CAP` ratio |
| | `mobTtdCritRatio` | `double` | `0.60` | `> 0.0` | `ENERGY_CRIT_HOLD` TTD threshold |
| | `mobShortContactSec` | `double` | `12.0` s | `> 0.0` | Mean contact duration threshold for `P2` cap |
| | `mobLongIctSec` | `double` | `180.0` s | `>= 30.0` | ICT scaling constant in $\theta_Q$ |
| | `mobAblationMode` | `String` | `"JOINT"` | `"JOINT"`, `"ENERGY_ONLY"`, `"BUFFER_ONLY"`, `"REPLICA_ONLY"` | Toggles optional Slice-2 coordination clauses |
| **Leave-One-Out** | `enableShortContactCap` | `boolean` | `true` | `true/false` | Disables `SHORT_CONTACT_CAP` + `P5` boost when `false` |
| | `enableDenseClusterCap` | `boolean` | `true` | `true/false` | Disables `q >= 0.75 && dens >= 5.0` cap when `false` |
| | `enablePeerBackpressure` | `boolean` | `true` | `true/false` | Disables beacon peer bulk gating when `false` |
| | `enableEnergyFloor` | `boolean` | `true` | `true/false` | Disables `SoC < 0.20` shedding (`NoEnergyFloor`) |

---

## 2. Preset Router Classes & Effective Settings Mapping (`src/routing/`)

| Class | Base Class | Effective Mode / Config Knobs | Experimental Role |
|---|---|---|---|
| `ManagedSprayAndWaitRouter` | `SprayAndWaitRouter` | `M2_MOBILITY_AWARE`, `L_crit = 6`, `trackDeliveryPreds=false` | Adaptive SnW adapter (`233` LOC) |
| `ManagedProphetV2Router` | `ProphetV2Router` | `M2_MOBILITY_AWARE`, native `P(a,b)`, `trackDeliveryPreds=false` | Adaptive PRoPHETv2 adapter (`244` LOC) |
| `ManagedMaxPropRouter` | `MaxPropRouter` | `M2_MOBILITY_AWARE`, native MaxProp, `trackDeliveryPreds=false` | Adaptive MaxProp adapter (`305` LOC) |
| `ManagedEpidemicRouter` | `EpidemicRouter` | `M2_MOBILITY_AWARE`, native Epidemic, `trackDeliveryPreds=false` | Adaptive Epidemic adapter (`201` LOC) |
| `Managed*StaticRouter` (`4`) | `Managed*Router` | `M0_STATIC`, `TIER1_PROTECTION_ONLY`, `staticBackpressure=false` | Level-2 Static controls (`19–20` LOC) |
| `ManagedSnWSrlRouter` | `ManagedSprayAndWaitRouter` | `M2_AUTONOMIC_SRL` (`rules_vdtn.txt`) | Declarative SRL SnW (`15` LOC) |
| `ManagedSnW{Energy,Buffer,Replica}OnlyRouter` | `ManagedSprayAndWaitRouter` | `mobAblationMode = {ENERGY,BUFFER,REPLICA}_ONLY` | Slice-2 policy variants (`17` LOC) |
| `ManagedSnWNo{ShortContactCap,DenseClusterCap,PeerBackpressure,EnergyFloor}Router` | `ManagedSprayAndWaitRouter` | Exact single flag `false` (`NoEnergyFloor` also sets `shieldEnergyMin=-1.0`) | Slice-2b leave-one-out arms (`18` LOC) |
| `KFCongSnWRouter` / `KFCongProphetV2Router` | `SprayAndWait` / `ProphetV2` | 1-D Kalman filter + per-contact transfer cap + TTL/hop utility | Single-class SOTA baselines (`86` / `106` LOC) |
| `CongestionAwareSnWRouter` | `SprayAndWaitRouter` | 5-min encounter utility + `SoC < 0.25` cutoff | CAFRep-style non-DTNMA baseline (`135` LOC) |

---

## 3. Unit Verification Suite Inventory (`tests/DtnmaUnitTests.java`, `24` Passing Tests)

Key tests verified in [`DtnmaUnitTests.java`](../../../tests/DtnmaUnitTests.java): `Test1a–1d` (`S1–S4` masks & `P0` liveness), `Test5` (`16 B` beacon & `4 B` ACK sizing), `Test6` (binary token conservation), `Test7` (full-buffer `occ <= 1.0` & eviction lock), `Test8–9` (protection & `M2-Mob` flags), `Test11–12` (CPU & `CTRL_UPDATE_*` compatibility), `Test13` (`4` `Managed*` substrates), `Test15` (`M0`/`M1`/`M2` separation), `Test18–21` (Tier `1/3`, nominal backpressure, `ACK`-pruned critical split, `M0e-25`), `Test23–26` (15 EDDs, `M2-Mob` coordination, mobile deployability metrics, `Managed*` `M2-Mob` support), `Test27` (`CongestionAwareSnWRouter`), `Test28` (`L_crit=6` parity + Option E1 energy conservation), `Test29` (`4`-arm leave-one-out presets), `Test30` (`KalmanCongestionHelper` + `KFCong*`).
