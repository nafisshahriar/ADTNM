# Supervisor & Reviewer Audit Checklist (`supervisor_review_checklist.md`)

Use this verification checklist when auditing manuscripts, architecture specs, or experimental extensions:

- [ ] **Three-Layer Architecture Framing:** ADTNM is presented consistently as a management layer (`DtnmaAgent`, `DtnmaManagedRouter`) preserving unmodified forwarding substrates (`trackDeliveryPreds = false`), never as a new routing heuristic.
- [ ] **Bounded RFC & Simulation Modeling Disclaimers:** IETF RFC 9675 and IRTF RFC 7575 are cited as conceptual inspiration (no CBOR/ADM wire-format compliance claims). Protection is framed strictly as preventing buffer-eviction drops (`0.0` evicted), not guaranteeing delivery across TTL expiry or dead nodes (`InBufferAtEnd`).
- [ ] **Three-Level Causal Separation (`F1b`):** Results report Level 1 (`Stock`), Level 2 (`Static` Tier 1: removes evictions, `0` survival gain), and Level 3 (`M2-Mob`: supplies survival gains via `-39.1%` data-TX reduction) cleanly side by side.
- [ ] **Honest Mechanism & Failure Reporting:** Slice-2 variants (`EnergyOnly`, `BufferOnly`, `ReplicaOnly`) are labelled management-policy variants with dormant `Energy-TTD` (`0` firings at `mobHorizonSec = 600 s`), while causal claims rely on Slice-2b's 4-arm leave-one-out suite (`F3b`). `MaxProp` battery collapse, `(5M, 720m)` source rejections (`attempted = 755` common denominator), and `NoEnergyFloor` (`+4.11` alive vs `-5.49 pp` bulk) / `KFCongSnW` (`-2.01 pp` bulk) trade-offs are disclosed explicitly.
- [ ] **Conservation & Seed Isolation (`1,862` Runs):** All primary metrics trace to [`data/suite24h/`](../data/suite24h/) (`8101..8269`, `202` Holm-Bonferroni tests, `crit_fate_err = 0.0`, `max_energy_cons_err = 0.000100 J`, strictly unpooled from 12h archives).
