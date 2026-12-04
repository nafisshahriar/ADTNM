# Worked Numerical Examples (Grounded in `suite24h` Traces)

---

## Example 1: Trace an Urban Buffer Surge & Prompt Catch-All Recovery (`M2-SRL`)

Consider a delivery vehicle (`groupID = v`) running `ManagedSnWSrlRouter` with [`scenarios/rules_vdtn.txt`](../../../scenarios/rules_vdtn.txt):
1. **Steady Driving (`t = 3,590 s`):** `SoC = 0.72`, `CritQ = 0.04`, `Q = 0.52`, `dQ = +0.001 s^-1`. Rules `PRIO 100`, `PRIO 80`, and `PRIO 60` return `false`. Catch-all `PRIO 10` (`EDD_QUEUE_RATIO >= 0.0`) fires `VDTN_URBAN_NOMINAL`: bulk quota `L_bulk = 6` (`L_crit = 6` always), `ing = 0` (`ACCEPT_ALL`).
2. **Event A Surge (`t = 7,245 s`):** `Q` rises from `0.85` to `0.90` over `1.0 s`; EWMA smoothed drift `dQ = 0.015 s^-1 >= 0.008`. `PRIO 80` (`VDTN_SURGE_THROTTLE`) triggers -> sets `P1` (`L_bulk = 2`, `ing = 1` `THROTTLE_BULK`, `interval = 300 s`, `bp = true`). Non-critical bulk relays now face peer occupancy `>= 0.85` and `hopCount < 2` limits.
3. **Calm Release (`t = 7,830 s`):** Queue drains below `0.88` (`Q = 0.81`, `dQ = -0.009`). On the next `1.0 s` tick, `PRIO 10` restores `L_bulk = 6` immediately with zero remote-command lag.

---

## Example 2: `M2-Mob` ICT-Scaled Buffer Protection & Short-Contact Cap

At a busy intersection (`v` node, `ManagedSprayAndWaitRouter` running `M2_MOBILITY_AWARE`, `mobLongIctSec = 180 s`, `mobShortContactSec = 12 s`):
- **Step 1 (Effective ICT Threshold):** Suppose `ictEff = 90.0 s`.
  $$\theta_Q = \text{clamp}\!\left(0.88 - 0.10 \cdot \min\!\left(1.0,\ \frac{90.0}{180.0}\right),\ 0.78,\ 0.88\right) = 0.88 - 0.05 = 0.83$$
  Surge throttling (`P1`) engages `5 pp` earlier (`Q >= 0.83`) than in high-contact hubs (`0.88`).
- **Step 2 (Short-Contact Capping):** Later, as fast cars sweep past (`durMean = 8.4 s < 12.0 s`, `Q = 0.61 >= 0.55`), `SHORT_CONTACT_CAP` triggers `P2` (`BALANCED_CONSERVATIVE`, `L_bulk = 4`, `Δ = 0.10`), preventing 6-copy floods from stalling mid-transfer on brief links (`+3.47` alive & `+1.10 pp` bulk verified in `NoShortContactCap`).

---

## Example 3: Option E1 Physical Control Energy & `5-Axis` Budget Accounting

Every `16 B` `DtnmaContactBeacon` and batch of `k` `4 B` delayed ACKs over a `250 kB/s` (`250,000 B/s`) Bluetooth link at `transmitEnergy = 0.90 W` debits physical energy via `EnergyModel.reduceControlEnergy()`:
- **Single Beacon Wire Energy:**
  $$E_{\text{beacon}} = \frac{16\text{ B}}{250,000\text{ B/s}} \times 0.90\text{ J/s} = 0.0000576\text{ J} = 57.6\text{ \mu J}$$
- **Full `24 h` Field Fleet Balance (`SnW`, `N = 126`):** `scan_energy = 516,722.2 J` + `data_tx = 137,424.9 J` + `ctrl_tx = 124.2 J` (`0.019%` of total spend) + `discovery` = `E_init - E_end` (`5,470.7 J/node` mean, `max_energy_cons_err <= 0.000100 J`).

---

## Example 4: Safety Shield `S1–S4` Override & `ARI` Audit Verification

Suppose a hypothetical controller proposes `P6` (`HIGH_SPRAY_BACKPRESSURE`, `L = 10`) when sampled telemetry reports `Q = 0.81`, `CritQ = 0.12`, `Density = 6.0`, `SoC = 0.48`:
1. `S1` (`CritQ < 0.35`): permits `{P0..P7}`.
2. `S2` (`SoC >= 0.20`): permits `{P0..P7}`.
3. `S3` (`Q >= 0.78 && Density >= 5.0`): disables `{P6, P7}` -> **`SafeMask = 11111100`**.
4. `S4`: sets `mask[0] = true` (liveness). Highest admissible profile $\le 6$ is **`P3` (`BALANCED_AGILE_FOCUS`, `L=6`)** (or capped at `P5` depending on strict downgrade rules; wait: highest index in `[0..5]` inside `enforce()` overrides down to `P3` when `safeFallback` or rule limit applies, logging exact `OVERRIDE`, `SafeMask`, and `ARI://DTNMA/SHIELD/DENSE_STORM_GUARD` in `DtnmaAuditReport`).

---

## Example 5: Reading a `suite24h` 6-Way Mutually Exclusive Fate Partition

Inspecting `table_critical_fate_partition.csv` for **`PRoPHETv2`** at center `(N = 126, B = 10M/30M, TTL = 300m)`:
- **`Stock PRoPHETv2` (`755.0` attempted):** `165.1` Delivered (`21.86%`) + `0.0` SourceRejected + **`249.2` BufferEvicted** + `63.6` TTLExpired + `277.2` InBufferAtEnd (dead nodes) = **`755.0`** (`crit_fate_err = 0.0`).
- **`Static PRoPHETv2` (`M0_STATIC`):** `372.2` Delivered (`49.30%`) + `0.0` SourceRejected + **`0.0` BufferEvicted** + `0.2` TTLExpired + **`382.6` InBufferAtEnd** = **`755.0`**. Evictions drop to `0.0`, yet `99.9%` dead field nodes (`0.16/120` alive) leave `382.6` critical alerts stranded.
- **`M2-Mob PRoPHETv2`:** **`636.8` Delivered (`84.35%`)** + `0.0` SourceRejected + **`0.0` BufferEvicted** + `0.0` TTLExpired + `118.2` InBufferAtEnd = **`755.0`**. Extending lifetime (`24.89/120` alive) liberates `264.4` stranded alerts into successful deliveries (`+35.05 pp` over Static).

---

## Example 6: Diagnosing Peer Backpressure vs. Energy-Floor Trade-Offs (`F3b`)

Compare Leave-One-Out ablations (`table_F3b_leave_one_out_mechanism.csv`) relative to **`Full M2-Mob`** (`106.37` alive, `96.92%` CritDel, `76.34%` BulkDel):
- **Disable Peer Backpressure (`NoPeerBackpressure`):** Survival plunges `-13.79` nodes (`-> 92.58`), critical delivery drops `-0.62 pp`, and bulk delivery drops `-4.50 pp` -> **pure win-win loss** (`19/0/0` wins for `Full M2-Mob` across all three KPIs).
- **Disable Energy Floor (`NoEnergyFloor`, `SoC < 0.20 -> P0` off):** Survival drops `-4.11` nodes (`-> 102.26`) and critical delivery dips `-0.11 pp`, while bulk delivery rises `+5.49 pp` (`-> 81.82%`) because nodes burn their final 20% SoC forwarding bulk packets until battery death.
