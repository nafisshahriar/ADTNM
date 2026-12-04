# Chapter 8: Design Evolution, Empirical Post-Mortems & ADRs

> **Scope:** Documents how ADTNM evolved into a composable Three-Layer management framework (`suite24h`: `1,862` runs, `202` statistical tests), alongside six engineering post-mortems and six Architectural Decision Records (`ADRs`).

---

## 1. Engineering Evolution Across Four Stages

| Stage | Core Architectural Step | Empirically Validated Lesson |
|---|---|---|
| **Stage 1: Critical Priority & ACK Pruning** | Added `4`-tier critical-first transfer scheduling, incoming byte reservation, and `4 B` delayed `ACK` duplicate pruning inside `DtnmaRouter` | Separating critical protection from redundant replica retention eliminates `unique_critical_lost` under buffer saturation (`0.0` evicted). |
| **Stage 2: Composable Substrate Pivot** | Extracted `DtnmaAgent`, `DtnmaManagedRouter`, and thin `Managed*Router` adapters (`mean = 245.8` LOC), disabling internal PRoPHET (`trackDeliveryPreds = false`) | Governs `SprayAndWait`, `PRoPHETv2`, `MaxProp`, and `Epidemic` uniformly without copying or mutating native forwarding logic. |
| **Stage 3: Telemetry & Mobility Coordination (`M2-Mob`)** | Elevated `15` EDDs (`contactDurationMean`, `ictEff`, `encounterRate`, `Energy-TTD`), closed-form coordination, and multi-mobility benchmarking (`mob_*.txt`) | Keying on contact duration and density/queue eliminates the low-speed blindness of `M2-SRL`, lifting SnW survival and bulk throughput cleanly. |
| **Stage 4: `24 h` Causal Decomposition, Option E1 & SOTA Baselines (`suite24h`)** | Added Option E1 physical TX energy accounting (`EnergyModel`), 6-way mutually exclusive message-fate accounting, `Managed*Static` (`Tier 1`), `4`-arm leave-one-out presets, and `KFCong` SOTA baselines across `1,862` 24-hour runs | Separated static buffer protection (`0.0` evicted, `0` survival gain) from adaptive resource governance (`2x` survival), pinpointed beacon peer backpressure (`+13.79` alive) as the primary driver, and quantified trade-offs against Kalman control (`KFCong`). |

---

## 2. Six Empirical Engineering Post-Mortems

### PM-1: Unintended Over-Throttling & `CritQ` Separation (`DtnmaSafetyShield`)
Early rules checked only aggregate queue occupancy `Q` without separating `CRITICAL_FAULT_` saturation (`CritQ`), causing healthy relays carrying bulk traffic to freeze into `SAFE_EMERGENCY_HOLD` (`P0`). Separating `CritQ >= 0.35 / 0.50` thresholds in `DtnmaSafetyShield` cut idle `P0` hold overrides down cleanly (`0.06%–0.51%` overrides across `suite24h`).

### PM-2: Pre-Decision Atomic Snapshots & `100%` `ARI` Traceability
Within-tick packet transfers previously altered buffer ratios between policy evaluation and audit logging. Locking an immutable pre-decision telemetry snapshot before evaluating `M2-Mob`/`SRL` and `DtnmaSafetyShield` ensures exact `100.00%` (`traceable_ari_ratio: 1.0000`) audit reproducibility.

### PM-3: Resolving Slice-2 Variant Equivalence & Dormant `Energy-TTD`
A forensic code and audit-log trace across `6.87M` 1-Hz decisions revealed why Slice-2 `BufferOnly` (`102.89` alive), `EnergyOnly` (`103.53`), and `ReplicaOnly` (`106.00` vs `Full M2-Mob` `106.37`, $p_{\text{Holm}}=0.903$) differed modestly: all four share the active autonomic core (`soc < 0.20 -> P0`, queue surge throttle, dense-cluster `P2`, peer backpressure), while under `mobHorizonSec = 600 s` and `5,300–7,300 J` batteries any alive node above `SoC = 0.20` has $\ge 1,060\text{ J}$ ($\text{ttdRatio} \ge 1.86 > 1.10$), keeping `ENERGY_HORIZON_*` dormant (`0` firings). Rather than retroactively retuning thresholds to force firings, ADTNM documents `Energy-TTD` dormancy transparently and added the **4-arm leave-one-out ablation (`s2b_mech_ablation`, `F3b`)** to isolate every active rule cleanly.

### PM-4: Option E1 Exact Physical Control Energy Accounting (`EnergyModel.java`)
Early simulator versions counted control beacon bytes logically without debiting `EnergyModel` watt-seconds. Adding `reduceControlEnergy()` (`3.6 uJ/B` on `250 kB/s` `0.90 W` radio) plus separate accumulators (`scan`, `discovery`, `dataTx`, `ctrlTx`) in `EnergyModel.java` yields exact conservation (`<= 0.000100 J`) across all `1,862` runs—establishing that full control TX energy is only `0.013%–0.070%` of total field spend (`N = 60..500`).

### PM-5: Mutually Exclusive 6-Way Fate Accounting & `attempted` Common Denominator
In `(5 MB, 720 min)` extreme small-buffer runs, un-ACKed critical accumulation causes `ManagedEpidemic` and `ManagedProphetV2` to reject new creations at source (`SourceRejected`). Using `critical_created` as denominator artificially inflates delivery ratios by dropping rejected messages; switching primary KPIs in `DtnmaMetricsReport.java` (`F1–F5`) to the invariant **`critical_attempted` (`755`)** and **`bulk_attempted` (`11,788`)** common denominators ensures zero survival/selection distortion (`max_crit_fate_err = 0.0`).

### PM-6: Why `M2-Mob` Beats `M2-SRL` (`+11.21` Alive, `+3.66 pp` Bulk)
`rules_vdtn.txt` gates `VDTN_TRAFFIC_JAM` on `EDD_NODE_SPEED < 2.0 m/s`, firing mainly on stopped pedestrians/parked cars (`12.69%` ticks) while missing congested moving cars and brief `5–10 s` encounters. `M2-Mob` replaces the speed gate with contact-duration capping (`durMean < 12 s`), dropping stale forwards early and cutting switching churn (`14.53` vs `20.66 sw/node-h`).

---

## 3. Architectural Decision Records (`ADRs`)

| ADR | Architectural Decision | Rejected Alternative | Primary Rationale |
|---|---|---|---|
| **ADR-01** | **Three-Layer Adapter Composition (`DtnmaManagedRouter`)** | Rewriting forwarding subclasses from scratch | Preserves native Spray/PRoPHET/MaxProp/Epidemic logic (`trackDeliveryPreds=false`) with `201–305` LOC adapters + shared `DtnmaAgent`. |
| **ADR-02** | **Finite `8`-Profile Catalog (`P0–P7`)** | Continuous unquantized tuning of `L` and `Δ` | Enables $O(8)$ bitmask safety decidability (`S1–S4`) and human-readable `ARI` audit logs. |
| **ADR-03** | **Three-Level Decomposition (`Stock -> Static -> M2-Mob`)** | Comparing adaptive control solely to unmodified stock | Separates buffer-protection gains (`Level 2`) from energy/backpressure survival gains (`Level 3`) across all `4` substrates. |
| **ADR-04** | **4-Arm Leave-One-Out Isolation (`F3b`)** | Relying solely on additive `mobAblationMode` presets | Disables one active rule at a time (`NoPeerBackpressure`, `NoEnergyFloor`, etc.), attributing `+13.79` alive to peer gating cleanly. |
| **ADR-05** | **Option E1 Energy & 6-Way Fate Conservation** | Logical-only control overhead or `created`-only ratios | Enforces physical watt-second parity (`<= 1e-4 J`) and zero accounting leaks (`crit_fate_err = 0.0`) under source rejections. |
| **ADR-06** | **Strict Unpooled Campaign Separation (`SEED_ROLES.md`)** | Pooling 12h mobility & 24h runs or tuning on held-out seeds | Keeps `suite24h` (`1,862` runs, `8101..8269`) and the 12h archive statistically clean and byte-auditable. |
