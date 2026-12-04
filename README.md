# ADTNM — Autonomic Delay/Disruption-Tolerant Network Management

[![Status: Work in Progress](https://img.shields.io/badge/status-work%20in%20progress-orange)](#project-status--license)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Simulator](https://img.shields.io/badge/simulator-The%20ONE%20(Java%2017%2B)-green)](#prerequisites)
[![Standards](https://img.shields.io/badge/design-RFC%209675%20%26%207575--inspired-informational)](#documentation--study-guide)

> [!NOTE] Work in Progress
> **ADTNM** is an active **work-in-progress** research framework released under the **[MIT License](LICENSE)** by **S. M. Nafis Shahriar, Pulok Akibuzzaman, Nusrat Rahman Aurna, and Md Safin Rahman**.

**ADTNM** (*Autonomic Delay/Disruption-Tolerant Network Management*) decouples *distributed resource and traffic management* from *bundle forwarding heuristics* inside **The ONE** simulator. Conceptually inspired by **IETF RFC 9675** (*DTN Management Architecture*, Nov 2024) and **IRTF RFC 7575** (*Autonomic Networking*, June 2015), its **Three-Layer Architecture** governs resource usage without modifying underlying forwarding estimators:

1. **Layer 1 — Thin Protocol Adapters (`DtnmaManagedRouter`):** Existing DTN protocols (**Spray-and-Wait**, **PRoPHETv2**, **MaxProp**, and **Epidemic**) keep their native path selection untouched (`trackDeliveryPreds = false` in `EddTelemetrySampler`).
2. **Layer 2 — ADTNM Management Core (`DtnmaAgent` & `DtnmaSafetyShield`):** Executes critical eviction locks, emergency creation reclamation, critical-first transfer priority, `4 B` delayed-ACK duplicate pruning, `16 B` quantized peer contact beacons, deterministic `S1–S4` safety bitmasking, Option E1 exact physical energy accounting (`EnergyModel.java`), and mutually exclusive 6-way message-fate accounting (`DtnmaMetricsReport.java`).
3. **Layer 3 — Closed-Form Mobility-Aware Policy (`M2-Mob`):** Maps local `15`-feature telemetry (including queue drift, battery time-to-depletion, contact duration, and inter-contact time) onto discrete management intents (`P0–P7`) with `100%` traceable `ARI` audit records.

![ADTNM Layered Autonomic Management Architecture](docs/study-guide/figures/svg/fig01_architecture_overview.svg)

---

## Prerequisites

- **Java JDK `17+`** (`javac`, `java`)
- **Python `3.10+`** (with `numpy`, `scipy`, `pandas`, `matplotlib` for analysis/plotting; add `markdown`, `pygments`, `reportlab`, `PyMuPDF`, `Pillow` only if rebuilding the Study Guide HTML/PDFs)
- **Git** and a sibling copy of **The ONE Simulator** (`https://github.com/akeranen/the-one.git`)

---

## Installation & Setup

ADTNM deploys into a sibling `the-one` directory via `install.py` (or `install.bat` / `install.sh`), automatically copying Java sources/scenarios and applying idempotent patches to `ActiveRouter.java`, `ProphetRouter.java`, `ProphetV2Router.java`, `MaxPropRouter.java`, and `EnergyModel.java`:

```powershell
# 1. Clone ADTNM and The ONE as sibling directories
git clone https://github.com/nafisshahriar/ADTNM.git
git clone https://github.com/akeranen/the-one.git the-one

# 2. Deploy ADTNM into The ONE, patch base classes, and compile
cd ADTNM
$env:PYTHONDONTWRITEBYTECODE = '1'
python install.py --one-dir ..\the-one
```

Useful installer options:
- `python install.py --one-dir ..\the-one --status` — audit SHA-256 sync state between `ADTNM` and `the-one`.
- `python install.py --one-dir ..\the-one --mode link` — hard-link files for live cross-IDE editing.
- `python install.py --one-dir ..\the-one --sync-back` — pull simulator edits back into `ADTNM`.
- `python install.py --one-dir ..\the-one --no-compile` — copy files without invoking `javac`.

---

## Verification & Workflow

### 1. Java Unit Test Suite (`24` Self-Contained Verification Tests)

```powershell
javac -cp "..\the-one\target;..\the-one\lib\*" -d ..\the-one\target tests\DtnmaUnitTests.java
java -cp "..\the-one\target;..\the-one\lib\*" DtnmaUnitTests
```

Expected output: `Results: 24 passed, 0 failed.` (covering `S1–S4` safety invariants, `16 B` beacons, `4 B` ACKs, binary token conservation, zero buffer overshoot, critical copy-quota parity, Option E1 physical energy accounting, `M2-Mob` coordination, 4-arm leave-one-out ablation presets, `CongestionAwareSnWRouter`, and `KFCong` baselines).

### 2. Unified 24-Hour Suite (`suite24h`, `1,862` Runs)

```powershell
# Dry-run all 13 main suite stages (plus standalone s2b_mech_ablation and s5_sota_baseline)
python tools\run_suite24h_campaign.py --one-dir ..\the-one --dry-run

# Verify exact unique-message fate & Option E1 energy conservation on center runs
python tools\audit_suite24h_smoke.py

# Run statistical analysis (202 tests across 7 Holm-Bonferroni families) and plot 6 figures
python tools\build_suite24h_package.py
python tools\plot_suite24h_figures.py
```

### 3. 1-Hour Quick Benchmark (`scenario_dtnma.txt`)

```powershell
Push-Location ..\the-one
java -Xmx512m -cp "target;lib\*" core.DTNSim -b 1 scenarios\scenario_dtnma.txt
Pop-Location
```

*(Omit `-b 1` to launch The ONE Swing GUI. Outputs under `..\the-one\reports\` include `MessageStatsReport`, `DtnmaMetricsReport`, 21-column `DtnmaAuditReport` ending with `traceable_ari_ratio: 1.0000`, and `300 s`-binned `DtnmaRecoveryTimelineReport`.)*

---

## Declarative Policy Configuration (`SRL` & Parameters)

In `M2_AUTONOMIC_SRL` mode (`scenarios/rules_vdtn.txt`), operators customize thresholds without recompiling Java:

```text
RULE: ARI://DTNMA/SRL/VDTN_BUFFER_CRITICAL | PRIORITY: 100 | DESC: Emergency hold on low battery or critical pressure
IF: (EDD_ENERGY_SOC < 0.20) || (EDD_CRIT_QUEUE_RATIO >= 0.50)
THEN: CTRL_SET_SPRAY_QUOTA(1); CTRL_SET_INGRESS_MODE(2); CTRL_SET_TELEMETRY_INTERVAL(600); CTRL_SET_BACKPRESSURE(true)
```

Controller defaults, Shield bounds, and mobility parameters (`mobHorizonSec`, `mobShortContactSec`, `mobLongIctSec`) live in [`scenarios/dtnma_params_default.txt`](scenarios/dtnma_params_default.txt) and [`DtnmaConfig.java`](src/routing/DtnmaConfig.java).

---

## Key Empirical Findings (`suite24h`, `1,862` Runs, `n = 19` Primes)

- **Three-Level Causal Separation (`F1b`):** Static integration (`M0_STATIC`) eliminates un-ACKed critical buffer evictions (`0.0` everywhere across `1,862` runs) and boosts critical delivery `+3.63` to `+27.44 pp`, yet saves `+0.00` to `+0.11` nodes (`ns`). Adding adaptive `M2-Mob` doubles SnW survival (`51.95 -> 106.37 / 120`, $p_{\text{Holm}}=4.5\times 10^{-25}$), reaches `96.92%` critical / `76.34%` bulk delivery, and lifts PRoPHETv2 critical delivery from `49.30%` to `84.35%`.
- **Mechanism Attribution (`F3b`, 4-Arm Leave-One-Out):** Disabling one rule at a time isolates **beacon peer backpressure** (`+13.79` alive, `+4.50 pp` bulk) as the single largest driver, followed by energy-floor bulk shedding (`+4.11` alive at `-5.49 pp` bulk trade-off), short-contact capping (`+3.47` alive, `+1.10 pp` bulk), and dense-cluster capping (`+2.26` alive, `+1.16 pp` bulk).
- **SOTA Kalman Baseline (`F5`):** Against scalar Kalman congestion control (`KFCong`), `M2-Mob` gains `+48.37` alive / `+19.39 pp` critical delivery on SnW (trading `-2.01 pp` bulk) and dominates across survival, critical delivery, and bulk delivery (`+24.32` alive, `+50.72 pp` crit, `+5.64 pp` bulk) on PRoPHETv2.
- **5-Axis Resource Cost (`N = 60..500`):** Mean decision time `14.3–21.5 us` (`p95 <= 38.6 us` on SnW), state RAM `15.6–37.0 KB/node` ($R^2 = 0.99999$), control traffic `0.51–3.47%` payload, and physical Option E1 control TX energy `0.013–0.070%` of total field spend.

---

## Repository Structure

| Path | Contents |
|---|---|
| [`src/routing/`](src/routing/) | Core engine (`DtnmaAgent`, `DtnmaConfig`, `EddTelemetrySampler`, `DtnmaSafetyShield`, `DtnmaRuleParser`, `PredicateExpression`, `ControlAction`, `StateBasedRule`, `DtnmaContactBeacon`, `DtnmaPolicyProfile`), adapters (`DtnmaManagedRouter`, `Managed{SprayAndWait,ProphetV2,MaxProp,Epidemic}Router`, `Managed*StaticRouter`), SnW variants (`ManagedSnW{Srl,EnergyOnly,BufferOnly,ReplicaOnly}Router`) & 4-arm ablations (`ManagedSnWNo*Router`), legacy presets (`DtnmaM*`), and baselines (`CongestionAwareSnWRouter`, `KalmanCongestionHelper`, `KFCong{SnW,ProphetV2}Router`) |
| [`src/report/`](src/report/) | `DtnmaMetricsReport` (fate-conserving & Option E1 metrics), `DtnmaAuditReport`, `DtnmaRecoveryTimelineReport`, `DtnmaDecisionReport` |
| [`scenarios/`](scenarios/) | Smoke (`scenario_dtnma.txt`), defaults (`dtnma_params_default.txt`), rules (`rules_vdtn.txt`), **Unified 24-Hour Suite (`suite24h/`)**, and archived 12-h scenarios (`mob_*.txt`, `sens_*.txt`) |
| [`tests/`](tests/) | `24`-test Java verification suite ([`DtnmaUnitTests.java`](tests/DtnmaUnitTests.java)) |
| [`tools/`](tools/) | Scenario generators, auditors, batch runners, Holm-Bonferroni packagers, and figure plotters ([`tools/README.md`](tools/README.md)) |
| [`figures/`](figures/) | Rendered 24-hour publication figures (`fig1_three_level_decomposition.png`..`fig6_mechanism_ablation_attribution.png`) |
| [`docs/`](docs/) | [`ARCHITECTURE_AND_MECHANISM_SPEC.md`](docs/ARCHITECTURE_AND_MECHANISM_SPEC.md) and complete zero-background-to-researcher **[Study Guide (`docs/study-guide/`)](docs/study-guide/index.md)** |

---

## Documentation & Study Guide

- **[Architecture & Causal Mechanism Spec](docs/ARCHITECTURE_AND_MECHANISM_SPEC.md)** — Authoritative technical reference for the 24-hour baseline.
- **[Comprehensive Study Guide (Index)](docs/study-guide/index.md)** — Zero-background DTN primer, `24`-mechanism encyclopedia (`04a`–`04d`), codebase tour, complete 24-hour empirical findings (`06_evaluation_and_results.md`), tutorials, worked examples, RFC alignment, glossary, and reference tables.
- **Prebuilt Offline Readers:** [`ADTNM_Study_Guide.html`](docs/study-guide/build/ADTNM_Study_Guide.html) | [`ADTNM_Study_Guide.pdf`](docs/study-guide/build/ADTNM_Study_Guide.pdf) | [`ADTNM_Executive_Summary.pdf`](docs/study-guide/build/ADTNM_Executive_Summary.pdf) | [`ADTNM_One_Page_Cheatsheet.pdf`](docs/study-guide/build/ADTNM_One_Page_Cheatsheet.pdf).
- **[Claims Ledger](CLAIMS_LEDGER.md)** & **[Seed Governance](SEED_ROLES.md)** — Predeclared 202-test Holm-Bonferroni families and seed isolation protocol.

---

## Project Status & License

This codebase is an active **work in progress**. Released under the **[MIT License](LICENSE)** — Copyright (c) 2026 **S. M. Nafis Shahriar, Pulok Akibuzzaman, Nusrat Rahman Aurna, Md Safin Rahman**.
