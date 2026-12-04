# Appendix A: Conceptual Relationship to IETF RFC 9675 & IRTF RFC 7575

> **Important Scope Notice:** **ADTNM** is **conceptually inspired by** IETF RFC 9675 (DTNMA) and IRTF RFC 7575 (Autonomic Networking). It is a simulation-level Java framework in **The ONE** and does **not** implement RFC 9675 binary `CBOR` wire encoding, formal YANG/ADM parser schemas, or cross-vendor wire-format interoperability.

---

## 1. Concept Mapping Table

| RFC Construct | Source Standard | How ADTNM Realizes the Concept | Boundary / Simplification |
|---|---|---|---|
| **Agent vs. Manager Split** | RFC 9675 Sec. 3–4 | Per-host `DtnmaAgent` evaluates local telemetry and enforces guards autonomously; ground `mgr` sinks (`hosts 120..125`) act as data sinks (and optional `CTRL_UPDATE_*` originators). | In `suite24h`, Manager downlink waves are disabled (`downlink_created = 0`) to test pure local autonomy cleanly. |
| **Externally Defined Data (`EDD`)** | RFC 9675 Sec. 5.2 | `EddTelemetrySampler` computes `15` named telemetry metrics (`EDD_QUEUE_RATIO`, `EDD_ENERGY_TTD_RATIO`, `EDD_INTER_CONTACT_TIME`, etc.). | Stored in native JVM `double` structs rather than binary CBOR tables; neighbor state arrives via `16 B` `DtnmaContactBeacon`. |
| **State-Based Rules (`SRL`)** | RFC 9675 Sec. 5.5 | `DtnmaRuleParser` parses `IF: (...) THEN: ...` plain-text policy blocks (`scenarios/rules_vdtn.txt`) into priority-sorted AST evaluators. | Custom readable text DSL rather than binary AMM/CBOR encoding; closed-form `M2-Mob` extends `M2-SRL` with contact-lifecycle terms. |
| **Application Resource Identifier (`ARI`)** | RFC 9675 Sec. 5.1 | Every active profile (`ARI://DTNMA/ACT/...`), rule (`ARI://DTNMA/SRL/...`), mobility trigger (`ARI://DTNMA/MOB/...`), and shield guard (`ARI://DTNMA/SHIELD/...`) emits an exact URI string into `DtnmaAuditReport`. | Uses human-readable strings for deterministic post-hoc auditability (`traceable_ari_ratio: 1.0000`). |
| **Closed Autonomic Loop & Safety Constraints** | RFC 7575 Sec. 3–5 | `DtnmaAgent` + `DtnmaSafetyShield` (`S1–S4`) enforce non-overridable survival invariants (`P0` liveness unconditionally admissible). | Deterministic `1 Hz` discrete polling loop inside The ONE discrete-event engine. |
| **Compact Physical Control Accounting** | Systems / Modeling Refinement | `DtnmaContactBeacon` (`16 B`) and delayed delivery ACKs (`4 B/ID`, `<= 32/contact`) debit `EnergyModel.reduceControlEnergy()` physically (`3.6 uJ/B`). | Exact simulator watt-second conservation (`<= 1e-4 J`), not physical V2X hardware validation. |
