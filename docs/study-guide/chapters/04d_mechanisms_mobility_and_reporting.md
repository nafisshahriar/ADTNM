# Chapter 4d: Mechanisms 17–24 — Mobility Coordinator, Ablations, SOTA Baselines & Reporting

> **Series:** Part 4 of 4 (`04a`–`04d`). Covers `M2_MOBILITY_AWARE`, Slice-2 policy variants vs. Slice-2b 4-arm leave-one-out ablations, `KFCong` Kalman baselines, Option E1 physical energy accounting, fate-conserving `DtnmaMetricsReport`, timeline/audit logs, and `DtnmaDecisionReport`.

---

## Mechanism 17: Mobility-Aware Distributed Resource Coordinator (`M2_MOBILITY_AWARE`)

### 1. Purpose & Problem Solved
Declarative urban rules (`rules_vdtn.txt`) key cluster throttling on near-stationary speed (`EDD_NODE_SPEED < 2.0 m/s`), missing congested moving traffic and brief encounters. [`DtnmaAgent.evaluateMobilityAwareController()`](../../../src/routing/DtnmaAgent.java#L793-L864) replaces speed brittle rules with a closed-form local cascade over buffer, battery, contact duration (`durMean`), effective `ICT` (`ictEff`), and encounter rate (`encRate`).

### 2. Coordination Equations & Priority Cascade (`DtnmaAgent.java:818-863`)
Every `1.0 s` evaluation step:
- ICT-scaled queue surge threshold:
  $$\theta_Q = \text{useBuf} \ ? \ \text{clamp}\!\left(0.88 - 0.10 \cdot \min\!\left(1.0,\ \frac{\text{ictEff}}{\max(30.0,\ \text{mobLongIctSec})}\right),\ 0.78,\ 0.88\right) : 0.88$$
- Descending condition cascade (each branch gated by both `mobAblationMode` flags `useEnergy`/`useBuf`/`useRep` and explicit leave-one-out config toggles):
  1. **Critical Hold (`P0`, `ARI://DTNMA/MOB/ENERGY_CRIT_HOLD`):** `critQ >= 0.50`, OR (`enableEnergyFloor && soc < 0.20`), OR (`useEnergy && enableEnergyFloor && soc < 0.45 && ttdRatio < 0.60`).
  2. **Energy Horizon Throttle (`P1`, `ARI://DTNMA/MOB/ENERGY_HORIZON_THROTTLE`):** `useEnergy && enableEnergyFloor && soc < 0.55 && ttdRatio < 0.90`.
  3. **ICT Surge Throttle (`P1`, `ARI://DTNMA/MOB/ICT_SURGE_THROTTLE`):** `(useBuf && q >= theta_Q && dq >= 0.008) || (q >= 0.88 && dq >= 0.008)`.
  4. **Energy Horizon Cap (`P2`, `ARI://DTNMA/MOB/ENERGY_HORIZON_CAP`):** `useEnergy && enableEnergyFloor && soc < 0.70 && ttdRatio < 1.10`.
  5. **Short-Contact / Dense Cluster Cap (`P2`, `SHORT_CONTACT_CAP`):** `(useRep && enableShortContactCap && durMean < 12.0 && q >= 0.55)` OR `(enableDenseClusterCap && q >= 0.75 && dens >= 5.0)`.
  6. **Sparse Long-Contact Boost (`P5`, `SPARSE_LONG_CONTACT_BOOST`):** `useRep && enableShortContactCap && durMean >= 25.0 && encRate < 1.5 && q < 0.60 && (!useEnergy || ttdRatio >= 1.25)`.
  7. **Nominal Balanced (`P3`, `NOMINAL_BALANCED`):** Default fallback (`L=6, bp=true`).
- Proposals then pass through `safetyShield.enforce()` (respecting `enableEnergyFloor` in `NoEnergyFloor` ablation) before actuating knobs and recording `ARI` provenance.

---

## Mechanism 18: Policy Variants (Slice 2) vs. Leave-One-Out Mechanism Ablations (Slice 2b)

### 1. Slice 2 Policy Variants (`ManagedSnW{Srl,EnergyOnly,BufferOnly,ReplicaOnly}Router`)
In Slice 2, four variants toggle optional `useEnergy`/`useBuf`/`useRep` clauses while sharing the active autonomic core (`soc < 0.20 -> P0`, queue surge throttle, `q >= 0.75 && dens >= 5.0 -> P2`, and beacon peer backpressure). Forensic auditing across `6.87M` 1-Hz decisions proved that under `mobHorizonSec = 600 s` and `5,300–7,300 J` batteries, `ttdRatio >= 1.86 > 1.10` everywhere above `SoC = 0.20`, so `ENERGY_HORIZON_*` fired `0` times (`0.000%`), making `Full M2-Mob` (`106.37` alive) and `ReplicaOnly` (`106.00` alive) statistically tied ($p_{\text{Holm}} = 0.903$).

### 2. Slice 2b Targeted Leave-One-Out Ablations (`ManagedSnWNo*Router`, Family `F3b`)
To isolate each active clause cleanly, four dedicated presets extend `ManagedSprayAndWaitRouter` and flip exactly one flag in `DtnmaConfig`:
- **`ManagedSnWNoShortContactCapRouter`** (`enableShortContactCap = false`): isolates contact-duration cap + `P5` sparse boost (`+3.47` alive, `+1.10 pp` bulk).
- **`ManagedSnWNoDenseClusterCapRouter`** (`enableDenseClusterCap = false`): isolates `q >= 0.75 && dens >= 5.0 -> P2` proactive congestion cap (`+2.26` alive, `+1.16 pp` bulk).
- **`ManagedSnWNoPeerBackpressureRouter`** (`enablePeerBackpressure = false`): isolates `16 B` beacon peer energy/queue/gradient gating (`+13.79` alive, `+4.50 pp` bulk — largest contributor).
- **`ManagedSnWNoEnergyFloorRouter`** (`enableEnergyFloor = false`, `shieldEnergyMin = -1.0`): isolates the `SoC < 0.20` bulk shedding floor (`+4.11` alive vs `-5.49 pp` bulk trade-off).

![Center Operating Point Controllers Comparison](../figures/svg/fig11_dissemination_modes.svg)

---

## Mechanism 19: Kalman-Filter Congestion SOTA Baselines (`KFCongSnW` & `KFCongProphetV2`)

### 1. Implementation (`KalmanCongestionHelper.java`, `KFCong*Router.java`)
Implements a state-of-the-art single-class local congestion controller inspired by Goudar & Batabyal (2022) without out-of-band beacons or critical-class priority isolation:
- **1-D Scalar Kalman Estimate (`updateEstimate` at `1 Hz`):** Combines queue occupancy `q` and 60-second drop intensity (`z = 0.70*q + 0.30*dropRatio`) with process noise `Q = 0.01` and measurement noise `R = 0.05` into congestion estimate $\hat{c} \in [0, 1]$.
- **Per-Contact Cap & Marginal Utility:** Limits relays per contact to $\lfloor 8 \cdot (1 - \hat{c}) \rfloor$ (`0` if $\hat{c} \ge 0.85$), ranks forwarding by $u(m) = \text{remTTL\_frac} / (1 + \text{hopCount})$, and evicts lowest-utility bundles first without protecting critical fault traffic.

---

## Mechanism 20: Option E1 Exact Physical Energy Accounting (`EnergyModel.java`)

Every node initializes `initialEnergyCaptured` at instantiation and tracks physical consumption across four mutually exclusive accumulators (`scanEnergySpent`, `discoveryEnergySpent`, `dataTxEnergySpent`, `ctrlTxEnergySpent`). Every `16 B` contact beacon (`57.6 uJ` on `250 kB/s` `0.90 W` radio) and `k * 4 B` ACK transmission debits real battery energy via `reduceControlEnergy()`, guaranteeing exact energy balance (`<= 0.000100 J`) across every run.

---

## Mechanism 21: Fate-Conserving `DtnmaMetricsReport` (`1,416` LOC)

[`src/report/DtnmaMetricsReport.java`](../../../src/report/DtnmaMetricsReport.java) enforces exact 6-way terminal fate accounting over every attempted critical (`755`) and bulk (`11,788`) bundle (`crit_fate_err == 0.0`, `bulk_fate_err == 0.0`), decouples wall-powered `mgr` sinks (`field_alive_end` out of `120` at `N=126`), emits `attempted`-normalized delivery KPIs, builds a `2901`-bin decision CPU microsecond histogram (`mean`, `p95`, `p99`), and outputs 5-axis overhead plus fixed-horizon event cohorts (`Events A/B/C`).

---

## Mechanism 22: Unsmoothed Health Trajectories (`DtnmaRecoveryTimelineReport`)

[`src/report/DtnmaRecoveryTimelineReport.java`](../../../src/report/DtnmaRecoveryTimelineReport.java) samples all nodes every `300 s`, reporting `AliveNodes`, `MeanSoC`, `ShieldSafeFrac`, `RollingDeliv`, `RollingCritDeliv`, `MeanAoI`, `V1Frac`, and `MeanBufferOcc` uniformly across both ADTNM adapters and unmanaged/Kalman baselines over full `24 h` (`86,400 s`) trajectories.

---

## Mechanism 23: `21`-Column Deterministic `ARI` Audit Trail (`DtnmaAuditReport`)

[`src/report/DtnmaAuditReport.java`](../../../src/report/DtnmaAuditReport.java) logs node telemetry snapshots, active shield masks, proposed vs. executed actions, active `ARI://...` rules, and causal strings (`traceable_ari_ratio: 1.0000`), summarized cleanly for center stages by `tools/extract_suite24h_audit_summaries.py`.

---

## Mechanism 24: Compact Decision Logger (`DtnmaDecisionReport`) & `MessageStatsReport`

[`DtnmaDecisionReport.java`](../../../src/report/DtnmaDecisionReport.java) prints high-level mission totals paired with The ONE's native `MessageStatsReport` (`created`, `relayed`, `delivered`, `delivery_prob`, `overhead_ratio`, `latency_avg/med`, `buffertime_avg`). Note that `DtnmaDecisionReport`'s generic critical drop count includes harmless `ACK`-pruned duplicate evictions; always use `DtnmaMetricsReport.unique_critical_lost` (and `critical_lost_buffer_evicted_unique`) for exact un-ACKed loss accounting.
