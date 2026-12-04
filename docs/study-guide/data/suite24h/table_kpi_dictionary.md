# ADTNM 24-Hour Publication KPI Dictionary

| Category | Metric Column | Definition / Numerator / Denominator & Scope Notes |
|---|---|---|
| **A. Delivery (Primary)** | `crit_deliv_pct` | `100 * critical_delivered_unique / critical_attempted` (common denominator `755` uplink `CRITICAL_FAULT_` messages across 24 h so source-rejected attempts at `5 MB / 720 min` cannot inflate delivery ratios). |
| **A. Delivery (Created)** | `crit_deliv_created_pct` | `100 * critical_delivered_unique / critical_created` (identical to `crit_deliv_pct` everywhere `critical_creation_rejected == 0`). |
| **A. Delivery (Primary)** | `bulk_deliv_pct` | `100 * bulk_delivered_unique / bulk_attempted` (common denominator `11,788` baseline + Events A, B, C peer-to-peer bulk attempts). |
| **A. Fate Conservation** | `crit_fate_err` | `critical_attempted - (creation_rejected + delivered_unique + lost_buffer_evicted_unique + lost_ttl_expired_unique + undelivered_in_buffer_at_end_unique + lost_other_removed_unique)`. Strictly `0.0` across all `1,862` runs. |
| **B. Latency** | `critical_latency_{avg,med,p95}` | End-to-end creation-to-delivery latency (s) measured strictly over delivered unique critical messages (`critical_delivered_unique`). |
| **C. Buffer** | `avg_buffer_occupancy` | Time- and host-averaged queue fill ratio `[0, 1]`. |
| **D. Efficiency** | `ms_overhead_ratio` | Stock ONE definition: `(relayed - delivered) / delivered` across all traffic classes. |
| **D. Contact** | `avg_ict_s`, `avg_contact_duration_s` | Uniform `ConnectionListener` observation across both Stock and Managed routers for all field contacts. |
| **E. Survival** | `field_alive_end` | Count of battery-constrained field nodes (`E_curr > 0`) at `t = 86,400 s` (excludes wall-powered `mgr` sinks: `120` at `N=126`, `57` at `N=60`, `238` at `N=250`, `476` at `N=500`). |
| **E. Energy Model** | `energy_cons_err` | `|(scan_energy_J + discovery_energy_J + data_tx_energy_J + ctrl_tx_energy_J) - field_energy_spent_total_J|`. Simulator energy accounting holds to `<= 1e-4 J`. |
| **F. Cost (5-Axis)** | `decision_cpu_us_{mean,p95,p99}`, `agent_state_kb`, `ctrl_payload_pct`, `ctrl_energy_pct`, `switches_per_node_h`, `shield_override_pct` | JVM host execution time (us, 2901-bin histogram), estimated per-node state footprint (KB), 16-B beacon + 4-B ACK wire bytes / delivered payload (%), Option E1 simulator control TX energy / total field energy (%), profile transitions per node-hour, and Safety Shield intervention rate (%). |
