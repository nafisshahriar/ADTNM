# ADTNM Experimental & Reproducibility Tooling (`tools/`)

This directory contains scenario generators, smoke auditors, multi-core resumable campaign runners, statistical analyzers (Holm-Bonferroni FWER control), and publication figure scripts for **ADTNM** atop **The ONE Simulator**.

## 1. Python Environment Requirements

- **Python:** `>= 3.10`
- **Packages:** `numpy`, `scipy` (paired $t$-test, Wilcoxon signed-rank test, exact $t$-quantiles), `pandas`, `matplotlib >= 3.7`
  ```powershell
  pip install numpy scipy pandas matplotlib
  ```
- Set `$env:PYTHONDONTWRITEBYTECODE = '1'` before running scripts on Windows to avoid `__pycache__` clutter.

---

## 2. Principal Pipeline: Unified 24-Hour Suite (`suite24h`, `1,862` Runs)

The unified 24-hour campaign evaluates three-level decomposition (`Stock -> Static -> M2-Mob`), $3\times 3$ Buffer $\times$ TTL robustness, policy variants, 4-arm leave-one-out mechanism ablations, scalability (`N = 60..500`), and Kalman-filter congestion baselines (`KFCong`) over `19` matched prime seeds (`8101..8269`).

| Script | Purpose | Key Usage |
|---|---|---|
| `generate_suite24h_scenarios.py` | Regenerates `suite24h` `.txt` scenarios into `scenarios/suite24h/` and `../the-one/scenarios/suite24h/`. | `python tools\generate_suite24h_scenarios.py` |
| `audit_suite24h_smoke.py` | Audits `s1_b10m_t300` and `s2_control_ablation` reports for exact critical/bulk fate balance, Option E1 energy conservation, NaNs, and `MeanBufferOcc` timeline columns. | `python tools\audit_suite24h_smoke.py` |
| `run_suite24h_campaign.py` | Orchestrates resumable multi-worker headless runs using `parallel_batch_runner.py`, writes `campaign_status.json`, and computes `sha256_manifest.json`. | `python tools\run_suite24h_campaign.py --one-dir ..\the-one --dry-run` |
| `extract_suite24h_audit_summaries.py` | Parses 21-column `DtnmaAuditReport` traces at center (`s1_b10m_t300`, `s2_control_ablation`) into per-rule ARI counts and hourly timelines (`audit_rule_timeline_center.csv`). | `python tools\extract_suite24h_audit_summaries.py` |
| `build_suite24h_package.py` | Runs conservation/NaN checks across all `1,862` runs and computes all **202 predeclared paired tests** across `7` Holm-Bonferroni families (`F1`, `F1b`, `F2`, `F3`, `F3b`, `F4`, `F5`), emitting CSV tables, `integrity_audit_report.json`, and `SUMMARY_REPORT_24H.md`. | `python tools\build_suite24h_package.py` |
| `plot_suite24h_figures.py` | Renders the 6 publication figures (`fig1_three_level_decomposition` .. `fig6_mechanism_ablation_attribution`) in vector PDF + 600-DPI PNG. | `python tools\plot_suite24h_figures.py` |
| `parallel_batch_runner.py` | Core Python worker pool dispatching `core.DTNSim -b 1` JVMs with `--resume`, coprime sweep validation, and low-priority scheduling. | `python tools\parallel_batch_runner.py --scenario scenarios/suite24h/s1_b10m_t300.txt --workers 6 --dry-run` |

### Seven Predeclared Multiple-Testing Families (`suite24h`, `202` Tests Total)

| Family ID | $m$ | Stage(s) | Target vs. Comparators | Endpoints Tested |
|---|---:|---|---|---|
| `F1_Center24h_CrossSub` | `16` | `s1_b10m_t300` | `Managed{SnW, PRoPHETv2, MaxProp, Epidemic}` (`M2-Mob`) vs. Stock | `field_alive_end`, `crit_deliv_pct`, `bulk_deliv_pct`, `unique_critical_lost` |
| `F1b_Center24h_StaticControl` | `24` | `s1_b10m_t300` + `s2` | `Static` vs. `Stock` and `M2-Mob` vs. `Static` across all 4 substrates | `field_alive_end`, `crit_deliv_pct`, `bulk_deliv_pct` |
| `F2_Factorial3x3_CrossSub` | `96` | `s1_b{5,10,20}m_t{120,300,720}` | `Managed*` vs. Stock across 8 non-center `(Buffer, TTL)` cells | `field_alive_end`, `crit_deliv_pct`, `bulk_deliv_pct` |
| `F3_SnW_Policy_Ablation` | `12` | `s1_b10m_t300` + `s2` | `M2-Mob` vs. `{M2-SRL, EnergyOnly, BufferOnly, ReplicaOnly}` | `field_alive_end`, `crit_deliv_pct`, `bulk_deliv_pct` |
| `F3b_SnW_LeaveOneOut_Mechanism` | `12` | `s1_b10m_t300` + `s2b` | `Full M2-Mob` vs. `{NoShortContactCap, NoDenseClusterCap, NoPeerBackpressure, NoEnergyFloor}` | `field_alive_end`, `crit_deliv_pct`, `bulk_deliv_pct` |
| `F4_Scalability24h` | `36` | `s3_scale_{60,250,500}` + `N=126` | `M2-Mob` vs. `{Stock, Static, M2-SRL}` across `N in {60, 126, 250, 500}` | `field_alive_end`, `crit_deliv_pct`, `bulk_deliv_pct` |
| `F5_SotaBaseline24h` | `6` | `s1_b10m_t300` + `s5_sota_baseline` | `ManagedSnW` vs. `KFCongSnW` and `ManagedProphetV2` vs. `KFCongProphetV2` | `field_alive_end`, `crit_deliv_pct`, `bulk_deliv_pct` |

---

## 3. Earlier 12-Hour Multi-Mobility & Sensitivity Suite Tooling (Unpooled Archive)

Preserved strictly separately for reproducing the earlier 12-hour `1,216`-run multi-mobility (`Env1`, `WorkingDay`, `Disaster Relief`) and `176`-run sensitivity campaigns:

- `validate_mobility_scenarios.py` — validates structure and runs optional `--smoke` 10 s tests across `mob_*.txt`.
- `run_mobility_campaign.py` — resumable orchestrator for `mob_*.txt` into `reports/mobility_suite/`.
- `run_sensitivity_exploratory.py` — isolated orchestrator for `sens_*.txt` (`20/55 m` range, `0.75x/1.35x` energy).
- `analyze_mobility_campaign.py` & `plot_mobility_figures.py` — standalone Holm-Bonferroni analyzer (`8` families, `112` tests) and plotter for `reports/mobility_suite/`.
- `build_publication_package.py` & `plot_publication_figures.py` — 12-hour archive packager (`publication_package/`).
