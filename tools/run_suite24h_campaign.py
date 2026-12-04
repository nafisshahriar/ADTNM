"""
Resumable Master Campaign Orchestrator for the Unified 24-Hour ADTNM Evaluation Suite.

Executes all 13 unified 24-hour scenarios sequentially by stage using
parallel_batch_runner.py with --resume support, routes per-run logs to
reports/suite24h/campaign.log, writes stage state to reports/suite24h/campaign_status.json,
and emits a frozen SHA-256 manifest upon completion.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone

STAGES = [
    ("center",    "s1_b10m_t300",             "scenarios/suite24h/s1_b10m_t300.txt",             "2048M"),
    ("ablation",  "s2_control_ablation",      "scenarios/suite24h/s2_control_ablation_b10m_t300.txt", "2048M"),
    ("factorial", "s1_b5m_t300",              "scenarios/suite24h/s1_b5m_t300.txt",              "2048M"),
    ("factorial", "s1_b20m_t300",             "scenarios/suite24h/s1_b20m_t300.txt",             "2048M"),
    ("factorial", "s1_b10m_t120",             "scenarios/suite24h/s1_b10m_t120.txt",             "2048M"),
    ("factorial", "s1_b10m_t720",             "scenarios/suite24h/s1_b10m_t720.txt",             "2048M"),
    ("factorial", "s1_b5m_t120",              "scenarios/suite24h/s1_b5m_t120.txt",              "2048M"),
    ("factorial", "s1_b5m_t720",              "scenarios/suite24h/s1_b5m_t720.txt",              "2048M"),
    ("factorial", "s1_b20m_t120",             "scenarios/suite24h/s1_b20m_t120.txt",             "2048M"),
    ("factorial", "s1_b20m_t720",             "scenarios/suite24h/s1_b20m_t720.txt",             "2048M"),
    ("scale",     "s3_scale_60",              "scenarios/suite24h/s3_scale_60.txt",              "1536M"),
    ("scale",     "s3_scale_250",             "scenarios/suite24h/s3_scale_250.txt",             "2048M"),
    ("scale",     "s3_scale_500",             "scenarios/suite24h/s3_scale_500.txt",             "2560M"),
]


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def count_completed_reports(report_dir):
    if not os.path.isdir(report_dir):
        return 0
    return sum(
        1
        for name in os.listdir(report_dir)
        if name.endswith("_MessageStatsReport.txt")
        and os.path.getsize(os.path.join(report_dir, name)) > 0
    )


def read_report_dir(scen_path, one_dir):
    with open(scen_path, "r", encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if s.startswith("Report.reportDir"):
                _, val = s.split("=", 1)
                return os.path.join(one_dir, val.strip().replace("/", os.sep))
    return ""


def write_status(status_path, state):
    os.makedirs(os.path.dirname(status_path), exist_ok=True)
    tmp = status_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2)
    os.replace(tmp, status_path)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(65536):
            h.update(chunk)
    return h.hexdigest()


def write_manifest(suite_dir, one_dir):
    manifest_path = os.path.join(suite_dir, "sha256_manifest.json")
    entries = {}
    for dirpath, _, filenames in os.walk(suite_dir):
        for fn in sorted(filenames):
            if fn.endswith(".txt"):
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, one_dir).replace(os.sep, "/")
                entries[rel] = {
                    "size": os.path.getsize(full),
                    "sha256": sha256_file(full),
                }
    tmp = manifest_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"generated_utc": utc_now(), "file_count": len(entries), "files": entries}, fh, indent=2)
    os.replace(tmp, manifest_path)


def run_runner(cmd, one_dir, log_fh):
    log_fh.write(f"\n>>> [{utc_now()}] CMD: {' '.join(cmd)}\n")
    log_fh.flush()
    proc = subprocess.Popen(
        cmd,
        cwd=one_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    try:
        for line in proc.stdout:
            log_fh.write(line)
            log_fh.flush()
        return proc.wait()
    except BaseException:
        proc.terminate()
        raise


def main():
    parser = argparse.ArgumentParser(description="Run unified 24-hour ADTNM evaluation campaign.")
    parser.add_argument("--one-dir", default=".", help="Path to the-one directory")
    parser.add_argument(
        "--stage",
        default="all",
        choices=["all", "center", "ablation", "factorial", "scale"],
        help="Stage group to run",
    )
    parser.add_argument("--workers", type=int, default=6, help="Parallel JVM workers (default: 6)")
    parser.add_argument(
        "--priority",
        default="low",
        choices=["low", "normal"],
        help="OS process priority passed to parallel_batch_runner.py",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Resolve and print stage plans without executing simulations",
    )
    args = parser.parse_args()

    one_dir = os.path.abspath(args.one_dir)
    runner_script = os.path.join(one_dir, "parallel_batch_runner.py")
    if not os.path.isfile(runner_script):
        print(f"ERROR: parallel_batch_runner.py not found in {one_dir}", file=sys.stderr)
        return 2

    suite_dir = os.path.join(one_dir, "reports", "suite24h")
    log_path = os.path.join(suite_dir, "campaign.log")
    status_path = os.path.join(suite_dir, "campaign_status.json")
    selected = [s for s in STAGES if args.stage == "all" or s[0] == args.stage]

    state = {
        "started_utc": utc_now(),
        "updated_utc": utc_now(),
        "one_dir": one_dir,
        "stage_filter": args.stage,
        "workers": args.workers,
        "priority": args.priority,
        "dry_run": args.dry_run,
        "stages": {
            name: {
                "scenario": scen_rel,
                "mem": mem,
                "status": "pending",
                "elapsed_sec": 0.0,
                "completed_runs": 0,
            }
            for _, name, scen_rel, mem in selected
        },
    }

    if args.dry_run:
        total_planned = 0
        for _, name, scen_rel, mem in selected:
            cmd = [
                sys.executable,
                runner_script,
                "--scenario",
                scen_rel,
                "--workers",
                str(args.workers),
                "--priority",
                args.priority,
                "--mem",
                mem,
                "--dry-run",
            ]
            res = subprocess.run(cmd, cwd=one_dir, capture_output=True, text=True)
            planned = "NA"
            for ln in (res.stdout or "").splitlines():
                if "Total Planned Runs:" in ln:
                    planned = ln.strip()
                    try:
                        n_str = planned.split(":")[1].strip().split()[0]
                        total_planned += int(n_str)
                    except Exception:
                        pass
                    break
            print(f"[DRY-RUN] {name:22s} | mem={mem:5s} | {planned}", flush=True)
            if res.returncode != 0:
                print(res.stdout, res.stderr, file=sys.stderr)
                return res.returncode
        print(f"[DRY-RUN] GRAND TOTAL PLANNED RUNS: {total_planned}", flush=True)
        return 0

    os.makedirs(suite_dir, exist_ok=True)
    write_status(status_path, state)
    all_ok = True

    with open(log_path, "a", encoding="utf-8") as log_fh:
        log_fh.write(f"\n==================== SUITE24H CAMPAIGN START {utc_now()} ====================\n")
        for _, name, scen_rel, mem in selected:
            scen_abs = os.path.join(one_dir, scen_rel.replace("/", os.sep))
            rep_dir = read_report_dir(scen_abs, one_dir)
            cmd = [
                sys.executable,
                runner_script,
                "--scenario",
                scen_rel,
                "--workers",
                str(args.workers),
                "--priority",
                args.priority,
                "--mem",
                mem,
                "--resume",
            ]
            t0 = time.time()
            state["stages"][name]["status"] = "running"
            state["updated_utc"] = utc_now()
            write_status(status_path, state)
            print(f"[START] {name} (mem={mem}, workers={args.workers})", flush=True)

            rc = run_runner(cmd, one_dir, log_fh)
            if rc != 0:
                print(f"[RETRY] {name} exited rc={rc}; running one --resume retry", flush=True)
                rc = run_runner(cmd, one_dir, log_fh)

            dur = round(time.time() - t0, 1)
            done_cnt = count_completed_reports(rep_dir) if rep_dir else 0
            st = "done" if rc == 0 else "failed"
            if rc != 0:
                all_ok = False
            state["stages"][name]["status"] = st
            state["stages"][name]["elapsed_sec"] = dur
            state["stages"][name]["completed_runs"] = done_cnt
            state["updated_utc"] = utc_now()
            write_status(status_path, state)
            print(f"[END  ] {name} | status={st} | completed={done_cnt} | {dur/60.0:.1f} min", flush=True)

        state["finished_utc"] = utc_now()
        state["updated_utc"] = state["finished_utc"]
        write_status(status_path, state)
        if all_ok:
            write_manifest(suite_dir, one_dir)

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
