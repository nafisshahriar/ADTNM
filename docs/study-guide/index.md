# ADTNM Comprehensive Study Guide

> **Status:** Active Research Framework (Work in Progress) · **License:** MIT (`LICENSE`) · **Standards Alignment:** IETF RFC 9675 & IRTF RFC 7575-Inspired · **Simulator:** The ONE (`Java`, JDK `17+`) · **Authors:** S. M. Nafis Shahriar, Pulok Akibuzzaman, Nusrat Rahman Aurna, Md Safin Rahman

**ADTNM** (*Autonomic Delay/Disruption-Tolerant Network Management*) is a **three-layer architectural management framework** for delay/disruption-tolerant networks (DTNs). Inspired by **IETF RFC 9675** (*Delay-Tolerant Networking Management Architecture*, Birrane et al., Nov 2024) and **IRTF RFC 7575** (*Autonomic Networking*, Behringer et al., June 2015), ADTNM decouples *distributed resource and traffic management* from *bundle forwarding heuristics*. Classical protocols (**Spray-and-Wait**, **PRoPHETv2**, **MaxProp**, **Epidemic**) run unchanged as **managed substrates** via lightweight composition adapters (`DtnmaManagedRouter`), governed by a shared local `DtnmaAgent` engine combining **15 Externally Defined Data (`EDD`)** telemetry indicators, closed-form **Mobility-Aware Distributed Resource Coordination (`M2-Mob`)**, declarative **State-Based Rules (`SRL`)**, discrete **`P0–P7` management intent profiles**, deterministic **Safety Shield (`S1–S4`)** bitmasks, `16 B` peer contact beacons, `4 B` delayed `ACK` pruning, Option E1 physical energy accounting, and `100%` traceable **Application Resource Identifier (`ARI`)** audit trails.

> **In 60 Seconds — Contribution, How It Functions, and Why It Functions:**
> - **Contribution:** Separates *what forwards a bundle* (native DTN routing) from *whether a node has buffer/battery headroom to accept or relay bulk load*, and causally proves buffer custody protection (`Tier 1`) vs. battery-saving peer coordination (`M2-Mob`).
> - **How it functions:** Every contact exchanges a `16 B` health beacon and `4 B` delivery ACKs (`57.6 uJ` overhead), every `1.0 s` local `M2-Mob` telemetry picks an intent `P0–P5`, Safety Shield `S1–S4` vetoes unsafe bulk transmission, and adapters lock critical alerts (`0.0` evictions) while throttling non-essential bulk copies.
> - **Why it functions:** Blocking doomed bulk transmissions into full or dying peers cuts radio TX energy **`-39.1%`**, doubling living field nodes on Spray-and-Wait (`51.95 -> 106.37 / 120`) so bundles are delivered instead of left stranded in dead-node buffers.

---

## Choose Your Reading Path

| Audience | Objective | Recommended Sequence |
|---|---|---|
| **(a) Newcomer** (no DTN, RFC, or simulator background) | Learn store-carry-forward concepts, Kalman congestion baselines, Option E1 energy accounting, and run a 24h benchmark check | [`01 Executive Summary`](chapters/01_executive_summary.md) -> [`02 Primer for Newcomers`](chapters/02_primer_for_newcomers.md) -> [`03 Architecture Overview`](chapters/03_architecture_overview.md) -> [`07 Tutorials`](chapters/07_howto_and_tutorials.md) -> [`Worked Examples`](worked_examples/worked_examples.md) -> [`Week 1 Plan`](extras/onboarding_week1_plan.md) |
| **(b) Developer** (extending adapters, baselines, or policies) | Inspect adapter contracts, 5-tier eviction invariants, SRL syntax, 4-arm ablation switches, and Java/Python hooks | [`03 Architecture Overview`](chapters/03_architecture_overview.md) -> [`04a`–`04d` Mechanism Encyclopedia](chapters/04a_mechanisms_telemetry_and_profiles.md) -> [`05 Codebase Tour`](chapters/05_codebase_tour.md) -> [`07 Tutorials`](chapters/07_howto_and_tutorials.md) -> [`Reference Tables`](appendices/appendix_c_reference_tables.md) -> [`One-Page Cheat Sheet`](extras/one_page_cheatsheet.md) |
| **(c) Supervisor & Reviewer** (auditing causal decomposition & rigor) | Audit Three-Level Decomposition (`Stock -> Static -> M2-Mob`), `1,862`-run `suite24h` conservation checks, `202` Holm-Bonferroni tests, `KFCong` SOTA comparisons, and honest failure boundaries | [`01 Executive Summary`](chapters/01_executive_summary.md) -> [`06 Evaluation & Empirical Results`](chapters/06_evaluation_and_results.md) -> [`08 Evolution & ADRs`](chapters/08_history_and_decisions.md) -> [`Appendix A: RFC Alignment`](appendices/appendix_a_rfc_conformance.md) -> [`Appendix D: Provenance`](appendices/appendix_d_provenance.md) -> [`Review Checklist`](extras/supervisor_review_checklist.md) |

---

## Status Taxonomy Used Throughout This Guide

- `Implemented+tested` — Built in the `ADTNM` repository, verified by `DtnmaUnitTests.java` (`24` passing tests / `30` `check()` assertions), automated `suite24h` conservation audits (`1,862` completed runs, `0.0` fate error, `<= 1e-4 J` energy balance error), and 100% deterministic `ARI` logging.
- `Legacy/compatibility hook` — Retained in engine APIs for backwards configuration compatibility or optional scenario sweeps (e.g., remote downlink `CTRL_UPDATE_*` wave hook, disabled with `downlink_created = 0` in `suite24h`; archived 12h multi-mobility scenarios `mob_*.txt` & `sens_*.txt`).
- `Dormant under 24h baseline` — Compiled and unit-tested features intentionally kept unmodified without retroactive threshold retuning (`Energy-TTD` horizon rules under `mobHorizonSec = 600 s` at `5,300–7,300 J` battery sizing).

---

## Complete Study Guide Structure

### Foundations & Three-Layer System Architecture
1. [`01_executive_summary.md`](chapters/01_executive_summary.md) — Standalone `<= 2`-page academic briefing covering Three-Layer Architecture, `1,862`-run `suite24h` findings (`F1`–`F5`), `KFCong` SOTA comparison, and honest operating boundaries.
2. [`02_primer_for_newcomers.md`](chapters/02_primer_for_newcomers.md) — Zero-background introduction to opportunistic DTNs, classical substrates (`SprayAndWait`, `PRoPHETv2`, `MaxProp`, `Epidemic`), Kalman-filtered congestion estimation (`KFCong`), Option E1 radio physics, and The ONE discrete-event engine.
3. [`03_architecture_overview.md`](chapters/03_architecture_overview.md) — Three-Layer Architecture (`Adapters`, `ADTNM Framework`, `M2-Mob Policy`), `P0–P7` substrate actuation mapping, Option E1 physical energy accounting, and mutually exclusive 6-way message-fate partitioning.

### Mechanism Encyclopedia (`24` Standardized Specifications)
4a. [`04a_mechanisms_telemetry_and_profiles.md`](chapters/04a_mechanisms_telemetry_and_profiles.md) — Mechanisms `01–06`: Agent–Adapter split, `15` EDD indicators, `16 B` quantized contact beacons, `5`-tier buffer eviction & critical eviction lock, byte-budget incoming reservation, and `P0–P7` profiles.
4b. [`04b_mechanisms_srl_and_shield.md`](chapters/04b_mechanisms_srl_and_shield.md) — Mechanisms `07–11`: Declarative `SRL` parser, priority scan & catch-all recovery, deterministic Safety Shield (`S1–S4`), `4 B` delayed `ACK` pruning (`512`-ID LRU), and atomic snapshot `ARI` tracing.
4c. [`04c_mechanisms_adapters_and_remote.md`](chapters/04c_mechanisms_adapters_and_remote.md) — Mechanisms `12–16`: `DtnmaManagedRouter` contract, 4 adaptive + 4 static substrate adapters (`L_crit = 6` copy parity), peer bulk backpressure gating, optional remote overlay hook, and `CongestionAwareSnWRouter`.
4d. [`04d_mechanisms_mobility_and_reporting.md`](chapters/04d_mechanisms_mobility_and_reporting.md) — Mechanisms `17–24`: `M2-Mob` closed-form controller, policy variants & 4-arm leave-one-out ablations, `KFCong` SOTA baselines, Option E1 `EnergyModel`, fate-conserving `DtnmaMetricsReport`, `DtnmaRecoveryTimelineReport`, `21`-col `DtnmaAuditReport`, and `DtnmaDecisionReport`.

### Codebase, 24-Hour Evaluation Methodology, Tutorials & History
5. [`05_codebase_tour.md`](chapters/05_codebase_tour.md) — Exact `code_inventory.json` map (`44` Java classes, `6,794` non-comment LOC), base ONE patches, `suite24h` Python orchestration pipeline, `24`-test `DtnmaUnitTests`, and clean extension patterns.
6. [`06_evaluation_and_results.md`](chapters/06_evaluation_and_results.md) — Complete `1,862`-run Unified 24-Hour Suite specification, Three-Level Decomposition (`F1`/`F1b`), `3×3` Buffer×TTL factorial (`F2`), 4-arm Leave-One-Out attribution (`F3b`), Scalability & 5-axis overhead (`F4`), `KFCong` SOTA comparison (`F5`), failure boundaries, and non-pooling note on 12h archives.
7. [`07_howto_and_tutorials.md`](chapters/07_howto_and_tutorials.md) — Six hands-on tutorials with live GUI and terminal verification screenshots (`01`–`04`).
8. [`08_history_and_decisions.md`](chapters/08_history_and_decisions.md) — Four-stage engineering progression, six empirical post-mortems (including Slice-2 shared core resolution, Option E1 conservation, and `Energy-TTD` dormancy), and Architecture Decision Records (`ADR-01..ADR-06`).

### Worked Examples, Appendices & Aids
- [`Worked Examples (1–6)`](worked_examples/worked_examples.md) — Six quantitative walkthroughs grounded in real `suite24h` `1,862`-run traces, `EnergyModel` physics, and 4-arm ablations.
- [`Appendix A: RFC Alignment`](appendices/appendix_a_rfc_conformance.md) | [`Appendix B: Glossary`](appendices/appendix_b_glossary.md) | [`Appendix C: Reference Tables`](appendices/appendix_c_reference_tables.md) | [`Appendix D: Provenance Ledger`](appendices/appendix_d_provenance.md)
- [`Week 1 Onboarding`](extras/onboarding_week1_plan.md) | [`One-Page Cheat Sheet`](extras/one_page_cheatsheet.md) | [`Supervisor Checklist`](extras/supervisor_review_checklist.md) | [`Build Guide`](README_BUILD.md)
