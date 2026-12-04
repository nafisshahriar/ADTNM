# Unified 24-Hour ADTNM Evaluation Summary (`suite24h`)

- **Generated UTC:** `2026-12-02T23:13:12Z`
- **Completed Runs Verified:** `1862 / 1,862` (`100%` complete across all 15 stages: `s1_b*` `1,368/1,368`, `s2_control_ablation` `152/152`, `s2b_mech_ablation` `76/76`, `s3_scale_60` `76/76`, `s3_scale_250` `76/76`, `s3_scale_500` `76/76`, `s5_sota_baseline` `38/38`)
- **Conservation Checks:** `max_crit_fate_err = 0.0`, `max_bulk_fate_err = 0.0`, `max_energy_cons_err_J = 0.000100 J`, primary KPI NaNs = `{'field_alive_end': 0, 'critical_delivery_prob': 0, 'bulk_delivery_prob': 0, 'unique_critical_lost': 0, 'field_energy_spent_total_J': 0, 'ms_overhead_ratio': 0}`.

## Family F3b: 4-Arm Leave-One-Out Mechanism Ablation (`ManagedSprayAndWaitRouter`, `n = 19`, Holm $m=12$)

| Comparison | Metric | Full M2-Mob Mean | Ablated Mean | Paired $\Delta \pm 95\%$ CI | Hedges' $g_z$ | W/L/T | $p_{\text{Holm}}$ | Sig |
|---|---|---:|---:|---:|---:|:---:|---:|:---:|
| M2-Mob vs NoShortContactCap | `field_alive_end` | 106.37 | 102.89 | +3.47 ± 1.14 | +1.41 | 17/1/1 | 2.51e-05 | *** |
| M2-Mob vs NoShortContactCap | `crit_deliv_pct` | 96.92 | 96.82 | +0.10 ± 0.09 | +0.51 | 13/3/3 | 3.26e-02 | * |
| M2-Mob vs NoShortContactCap | `bulk_deliv_pct` | 76.34 | 75.23 | +1.10 ± 0.16 | +3.17 | 19/0/0 | 1.93e-10 | *** |
| M2-Mob vs NoDenseClusterCap | `field_alive_end` | 106.37 | 104.11 | +2.26 ± 0.80 | +1.30 | 17/0/2 | 5.12e-05 | *** |
| M2-Mob vs NoDenseClusterCap | `crit_deliv_pct` | 96.92 | 96.77 | +0.15 ± 0.09 | +0.82 | 13/2/4 | 4.55e-03 | ** |
| M2-Mob vs NoDenseClusterCap | `bulk_deliv_pct` | 76.34 | 75.18 | +1.16 ± 0.15 | +3.57 | 19/0/0 | 3.08e-11 | *** |
| M2-Mob vs NoPeerBackpressure | `field_alive_end` | 106.37 | 92.58 | +13.79 ± 1.15 | +5.52 | 19/0/0 | 1.84e-14 | *** |
| M2-Mob vs NoPeerBackpressure | `crit_deliv_pct` | 96.92 | 96.30 | +0.62 ± 0.14 | +2.01 | 18/0/1 | 2.07e-07 | *** |
| M2-Mob vs NoPeerBackpressure | `bulk_deliv_pct` | 76.34 | 71.84 | +4.50 ± 0.19 | +10.71 | 19/0/0 | 1.58e-19 | *** |
| M2-Mob vs NoEnergyFloor | `field_alive_end` | 106.37 | 102.26 | +4.11 ± 0.86 | +2.19 | 19/0/0 | 6.38e-08 | *** |
| M2-Mob vs NoEnergyFloor | `crit_deliv_pct` | 96.92 | 96.81 | +0.11 ± 0.08 | +0.59 | 10/2/7 | 2.88e-02 | * |
| M2-Mob vs NoEnergyFloor | `bulk_deliv_pct` | 76.34 | 81.82 | -5.49 ± 0.08 | -29.96 | 0/19/0 | 1.65e-27 | *** |
