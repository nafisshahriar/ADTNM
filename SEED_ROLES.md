# ADTNM Seed Governance & Experimental Isolation Record

To prevent post-hoc seed selection or parameter tuning on evaluation trajectories, confirmatory 24-hour campaigns, calibration pilots, and earlier 12-hour mobility archives follow a strict seed-partitioning and non-pooling discipline.

## 1. Unified 24-Hour Campaign Seed Partitions (`suite24h`)

| Role | Seeds (`MovementModel.rngSeed`) | Runs | Usage Policy |
|---|---|---:|---|
| **Development & Calibration** | `4001, 4003, 4007, 4009, 4021` | Pilots only | Bug hunting, energy-budget calibration, and smoke sanity checks. Never cited in confirmatory statistical tables. |
| **Principal 24-Hour Suite (`scenarios/suite24h/*.txt`)** | `8101, 8111, 8117, 8123, 8147, 8161, 8167, 8171, 8179, 8191, 8209, 8219, 8221, 8231, 8233, 8237, 8243, 8263, 8269` (`19` primes) | `1,862` | Reserved exclusively for the `15`-stage 24-hour evaluation (`s1_b*` `1,368`, `s2_control_ablation` `152`, `s2b_mech_ablation` `76`, `s3_scale_{60,250,500}` `228`, `s5_sota_baseline` `38`), analyzed across `7` predeclared Holm-Bonferroni families (`202` tests). Prime count `19` is coprime to router sweep counts (`2, 4, 8`). |

## 2. Earlier 12-Hour Multi-Mobility & Sensitivity Archive (Strictly Unpooled)

| Role | Seeds (`MovementModel.rngSeed`) | Runs | Usage Policy |
|---|---|---:|---|
| **12-Hour Multi-Mobility Suite (`mob_*.txt`)** | `8101..8269` (`19` primes) | `1,216` | Earlier `2,650–3,650 J` / `12 h` multi-mobility benchmark (`Env 1 Stress/Benign`, `WorkingDay`, `Disaster Relief`, `Cross-Substrate`, `Scale 60..500`). Analyzed strictly separately via `tools/analyze_mobility_campaign.py`; never pooled with `suite24h`. |
| **12-Hour Exploratory Sensitivity (`sens_*.txt`)** | `8101..8209` (first `11` primes) | `176` | Standalone range (`20/55 m`) and energy (`0.75x/1.35x`) sweeps around the 12-hour `Env 1 Stress` baseline. Kept strictly outside all confirmatory Holm-Bonferroni tables. |

## 3. Stochastic Scope & Verification Note

Across matched runs within each seed, only `MovementModel.rngSeed` varies across the `19` (or `11`) trajectories. `MessageEventGenerator`, `EnergyModel`, and host update schedules remain deterministic per scenario configuration. Paired differences $d_i = X_{A,i} - X_{B,i}$ therefore quantify controller robustness across independent mobility realizations under identical traffic and radio workloads. In `suite24h`, all `1,862` runs verified `max_crit_fate_err = 0.0`, `max_bulk_fate_err = 0.0`, `max_energy_cons_err_J = 0.000100 J`, and `0` primary KPI NaNs.
