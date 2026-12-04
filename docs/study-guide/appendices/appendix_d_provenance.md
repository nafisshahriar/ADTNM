# Appendix D: Programmatic Provenance Ledger (`suite24h`)

Every quantitative number across Chapters `01`–`08`, Worked Examples `1`–`6`, and Figures `15`–`20` traces programmatically without manual edits to the frozen 24-hour datasets staged inside [`docs/study-guide/data/suite24h/`](../data/suite24h/):

- **[`SUMMARY_REPORT_24H.md`](../data/suite24h/SUMMARY_REPORT_24H.md)** & **[`integrity_audit_report.json`](../data/suite24h/integrity_audit_report.json):** Generated `2026-12-02T23:13:12Z` by `tools/build_suite24h_package.py` over `1,862 / 1,862` completed runs (`15` stages, `0` provisional stages, `max_crit_fate_err = 0.0`, `max_bulk_fate_err = 0.0`, `max_energy_cons_err_J = 0.000100`, `0` primary KPI NaNs, RAM OLS fit `slope = 0.04854 KB/node`, `intercept = 12.684 KB`, `R^2 = 0.999991`).
- **[`table_kpi_dictionary.md`](../data/suite24h/table_kpi_dictionary.md):** Exact numerator/denominator definitions for all `A–F` KPIs.
- **Statistical Hypothesis Family Tables (`n = 19`, Holm–Bonferroni `p_holm`, `202` total tests):**
  - [`table_F1_center_cross_sub.csv`](../data/suite24h/table_F1_center_cross_sub.csv) (`m = 16`, center `M2-Mob` vs Stock across 4 substrates)
  - [`table_F1b_three_level_decomp.csv`](../data/suite24h/table_F1b_three_level_decomp.csv) (`m = 24`, Static vs Stock & `M2-Mob` vs Static)
  - [`table_F2_factorial_3x3.csv`](../data/suite24h/table_F2_factorial_3x3.csv) (`m = 96`, `8` non-center Buffer x TTL cells x `4` substrates)
  - [`table_F3_policy_variants.csv`](../data/suite24h/table_F3_policy_variants.csv) (`m = 12`, `M2-SRL` / `EnergyOnly` / `BufferOnly` / `ReplicaOnly` vs `M2-Mob`)
  - [`table_F3b_leave_one_out_mechanism.csv`](../data/suite24h/table_F3b_leave_one_out_mechanism.csv) (`m = 12`, `4`-arm leave-one-out attribution)
  - [`table_F4_scalability.csv`](../data/suite24h/table_F4_scalability.csv) (`m = 36`, `N = 60, 126, 250, 500` scalability)
  - [`table_F5_sota_baseline.csv`](../data/suite24h/table_F5_sota_baseline.csv) (`m = 6`, `M2-Mob` vs `KFCongSnW` & `KFCongProphetV2`)
- **Auxiliary Center & Resource Cost Tables:**
  - [`table_critical_fate_partition.csv`](../data/suite24h/table_critical_fate_partition.csv)
  - [`table_latency_and_buffer_center.csv`](../data/suite24h/table_latency_and_buffer_center.csv)
  - [`table_overhead_5axis.csv`](../data/suite24h/table_overhead_5axis.csv)
- **Repository Snapshot:** [`code_inventory.json`](../data/code_inventory.json) (scanned by `extract_code_inventory.py` across `111` files).
