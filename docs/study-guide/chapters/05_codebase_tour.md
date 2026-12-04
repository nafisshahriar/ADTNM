# Chapter 5: Codebase Tour & Developer Guide

> **Scope:** Complete architectural map of the `ADTNM` repository (`111` files total: `44` Java classes in `src/` totaling `6,794` non-comment LOC, `30` `DtnmaConfig` keys, `31` `.txt` scenarios/rule sets, `14` Python automation/analysis scripts in `tools/`, and `24` test methods / `30` assertions in `tests/DtnmaUnitTests.java`), generated from [`code_inventory.json`](../data/code_inventory.json).

---

## 1. Zero-Cycle Dependency DAG (`Figure 13`)

ADTNM strictly avoids circular dependencies across four structural tiers inside `package routing` and `package report`:

1. **Tier 0 (Value Objects & Configuration):** `DtnmaConfig` (`291` LOC, `30` parameters), `ControlAction` (`90` LOC), `DtnmaPolicyProfile` (`71` LOC, `P0–P7`), `DtnmaContactBeacon` (`59` LOC, `16 B`).
2. **Tier 1 (Telemetry, AST & Guard):** `PredicateExpression` (`121` LOC) -> `StateBasedRule` (`61` LOC) -> `DtnmaRuleParser` (`125` LOC); `EddTelemetrySampler` (`365` LOC, `15` EDDs); `DtnmaSafetyShield` (`211` LOC, `S1–S4`).
3. **Tier 2 (Orchestration Core & Contract):** `DtnmaManagedRouter` (`31` LOC interface) <-> `DtnmaAgent` (`1,046` LOC engine), interfacing with The ONE's patched `ActiveRouter` (`getEnergyModel()`) and Option E1 `EnergyModel`.
4. **Tier 3 (Substrates, Ablations, Baselines & Reporting):** `Managed*Router` adapters, `Managed*StaticRouter` controls, `ManagedSnW*` policy variants & 4-arm leave-one-out presets, `KFCong*` / `CongestionAwareSnWRouter` baselines, `DtnmaRouter` + legacy presets, and `4` classes in `src/report/` (`1,956` LOC).

![ADTNM Package and Class Dependency DAG](../figures/svg/fig13_codebase_dag.svg)

---

## 2. Exact Java Module Catalog (`44` Classes, `6,794` Non-Comment LOC)

### Core Management & Telemetry Plane (`src/routing/`)

| Class | Total Lines | Non-Comment LOC | Architectural Responsibility |
|---|---:|---:|---|
| `DtnmaAgent.java` | `1,229` | `1,046` | Core `1 Hz` coordinator (`M2-Mob` / `SRL` / overlay), 5-tier eviction lock, `4 B` ACK LRU, peer bulk backpressure, atomic snapshots |
| `DtnmaRouter.java` | `635` | `518` | Standalone reference router + `sortCriticalFirst()`, `isCriticalMessage()`, `computeReservedIncomingBytes()` helpers |
| `EddTelemetrySampler.java` | `471` | `365` | `15` standardized EDDs with EWMA drift/speed/drain, contact lifecycle (`durMean`, `ictEff`, `encRate`), `Energy-TTD`, RAM estimator |
| `DtnmaConfig.java` | `353` | `291` | Precedence-ordered config (`defaults -> configFile -> DtnmaRouter.* -> Group.*`), `30` keys across `M0..M2-Mob` and `Tiers 1–3` |
| `DtnmaSafetyShield.java` | `264` | `211` | `S1–S4` admissibility bitmasking, rule sanitization (`sanitizeRules()`), unconditional `P0` liveness guarantee |
| `DtnmaRuleParser.java` / `StateBasedRule` / `PredicateExpression` / `ControlAction` | `504` | `397` | Recursive boolean predicate parser (`&&`, `||`), descending priority rule sort, typed action executors |
| `DtnmaPolicyProfile.java` | `96` | `71` | Immutable `8`-profile intent catalog (`P0–P7`) with ARI strings, spray quotas, deltas, ingress & backpressure knobs |
| `DtnmaContactBeacon.java` | `98` | `59` | Fixed `16 B` quantized wire telemetry payload and density-adaptive beacon refresh interval helper |

### Substrate Adapters, Policy Variants & Ablations (`src/routing/`)

| Family | Classes & Non-Comment LOC | Role |
|---|---|---|
| **Adaptive Substrates (`4`)** | `ManagedSprayAndWaitRouter` (`233`), `ManagedProphetV2Router` (`244`), `ManagedMaxPropRouter` (`305`), `ManagedEpidemicRouter` (`201`) | `M2-Mob` composition adapters (`mean = 245.8` LOC; `trackDeliveryPreds = false`; `L_crit = 6` copy parity in SnW) |
| **Static Tier-1 Substrates (`4`)** | `ManagedSnWStaticRouter` (`20`), `ManagedProphetV2StaticRouter` (`19`), `ManagedMaxPropStaticRouter` (`19`), `ManagedEpidemicStaticRouter` (`19`) | Level-2 `M0_STATIC` (`TIER1_PROTECTION_ONLY`, `staticBackpressure = false`) controls isolating static safety from adaptive policy |
| **SnW Policy Variants (`4`)** | `ManagedSnWSrlRouter` (`15`), `ManagedSnWEnergyOnlyRouter` (`17`), `ManagedSnWBufferOnlyRouter` (`17`), `ManagedSnWReplicaOnlyRouter` (`17`) | Slice-2 policy-clause presets evaluated at the 24h center operating point (`F3`) |
| **SnW Leave-One-Out (`4`)** | `ManagedSnWNoShortContactCapRouter` (`18`), `ManagedSnWNoDenseClusterCapRouter` (`18`), `ManagedSnWNoPeerBackpressureRouter` (`18`), `ManagedSnWNoEnergyFloorRouter` (`18`) | Slice-2b single-mechanism disable presets isolating exact causal attribution (`F3b`) |
| **SOTA & Literature Baselines (`4`)** | `CongestionAwareSnWRouter` (`135`), `KalmanCongestionHelper` (`179`), `KFCongSnWRouter` (`86`), `KFCongProphetV2Router` (`106`) | Non-DTNMA comparison routers (`CA-SnW` and Goudar & Batabyal-inspired 1-D Kalman congestion control) |
| **Legacy `DtnmaRouter` Presets (`8`)** | `DtnmaM0bStatic` (`17`), `DtnmaM0eEnergy25` (`32`), `DtnmaM1Remote` (`17`), `DtnmaM2Srl` (`17`), `DtnmaM2Mob` (`17`), `DtnmaM2Mob{Energy,Buffer,Replica}Only` (`15` each) | `DtnmaRouter`-backed presets preserved for backwards reproduction of earlier 12h multi-mobility/sensitivity suites |

### Observability & Reporting (`src/report/`, `1,956` Non-Comment LOC)
- `DtnmaMetricsReport.java` (`1,416` LOC) — Primary conservation-checked KPIs (`crit_fate_err`, `bulk_fate_err`, Option E1 energy parts, 5-axis cost, CPU histogram, event cohorts).
- `DtnmaRecoveryTimelineReport.java` (`276` LOC) — Unsmoothed `300 s` fleet health, survival, energy, and `MeanBufferOcc` curves.
- `DtnmaDecisionReport.java` (`153` LOC) — High-level per-run summary (`Delivered`, `Dropped`, shield totals).
- `DtnmaAuditReport.java` (`111` LOC) — `21`-column deterministic `ARI` provenance trace (`traceable_ari_ratio: 1.0000`).

---

## 3. Base Simulator Patching & Deployment (`install.py`)

`install.py` deploys `ADTNM` cleanly into a sibling `the-one` tree (`python install.py --one-dir ..\the-one`), compiles `src/routing/*.java`, `src/routing/util/*.java`, and `src/report/*.java`, and applies idempotent patches to 5 base ONE classes:
- **`ActiveRouter.java`:** Promotes `private EnergyModel energy` -> `protected`, and adds `public EnergyModel getEnergyModel()`.
- **`util/EnergyModel.java`:** Adds Option E1 accumulators (`initialEnergyCaptured`, `scanEnergySpent`, `discoveryEnergySpent`, `dataTxEnergySpent`, `ctrlTxEnergySpent`), `reduceEnergyActual()`, `reduceControlEnergy()`, and exact getters.
- **`ProphetRouter.java` / `ProphetV2Router.java` / `MaxPropRouter.java`:** Opens subclass visibility (`getDeliveryPreds()`, `tryOtherMessages()`, `ackedMessageIds`, `sentMessages`, `MaxPropComparator`, `MaxPropTupleComparator`) so adapters wrap native algorithms without copying them.

---

## 4. `suite24h` Scenario & Tooling Pipeline (`tools/` & `tests/`)

- **Verification (`tests/DtnmaUnitTests.java`):** `24` test methods (`30` `check()` assertions), verifying `S1–S4` safety masks, `16 B` beacons, binary token conservation, `0` buffer overshoot, `L_crit = 6` copy parity, Option E1 energy conservation, `4`-arm leave-one-out presets, and `KFCong` baselines (`Results: 24 passed, 0 failed.`).
- **24-Hour Suite Pipeline (`tools/`):** `generate_suite24h_scenarios.py` -> `run_suite24h_campaign.py` (orchestrating `parallel_batch_runner.py` with `--resume`) -> `audit_suite24h_smoke.py` -> `extract_suite24h_audit_summaries.py` -> `build_suite24h_package.py` (`7` Holm families, `202` tests) -> `plot_suite24h_figures.py` (`6` figures).

---

## 5. How to Extend ADTNM Safely

1. **Add a New Substrate Adapter:** Extend your stock ONE router, implement [`DtnmaManagedRouter`](../../../src/routing/DtnmaManagedRouter.java), initialize `DtnmaAgent` with `eddSampler.setTrackDeliveryPreds(false)` and `Tier1/3` config, hook `checkReceiving()`, `getNextMessageToRemove()`, `tryOtherMessages()` (via `DtnmaRouter.sortCriticalFirst()` + `agent.allowNonDirectBulkForward()`), and `changedConnection()`/`transferDone()`.
2. **Add a New Leave-One-Out Mechanism Flag:** Add a boolean field inside [`DtnmaConfig.java`](../../../src/routing/DtnmaConfig.java) (copied in copy constructor and parsed in `loadFromSettings`), gate the target branch inside `DtnmaAgent` or `DtnmaSafetyShield`, create a thin `ManagedSnWNo<Flag>Router` preset, and add a unit test in `DtnmaUnitTests.java`.
