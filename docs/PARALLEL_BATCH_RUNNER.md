# `parallel_batch_runner.py` — Multi-Core Batch Runner Reference

[`tools/parallel_batch_runner.py`](../tools/parallel_batch_runner.py) is a multi-core process orchestrator for **The ONE** simulator. Because stock `DTNSim -b 1:N` runs swept parameter combinations sequentially inside a single JVM, `parallel_batch_runner.py` parses the ONE scenario file and runs individual run indices (`-b k:k`) concurrently across multiple isolated low-priority JVM processes.

---

## Architecture & Execution Pipeline

```mermaid
flowchart TD
    A["1. Parse Scenario .txt<br/>(parse_scenario_settings)"] --> B["2. Pairwise Coprime Guard<br/>(gcd == 1 across swept lists)"]
    B -->|"--dry-run"| C["Print Resolved Scenario Names & Total Runs"]
    B -->|"Execute"| D{"--resume?"}
    D -->|"Yes"| E["Skip Runs With Non-Empty *_MessageStatsReport.txt"]
    D -->|"No"| F["Queue Full Run Range [start .. end]"]
    E --> G["ThreadPoolExecutor (default: 50% CPU cores)"]
    F --> G
    G --> H["Child JVM Pool (-b id:id, -Xmx, BELOW_NORMAL/nice=10)"]
    H --> I["Live Console Progress ([START] / [DONE] / [FAIL])"]
    H -->|"SIGINT / SIGTERM / Exit"| J["terminate_all_children()<br/>Kill Child Process Trees Cleanly"]
```

---

## Core Mechanisms (`tools/parallel_batch_runner.py`)

1. **Scenario Parsing & ONE Modulo Indexing (`parse_scenario_settings`, `resolve_run_setting`, `resolve_scenario_name`)**
   - Reads `key = value` settings and extracts bracketed sweep lists (`[val1; val2; ...]`).
   - Replicates The ONE's exact 1-based list indexing rule: `vals[(run_id - 1) % len(vals)]`.
   - Expands `%%Key%%` placeholders inside `Scenario.name` so every run's exact report filename prefix is resolved prior to launching Java.
2. **Pairwise-Coprime Sweep Validation Guard (`validate_coprime_sweeps`)**
   - Computes `math.gcd(len_i, len_j)` across all swept parameter arrays.
   - Prevents silent modulo aliasing where non-coprime counts (such as `8` routers × `10` seeds, `gcd = 2`) skip combinations. Aborts with exit code `2` unless `--force` is passed.
   - Computes `total_cartesian = prod(len_i)` so `--end` can be inferred automatically.
3. **Dry-Run & Crash-Safe Resume (`--dry-run`, `--resume`)**
   - `--dry-run` validates coprimality and prints the target report directory, first 5 + last resolved scenario names, and run count without launching any JVM.
   - `--resume` inspects `<Report.reportDir>/<resolved_name>_MessageStatsReport.txt` and queues only missing or zero-byte runs.
4. **Polite Multi-Core Worker Pool & JVM Flags (`run_single`, `_build_popen_kwargs`)**
   - Spawns up to `--workers` parallel child processes (default: `max(1, cpu_count // 2)`) inside a `ThreadPoolExecutor`.
   - Sets `BELOW_NORMAL_PRIORITY_CLASS | CREATE_NEW_PROCESS_GROUP` on Windows and `os.nice(10)` + `start_new_session=True` on POSIX so interactive desktop responsiveness stays smooth during long multi-hour campaigns.
   - Passes tuned child JVM flags: `-server`, `-Xms512M`, `-Xmx<--mem>`, `-XX:+UseParallelGC`, `-XX:+TieredCompilation`, `-XX:TieredStopAtLevel=4`, `-Djava.awt.headless=true`, and `-Djava.util.Arrays.useLegacyMergeSort=true` (preventing comparator contract exceptions in stock ONE routers).
5. **Zero-Orphan Process Tree Termination (`terminate_all_children`, `_kill_proc_tree`)**
   - Hooks `atexit`, `SIGINT`, `SIGTERM`, and `SIGBREAK`.
   - On Ctrl+C or exit, sets `_STOP_EVENT` to cancel queued futures and forcefully kills every tracked child JVM process tree (`taskkill /F /T /PID` on Windows, `os.killpg(..., SIGKILL)` on Linux/macOS).

---

## CLI Options Reference

| Flag | Short | Default | Description |
|---|---|---|---|
| `--scenario` | `-s` | `scenarios/dtnma_batch_scenario.txt` | Scenario `.txt` path (relative to `the-one/` or absolute) |
| `--start` | — | `1` | Starting 1-based run index |
| `--end` | — | Cartesian product | Ending 1-based run index (inclusive) |
| `--workers` | `-w` | `max(1, cpu_count // 2)` | Maximum concurrent child JVM processes |
| `--priority` | — | `low` | OS scheduling priority (`low` or `normal`) |
| `--mem` | `-m` | `1536M` | Maximum JVM heap per child worker (`-Xmx`) |
| `--force` | — | `false` | Bypass pairwise-coprime length guard |
| `--dry-run` | — | `false` | Validate coprimality and preview resolved runs without executing |
| `--resume` | — | `false` | Skip runs with non-empty `*_MessageStatsReport.txt` |

---

## Usage Examples

Always execute `parallel_batch_runner.py` from inside the deployed `the-one/` directory (`install.py` copies it there automatically so `target/` and `lib/*.jar` sit in the runner's base directory):

```powershell
# PowerShell (inside ..\the-one)
$env:PYTHONDONTWRITEBYTECODE = '1'

# 1. Validate coprime counts and preview run names
python parallel_batch_runner.py --scenario scenarios\suite24h\s1_b10m_t300.txt --dry-run

# 2. Run 6 parallel low-priority JVMs with 2 GB heap each and crash-safe resume
python parallel_batch_runner.py --scenario scenarios\suite24h\s1_b10m_t300.txt --workers 6 --mem 2048M --priority low --resume

# 3. Run only indices 1..38 (e.g., partial slice)
python parallel_batch_runner.py --scenario scenarios\suite24h\s1_b10m_t300.txt --start 1 --end 38 --workers 4
```

```bash
# Linux / macOS (inside ../the-one)
PYTHONDONTWRITEBYTECODE=1 python3 parallel_batch_runner.py \
  --scenario scenarios/suite24h/s1_b10m_t300.txt \
  --workers 6 --mem 2048M --priority low --resume
```

---

## Operational Notes

- **Directory Assumption (`the_one_dir`):** `parallel_batch_runner.py` resolves `the_one_dir = os.path.dirname(os.path.abspath(__file__))` and constructs classpath `target;lib/ECLA.jar;lib/DTNConsoleConnection.jar` relative to itself. Run the copy deployed inside `the-one/`, not directly inside `ADTNM/tools/`.
- **ETA Estimate Caveat:** Because `elapsed / completed` already reflects wall-clock parallel throughput and the progress formatter divides remaining work by `workers` again (`(total_to_run - completed) * avg_per_run / workers`), the printed `ETA` underestimates true wall time remaining by approximately a factor of `workers`.
