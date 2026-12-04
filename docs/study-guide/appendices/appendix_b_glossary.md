# Appendix B: Glossary & Terminology Reference

| Term / Acronym | Clear Definition | Where Used in ADTNM |
|---|---|---|
| **ACK Pruning (`4 B`)** | Sharing up to `32` delivered bundle ID hashes (`4 B` each) on contact so relays evict redundant delivered critical/bulk copies early. | `DtnmaAgent.exchangeDelayedAcksWithPeer()` |
| **Adapter (`DtnmaManagedRouter`)** | Thin composition wrapper allowing unmodified stock ONE routers to connect to `DtnmaAgent` without altering native forwarding logic. | `src/routing/Managed*Router.java` |
| **ADTNM** | *Autonomic Delay/Disruption-Tolerant Network Management* — this Three-Layer architectural framework. | Whole repository |
| **ARI** | *Application Resource Identifier* — human-readable URI logged per decision (e.g., `ARI://DTNMA/MOB/SHORT_CONTACT_CAP`). | `DtnmaAuditReport.java` |
| **Attempted Denominator** | Fixed bundle total (`755` critical, `11,788` bulk in 24h) counting source-rejected creations so extreme-stress delivery percentages stay unbiased. | `DtnmaMetricsReport.java` |
| **Backpressure ($\Delta$)** | Withholding bulk forwarding when peer buffer fill `peerQ >= 0.72` and `peerQ >= myQ + Δ` (or `peerQ >= 0.94`, `peerSoc < 0.20`). | `DtnmaAgent.allowNonDirectBulkForward()` |
| **Contact Beacon (`16 B`)** | Quantized `16`-byte peer state packet (`hostId, ts, Q, dQ, SoC, speed, class, degree`) exchanged at contact setup and refreshed periodically. | `DtnmaContactBeacon.java` |
| **`CRITICAL_FAULT_`** | High-priority emergency telemetry message prefix protected by eviction lock, creation reclamation, critical-first priority, and `L_crit = 6` copy parity. | `DtnmaRouter.isCriticalMessage()` |
| **EDD** | *Externally Defined Data* — `15` strongly-typed local telemetry indicators sampled and smoothed by `EddTelemetrySampler`. | `EddTelemetrySampler.java` |
| **EWMA** | Exponentially Weighted Moving Average smoothing (`ALPHA_DRIFT=0.30`, `ALPHA_SPEED=0.25`, `ALPHA_DRAIN=0.20`, `ALPHA_MOBILITY=0.30`). | `EddTelemetrySampler.java` |
| **Fate Conservation** | Invariant `Attempted == Delivered + SourceRejected + BufferEvicted + TTLExpired + InBufferAtEnd + OtherRemoved` (`crit_fate_err == 0.0`). | `DtnmaMetricsReport.java` |
| **Hedges' $g_z$** | Small-sample bias-corrected standardized paired effect size reported alongside `95%` $t$-CIs and Holm–Bonferroni `p_holm`. | `tools/build_suite24h_package.py` |
| **ICT (`ictEff`)** | Effective Inter-Contact Time between consecutive encounters; scales surge threshold $\theta_Q \in [0.78, 0.88]$ in `M2-Mob`. | `EddTelemetrySampler.java` |
| **`InBufferAtEnd`** | Terminal fate counting bundles still buffered (often stranded inside `0 J` dead nodes) at simulation end (`t = 86,400 s`). | `DtnmaMetricsReport.java` |
| **`KFCong`** | Kalman-Filtered Congestion & Marginal Utility SOTA baselines (`KFCongSnWRouter`, `KFCongProphetV2Router`) without beacons/priority locks. | `KalmanCongestionHelper.java` |
| **`M0_STATIC` (`Static`)** | Level 2 Tier-1 control enabling critical protection & ACK pruning while disabling dynamic profile switching and backpressure. | `Managed*StaticRouter.java` |
| **`M2-Mob` (`M2_MOBILITY_AWARE`)** | Level 3 Layer-3 closed-form coordinator combining energy-horizon, ICT surge, short-contact, and dense-cluster branches over `P0–P7`. | `DtnmaAgent.java` |
| **Option E1 Energy Conservation** | Physical battery accumulator extension in `EnergyModel.java` balancing `scan + discovery + dataTx + ctrlTx == E_init - E_end` within `<= 1e-4 J`. | `the-one/src/routing/util/EnergyModel.java` |
| **Safety Shield (`S1–S4`)** | Deterministic bitmask filter capping profiles under `CritQ`/`dQ`, low `SoC`, or dense congestion storms while guaranteeing `P0` liveness. | `DtnmaSafetyShield.java` |
| **`SRL`** | Declarative *State-Based Rule* text blocks (`IF ... THEN ...`) sorted by priority with catch-all recovery (`PRIORITY: 10`). | `scenarios/rules_vdtn.txt` |
