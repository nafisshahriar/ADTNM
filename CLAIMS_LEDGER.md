# ADTNM Predeclared Claims Ledger (Unified 24-Hour Framework Evaluation)

All statistical hypothesis tests are evaluated under predeclared Holm–Bonferroni family-wise error rate control across matched mobility seeds (`n = 19` primes `8101..8269`).

## 1. Unified 24-Hour Evaluation Matrix (`scenarios/suite24h/`, `1,862` Runs)

- **Topology & Duration:** Helsinki Urban VDTN (`4500 x 3400 m`, `endTime = 86,400 s` = 24 h, `updateInterval = 0.5 s`, `warmup = 1000 s`).
- **Energy Budget (Physics-Matched to 24 h):** `initialEnergy = 5,300–7,300 J` (`scanEnergy = 0.05 J/s`, `scanResponseEnergy = 0.02 J`, `transmitEnergy = 0.90 J/s`, exact `1.46x` battery-to-scan stress ratio). Option E1 physical control-energy debit is active for beacons (`16 B`) and ACKs (`4 B`).
- **Control Plane:** Pure local distributed management (`M2_MOBILITY_AWARE`), zero Manager downlink waves (`downlink_created = 0`).
- **Stress Events:** Event A (`t = 7,200..7,800 s`), Event B (`t = 21,600..25,200 s`), Event C (`t = 43,200..54,000 s`), `eventHorizon = 3,600 s`.
- **Copy Parity:** `SprayAndWaitRouter.nrofCopies = 6` (`binaryMode = true`), matched by `ManagedSprayAndWaitRouter` (`L_crit = 6`).

## 2. Predeclared Confirmatory Holm–Bonferroni Families (`202` Tests Total)

| Family ID | Tests ($m$) | Scenario Slice | Target vs. Comparators | Endpoints Tested |
|---|---:|---|---|---|
| **F1_Center24h_CrossSub** | `16` | `s1_b10m_t300` (`N=126`, `B=10M/30M`, `T=300m`) | `Managed{SprayAndWait, ProphetV2, MaxProp, Epidemic}` (`M2-Mob`) vs. stock counterparts | `field_alive_end`, `critical_delivery_prob`, `bulk_delivery_prob`, `unique_critical_lost` |
| **F1b_Center24h_StaticControl** | `24` | `s1_b10m_t300` + `s2_control_ablation_b10m_t300` | `M2-Mob` vs. `Static` (`M0_STATIC`, `staticBackpressure=false`) AND `Static` vs. `Stock` across `{SnW, ProphetV2, MaxProp, Epidemic}` | `field_alive_end`, `critical_delivery_prob`, `bulk_delivery_prob` |
| **F2_Factorial3x3_CrossSub** | `96` | `s1_b{5,10,20}m_t{120,300,720}` (8 non-center cells) | `Managed{SnW, ProphetV2, MaxProp, Epidemic}` (`M2-Mob`) vs. stock counterparts across all 8 non-center `(Buffer, TTL)` regimes | `field_alive_end`, `critical_delivery_prob`, `bulk_delivery_prob` |
| **F3_SnW_Policy_Ablation** | `12` | `s1_b10m_t300` + `s2_control_ablation_b10m_t300` | `ManagedSprayAndWaitRouter` (`M2-Mob`) vs. `{ManagedSnWSrl, ManagedSnWEnergyOnly, ManagedSnWBufferOnly, ManagedSnWReplicaOnly}` | `field_alive_end`, `critical_delivery_prob`, `bulk_delivery_prob` |
| **F3b_SnW_LeaveOneOut_Mechanism** | `12` | `s1_b10m_t300` + `s2b_mech_ablation_b10m_t300` | `ManagedSprayAndWaitRouter` (`Full M2-Mob`) vs. `{ManagedSnWNoShortContactCap, ManagedSnWNoDenseClusterCap, ManagedSnWNoPeerBackpressure, ManagedSnWNoEnergyFloor}` | `field_alive_end`, `critical_delivery_prob`, `bulk_delivery_prob` |
| **F4_Scalability24h** | `36` | `s3_scale_{60,250,500}` + center `N=126` (`B=10M/30M`, `T=300m`) | `ManagedSprayAndWaitRouter` (`M2-Mob`) vs. `{SprayAndWait, ManagedSnWStatic, ManagedSnWSrl}` across `N in {60, 126, 250, 500}` | `field_alive_end`, `critical_delivery_prob`, `bulk_delivery_prob` |
| **F5_SotaBaseline24h** | `6` | `s1_b10m_t300` + `s5_sota_baseline_b10m_t300` | `ManagedSprayAndWaitRouter` vs. `KFCongSnWRouter` and `ManagedProphetV2Router` vs. `KFCongProphetV2Router` | `field_alive_end`, `critical_delivery_prob`, `bulk_delivery_prob` |

## 3. Statistical Reporting Rules

- Every test reports `n = 19` matched seeds, paired mean delta, 95% t-confidence interval, Hedges' $g_z$, Win/Loss/Tie (`W/L/T`), raw two-sided paired $t$-test $p_t$, raw Wilcoxon signed-rank $p_w$, and Holm-adjusted $p_{\text{Holm}}$ within its predeclared family.
- Non-significant differences ($p_{\text{Holm}} \ge 0.05$) are never interpreted as equivalence; zero observed losses in finite samples are never claimed as zero failure probability under arbitrary out-of-distribution stress.
