# Chapter 1: Executive Summary

> **Status:** Active Research Framework (Work in Progress) · **License:** MIT · **Evaluation Baseline:** Unified 24-Hour Suite (`suite24h`, `1,862 / 1,862` complete runs, `202` Holm-Bonferroni tests) · **Authors:** S. M. Nafis Shahriar, Pulok Akibuzzaman, Nusrat Rahman Aurna, Md Safin Rahman

---

## 1. Architectural Identity, Contribution & Causal Intuition

**ADTNM** (*Autonomic Delay/Disruption-Tolerant Network Management*) decouples *distributed resource governance* from *bundle forwarding heuristics* inside **The ONE** simulator without touching routing estimators (`trackDeliveryPreds = false`):

- **Intuitive Problem & Contribution:** Opportunistic DTNs fail from two coupled traps—massive bulk payloads (`400–900 KB`) evicting small critical alerts (`16–32 KB`), and blind relaying exhausting batteries (`0.0 J` halts nodes and strands buffers). ADTNM keeps native forwarding math intact across **Three Layers** while separating *custody protection* (`Tier 1`) from *adaptive traffic/energy control* (`M2-Mob`):
  1. **Layer 1 (`DtnmaManagedRouter`):** Wraps `SprayAndWait`, `ProphetV2`, `MaxProp`, and `Epidemic` cleanly.
  2. **Layer 2 (`DtnmaAgent` + `DtnmaSafetyShield`):** Runs critical eviction locks, creation reclamation, `4 B` delayed-ACK pruning, `16 B` peer beacons (`57.6 uJ`), `S1–S4` safety bitmasks, Option E1 physical energy (`3.6 uJ/B`), and 6-way fate conservation (`Attempted = Delivered + SourceRejected + BufferEvicted + TTLExpired + InBufferAtEnd + OtherRemoved`).
  3. **Layer 3 (`M2-Mob`):** Maps `15` local `EDD` features onto `P0–P7` intents (`100%` `ARI` traced), blocking futile bulk TX into congested/dying peers (`-39.1%` data-TX energy) so nodes stay alive twice as long instead of stranding alerts in dead buffers.

![ADTNM Three-Layer Autonomic Management Architecture](../figures/svg/fig01_architecture_overview.svg)

---

## 2. Headline Empirical Findings (`suite24h`: `1,862` Runs, `n = 19` Seeds `8101..8269`)

Evaluated over `24 h` (`86,400 s`) in Helsinki VDTN (`126` hosts: `120` battery-constrained `5,300–7,300 J` field nodes + `6` mains-powered `mgr` sinks, zero downlink waves, `Events A/B/C`) with **`0.0` fate-conservation errors**, **`<= 0.000100 J` energy error**, and **`0` primary KPI NaNs**:

| Family / Slice | Comparison (`n = 19` matched seeds) | Key Quantitative Outcome (`Mean +/- 95% CI` or Delta, Holm `sig`) | Causal Interpretation |
|---|---|---|---|
| **F1b Three-Level (SnW Center)** | `Stock` -> `Static` (`M0`) -> `M2-Mob` (`B=10M/30M, TTL=300m`) | **Alive (`/120`):** `51.95` -> `51.95` (`+0.00 ns`) -> **`106.37`** (`+54.42 ***`); **CritDel:** `76.35%` -> `91.45%` (`+15.10 pp ***`) -> **`96.92%`** (`+5.47 pp ***`); **BulkDel:** `72.92%` -> `75.18%` -> **`76.34%`** | Static (`Tier 1`) removes `100%` of critical buffer evictions (`0.0` evicted) with zero survival gain; `M2-Mob` cuts data-TX energy **`-39.1%`** to double survival and cut dead-node stranding (`64.4 -> 22.9`). |
| **F1 Cross-Substrate Center** | `M2-Mob` vs `Stock` across all `4` substrates | **CritDel lifts:** SnW `+20.57 pp`, PRoPHETv2 **`+62.49 pp`** (`21.86% -> 84.35%`), MaxProp `+24.27 pp` (`39.10% -> 63.37%`), Epidemic **`+51.00 pp`** (`22.29% -> 73.29%`); **UniqCritEvicted = `0.0`** (`vs 96–250` Stock) | Uniformly protects critical alerts across disparate algorithms and halves mid-run dead-node stranding on PRoPHETv2 (`382.6 -> 118.2`) and Epidemic (`413.5 -> 201.7`). |
| **F2 Factorial (`3x3` B x TTL)** | `1,368` runs (`5/10/20M` x `120/300/720m` x `4` substrates) | **`0.0`** unique critical buffer evictions across all `684` managed runs; CritDel (`attempted=755` denom) gains **`+11.45` to `+67.80 pp ***`** (`19/0/0`) in `36/36` cells | Protection holds across scarce to ample storage and short to long lifetimes. |
| **F3b Leave-One-Out (`SnW`, `76` runs)** | `Full M2-Mob` vs `NoPeerBackpressure`, `NoEnergyFloor`, `NoShortContactCap`, `NoDenseClusterCap` | **NoPeerBP:** Alive `+13.79 ***` (`106.37` vs `92.58`), Bulk `+4.50 pp ***`; **NoEnergyFloor:** Alive `+4.11 ***`, Bulk **`-5.49 pp ***`** (`76.34%` vs `81.82%`); **NoShortContact:** Alive `+3.47 ***`, Bulk `+1.10 pp ***`; **NoDenseCap:** Alive `+2.26 ***`, Bulk `+1.16 pp ***` | **Beacon peer backpressure** is the #1 mechanism driver; below-20% SoC bulk shedding trades `-5.49 pp` bulk throughput for `+4.11` alive nodes and critical safety. |
| **F3 Policy Variants vs `M2-SRL`** | `M2-Mob` vs `M2-SRL`, `EnergyOnly`, `BufferOnly`, `ReplicaOnly` | **`M2-Mob` vs `M2-SRL`:** `+11.21` alive (`106.37` vs `95.16`), `+0.52 pp` CritDel, **`+3.66 pp` BulkDel** (`p_holm < 1e-13`); `M2-Mob` vs `ReplicaOnly`: `ns` (`p = 0.903`) | `M2-SRL`'s low-speed cluster gate misses moving vehicle congestion; `Energy-TTD` horizon rules remain dormant under `600 s` lookahead & `5,300–7,300 J` batteries. |
| **F4 Scalability & 5-Axis Overhead** | `SnW` across `N in {60, 126, 250, 500}` (`228` + `76` runs) | **At `N=500`:** Alive `311.8 -> 461.3 / 476` (`+149.5 ***`), CritDel `+13.03 pp ***` (`97.84%`); **Cost (`60->500`):** CPU `14.8 -> 21.5 us`, State RAM `15.6 -> 37.0 KB/node` (`R^2=0.99999`), Ctrl Traffic `0.51% -> 3.47%` payload, Ctrl Energy `0.013% -> 0.070%` | Sub-25 us per-decision compute and `<= 0.070%` simulator control TX energy up to `500` hosts (`11.7–14.5 sw/node-h`). |
| **F5 SOTA Baseline (`KFCong`, `38` runs)** | `M2-Mob` vs single-class Kalman filter (`KFCongSnW`, `KFCongProphetV2`) | **SnW:** Alive **`+48.37`** (`106.37` vs `58.00 ***`), CritDel **`+19.39 pp`** (`96.92%` vs `77.53% ***`), Bulk `-2.01 pp ***`; **PRoPHETv2:** Alive **`+24.32`**, CritDel **`+50.72 pp`**, Bulk **`+5.64 pp ***`** | Single-class Kalman estimation evicts `93.7–156.2` critical alerts and exhausts `52–99.5%` of nodes; priority separation + peer gating dominates on reliability & lifetime. |

---

## 3. Bounded Scope & Honest Failure Boundaries

1. **MaxProp Energy Exhaustion (`0.16–0.63/120` alive):** Hop-threshold flooding drains batteries across all `3x3` cells; protection still rescues `+20.42` to `+30.76 pp` CritDel (`InBufAtEnd` cut `432 -> 277`), trading `-1.57` to `-4.75 pp` bulk delivery in `10–20 MB` cells.
2. **Small Buffer + Long TTL (`5 MB, 720 min`) Source Rejections:** Un-ACKed 12h critical accumulation triggers source creation rejections on Epidemic (`167.1` crit) and PRoPHETv2 (`123.4` crit), included honestly in the `attempted` denominator while still beating Stock (`59.87%` vs `20.93%`).
3. **Dormant Energy-TTD & Archive Separation:** Pre-configured `ENERGY_HORIZON_*` lookahead fired `0` times in `24h` sizing (`mobHorizonSec = 600 s`) and is documented candidly; `suite24h` is kept strictly separate from the earlier 12-hour multi-mobility suite (`1,216` runs) and sensitivity sweeps (`176` runs).
