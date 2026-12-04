# ADTNM Simulation Workflow & Custom City Reproduction Guide

This guide walks through setting up **The ONE** (*Opportunistic Network Environment*) simulator alongside **ADTNM** from a fresh clone, understanding how campaigns run in parallel, why the Kalman congestion baseline (`s5_sota_baseline`) executes rapidly compared to full multi-router sweeps, and how to reproduce the 24-hour (`86,400 s`) benchmark on a custom city `.wkt` map.

---

## 1. Fresh-Clone Setup (`the-one` + `ADTNM`)

Place `ADTNM` and an upstream checkout of **The ONE** as sibling directories:

```powershell
# 1. Clone both repositories side by side
git clone https://github.com/akeranen/the-one.git the-one
git clone https://github.com/nafisshahriar/ADTNM.git ADTNM

# 2. Deploy Java sources, scenarios, runner scripts, base ONE patches, and compile
cd ADTNM
$env:PYTHONDONTWRITEBYTECODE = '1'
python install.py --one-dir ..\the-one

# 3. Run the 24-test Java verification suite
javac -cp "..\the-one\target;..\the-one\lib\*" -d ..\the-one\target tests\DtnmaUnitTests.java
java -cp "..\the-one\target;..\the-one\lib\*" DtnmaUnitTests
```

### What `install.py` Automatically Performs
- **Deploys Framework Files:** Copies `src/routing/*.java`, `src/report/*.java`, `scenarios/*.txt`, `scenarios/suite24h/*.txt`, and orchestrator scripts (`parallel_batch_runner.py`, `validate_mobility_scenarios.py`, `run_mobility_campaign.py`, `run_suite24h_campaign.py`) into `..\the-one`.
- **Idempotent Upstream Patches (`.bak` Backups Kept):** Exposes required `protected`/`public` fields and hooks on base ONE classes (`ActiveRouter.java`, `ProphetRouter.java`, `ProphetV2Router.java`, `MaxPropRouter.java`, and **Option E1** physical radio-TX vs. idle-scan tracking in `EnergyModel.java`).
- **Tunes Launch Scripts, Compiles & Smoke-Tests:** Updates heap settings in `one.bat`/`one.sh`, invokes `javac` into `..\the-one\target`, and executes a 1-run headless smoke verification on `scenarios/scenario_dtnma.txt`.

---

## 2. How Simulations Execute Inside The ONE

```mermaid
flowchart LR
    A["1. Fresh Clone<br/>the-one + ADTNM"] --> B["2. python install.py<br/>Deploy, Patch, javac, Smoke"]
    B --> C["3. Scenario .txt<br/>[Routers] x [19 Seeds]"]
    C --> D["4. parallel_batch_runner.py<br/>Spawn Concurrent JVMs (-b k:k)"]
    D --> E["5. Four Report Streams<br/>Metrics, Audit, Timeline, MsgStats"]
    E --> F["6. Audit & Package Tools<br/>Conservation + Holm-Bonferroni Stats"]
```

### Single Runs vs. Bracketed Parameter Sweeps
- **Single Interactive or Headless Run** (from inside `..\the-one\`):
  ```powershell
  # Headless batch index 1
  java -Xmx2048M -cp "target;lib\*" core.DTNSim -b 1 scenarios\scenario_dtnma.txt

  # Omit -b 1 to open the interactive Swing GUI
  java -Xmx2048M -cp "target;lib\*" core.DTNSim scenarios\scenario_dtnma.txt
  ```
- **Cartesian Parameter Sweeps (`[a; b; ...]`)**:
  In suite scenario files such as `scenarios/suite24h/s1_b10m_t300.txt`, both routers and random seeds are swept using ONE bracket lists:
  ```ini
  Group.router = [SprayAndWaitRouter; ...; ManagedSprayAndWaitRouter]   # length = 8 (or 4 / 2)
  MovementModel.rngSeed = [8101; 8111; ...; 8269]                       # length = 19 (primes)
  ```
  The ONE resolves parameter index $k$ (`1`-based) via `(k - 1) % len(list)`. Keeping all swept array lengths **pairwise coprime** (`gcd(8, 19) = 1`, `gcd(4, 19) = 1`, `gcd(2, 19) = 1`) guarantees every `(router, seed)` pair runs once without modulo aliasing.

### Parallel Execution & Full 24-Hour Campaign Orchestration
- Stock `DTNSim -b 1:N` runs all `N` indices serially inside one JVM. Instead, ADTNM executes runs in parallel via [parallel_batch_runner.py](PARALLEL_BATCH_RUNNER.md) (`-b k:k` across concurrent low-priority JVMs).
- [run_suite24h_campaign.py](../tools/run_suite24h_campaign.py) drives the 13 unified 24-hour stages (`s1_b10m_t300` center, `s2_control_ablation`, `8` buffer/TTL factorial stages, and `s3_scale_{60,250,500}`), logging per-run progress to `reports/suite24h/campaign.log`, saving JSON state in `campaign_status.json`, and generating `sha256_manifest.json`.
- Standalone comparison slices (`scenarios/suite24h/s2b_mech_ablation_b10m_t300.txt` and `s5_sota_baseline_b10m_t300.txt`) are executed directly with `parallel_batch_runner.py`.
- Post-run analysis scripts ([audit_suite24h_smoke.py](../tools/audit_suite24h_smoke.py), [build_suite24h_package.py](../tools/build_suite24h_package.py), and [plot_suite24h_figures.py](../tools/plot_suite24h_figures.py)) verify zero message-fate or energy conservation errors and output Holm-Bonferroni tables and figures.

---

## 3. Why the Kalman Baseline (`s5_sota_baseline`) Runs So Fast

In verified `suite24h` timing records, all `38` runs of `s5_sota_baseline` finished in **`10.6 min`** wall-clock time (`6` parallel workers), whereas `s1_b10m_t300` took **`147.8 min`** (`8,866.4 s`) for `152` runs. Five concrete codebase and scenario differences explain this speed difference:

1. **4× Fewer Total Runs (`38` vs. `152`):**
   `scenarios/suite24h/s5_sota_baseline_b10m_t300.txt` sweeps only `2` routers (`KFCongSnWRouter`, `KFCongProphetV2Router`) × `19` seeds = `38` runs, rather than `8` routers × `19` seeds = `152` runs in each `s1_*` slice.
2. **No High-Overhead Forwarding Substrates (`Epidemic` / `MaxProp`):**
   `s1_b10m_t300` runs `EpidemicRouter` (`189.25x` overhead ratio), `ManagedEpidemicRouter` (`66.16x`), `MaxPropRouter` (`36.64x`, running Dijkstra path-cost graphs), and `ManagedMaxPropRouter` (`32.39x`), which dominate per-tick transfer and sorting CPU time. `s5` runs only `KFCongSnWRouter` (`5.60x` overhead) and `KFCongProphetV2Router` (`24.47x`).
3. **Aggressive Per-Contact Relay Caps & Early Battery Exhaustion:**
   - `KalmanCongestionHelper.java` (inspired by Goudar & Batabyal, 2022) caps bulk relays per contact at $\lfloor 8 \cdot (1 - \hat{c}) \rfloor$ and drops the cap to **`0`** whenever $\hat{c} \ge 0.85$ (`SEVERE_CONG_THRESH`), skipping transfer loops during congestion.
   - `KFCongProphetV2Router` lacks energy-saving throttling and drops to `0.5%` surviving field nodes by `24 h`; once batteries hit `0.0 J`, The ONE freezes dead hosts so subsequent ticks advance rapidly.
4. **Minimal Decision Compute & No `DtnmaAuditReport` Disk I/O:**
   - `KalmanCongestionHelper` runs only a lightweight scalar 1-D filter once per second without `16 B` peer beacons, `4 B` ACK cache pruning, 15-EDD mobility tracking, or `S1–S4` Shield evaluation.
   - `s5_sota_baseline_b10m_t300.txt` configures `Report.nrofReports = 3` and omits `DtnmaAuditReport`, avoiding per-decision 21-column TSV file writes.
5. **Parallel Wave Scheduling:**
   Across `6` parallel JVM workers (`2048M` heap each), `38` relatively light runs complete in roughly `6–7` parallel waves.

---

## 4. Reproducing the 24-Hour Scenario on a Custom City `.wkt` Map

Follow these steps to run the `24 h` (`86,400 s`) benchmark topology on another city from a fresh clone of `the-one` and `ADTNM`:

### Step 1: Prepare Valid Projected `.wkt` Road Files
The ONE's `MapBasedMovement` and `ShortestPathMapBasedMovement` read plain-text Well-Known Text (`LINESTRING (x1 y1, x2 y2, ...)`) geometry files with three hard constraints:
1. **Use Projected Coordinates in Meters (Not Lat/Lon):** Convert OpenStreetMap roads to planar **meter** coordinates (for example, local UTM zone via QGIS or `osm2wkt`). Unprojected WGS84 latitude/longitude degrees will compress an entire city into a sub-meter square.
2. **Ensure a Single Connected Road Graph:** `ShortestPathMapBasedMovement` computes Dijkstra shortest paths across shared endpoint coordinates. Prune disconnected road islands so all nodes can navigate cleanly without pathfinding stalls.
3. **Measure Your Bounding Box (`worldSize`):** Record `(max_x - min_x)` and `(max_y - min_y)` in meters and add `50–100 m` padding for `MovementModel.worldSize`.
4. **Place Files Under `..\the-one\data\<city>\`:** For example, `data/mycity/roads.wkt` (and optional transit route `.wkt` lines in the **exact same CRS**).

### Step 2: Configure Your 24-Hour City Scenario File
Copy `scenarios/suite24h/s1_b10m_t300.txt` to `scenarios/suite24h/mycity_b10m_t300.txt` (or parameterize the template in `tools/generate_suite24h_scenarios.py`) and edit the map, world bounds, and report path:

```ini
# 1. Isolate output path and scenario prefix
Scenario.name = MyCity24h_B10M_T300_%%Group.router%%_%%MovementModel.rngSeed%%
Report.reportDir = reports/mycity_24h/s1_b10m_t300

# 2. Match MovementModel.worldSize to >= your WKT bounding box (width, height in meters)
MovementModel.worldSize = <WIDTH_M>, <HEIGHT_M>

# 3. Point MapBasedMovement to your custom WKT file(s)
MapBasedMovement.nrofMapFiles = 1
MapBasedMovement.mapFile1 = data/mycity/roads.wkt
# (Remove mapFile2..mapFile4 unless supplying separate road layers)

# 4. Keep Group okMaps indices within [1 .. nrofMapFiles]
Group2.okMaps = 1
Group3.okMaps = 1
Group7.okMaps = 1

# 5. Update fixed-route transit groups (Group4, Group5, Group6):
#    Option A — Custom transit routes exported in the SAME projected meter CRS:
#      Group4.movementModel = MapRouteMovement
#      Group4.routeFile = data/mycity/transit_line1.wkt
#    Option B — Single-layer city map (no separate transit routes):
Group4.movementModel = ShortestPathMapBasedMovement
Group4.okMaps = 1
#    (Repeat Option B for Group5 and Group6, removing routeFile/routeType keys)
```

Retain the remaining 24-hour evaluation settings for comparability: `Scenario.endTime = 86400`, `Scenario.updateInterval = 0.5`, `Group.initialEnergy = 5300, 7300`, `Events1..6` (including Events A/B/C), and the `19` prime seeds `[8101; ...; 8269]`. Note that if your city bounding area differs significantly from Helsinki's `4,500 × 3,400 m` (`15.3 km²`), encounter frequency will scale with spatial density unless you adjust `Group1..3.nrofHosts` proportionally.

### Step 3: Smoke-Test, Run in Parallel & Analyze
1. **10-Minute Single-Run Map Smoke Test** (from `..\the-one\`; use a temporary copy with `Scenario.endTime = 600`, single router `ManagedSprayAndWaitRouter`, single seed `8101`):
   ```powershell
   java -Xmx1536M -cp "target;lib\*" core.DTNSim -b 1 scenarios\mycity_smoke.txt
   ```
   Confirm trajectories load cleanly without `SimError` map/coordinate exceptions.
2. **Dry-Run & Launch Parallel 24-Hour Sweep:**
   ```powershell
   python parallel_batch_runner.py --scenario scenarios\suite24h\mycity_b10m_t300.txt --dry-run
   python parallel_batch_runner.py --scenario scenarios\suite24h\mycity_b10m_t300.txt --workers 6 --mem 2048M --priority low --resume
   ```
3. **Post-Run Audit & Plots:** Run `audit_suite24h_smoke.py` and `build_suite24h_package.py` / `plot_suite24h_figures.py` over `reports/mycity_24h/` to verify message/energy conservation and generate summary tables and plots.
