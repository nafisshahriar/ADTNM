# ADTNM Verification Screenshots (`screenshots/`)

| File (`raw/` & `annotated/`) | Capture Method | Underlying Evidence |
|---|---|---|
| `01_the_one_gui.png` | Swing GUI map capture on Helsinki urban topology | Live mobility, connectivity links, and bundle relay trace |
| `02_compile_tests_smoke.png` | Live subprocess stdout capture | `DtnmaUnitTests` (`24 passed, 0 failed`) + 1 h `scenario_dtnma.txt` smoke run |
| `03_audit_mob_excerpts.png` | Live `DtnmaAuditReport` & `DtnmaMetricsReport` slices | `21`-col `ARI` trace, `unique_critical_lost: 0`, and `24h` center `F1`/`F5` gains |
| `04_validate_and_campaign.png` | Live `audit_suite24h_smoke.py` & `run_suite24h_campaign.py --dry-run` | Exact fate & Option E1 energy conservation audit + `suite24h` schedule |
