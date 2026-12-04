#!/usr/bin/env python3
"""
Smoke-audit script for the unified 24-hour ADTNM suite.
Verifies across all completed runs in s1_b10m_t300 and s2_control_ablation:
1. Exact unique-message fate balance for critical and bulk messages.
2. Exact Option E1 energy conservation (scan + discovery + dataTx + ctrlTx == init - end).
3. Presence and validity of all A-F KPIs and MeanBufferOcc timeline column.
"""

import math
from pathlib import Path


def parse_kv(path: Path):
    data = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if ": " in line and not line.startswith("#"):
            k, v = line.split(": ", 1)
            k = k.strip()
            v = v.strip()
            try:
                data[k] = float(v)
            except ValueError:
                pass
    return data


def audit_dir(rep_dir: Path, label: str):
    files = sorted(rep_dir.glob("*_DtnmaMetricsReport.txt"))
    print(f"\n=== {label} ({len(files)} runs) ===")
    if not files:
        print("NO REPORT FILES FOUND")
        return False

    ok_all = True
    hdr = (
        f"{'Router':<30} {'Seed':>4} {'Alive':>5} {'CritDel':>8} {'BulkDel':>8} "
        f"{'UniqLost':>8} {'AvgQ':>6} {'ICT_s':>7} {'CtrlE_J':>8} {'CPU_p95':>7} {'Sw/nh':>6}"
    )
    print(hdr)
    print("-" * len(hdr))

    for f in files:
        stem = f.name.replace("_DtnmaMetricsReport.txt", "")
        parts = stem.split("_")
        seed = parts[-1]
        router = "_".join(parts[2:-1]) if stem.startswith("S1_") else "_".join(parts[1:-1])
        d = parse_kv(f)

        # 1. Exact unique fate balance
        crit_sum = (
            d["critical_delivered_unique"]
            + d["critical_lost_buffer_evicted_unique"]
            + d["critical_lost_ttl_expired_unique"]
            + d["critical_undelivered_in_buffer_at_end_unique"]
            + d["critical_lost_other_removed_unique"]
        )
        crit_diff = abs(crit_sum - d["critical_created"])

        bulk_sum = (
            d["bulk_delivered_unique"]
            + d["bulk_lost_buffer_evicted_unique"]
            + d["bulk_lost_ttl_expired_unique"]
            + d["bulk_undelivered_in_buffer_at_end_unique"]
            + d["bulk_lost_other_removed_unique"]
        )
        bulk_diff = abs(bulk_sum - d["bulk_created"])

        # 2. Exact Option E1 energy conservation
        e_parts = (
            d["scan_energy_J"]
            + d["discovery_energy_J"]
            + d["data_tx_energy_J"]
            + d["ctrl_tx_energy_J"]
        )
        e_diff = abs(e_parts - d["field_energy_spent_total_J"])

        is_managed = "Managed" in router
        ctrl_ok = (d["ctrl_tx_energy_J"] > 0.0) if is_managed else (d["ctrl_tx_energy_J"] == 0.0)

        # 3. Check NaNs and required metrics
        has_nan = any(math.isnan(v) or math.isinf(v) for v in d.values())
        ict_ok = d["avg_ict_s"] > 0.0
        q_ok = d["avg_buffer_occupancy"] >= 0.0

        # 4. Check timeline column MeanBufferOcc
        tl_file = rep_dir / f"{stem}_DtnmaRecoveryTimelineReport.txt"
        tl_ok = False
        if tl_file.is_file():
            tl_lines = tl_file.read_text(encoding="utf-8").splitlines()
            if tl_lines and "MeanBufferOcc" in tl_lines[0] and len(tl_lines) > 10:
                last_cols = tl_lines[-1].split("\t")
                tl_ok = len(last_cols) == 11 and float(last_cols[8]) >= 0.0

        row_ok = (
            crit_diff == 0.0
            and bulk_diff == 0.0
            and e_diff < 0.05
            and ctrl_ok
            and not has_nan
            and ict_ok
            and q_ok
            and tl_ok
        )
        if not row_ok:
            ok_all = False
            print(
                f"  [WARN] {stem}: crit_diff={crit_diff}, bulk_diff={bulk_diff}, "
                f"e_diff={e_diff:.6f}, ctrl_ok={ctrl_ok}, nan={has_nan}, ict_ok={ict_ok}, tl_ok={tl_ok}"
            )

        print(
            f"{router:<30} {seed:>4} {int(d['field_alive_end']):>5} "
            f"{d['critical_delivery_prob']*100:>7.2f}% {d['bulk_delivery_prob']*100:>7.2f}% "
            f"{int(d['unique_critical_lost']):>8} {d['avg_buffer_occupancy']:>6.3f} "
            f"{d['avg_ict_s']:>7.1f} {d['ctrl_tx_energy_J']:>8.3f} "
            f"{d['decision_cpu_us_p95']:>7.1f} {d['reconfigurations_per_node_hour']:>6.2f}"
        )

    return ok_all


def main():
    base = Path(r"n:\R&D\cog\the-one\reports\suite24h")
    ok1 = audit_dir(base / "s1_b10m_t300", "S1 Center (10M/30M, 300m)")
    ok2 = audit_dir(base / "s2_control_ablation", "S2 Control & Ablation (10M/30M, 300m)")
    print(f"\nOVERALL SMOKE AUDIT: {'PASSED' if (ok1 and ok2) else 'FAILED'}")
    raise SystemExit(0 if (ok1 and ok2) else 1)


if __name__ == "__main__":
    main()
