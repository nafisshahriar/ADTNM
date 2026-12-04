# Chapter 4b: Mechanisms 07–11 — Declarative Rules, Safety Shield, ACKs & Audit Replay

> **Series:** Part 2 of 4 (`04a`–`04d`). Covers plain-text State-Based Rule (`SRL`) parsing, priority precedence, deterministic Safety Shield bitmasks (`S1–S4`), delayed `4 B` delivery `ACK` copy pruning, and atomic snapshot `ARI` provenance.

---

## Mechanism 07: Declarative State-Based Rule Parser (`DtnmaRuleParser` & AST)

### 1. Purpose & Problem Solved
Allows network operators to specify emergency, congestion, and recovery rules in portable plain-text `.txt` policy files (`scenarios/rules_vdtn.txt`) without modifying or recompiling Java source code.

### 2. Rule Syntax & Load-Time Sanitization
- **Grammar Classes:** [`DtnmaRuleParser.java`](../../../src/routing/DtnmaRuleParser.java) parses blocks into [`StateBasedRule.java`](../../../src/routing/StateBasedRule.java) objects holding a boolean [`PredicateExpression.java`](../../../src/routing/PredicateExpression.java) tree (`&&`, `||`, `>=`, `<=`, `>`, `<`, `==`) and a list of [`ControlAction.java`](../../../src/routing/ControlAction.java) setters (`CTRL_SET_SPRAY_QUOTA`, `CTRL_SET_INGRESS_MODE`, `CTRL_SET_TELEMETRY_INTERVAL`, `CTRL_SET_BACKPRESSURE`).
- **Safety Sanitization:** At load time, `DtnmaSafetyShield.sanitizeRules()` clamps invalid rule parameters (`sprayQuota` in `[1, 16]`, `telemetryInterval` in `[10.0, 3600.0] s`, `ingressMode` in `{0, 1, 2}`) so typos cannot crash routers.

---

## Mechanism 08: Descending Priority Scan & Catch-All Recovery (`Figure 06`)

### 1. Purpose & Problem Solved
Early rule prototypes lacked an explicit nominal recovery rule, causing nodes that once throttled under a transient surge to remain stuck at `L = 1` forever. ADTNM sorts `ruleDatabase` strictly by descending integer `PRIORITY` and pairs hazard rules with a Priority-`10` catch-all release rule.

### 2. Urban VDTN Rule Cascade (`scenarios/rules_vdtn.txt`)
1. **`PRIO 100 | ARI://DTNMA/SRL/VDTN_BUFFER_CRITICAL`:** `(EDD_ENERGY_SOC < 0.20) || (EDD_CRIT_QUEUE_RATIO >= 0.50)` -> `L=1`, `ing=2` (`CRITICAL_ONLY`), `interval=600 s`, `bp=true`.
2. **`PRIO 80 | ARI://DTNMA/SRL/VDTN_SURGE_THROTTLE`:** `(EDD_QUEUE_RATIO >= 0.88) && (EDD_QUEUE_DRIFT >= 0.008)` -> `L=2`, `ing=1` (`THROTTLE_BULK`), `interval=300 s`, `bp=true`.
3. **`PRIO 60 | ARI://DTNMA/SRL/VDTN_TRAFFIC_JAM`:** `(EDD_QUEUE_RATIO >= 0.75) && (EDD_NODE_DENSITY >= 5.0) && (EDD_NODE_SPEED < 2.0)` -> `L=4`, `ing=0`, `interval=180 s`, `bp=true`.
4. **`PRIO 10 | ARI://DTNMA/SRL/VDTN_URBAN_NOMINAL`:** `(EDD_QUEUE_RATIO >= 0.0)` -> `L=6`, `ing=0`, `interval=60 s`, `bp=true` (restores full mobility operation on the very first calm `1.0 s` tick).

![State-Based Rule Priority Evaluation](../figures/svg/fig06_srl_priority_flow.svg)

---

## Mechanism 09: Deterministic Safety Shield (`S1–S4`, `DtnmaSafetyShield`)

### 1. Purpose & Problem Solved
Computes an `8`-bit admissibility bitmask $A_{\text{safe}}(s_t) \subseteq \{P_0..P_7\}$ ahead of actuation so neither local congestion bursts, low batteries, nor faulty profile proposals can violate critical-buffer or survival invariants.

### 2. Exact Four-Invariant Mask (`Figure 07`)
Evaluated on every `1.0 s` cycle inside [`DtnmaSafetyShield.java`](../../../src/routing/DtnmaSafetyShield.java):
- **`S1` (Buffer Criticality & Surge Guard):**
  - If `CritQ >= 0.50` or (`Q >= 0.94 && dQ >= 0.015`): restrict strictly to `{P0}` (`mask[0] = true`).
  - Else if `CritQ >= 0.35` or (`Q >= 0.82 && dQ > 0.015`): restrict to `{P0, P1, P2}`.
- **`S2` (Battery Survival Failsafe):** If `SoC < shieldEnergyMin` (`0.20`, unless `enableEnergyFloor == false` in `NoEnergyFloor` ablation), restrict to `{P0, P1}` (in `M2-Mob`, energy floor enters `P0`).
- **`S3` (Dense Storm Guard):** If `Q >= 0.78 && Density >= 5.0`, forbid `{P6, P7}` (`mask[6] = mask[7] = false`).
- **`S4` (Critical Rule Bound & Unconditional Liveness):** Clamps max index to any triggered `Priority >= 100` rule bound, and unconditionally sets `mask[0] = true` so every node always has a live fallback (`SAFE_EMERGENCY_HOLD`).
- **Override Resolution:** If `mask[proposed]` is `false`, `safetyShield.enforce()` selects the highest admissible index $\le \text{proposed}$ (or falls back toward `P0`) and emits `OVERRIDE` + the active shield `ARI`.

![Deterministic Safety Shield Bitmask](../figures/svg/fig07_safety_shield_bitmask.svg)

---

## Mechanism 10: Delayed `4 B` Delivery ACK Exchange & Copy Pruning

### 1. Purpose & Problem Solved
After a single replica of `CRITICAL_FAULT_12` reaches a Manager sink, stale copies remain buffered on up to 5 other relays, wasting scarce memory for the full `300`-minute TTL. Opportunistic `4 B` delayed delivery receipts reclaim those copies cleanly without end-to-end acknowledgments.

### 2. Protocol Mechanics (`Figure 08`)
- Each node maintains a bounded `512`-entry LRU `deliveredAckSet` (`ackCacheSize = 512`). When destination `Dst` confirms delivery, `Dst` caches the `4`-byte hash/ID (`ACK_ID_BYTES = 4`).
- On peer contact, up to `ackMaxPerContact = 32` unshared ACK IDs (`<= 128 B/contact`) synchronize between peers (`DtnmaAgent.exchangeDelayedAcksWithPeer()`), charging physical control energy via `EnergyModel.reduceControlEnergy()`.
- Recipients immediately delete matching delivered bulk bundles (`deleteManagedMessage(id, false)`) and mark matching critical copies as first-evictable (`critical_buffer_dropped_acked`) while blocking future duplicate re-admissions (`DENIED_OLD`).

![Delayed 4-Byte Delivery ACK Copy Pruning](../figures/svg/fig08_ack_pruning_seq.svg)

---

## Mechanism 11: Atomic Pre-Decision Telemetry Snapshot & `ARI` Provenance

### 1. Purpose & Problem Solved
Without locking telemetry before evaluation, within-tick message arrivals modify host buffer occupancy *after* a decision runs, breaking reproducibility between live logs and post-hoc verification.

### 2. Execution Flow (`Figure 09`)
Every decision tick captures immutable local telemetry (`Q`, `CritQ`, `dQ`, `Density`, `Speed`, `SoC`, `ActiveConn`, `CtrlVer`, `ShieldEnergyMin`, `ShieldWarnCritQ`), passes those exact values into `M2-Mob`/`SRL` and `DtnmaSafetyShield`, and streams a `21`-column tab-separated record to [`DtnmaAuditReport.java`](../../../src/report/DtnmaAuditReport.java) (`traceable_ari_ratio: 1.0000` verified across all simulations).

![Atomic Snapshot and Deterministic ARI Provenance](../figures/svg/fig09_atomic_replay_flow.svg)
