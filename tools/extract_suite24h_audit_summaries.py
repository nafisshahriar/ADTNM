"""
Extract compact per-run ARI counts and hourly timeline breakdowns from
suite24h center DtnmaAuditReport files prior to reclaiming raw audit log space.
"""

import csv
import os
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

ONE_DIR = r"n:\R&D\cog\the-one"
OUT_DIR = r"n:\R&D\cog\publication_package_24h\data"

TARGET_STAGES = [
    ("s1_b10m_t300", os.path.join(ONE_DIR, "reports", "suite24h", "s1_b10m_t300")),
    ("s2_control_ablation", os.path.join(ONE_DIR, "reports", "suite24h", "s2_control_ablation")),
]

TIMELINE_ROUTERS = {
    "ManagedSprayAndWaitRouter",
    "ManagedProphetV2Router",
    "ManagedMaxPropRouter",
    "ManagedEpidemicRouter",
}

PROF_MAP = {
    "SAFE_EMERGENCY_HOLD": 0,
    "SAFE_THROTTLE_STRICT": 1,
    "BALANCED_CONSERVATIVE": 2,
    "BALANCED_AGILE_FOCUS": 3,
    "STANDARD_SPRAY_FOCUS": 4,
    "EXPLORE_AGILE_SPRAY": 5,
    "HIGH_SPRAY_BACKPRESSURE": 6,
    "HIGH_SPRAY_OPEN": 7,
}

FN_RE = re.compile(r"^(?:S1_B10M_T300|S2_CtrlAbl)_([A-Za-z0-9]+)_(\d+)_DtnmaAuditReport\.txt$")


def process_file(task):
    stage, router, seed, path = task
    ari_counts = Counter()
    ari_overrides = Counter()
    total_rows = 0

    want_timeline = (stage == "s1_b10m_t300" and router in TIMELINE_ROUTERS)
    # 24 bins x [total, p0, p1, p2, p3, p4, p5, short_contact, energy_crit, ict_surge, sparse_boost, nominal, energy_horizon, shield_override]
    bins = [[0] * 14 for _ in range(24)] if want_timeline else None

    with open(path, "r", encoding="utf-8", buffering=4 * 1024 * 1024) as fh:
        for line in fh:
            if not line or line[0] == "#":
                continue
            parts = line.rstrip("\r\n").split("\t")
            if len(parts) < 20:
                continue
            total_rows += 1
            exec_act = parts[16]
            status = parts[17]
            ari = parts[19]
            is_ov = 1 if status == "OVERRIDE" else 0
            ari_counts[ari] += 1
            if is_ov:
                ari_overrides[ari] += 1

            if want_timeline:
                try:
                    t = float(parts[0])
                except ValueError:
                    continue
                hb = int(t // 3600.0)
                if hb < 0:
                    hb = 0
                elif hb > 23:
                    hb = 23
                row = bins[hb]
                row[0] += 1
                pidx = PROF_MAP.get(exec_act, -1)
                if 0 <= pidx <= 5:
                    row[1 + pidx] += 1
                if ari == "ARI://DTNMA/MOB/SHORT_CONTACT_CAP":
                    row[7] += 1
                elif ari == "ARI://DTNMA/MOB/ENERGY_CRIT_HOLD":
                    row[8] += 1
                elif ari == "ARI://DTNMA/MOB/ICT_SURGE_THROTTLE":
                    row[9] += 1
                elif ari == "ARI://DTNMA/MOB/SPARSE_LONG_CONTACT_BOOST":
                    row[10] += 1
                elif ari == "ARI://DTNMA/MOB/NOMINAL_BALANCED":
                    row[11] += 1
                elif ari.startswith("ARI://DTNMA/MOB/ENERGY_HORIZON_"):
                    row[12] += 1
                if is_ov:
                    row[13] += 1

    return stage, router, seed, total_rows, dict(ari_counts), dict(ari_overrides), bins


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    tasks = []
    for stage, sdir in TARGET_STAGES:
        if not os.path.isdir(sdir):
            continue
        for fn in sorted(os.listdir(sdir)):
            m = FN_RE.match(fn)
            if not m:
                continue
            router, seed_str = m.group(1), m.group(2)
            full = os.path.join(sdir, fn)
            if os.path.getsize(full) < 4096:
                continue
            tasks.append((stage, router, int(seed_str), full))

    print(f"Found {len(tasks)} non-trivial audit logs across center stages.")
    counts_rows = []
    timeline_agg = defaultdict(lambda: [[0] * 14 for _ in range(24)])

    with ProcessPoolExecutor(max_workers=4) as pool:
        for res in pool.map(process_file, tasks, chunksize=4):
            stage, router, seed, total_rows, ari_counts, ari_overrides, bins = res
            for ari, cnt in sorted(ari_counts.items()):
                counts_rows.append((
                    stage, router, seed, total_rows, ari, cnt, ari_overrides.get(ari, 0)
                ))
            if bins is not None:
                acc = timeline_agg[router]
                for hb in range(24):
                    for k in range(14):
                        acc[hb][k] += bins[hb][k]

    counts_rows.sort(key=lambda r: (r[0], r[1], r[2], r[4]))
    counts_path = os.path.join(OUT_DIR, "audit_rule_counts_center.csv")
    with open(counts_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["stage", "router", "seed", "total_rows", "ari", "count", "override_count"])
        w.writerows(counts_rows)

    timeline_path = os.path.join(OUT_DIR, "audit_rule_timeline_center.csv")
    with open(timeline_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow([
            "router", "hour_bin", "total_rows",
            "p0_frac", "p1_frac", "p2_frac", "p3_frac", "p4_frac", "p5_frac",
            "short_contact_frac", "energy_crit_frac", "ict_surge_frac",
            "sparse_boost_frac", "nominal_frac", "energy_horizon_frac",
            "shield_override_frac",
        ])
        for router in sorted(timeline_agg.keys()):
            acc = timeline_agg[router]
            for hb in range(24):
                row = acc[hb]
                tot = row[0]
                if tot > 0:
                    fracs = [f"{row[k] / tot:.8f}" for k in range(1, 14)]
                else:
                    fracs = ["0.00000000"] * 13
                w.writerow([router, hb, tot] + fracs)

    print(f"Wrote {len(counts_rows)} rows -> {counts_path}")
    print(f"Wrote {len(timeline_agg) * 24} rows -> {timeline_path}")


if __name__ == "__main__":
    main()
