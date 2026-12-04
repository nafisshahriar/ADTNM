# Chapter 2: Zero-Background Primer for Newcomers

> **Audience:** Students, engineers, or reviewers new to Delay/Disruption-Tolerant Networking (`DTN`), RFC 9675, Option E1 radio energy modeling, Kalman congestion baselines, or **The ONE Simulator**. No prior domain knowledge is assumed.

---

## 1. Why Classical Internet Networking Breaks Under Mobility Disruption

Conventional TCP/IP protocols assume a stable end-to-end physical path exists from sender to receiver at the moment a packet leaves a host. Whenever two urban vehicles pass within `35 m` Bluetooth range for only `6–15 s`, or an emergency telemetry alert must cross disconnected city neighborhoods without cellular towers, TCP handshakes time out cleanly and packets vanish.

**Delay/Disruption-Tolerant Networking (`DTN`)** solves intermittent connectivity using **Store-Carry-Forward** custody:

```text
  Source Node A ──(contact)──> Relay Vehicle B ──(physically carries in RAM/Flash)──> Sink C
                                     ^
                                     |--- Finite buffer (e.g. 5-20 MB) & finite battery (e.g. 5.3-7.3 kJ)
```

Instead of dropping bundles when no next hop exists, every DTN node stores self-contained messages (**bundles**) in a local buffer, physically carries them as pedestrians, cars, delivery vans, or trams move through street topologies, and opportunistically forwards copies when another node moves inside radio range.

---

## 2. Two Core Resource Problems in Urban Challenged Networks

Because urban mobile nodes operate with finite buffer memory and finite batteries (`scanEnergy = 0.05 W` idle discovery floor plus `0.90 W` active radio TX/RX), opportunistic forwarding creates two intertwined hazards:

1. **Emergency Blindness under Buffer Saturation:** Opportunistic routers mix urgent system faults (`CRITICAL_FAULT_` uplinks, `16–32 KB`) in the same FIFO queue as massive routine transfers (`BULK_` payloads, `400–900 KB`). During sudden traffic bursts (**Events A, B, C**), incoming bulk traffic evicts urgent fault alerts permanently (`96–250` unique critical alerts evicted in 24-hour runs).
2. **Blind Battery Exhaustion & Dead-Node Stranding (`InBufferAtEnd`):** When forwarding protocols replicate bundles indiscriminately (`Epidemic`, `MaxProp`) or forward into already-congested peers (`ProphetV2`, `SprayAndWait`), field nodes exhaust their batteries mid-mission. In **The ONE** simulator, once a node reaches `0.0 J`, `ActiveRouter.update()` halts completely—permanently stranding every buffered bundle inside dead nodes until simulation end.

---

## 3. Five Protocols You Will Meet in This Repository

ADTNM evaluates management atop **four established DTN routing substrates** plus **two non-DTNMA comparison baselines**:

1. **Epidemic Routing (`EpidemicRouter`):** Floods every bundle to every encountered peer lacking a copy. Achieves near-minimum delay in lightly loaded infinite networks, yet collapses completely under finite energy (`0.0 / 120` survivors, `189.2` overhead ratio in 24h center runs).
2. **PRoPHETv2 (`ProphetV2Router`, RFC 6693):** Estimates probabilistic delivery likelihood $P(a, b) \in [0, 1]$ per encountered peer with transitivity and time aging, forwarding only when peer predictability improves (`peerPred >= myPred`). Over-relays along popular hubs without queue/energy feedback (`0.05 / 120` alive in 24h).
3. **MaxProp (`MaxPropRouter`):** Estimates path costs over peer encounter frequencies, granting low-hop bundles (`hopCount < threshold`) priority propagation and using cost-ordered drop decisions (`MaxPropComparator`). Rapid head-start spreading drains batteries (`0.0 / 120` alive in 24h).
4. **Binary Spray-and-Wait (`SprayAndWaitRouter`):** Attaches a discrete copy budget $L = 6$ to each new bundle. Each relay hands off $\lceil L / 2 \rceil$ tokens while retaining $\lfloor L / 2 \rfloor$; once $L = 1$, the holder waits strictly for the final destination (`51.95 / 120` alive, `76.35%` CritDel).
5. **Congestion Baselines (`KFCong*Router` & `CongestionAwareSnWRouter`):**
   - **`CongestionAwareSnWRouter`:** Uses 5-minute encounter rates and a hard `25%` battery cutoff alongside binary Spray-and-Wait, without separating critical traffic classes.
   - **`KFCongSnWRouter` & `KFCongProphetV2Router`** (*Kalman-Filtered Congestion Control*, inspired by Goudar & Batabyal 2022): Run a 1-D scalar Kalman filter combining queue fill and 60-second drop intensity to cap per-contact transfers and rank messages by remaining-TTL/hop utility. Because they lack explicit critical-priority locks and peer beacons, congested queues still evict `93.7–156.2` unique critical alerts.

---

## 4. What ADTNM Adds: Conceptual Inspiration from RFC 9675 & RFC 7575

Rather than inventing a 5th routing heuristic, **ADTNM** borrows architectural separation from two IETF/IRTF standards:

- **IETF RFC 9675 (*DTN Management Architecture*, Nov 2024):** Defines asynchronous node-local management using **Externally Defined Data (`EDD`)** telemetry variables, declarative **State-Based Rules (`SRL`)**, compact parameterized controls (`CTRL`), and traceable **Application Resource Identifiers (`ARI`)**. Because long delays make synchronous round-trip queries (`SNMP`/`NETCONF`) brittle, agents act autonomously on local observations.
- **IRTF RFC 7575 (*Autonomic Networking*, June 2015):** Formalizes self-protecting closed control loops that continuously sense local state, react immediately to local resource hazards, and recover promptly when overload subsides.

> **Important Scope Clarification:** ADTNM adapts these architectural abstractions inside Java (`DtnmaAgent`, `EddTelemetrySampler`, `StateBasedRule`, `DtnmaSafetyShield`). It does **not** implement RFC 9675 binary `CBOR` wire encoding or claim cross-vendor wire-format protocol compliance.

---

## 5. How The ONE Simulator Works (and Our Option E1 Energy Extension)

**The ONE** (*Opportunistic Network Environment*) executes discrete simulation ticks (`Scenario.updateInterval = 0.5 s` across `endTime = 86,400 s` = `24 hours`):
1. **Mobility Step:** Updates pedestrian, vehicle, and tram positions along Helsinki street maps (`ShortestPathMapBasedMovement` & `MapRouteMovement`).
2. **Interface Step:** Computes radio link-up and link-down events (`250 kB/s` `35 m` Bluetooth; `10 MB/s` `1,000 m` tram backbone).
3. **Energy Step (`EnergyModel.java`):** Deducts idle radio scanning (`0.05 W`), device discovery (`0.02 J`), active data transfer (`0.90 W`), and—under ADTNM's **Option E1 exact physical energy patch**—physical wire energy (`3.6 uJ/byte`) for every `16 B` beacon and `4 B` ACK. Energy balances satisfy `scan + discovery + dataTx + ctrlTx == E_init - E_end` within `<= 0.000100 J`.
4. **Routing & Reporting Step:** Calls `router.update()` (`DtnmaAgent.evaluate()` runs at `1.0 Hz`) and logs `MessageStatsReport`, `DtnmaMetricsReport`, `DtnmaAuditReport`, and `DtnmaRecoveryTimelineReport`.

**Next Step:** Proceed to [`Chapter 3: Three-Layer Architecture Overview`](03_architecture_overview.md) to trace how `DtnmaAgent`, Safety Shield `S1–S4`, `M2-Mob`, and substrate adapters coordinate every tick.
