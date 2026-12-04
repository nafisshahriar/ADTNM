# Chapter 7: Hands-On Tutorials & Live Verification Walkthroughs

> **Conventions:** All PowerShell commands run inside `ADTNM\` (or `..\the-one\` where indicated) with `$env:PYTHONDONTWRITEBYTECODE = '1'` to prevent `__pycache__` clutter. All 4 screenshots below were captured from real builds and simulations.

---

## Tutorial 1: Deploy into The ONE & Verify Base Patches (`install.py`)

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
cd ADTNM
python install.py --one-dir ..\the-one
python install.py --one-dir ..\the-one --status
```

**Expected Result:** Copies `40` routing + `4` report classes and `31` scenario/rule `.txt` files (`scenarios/` and `scenarios/suite24h/`), patches `ActiveRouter` (`getEnergyModel()`), `EnergyModel` (Option E1 accumulators), `ProphetRouter`, `ProphetV2Router`, and `MaxPropRouter`, compiles cleanly, passes the smoke run, and `--status` prints `79 in sync, 0 simulator newer, 0 repo newer, 0 missing`.

![The ONE Simulator GUI Map Visualization](../screenshots/annotated/01_the_one_gui_annotated.png)

*(Omit `-b 1` when invoking `core.DTNSim` to open The ONE Swing GUI map above.)*

---

## Tutorial 2: Run the `24`-Test Suite (`DtnmaUnitTests`) & `1 h` Smoke Benchmark

```powershell
javac -cp "..\the-one\target;..\the-one\lib\*" -d ..\the-one\target tests\DtnmaUnitTests.java
java -cp "..\the-one\target;..\the-one\lib\*" DtnmaUnitTests

Push-Location ..\the-one
java -Xmx512m -cp "target;lib\*" core.DTNSim -b 1 scenarios\scenario_dtnma.txt
Pop-Location
```

**Expected Output (`DtnmaUnitTests`):** `Results: 24 passed, 0 failed.` (verifying Shield `S1–S4`, `16 B` beacons, binary token splitting, `0` overshoot, `L_crit = 6` copy parity, Option E1 energy conservation, `4`-arm leave-one-out presets, and `KFCong` baselines). In `..\the-one\reports\`, `Dtnma_Benchmark_DtnmaAuditReport.txt` ends with `traceable_ari_ratio: 1.0000`.

![Verification Terminal: DtnmaUnitTests and 1h Smoke Run](../screenshots/annotated/02_compile_tests_smoke_annotated.png)

---

## Tutorial 3: Audit `suite24h` Fate & Energy Conservation (`audit_suite24h_smoke.py`)

```powershell
python tools\audit_suite24h_smoke.py
python tools\run_suite24h_campaign.py --one-dir ..\the-one --dry-run
```

`audit_suite24h_smoke.py` parses completed center reports (`s1_b10m_t300` and `s2_control_ablation`), verifying exact `crit_fate_err == 0.0`, `bulk_fate_err == 0.0`, Option E1 physical energy balance, zero NaNs, and `MeanBufferOcc` timeline columns before printing `OVERALL SMOKE AUDIT: PASSED`.

![Live Audit Provenance and 24h Center Results](../screenshots/annotated/03_audit_mob_excerpts_annotated.png)

![Suite24h Conservation Audit and Campaign Scheduler](../screenshots/annotated/04_validate_and_campaign_annotated.png)

---

## Tutorial 4: Regenerate All `202` Holm-Bonferroni Tests & 6 Publication Figures

```powershell
python tools\build_suite24h_package.py
python tools\plot_suite24h_figures.py
```

Reads `..\the-one\reports\suite24h\*` without altering raw reports, checks integrity across all `1,862` runs (`integrity_audit_report.json`), writes CSV statistical tables for families `F1`, `F1b`, `F2`, `F3`, `F3b`, `F4`, `F5` (`202` tests), and plots `fig1_three_level_decomposition` .. `fig6_mechanism_ablation_attribution` (`.pdf` + `.png`).

---

## Tutorial 5: Author & Test a Custom `SRL` Policy Rule File

1. Copy [`scenarios/rules_vdtn.txt`](../../../scenarios/rules_vdtn.txt) to `scenarios/rules_custom.txt` and ensure your catch-all rule (`IF: (EDD_QUEUE_RATIO >= 0.0)`) sits at `PRIORITY: 10` at the bottom.
2. Point a test scenario (`DtnmaRouter.rulesFile = scenarios/rules_custom.txt`) with `ManagedSnWSrlRouter` and run `core.DTNSim -b 1`.
3. Inspect `DtnmaAuditReport` (`ActiveRuleARI` column) to confirm exact `ARI://DTNMA/SRL/...` firing under bursts and prompt `PRIORITY: 10` recovery afterwards.

---

## Tutorial 6: Implement a New `DtnmaManagedRouter` Substrate Adapter or Ablation Preset

1. **New Adapter:** Extend the target ONE router (`ActiveRouter` subclass), implement [`DtnmaManagedRouter`](../../../src/routing/DtnmaManagedRouter.java), initialize `DtnmaAgent` with `this.agent.getEddSampler().setTrackDeliveryPreds(false)`, delegate `checkReceiving()` -> `canAcceptIncomingMessage()`, `getNextMessageToRemove()` -> `selectNextMessageToRemove()`, and filter `tryOtherMessages()` with `DtnmaRouter.sortCriticalFirst()` + `agent.allowNonDirectBulkForward()`.
2. **New Leave-One-Out Preset:** Add a boolean flag in [`DtnmaConfig.java`](../../../src/routing/DtnmaConfig.java), create a 20-line subclass of `ManagedSprayAndWaitRouter` toggling only that flag inside its constructor, re-run `python install.py --one-dir ..\the-one`, and add a unit test check in [`DtnmaUnitTests.java`](../../../tests/DtnmaUnitTests.java).
