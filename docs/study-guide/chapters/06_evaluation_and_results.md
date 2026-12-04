# Chapter 6: Configurations, Methodology & 24-Hour Empirical Findings

> **Authoritative Campaign Scope:** Unified 24-Hour Suite (**`suite24h`**) spanning **`1,862 / 1,862` completed runs** across `15` stages (`n = 19` matched prime mobility seeds `8101..8269`), **`202` predeclared Holm-Bonferroni tests across `7` families (`F1`, `F1b`, `F2`, `F3`, `F3b`, `F4`, `F5`)**, `0.0` critical/bulk message-fate conservation errors (`crit_fate_err = 0.0`, `bulk_fate_err = 0.0`), `max_energy_cons_err_J = 0.000100 J`, and `0` primary KPI NaNs ([`integrity_audit_report.json`](../data/suite24h/integrity_audit_report.json)).

---

## 1. Seed Governance, Experimental Physics & Scenario Stages

### Matched Seed Discipline (`Figure 14`)
1. **Confirmatory 24h Seed Pool (`suite24h`, `1,862` runs):** `19` primes `8101..8269` (`8101, 8111, 8117, 8123, 8147, 8161, 8167, 8171, 8179, 8191, 8209, 8219, 8221, 8231, 8233, 8237, 8243, 8263, 8269`), coprime to router sweep counts `{2, 4, 8}`.
2. **Dev/Calibration Pool (`4001..4021`):** Used purely during early debugging and energy-budget sizing; never included in confirmatory tables.
3. **Strict Non-Pooling Rule:** Earlier 12-hour multi-mobility (`mob_*.txt`, `1,216` runs) and exploratory sensitivity (`sens_*.txt`, `176` runs) archives used different mission duration (`12 h`), battery energy budgets (`2,650–3,650 J`), energy-horizon settings (`mobHorizonSec = 0.0`), and Manager downlink waves (`Events W1–W3`), and are **never pooled** with `suite24h`.

![Seed Isolation and Statistical Family Governance](../figures/svg/fig14_seed_governance.svg)

### Unified 24-Hour Scenario Physics (`scenarios/suite24h/`)
- **Topology & Fleet (`N = 126` Center):** Helsinki street network (`4,500 x 3,400 m`), `86,400 s` (`24 h`), `0.5 s` tick, `1,000 s` warmup. `120` battery-constrained field agents (`40` pedestrians `0.5–1.5 m/s`, `40` cars `2.7–13.9 m/s`, `34` delivery/patrol vehicles `2.5–11.5 m/s`, `6` trams `7–10 m/s` with `3x` buffer and `10M/1000m` radio) + `6` wall-powered `mgr` sinks (`500 kJ`, excluded from `field_alive_end` and field energy denominators).
- **Option E1 Battery & Radio Model:** `initialEnergy = 5,300–7,300 J`, `scanEnergy = 0.05 J/s` (`4,320 J` 24h idle floor; `1.46x` ratio), `scanResponseEnergy = 0.02 J`, `transmitEnergy = 0.90 J/s` (`250 kB/s` Bluetooth `35 m` -> `3.6 uJ/byte` physical control TX debit for beacons & ACKs).
- **Non-Stationary Traffic (`downlink_created = 0`):** Baseline bulk (`400–700 KB / 14–20 s`), routine telemetry (`32–64 KB / 30–45 s`), uplink critical faults (`16–32 KB / 90–140 s`, `755.0` attempted/run), plus **Event A** (`7,200–7,800 s`, `1–2 s` interval), **Event B** (`21,600–25,200 s`, `2–3 s`), **Event C** (`43,200–54,000 s`, `5–8 s`) -> `11,788` bulk attempts/run.

| Stage Group (`scenarios/suite24h/*.txt`) | Stage Directories (`15` Total) | Configurations Evaluated | Runs (`x19`) | Family (`m`) |
|---|---|---|---:|---|
| **Slice 1 Center & `3x3` Factorial** | `s1_b10m_t300` + 8 `s1_b{5,10,20}m_t{120,300,720}` | `4` Stock/Managed pairs (`SnW`, `PRoPHETv2`, `MaxProp`, `Epidemic`) | `1,368` | `F1 (16)`, `F2 (96)` |
| **Slice 2 Control & Variant Ladder** | `s2_control_ablation` (`s2_control_ablation_b10m_t300.txt`) | `Managed*Static` (`4` substrates) + `ManagedSnW{Srl,EnergyOnly,BufferOnly,ReplicaOnly}` | `152` | `F1b (24)`, `F3 (12)` |
| **Slice 2b Leave-One-Out Mechanism Ablation** | `s2b_mech_ablation` (`s2b_mech_ablation_b10m_t300.txt`) | `ManagedSnWNo{ShortContactCap,DenseClusterCap,PeerBackpressure,EnergyFloor}` | `76` | `F3b (12)` |
| **Slice 3 Scalability (`N = 60, 250, 500`)** | `s3_scale_60`, `s3_scale_250`, `s3_scale_500` (+ center `N=126`) | `SnW`: `Stock`, `Static`, `M2-SRL`, `M2-Mob` (`B = 10M/30M, TTL = 300m`) | `228` | `F4 (36)` |
| **Slice 5 SOTA Kalman Baseline** | `s5_sota_baseline` (`s5_sota_baseline_b10m_t300.txt`) | `KFCongSnWRouter` & `KFCongProphetV2Router` vs `Managed{SnW,ProphetV2}` | `38` | `F5 (6)` |

---

## 2. Finding 1 — Three-Level Causal Decomposition (`F1` & `F1b`, Center `N = 126`)

Evaluating `Stock` (Level 1) -> `Static` (`M0_STATIC`, Tier 1, Level 2) -> `M2-Mob` (Level 3) across all four routing substrates at `(10M/30M, 300m, n=19)` separates *buffer protection* from *adaptive energy/traffic governance*:

| Substrate | Level | Field Alive (`/120`) | CritDel (`%`, $\Delta$ Prev) | BulkDel (`%`, $\Delta$ Prev) | Uniq Crit Evicted | Uniq Crit `InBufAtEnd` | Overhead |
|---|---|---:|---:|---:|---:|---:|---:|
| **SnW** | Stock | `51.95` | `76.35%` | `72.92%` | `96.1` (`117.3` lost) | `70.4` | `6.3` |
| | Static (`Static - Stock`) | `51.95` (`+0.00 ns`) | `91.45%` (`+15.10 ***`) | `75.18%` (`+2.26 ***`) | `0.0` | `64.4` | `6.0` |
| | **M2-Mob** (`M2 - Static`) | **`106.37`** (`+54.42 ***`) | **`96.92%`** (`+5.47 ***`) | **`76.34%`** (`+1.15 ***`) | **`0.0`** | **`22.9`** | **`3.6`** |
| **PRoPHETv2** | Stock | `0.05` | `21.86%` | `21.44%` | `249.2` | `277.2` | `66.0` |
| | Static (`Static - Stock`) | `0.16` (`+0.11 ns`) | `49.30%` (`+27.44 ***`) | `25.30%` (`+3.86 ***`) | `0.0` | `382.6` | `60.5` |
| | **M2-Mob** (`M2 - Static`) | **`24.89`** (`+24.74 ***`) | **`84.35%`** (`+35.05 ***`) | **`43.55%`** (`+18.25 ***`) | **`0.0`** | **`118.2`** | **`30.6`** |
| **MaxProp** | Stock | `0.00` | `39.10%` | `41.05%` | `249.6` | `169.6` | `36.6` |
| | Static (`Static - Stock`) | `0.00` (`+0.00 ns`) | `42.73%` (`+3.63 ***`) | `41.66%` (`+0.61 ***`) | `0.0` | `432.3` | `37.0` |
| | **M2-Mob** (`M2 - Static`) | **`0.21`** (`+0.21 ns`) | **`63.37%`** (`+20.64 ***`) | `39.48%` (`-2.18 ***`) | **`0.0`** | **`276.5`** | **`32.4`** |
| **Epidemic** | Stock | `0.00` | `22.29%` | `17.68%` | `242.5` | `276.9` | `189.2` |
| | Static (`Static - Stock`) | `0.00` (`+0.00 ns`) | `45.24%` (`+22.94 ***`) | `22.08%` (`+4.40 ***`) | `0.0` | `413.5` | `151.0` |
| | **M2-Mob** (`M2 - Static`) | **`5.74`** (`+5.74 ***`) | **`73.29%`** (`+28.05 ***`) | **`31.18%`** (`+9.09 ***`) | **`0.0`** | **`201.7`** | **`66.2`** |

1. **Level 2 (`Static`) Removes Buffer Loss Only:** `M0_STATIC` drives `buffer_evicted_unique = 0.0` everywhere, boosting CritDel (`+3.63` to `+27.44 pp`), yet produces **zero survival gain** (`+0.00` to `+0.11` nodes, `ns`)—leaving `64.4–432.3` critical messages stranded inside dead nodes (`InBufAtEnd`).
2. **Level 3 (`M2-Mob`) Unlocks Survival & Rescues Stranded Messages:** On SnW, data-TX energy falls **`-39.1%`** (`1,879.7 -> 1,145.2 J/node`), surviving field nodes double (`51.95 -> 106.37`), dead-node stranding drops `64.4 -> 22.9`, and critical delivery reaches **`96.92%`**. Even on PRoPHETv2 and Epidemic, cutting mid-run death halves stranded alerts (`382.6 -> 118.2`, `413.5 -> 201.7`).

![Three-Level Architectural and Policy Decomposition](../figures/png/fig15_three_level_decomposition.png)

![Critical Message Fate Partition and Paired Effect Sizes](../figures/png/fig17_critical_fate_and_effects.png)

---

## 3. Finding 2 — `3x3` Buffer x TTL Factorial Robustness (`F2`, `1,368` Runs) & Failure Boundaries

Across all **`36` factorial cells** (`Buffer in {5M, 10M, 20M}` x `TTL in {120m, 300m, 720m}` x `4` substrates, `684` managed runs), **`unique_critical_lost` is strictly `0.0` everywhere**, and CritDel (`755` attempted denominator) gains **`+11.45` to `+67.80 pp ***`** (`19/0/0`):

- **SnW (`8/9` cells win all 3 KPIs):** Alive `+45.16` to `+68.68 ***`, CritDel `93.71%–97.30%`, BulkDel `+1.71` to `+3.67 pp ***` (except `(20M, 120m)` where `L=4` conservative capping slows 2h bulk diffusion slightly `-1.21 pp ***`: `83.19% -> 81.98%`).
- **PRoPHETv2 (`9/9` cells win all 3 KPIs):** Alive `+12.37` to `+39.37 ***`, CritDel `+50.60` to `+67.80 pp ***` (`75.50%–88.16%`), BulkDel `+2.84` to `+35.07 pp ***`. Notice in `(5M, 720m)` extreme small buffer + 12h lifetime, un-ACKed criticals trigger source creation rejections (included cleanly in the `attempted` denominator while still doubling delivery `20.40% -> 75.50%`).
- **Epidemic (`9/9` cells win CritDel & Alive):** Alive `+0.74 *` to `+17.32 ***`, CritDel `+38.93` to `+57.78 pp ***`, BulkDel `+0.12 pp ns` (`5M, 720m`) to `+32.46 pp ***` (`20M, 300m`).
- **MaxProp Honest Failure Boundary:** Hop-threshold flooding drains field batteries regardless of management (`0.16–0.63/120` alive, `ns` in `8/9` cells). `SoC < 0.20` critical protection gains `+20.42` to `+30.76 pp ***` CritDel while trading `-1.99` to `-4.75 pp ***` BulkDel in `10–20M` regimes (`+0.50` to `+0.99 pp` at `5M`).

![3x3 Buffer x TTL Factorial Heatmaps](../figures/png/fig16_factorial_3x3_heatmaps.png)

---

## 4. Finding 3 — Policy Variants (`F3`) & 4-Arm Leave-One-Out Mechanism Attribution (`F3b`)

At the center SnW configuration (`n = 19`), disabling **exactly one** active rule at a time (`s2b_mech_ablation`, Holm $m=12$) isolates true single-mechanism causation atop `Static`:

| Configuration (`s1` / `s2` / `s2b`) | Field Alive (`/120`) | `M2-Mob` $\Delta$ Alive | CritDel (`%`) | BulkDel (`%`) | `M2-Mob` $\Delta$ Bulk (`pp`) | Causal Interpretation |
|---|---:|---:|---:|---:|---:|---|
| **Full `M2-Mob` (`JOINT`)** | **`106.37`** | — | **`96.92%`** | `76.34%` | — | Reference joint policy (`11.21` ahead of `M2-SRL` `95.16`) |
| `NoShortContactCap` (`BufferOnly`) | `102.89` | **`+3.47 ± 1.14 ***`** | `96.82%` | `75.23%` | **`+1.10 ± 0.16 ***`** | Isolates contact-duration cap + `P5` sparse boost |
| `NoDenseClusterCap` | `104.11` | **`+2.26 ± 0.80 ***`** | `96.77%` | `75.18%` | **`+1.16 ± 0.15 ***`** | Isolates proactive dense cluster `P2` capping |
| **`NoPeerBackpressure`** | **`92.58`** | **`+13.79 ± 1.15 ***`** | `96.30%` | `71.84%` | **`+4.50 ± 0.19 ***`** | **#1 contributor across survival, crit & bulk** |
| **`NoEnergyFloor`** | `102.26` | **`+4.11 ± 0.86 ***`** | `96.81%` | **`81.82%`** | **`-5.49 ± 0.08 ***`** | Explicit **survival-vs-bulk** trade-off (`SoC < 0.20`) |
| `M2-SRL` (Rules baseline, `F3`) | `95.16` | `+11.21 ± 0.98 ***` | `96.40%` | `72.67%` | `+3.66 ± 0.18 ***` | Low-speed cluster gate misses congested moving vehicles |

*Transparent Disclosure on Slice 2 Variants:* `ReplicaOnly` (`106.00` alive, `76.24%` bulk) is statistically indistinguishable from `Full M2-Mob` ($p_{\text{Holm}} = 0.903$) because `ENERGY_HORIZON_*` lookahead remains dormant (`ttdRatio >= 1.86 > 1.10`) under `mobHorizonSec = 600 s` and `5,300–7,300 J` batteries.

![Mechanism Ablation and Attribution](../figures/png/fig20_mechanism_ablation_attribution.png)

---

## 5. Finding 4 — 24-Hour Temporal Dynamics, Scalability (`N = 60..500`, `F4`) & 5-Axis Overhead

Across 24 hours (`Figure 18`), adaptive throttling curbs transmission burn continuously across shocks `Events A/B/C` while holding `MeanSoC` far above Stock. Across fleet sizes `N = 60..500` (`Figure 19`, `F4`, `n=19`):

| Configuration | Field Alive (`Stock -> Managed`) | Managed Crit / Bulk (`%`) | CPU Mean / p95 / p99 (`us`) | Per-Node RAM | Control Traffic (`%` Payl.) | Option E1 Ctrl TX (`%` Field E) | Churn (`sw/n-h`) / Ovrd (`%`) |
|---|---|---|---|---:|---:|---:|---|
| **SnW `N=60`** | `36.05 -> 54.11 / 57` (`+18.05 ***`) | `97.08%` / `79.60%` | `14.8 / 29.4 / 43.0` | `15.6 KB` | `0.51%` | `0.013%` (`39.1 J`) | `13.1` / `0.05%` |
| **SnW `N=126`** | `51.95 -> 106.37 / 120` (`+54.42 ***`) | `96.92%` / `76.34%` | `14.3 / 24.2 / 34.7` | `18.8 KB` | `0.81%` | `0.019%` (`124.2 J`) | `14.5` / `0.07%` |
| **SnW `N=250`** | `109.63 -> 210.00 / 238` (`+100.37 ***`) | `97.32%` / `76.81%` | `16.8 / 29.0 / 41.6` | `24.8 KB` | `1.54%` | `0.035%` (`450.7 J`) | `13.6` / `0.07%` |
| **SnW `N=500`** | `311.79 -> 461.32 / 476` (`+149.53 ***`) | `97.84%` / `84.03%` | `21.5 / 38.6 / 58.3` | `37.0 KB` | `3.47%` | `0.070%` (`1,778.1 J`) | `11.7` / `0.06%` |

State RAM scales linearly (`12.68 + 0.0485 * N` KB/node, $R^2 = 0.99999$), CPU stays `<= 24.4 us` mean across all `4` substrates at `N = 126`, and `M2-Mob` beats `M2-SRL` (`+1.22` to `+4.31 pp ***` Bulk, `+12.1` to `+31.8` alive) through `N = 500`.

![24-Hour Temporal Dynamics Across Events A, B, C](../figures/png/fig18_temporal_dynamics_24h.png)

![Scalability N=60..500 and Five-Axis Resource Overhead](../figures/png/fig19_scalability_and_overhead.png)

---

## 6. Finding 5 — Comparison Against Kalman-Filter Congestion SOTA (`KFCong`, `F5`)

At center `(10M/30M, 300m, N=126, n=19)`, comparing against single-class Kalman congestion control (`KFCongSnWRouter` & `KFCongProphetV2Router` without priority separation or beacons):
- **`M2-Mob` vs `KFCongSnW`:** **`+48.37 ± 1.43` alive** (`106.37` vs `58.00`, $g_z = +15.62$, `19/0/0`, $p_{\text{Holm}} = 8.35\times 10^{-23}$), **`+19.39 ± 0.90 pp` CritDel** (`96.92%` vs `77.53%`), trading `-2.01 ± 0.18 pp` BulkDel (`76.34%` vs `78.35%`) because `KFCongSnW` keeps relaying bulk until batteries die while evicting `93.7` unique critical alerts.
- **`M2-Mob` vs `KFCongProphetV2`:** Wins **all three** KPIs across `19/19` seeds — **`+24.32 ± 0.90` alive** (`24.89` vs `0.58`), **`+50.72 ± 0.66 pp` CritDel** (`84.35%` vs `33.63%`, stopping `156.2` critical evictions), and **`+5.64 ± 0.26 pp` BulkDel** (`43.55%` vs `37.91%`).

---

## 7. Unpooled Archive Note (12-Hour Multi-Mobility & Sensitivity Suites)

An earlier 12-hour evaluation (`mob_*.txt` `1,216` runs across Helsinki Stress/Benign, WorkingDay `10,000 x 8,000 m`, Disaster Relief `1,000 x 1,000 m`, plus isolated sensitivity sweeps `sens_range_{20m,55m}` and `sens_energy_{075x,135x}`) confirmed consistent regime trends (`0.0` critical loss, `+18.42` alive over `M2-SRL` in 12h Env 1 Stress) and remains preserved separately in `tools/analyze_mobility_campaign.py` without pooling into `suite24h`.
