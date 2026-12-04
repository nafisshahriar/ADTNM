"""
Generate 6 IEEE TMC publication-grade figures (vector PDF + 600 DPI PNG)
for the Unified 24-Hour ADTNM Evaluation Suite (suite24h).

Reads strictly from:
  - n:/R&D/cog/publication_package_24h/data/runs_master_suite24h.csv
  - n:/R&D/cog/publication_package_24h/data/audit_rule_timeline_center.csv
  - n:/R&D/cog/publication_package_24h/tables/*.csv
  - n:/R&D/cog/the-one/reports/suite24h/s1_b10m_t300/*_DtnmaRecoveryTimelineReport.txt
  - n:/R&D/cog/the-one/reports/suite24h/s2_control_ablation/*_DtnmaRecoveryTimelineReport.txt
"""

import glob
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
from scipy import stats

PKG_DIR = r"n:\R&D\cog\publication_package_24h"
FIG_DIR = os.path.join(PKG_DIR, "figures")
REPORTS_ROOT = r"n:\R&D\cog\the-one\reports\suite24h"

# IEEE TMC Typography & Style
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif", "Liberation Serif"],
    "font.size": 8.0,
    "axes.titlesize": 8.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.0,
    "xtick.labelsize": 7.4,
    "ytick.labelsize": 7.4,
    "legend.fontsize": 7.3,
    "figure.titlesize": 9.5,
    "axes.linewidth": 0.7,
    "grid.linewidth": 0.45,
    "lines.linewidth": 1.4,
    "patch.linewidth": 0.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "savefig.dpi": 600,
})

# Colorblind-safe Okabe-Ito / Tol palette
COL_STOCK = "#7B848F"
COL_STATIC = "#009E73"
COL_SRL = "#E69F00"
COL_M2MOB = "#0072B2"
COL_VERM = "#D55E00"
COL_PURPLE = "#CC79A7"
COL_SKY = "#56B4E9"
COL_DARK = "#2B303A"
COL_EVENT = "#ECEFF4"


def save_fig(fig, stem):
    os.makedirs(FIG_DIR, exist_ok=True)
    for ext in ("pdf", "png"):
        out = os.path.join(FIG_DIR, f"{stem}.{ext}")
        fig.savefig(out, bbox_inches="tight", pad_inches=0.04, dpi=600)
    plt.close(fig)
    print(f"Saved {stem}.{{pdf,png}}")


def ci95_half(vals):
    arr = np.asarray(vals, dtype=float)
    arr = arr[~np.isnan(arr)]
    n = len(arr)
    if n < 2:
        return 0.0
    sd = float(np.std(arr, ddof=1))
    if sd == 0.0:
        return 0.0
    return float(stats.t.ppf(0.975, df=n - 1) * sd / np.sqrt(n))


def load_timelines(stage_dir, router_name):
    spath = os.path.join(REPORTS_ROOT, stage_dir)
    pattern = os.path.join(spath, f"*_{router_name}_*_DtnmaRecoveryTimelineReport.txt")
    files = sorted(glob.glob(pattern))
    dfs = []
    for fp in files:
        try:
            tdf = pd.read_csv(fp, sep="\t")
            tdf.columns = [c.lstrip("# ").strip() for c in tdf.columns]
            tdf["Hour"] = tdf["SimTime"] / 3600.0
            dfs.append(tdf)
        except Exception:
            pass
    if not dfs:
        return None
    cat = pd.concat(dfs, ignore_index=True)
    # Round SimTime to nearest snapshot to align cleanly across seeds
    cat["SnapT"] = cat["SimTime"].round(1)
    grp = cat.groupby("SnapT")
    out = pd.DataFrame({"Hour": grp["SnapT"].first() / 3600.0})
    for col in ["FieldAliveNodes", "FieldMeanSoC", "MeanBufferOcc", "RollingCritDeliv", "RollingDeliv"]:
        if col in cat.columns:
            out[f"{col}_mean"] = grp[col].mean().values
            out[f"{col}_ci"] = grp[col].apply(ci95_half).values
    return out.sort_values("Hour").reset_index(drop=True)


# ------------------------------------------------------------------
# Figure 1: Three-Level Decomposition across 4 Substrates
# ------------------------------------------------------------------
def plot_fig1(df):
    subs = [
        ("SnW", "Spray-and-Wait", "SprayAndWaitRouter", "ManagedSnWStaticRouter", "ManagedSprayAndWaitRouter"),
        ("PRoPHETv2", "PRoPHETv2", "ProphetV2Router", "ManagedProphetV2StaticRouter", "ManagedProphetV2Router"),
        ("MaxProp", "MaxProp", "MaxPropRouter", "ManagedMaxPropStaticRouter", "ManagedMaxPropRouter"),
        ("Epidemic", "Epidemic", "EpidemicRouter", "ManagedEpidemicStaticRouter", "ManagedEpidemicRouter"),
    ]
    levels = [
        ("Level 1: Stock Forwarding", "s1_b10m_t300", 2, COL_STOCK, ""),
        ("Level 2: Static ADTNM", "s2_control_ablation", 3, COL_STATIC, "//"),
        ("Level 3: Adaptive M2-Mob", "s1_b10m_t300", 4, COL_M2MOB, ""),
    ]
    panels = [
        ("field_alive_end", "(a) 24-Hour Field Survival", "Surviving Field Nodes (/120)", (0, 128), "{:.1f}"),
        ("crit_deliv_pct", "(b) Critical Telemetry Delivery", "Critical Delivery Ratio (%)", (0, 114), "{:.1f}"),
        ("bulk_deliv_pct", "(c) Peer Bulk Delivery", "Bulk Delivery Ratio (%)", (0, 92), "{:.1f}"),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.80), constrained_layout=False)
    fig.subplots_adjust(left=0.065, right=0.99, bottom=0.18, top=0.80, wspace=0.34)

    x = np.arange(len(subs))
    w = 0.255

    for ax, (met, title, ylabel, ylim, fmt) in zip(axes, panels):
        for li, (lvl_label, stage, s_idx, color, hatch) in enumerate(levels):
            means, cis = [], []
            for tup in subs:
                sub_df = df[(df["stage_dir"] == stage) & (df["router"] == tup[s_idx])]
                vals = sub_df[met].to_numpy(dtype=float)
                means.append(float(np.mean(vals)))
                cis.append(ci95_half(vals))
            xpos = x + (li - 1) * w
            ax.bar(
                xpos, means, width=w, yerr=cis, capsize=2.6,
                color=color, edgecolor="#222222", linewidth=0.5,
                hatch=hatch, error_kw={"elinewidth": 1.05, "ecolor": "#111111"},
                label=lvl_label if ax is axes[0] else None, zorder=3
            )
            for bx, by, bci in zip(xpos, means, cis):
                y_txt = by + bci + (ylim[1] - ylim[0]) * 0.020
                ax.text(bx, y_txt, fmt.format(by), ha="center", va="bottom",
                        fontsize=6.0, rotation=90, color="#222222")

        ax.set_title(title, pad=6)
        ax.set_ylabel(ylabel)
        ax.set_xticks(x)
        ax.set_xticklabels([s[1] for s in subs], rotation=18, ha="right")
        ax.set_ylim(*ylim)
        ax.grid(axis="y", linestyle="--", alpha=0.35, zorder=0)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.52, 0.99),
               ncol=3, frameon=True, framealpha=0.95, edgecolor="#CCCCCC")
    save_fig(fig, "fig1_three_level_decomposition")


# ------------------------------------------------------------------
# Figure 2: 3x3 Buffer x TTL Factorial Heatmaps (4 Substrates)
# ------------------------------------------------------------------
def plot_fig2(df):
    subs = [
        ("Spray-and-Wait", "SprayAndWaitRouter", "ManagedSprayAndWaitRouter"),
        ("PRoPHETv2", "ProphetV2Router", "ManagedProphetV2Router"),
        ("MaxProp", "MaxPropRouter", "ManagedMaxPropRouter"),
        ("Epidemic", "EpidemicRouter", "ManagedEpidemicRouter"),
    ]
    bufs = [5, 10, 20]
    ttls = [120, 300, 720]

    # Build 3x3 grids for each substrate and metric
    fig, axes = plt.subplots(3, 4, figsize=(7.16, 5.10), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.09, right=0.89, bottom=0.09, top=0.92, wspace=0.10, hspace=0.18)

    row_specs = [
        ("Δ Critical Delivery (pp)", "crit_deliv_pct", True, "YlGnBu", (0, 75), "{:+.1f}"),
        ("Δ Bulk Delivery (pp)", "bulk_deliv_pct", True, "RdBu", (-25, 25), "{:+.1f}"),
        ("Managed Alive (/120)", "field_alive_end", False, "YlGn", (0, 120), "{:.1f}"),
    ]

    f2_tbl = pd.read_csv(os.path.join(PKG_DIR, "tables", "table_F2_factorial_3x3.csv"))

    for ri, (rtitle, met, is_delta, cmap_name, (vmin, vmax), fmt) in enumerate(row_specs):
        cmap = plt.get_cmap(cmap_name)
        last_im = None
        for ci, (sub_lbl, s_r, m_r) in enumerate(subs):
            ax = axes[ri, ci]
            mat = np.zeros((len(bufs), len(ttls)), dtype=float)
            for bi, b in enumerate(bufs):
                for ti, t in enumerate(ttls):
                    st = f"s1_b{b}m_t{t}"
                    mdf = df[(df["stage_dir"] == st) & (df["router"] == m_r)][["seed", met]]
                    sdf = df[(df["stage_dir"] == st) & (df["router"] == s_r)][["seed", met]]
                    mg = pd.merge(mdf, sdf, on="seed", suffixes=("_m", "_s"))
                    if is_delta:
                        mat[bi, ti] = float((mg[f"{met}_m"] - mg[f"{met}_s"]).mean())
                    else:
                        mat[bi, ti] = float(mg[f"{met}_m"].mean())

            im = ax.imshow(mat, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
            last_im = im
            for bi in range(len(bufs)):
                for ti in range(len(ttls)):
                    val = mat[bi, ti]
                    norm_v = (val - vmin) / max(1e-9, (vmax - vmin))
                    if cmap_name == "RdBu":
                        txt_col = "white" if abs(norm_v - 0.5) > 0.30 else "#111111"
                    else:
                        txt_col = "white" if norm_v > 0.56 else "#111111"
                    star = ""
                    if b_star := (bufs[bi] == 10 and ttls[ti] == 300):
                        star = ""
                    ax.text(ti, bi, fmt.format(val), ha="center", va="center",
                            fontsize=6.8, fontweight="bold" if b_star else "normal", color=txt_col)
                    if b_star:
                        rect = mpatches.Rectangle((ti - 0.47, bi - 0.47), 0.94, 0.94,
                                                  fill=False, edgecolor="#111111", linewidth=1.1, linestyle="-")
                        ax.add_patch(rect)

            if ri == 0:
                ax.set_title(sub_lbl, pad=6)
            if ci == 0:
                ax.set_ylabel(f"{rtitle}\nField Buf (MB)", fontsize=7.5)
            ax.set_xticks(np.arange(len(ttls)))
            ax.set_xticklabels([f"{t}m" for t in ttls])
            ax.set_yticks(np.arange(len(bufs)))
            ax.set_yticklabels([f"{b}M" for b in bufs])
            ax.spines["top"].set_visible(True)
            ax.spines["right"].set_visible(True)

        cax = fig.add_axes([0.905, axes[ri, -1].get_position().y0, 0.015, axes[ri, -1].get_position().height])
        cb = fig.colorbar(last_im, cax=cax)
        cb.ax.tick_params(labelsize=6.8)

    fig.text(0.49, 0.02, "Message TTL (min)  —  Bold black border marks center operating regime (10 MB / 300 min)",
             ha="center", fontsize=7.8)
    save_fig(fig, "fig2_factorial_3x3_heatmaps")


# ------------------------------------------------------------------
# Figure 3: Mutually Exclusive Critical Fate & Effect Sizes
# ------------------------------------------------------------------
def plot_fig3(df):
    fate = pd.read_csv(os.path.join(PKG_DIR, "tables", "table_critical_fate_partition.csv"))
    f1 = pd.read_csv(os.path.join(PKG_DIR, "tables", "table_F1_center_cross_sub.csv"))

    fig = plt.figure(figsize=(7.16, 3.60))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.22, 1.0], height_ratios=[1.0, 1.0],
                          left=0.07, right=0.98, bottom=0.15, top=0.83, wspace=0.33, hspace=0.66)
    ax_fate = fig.add_subplot(gs[:, 0])
    ax_del = fig.add_subplot(gs[0, 1])
    ax_alive = fig.add_subplot(gs[1, 1])

    # Panel (a): Critical fate partition across 12 bars
    subs_order = ["SnW", "PRoPHETv2", "MaxProp", "Epidemic"]
    lvls_order = ["Stock", "Static", "M2-Mob"]
    rows = []
    for s in subs_order:
        for l in lvls_order:
            r = fate[(fate["substrate"] == s) & (fate["level"] == l)].iloc[0]
            rows.append(r)
    fdf = pd.DataFrame(rows).reset_index(drop=True)

    # Slight group gaps between substrates
    xpos = []
    cur = 0.0
    for i in range(len(subs_order)):
        for j in range(len(lvls_order)):
            xpos.append(cur)
            cur += 0.85
        cur += 0.55
    xpos = np.array(xpos)

    deliv = fdf["delivered_unique"].to_numpy()
    evict = fdf["buffer_evicted_unique"].to_numpy()
    ttl_ex = fdf["ttl_expired_unique"].to_numpy()
    in_buf = fdf["in_buffer_at_end_unique"].to_numpy()

    b1 = ax_fate.bar(xpos, deliv, width=0.72, color=COL_M2MOB, edgecolor="#222", linewidth=0.4, label="Delivered", zorder=3)
    b2 = ax_fate.bar(xpos, evict, width=0.72, bottom=deliv, color=COL_VERM, edgecolor="#222", linewidth=0.4, label="Buffer Evicted", zorder=3)
    b3 = ax_fate.bar(xpos, ttl_ex, width=0.72, bottom=deliv + evict, color=COL_SRL, edgecolor="#222", linewidth=0.4, label="TTL Expired", zorder=3)
    b4 = ax_fate.bar(xpos, in_buf, width=0.72, bottom=deliv + evict + ttl_ex, color=COL_PURPLE, edgecolor="#222", linewidth=0.4, label="Stranded (Dead/End)", zorder=3)

    ax_fate.set_xticks(xpos)
    ax_fate.set_xticklabels(["St", "Sa", "M2"] * 4, fontsize=6.5)
    for si, s_lbl in enumerate(["Spray-and-Wait", "PRoPHETv2", "MaxProp", "Epidemic"]):
        mid = xpos[si * 3 + 1]
        ax_fate.text(mid, -88, s_lbl, ha="center", va="top", fontsize=7.3, fontweight="bold")
    ax_fate.set_ylim(0, 800)
    ax_fate.set_ylabel("Uplink Critical Faults (out of 755)")
    ax_fate.set_title("(a) Mutually Exclusive Critical Message Fate (24 h)", pad=7)
    ax_fate.grid(axis="y", linestyle="--", alpha=0.35, zorder=0)
    ax_fate.legend(loc="upper center", bbox_to_anchor=(0.5, 1.24), ncol=2, frameon=True, fontsize=6.7)
    ax_fate.text(0.01, -0.22, "St=Stock, Sa=Static, M2=M2-Mob (SourceRej=0, Other=0)", transform=ax_fate.transAxes,
                 fontsize=6.3, color="#555555")

    # Panel (b1): Delivery deltas (pp) + CI (annotate BOTH Crit and Bulk cleanly)
    y_sub = np.arange(len(subs_order))[::-1]
    for si, sub in enumerate(subs_order):
        y0 = y_sub[si]
        rc = f1[(f1["substrate"] == sub) & (f1["metric"] == "crit_deliv_pct")].iloc[0]
        rb = f1[(f1["substrate"] == sub) & (f1["metric"] == "bulk_deliv_pct")].iloc[0]
        ax_del.errorbar(rc["delta_mean"], y0 + 0.16, xerr=rc["delta_ci95"], fmt="o", markersize=4.3,
                        color=COL_M2MOB, ecolor=COL_M2MOB, capsize=2.4,
                        label="Crit Del Δ (pp)" if si == 0 else None, zorder=4)
        ax_del.errorbar(rb["delta_mean"], y0 - 0.16, xerr=rb["delta_ci95"], fmt="s", markersize=4.0,
                        color=COL_STATIC, ecolor=COL_STATIC, capsize=2.4,
                        label="Bulk Del Δ (pp)" if si == 0 else None, zorder=4)
        ax_del.text(rc["delta_mean"] + rc["delta_ci95"] + 1.8, y0 + 0.16,
                    f"{rc['delta_mean']:+.1f} (g={rc['hedges_gz']:.1f})", va="center", fontsize=5.8, color=COL_M2MOB)
        ax_del.text(rb["delta_mean"] + rb["delta_ci95"] + 1.8, y0 - 0.16,
                    f"{rb['delta_mean']:+.1f} (g={rb['hedges_gz']:.1f})", va="center", fontsize=5.8, color=COL_STATIC)

    ax_del.axvline(0.0, color="#333333", linestyle=":", linewidth=0.8)
    ax_del.set_yticks(y_sub)
    ax_del.set_yticklabels(["SnW", "PRoPHETv2", "MaxProp", "Epidemic"], fontsize=7.2)
    ax_del.set_xlim(-12, 102)
    ax_del.set_ylim(-0.55, 3.60)
    ax_del.set_xlabel("Paired Delivery Δ (pp)", fontsize=7.5)
    ax_del.set_title("(b) Paired Delivery Gain Δ ± 95% CI (M2−Stock)", pad=18)
    ax_del.grid(axis="x", linestyle="--", alpha=0.35)
    ax_del.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=True, fontsize=6.3)

    # Panel (b2): Survival delta (field nodes)
    for si, sub in enumerate(subs_order):
        y0 = y_sub[si]
        ra = f1[(f1["substrate"] == sub) & (f1["metric"] == "field_alive_end")].iloc[0]
        col = COL_VERM if ra["sig_holm"] == "ns" else COL_M2MOB
        ax_alive.errorbar(ra["delta_mean"], y0, xerr=ra["delta_ci95"], fmt="D", markersize=4.5,
                          color=col, ecolor=col, capsize=2.5, zorder=4)
        ax_alive.text(ra["delta_mean"] + ra["delta_ci95"] + 1.5, y0,
                      f"{ra['delta_mean']:+.1f} ({ra['sig_holm']})", va="center", fontsize=6.5, color=col)

    ax_alive.axvline(0.0, color="#333333", linestyle=":", linewidth=0.8)
    ax_alive.set_yticks(y_sub)
    ax_alive.set_yticklabels(["SnW", "PRoPHETv2", "MaxProp", "Epidemic"], fontsize=7.2)
    ax_alive.set_xlim(-6, 76)
    ax_alive.set_ylim(-0.5, 3.5)
    ax_alive.set_xlabel("Paired Field Survival Δ (nodes / 120)")
    ax_alive.set_title("(c) Paired Battery Survival Gain Δ ± 95% CI", pad=6)
    ax_alive.grid(axis="x", linestyle="--", alpha=0.35)

    save_fig(fig, "fig3_critical_fate_and_effects")


# ------------------------------------------------------------------
# Figure 4: 24-Hour Temporal Dynamics, Buffer Occupancy & SOTA Comparison
# ------------------------------------------------------------------
def plot_fig4(df):
    snw_st = load_timelines("s1_b10m_t300", "SprayAndWaitRouter")
    snw_sa = load_timelines("s2_control_ablation", "ManagedSnWStaticRouter")
    snw_kf = load_timelines("s5_sota_baseline", "KFCongSnWRouter")
    snw_m2 = load_timelines("s1_b10m_t300", "ManagedSprayAndWaitRouter")
    pr_st = load_timelines("s1_b10m_t300", "ProphetV2Router")
    pr_kf = load_timelines("s5_sota_baseline", "KFCongProphetV2Router")
    pr_m2 = load_timelines("s1_b10m_t300", "ManagedProphetV2Router")
    ep_m2 = load_timelines("s1_b10m_t300", "ManagedEpidemicRouter")

    rule_tl = pd.read_csv(os.path.join(PKG_DIR, "data", "audit_rule_timeline_center.csv"))
    snw_rules = rule_tl[rule_tl["router"] == "ManagedSprayAndWaitRouter"].sort_values("hour_bin")

    fig, axes = plt.subplots(3, 2, figsize=(7.16, 6.20))
    fig.subplots_adjust(left=0.08, right=0.98, bottom=0.07, top=0.94, wspace=0.25, hspace=0.36)

    def shade_events(ax, show_labels=False):
        events = [(2.0, 2.17, "EvA"), (6.0, 7.0, "EvB"), (12.0, 15.0, "EvC")]
        for x0, x1, lbl in events:
            ax.axvspan(x0, x1, color="#FFE6CC", alpha=0.65, zorder=0)
            if show_labels:
                ymax = ax.get_ylim()[1]
                ax.text(0.5 * (x0 + x1), ymax * 0.96, lbl, ha="center", va="top",
                        fontsize=6.0, color="#8C4A00", fontweight="bold")

    def plot_band(ax, tdf, col, label, color, ls="-", smooth=False):
        if tdf is None or f"{col}_mean" not in tdf.columns:
            return
        h = tdf["Hour"].to_numpy()
        s_m = tdf[f"{col}_mean"]
        s_c = tdf[f"{col}_ci"]
        if smooth:
            m = s_m.rolling(3, center=True, min_periods=1).mean().to_numpy()
            c = s_c.rolling(3, center=True, min_periods=1).mean().to_numpy()
        else:
            m = s_m.to_numpy()
            c = s_c.to_numpy()
        ax.plot(h, m, color=color, linestyle=ls, label=label, zorder=3)
        ax.fill_between(h, m - c, m + c, color=color, alpha=0.14, zorder=2)

    # (a) Field Alive Nodes
    ax = axes[0, 0]
    plot_band(ax, snw_m2, "FieldAliveNodes", "SnW M2-Mob", COL_M2MOB, "-")
    plot_band(ax, snw_sa, "FieldAliveNodes", "SnW Static", COL_STATIC, "--")
    plot_band(ax, snw_kf, "FieldAliveNodes", "SnW KFCong", "#A65628", "-.")
    plot_band(ax, snw_st, "FieldAliveNodes", "SnW Stock", COL_STOCK, ":")
    plot_band(ax, pr_m2, "FieldAliveNodes", "PRoPHETv2 M2", COL_PURPLE, "-")
    plot_band(ax, pr_st, "FieldAliveNodes", "PRoPHETv2 Stock", COL_VERM, ":")
    ax.set_xlim(0, 24)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
    ax.set_ylim(0, 134)
    shade_events(ax, show_labels=True)
    ax.set_ylabel("Alive Field Nodes (/120)")
    ax.set_title("(a) 24-Hour Field Node Survival Trajectory", pad=5)
    ax.grid(True, linestyle="--", alpha=0.30)
    ax.legend(loc="lower left", fontsize=5.6, ncol=2, frameon=True, framealpha=0.92)

    # (b) Field Mean SoC
    ax = axes[0, 1]
    plot_band(ax, snw_m2, "FieldMeanSoC", "SnW M2-Mob", COL_M2MOB, "-")
    plot_band(ax, snw_sa, "FieldMeanSoC", "SnW Static", COL_STATIC, "--")
    plot_band(ax, snw_kf, "FieldMeanSoC", "SnW KFCong", "#A65628", "-.")
    plot_band(ax, snw_st, "FieldMeanSoC", "SnW Stock", COL_STOCK, ":")
    plot_band(ax, pr_m2, "FieldMeanSoC", "PRoPHETv2 M2", COL_PURPLE, "-")
    plot_band(ax, ep_m2, "FieldMeanSoC", "Epidemic M2", COL_SRL, "-.")
    ax.axhline(0.20, color=COL_VERM, linestyle="--", linewidth=0.8, alpha=0.8)
    ax.text(0.5, 0.22, "P0 floor (0.20)", ha="left", fontsize=6.0, color=COL_VERM)
    ax.set_xlim(0, 24)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
    ax.set_ylim(0, 1.12)
    shade_events(ax, show_labels=True)
    ax.set_ylabel("Mean Field Battery SoC")
    ax.set_title("(b) Residual Battery SoC (Mean ± 95% CI)", pad=5)
    ax.grid(True, linestyle="--", alpha=0.30)
    ax.legend(loc="upper right", fontsize=5.6, frameon=True, framealpha=0.92)

    # (c) Field Mean Buffer Occupancy Over Time
    ax = axes[1, 0]
    plot_band(ax, snw_m2, "MeanBufferOcc", "SnW M2-Mob", COL_M2MOB, "-")
    plot_band(ax, snw_sa, "MeanBufferOcc", "SnW Static", COL_STATIC, "--")
    plot_band(ax, snw_kf, "MeanBufferOcc", "SnW KFCong", "#A65628", "-.")
    plot_band(ax, snw_st, "MeanBufferOcc", "SnW Stock", COL_STOCK, ":")
    plot_band(ax, pr_m2, "MeanBufferOcc", "PRoPHETv2 M2", COL_PURPLE, "-")
    ax.set_xlim(0, 24)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
    ax.set_ylim(0, 1.08)
    shade_events(ax, show_labels=True)
    ax.set_ylabel("Mean Field Buffer Fill")
    ax.set_title("(c) Alive-Node Buffer Occupancy (Mean ± 95% CI)", pad=5)
    ax.grid(True, linestyle="--", alpha=0.30)
    ax.legend(loc="lower right", fontsize=5.6, ncol=2, frameon=True, framealpha=0.92)

    # (d) Rolling Critical Delivery Ratio (900s cohort window, 3-step smoothed across 300s bins)
    ax = axes[1, 1]
    for tdf, lbl, col, ls in [
        (snw_m2, "SnW M2-Mob", COL_M2MOB, "-"),
        (snw_kf, "SnW KFCong", "#A65628", "-."),
        (snw_st, "SnW Stock", COL_STOCK, ":"),
        (pr_m2, "PRoPHETv2 M2", COL_PURPLE, "-"),
        (pr_st, "PRoPHETv2 Stock", COL_VERM, ":"),
    ]:
        if tdf is not None:
            sub_t = tdf[tdf["Hour"] >= 0.08].copy()
            plot_band(ax, sub_t, "RollingCritDeliv", lbl, col, ls, smooth=True)
    ax.set_xlim(0, 24)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
    ax.set_ylim(0, 1.08)
    shade_events(ax, show_labels=False)
    ax.set_ylabel("Rolling Critical Delivery")
    ax.set_title("(d) Critical Delivery (900 s Window, 3.6 ks Horizon)", pad=5)
    ax.grid(True, linestyle="--", alpha=0.30)
    ax.legend(loc="lower left", fontsize=5.6, ncol=2, frameon=True, framealpha=0.92)

    # (e) SnW 24-hour Operating Profile Mix (Hours 0..23)
    ax = axes[2, 0]
    hrs = snw_rules["hour_bin"].to_numpy() + 0.5
    p0 = 100.0 * snw_rules["p0_frac"].to_numpy()
    p1 = 100.0 * snw_rules["p1_frac"].to_numpy()
    p2 = 100.0 * snw_rules["p2_frac"].to_numpy()
    p3 = 100.0 * snw_rules["p3_frac"].to_numpy()
    p5 = 100.0 * snw_rules["p5_frac"].to_numpy()
    ax.stackplot(
        hrs, p0, p1, p2, p3, p5,
        labels=["P0 (Hold, L=1)", "P1 (Throt, L=2)", "P2 (Cap, L=4)", "P3 (Nom, L=6)", "P5 (Boost, L=8)"],
        colors=[COL_VERM, COL_SRL, COL_M2MOB, "#A8C6DF", COL_STATIC],
        alpha=0.90, edgecolor="none"
    )
    ax.set_xlim(0, 24)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
    ax.set_ylim(0, 102)
    ax.set_ylabel("Profile Share (%)")
    ax.set_xlabel("Simulation Time (hours)")
    ax.set_title("(e) SnW M2-Mob Policy Profile Mix (TTD = 0.00%)", pad=5)
    ax.legend(loc="upper right", fontsize=5.6, ncol=2, frameon=True, framealpha=0.92)

    # (f) Contemporary Baseline Comparison at Center (SnW & PRoPHETv2)
    ax = axes[2, 1]
    comp_cfgs = [
        ("SnW\nStock", "s1_b10m_t300", "SprayAndWaitRouter"),
        ("SnW\nStatic", "s2_control_ablation", "ManagedSnWStaticRouter"),
        ("SnW\nKFCong", "s5_sota_baseline", "KFCongSnWRouter"),
        ("SnW\nM2-Mob", "s1_b10m_t300", "ManagedSprayAndWaitRouter"),
        ("PR\nStock", "s1_b10m_t300", "ProphetV2Router"),
        ("PR\nKFCong", "s5_sota_baseline", "KFCongProphetV2Router"),
        ("PR\nM2-Mob", "s1_b10m_t300", "ManagedProphetV2Router"),
    ]
    cx = np.arange(len(comp_cfgs))
    cw = 0.36
    surv_m, surv_ci, crit_m, crit_ci = [], [], [], []
    for _, st, rn in comp_cfgs:
        sub_df = df[(df["stage_dir"] == st) & (df["router"] == rn)]
        sv = sub_df["field_alive_pct"].to_numpy(dtype=float)
        cv = sub_df["crit_deliv_pct"].to_numpy(dtype=float)
        surv_m.append(float(np.mean(sv)))
        surv_ci.append(ci95_half(sv))
        crit_m.append(float(np.mean(cv)))
        crit_ci.append(ci95_half(cv))
    ax.bar(cx - cw / 2, surv_m, width=cw, yerr=surv_ci, capsize=2.0,
           color=COL_STATIC, edgecolor="#222", linewidth=0.4, label="Field Survival (%)")
    ax.bar(cx + cw / 2, crit_m, width=cw, yerr=crit_ci, capsize=2.0,
           color=COL_M2MOB, edgecolor="#222", linewidth=0.4, label="Critical Deliv. (%)")
    ax.axvline(3.5, color="#888888", linestyle=":", linewidth=0.8)
    ax.set_xticks(cx)
    ax.set_xticklabels([c[0] for c in comp_cfgs], fontsize=6.0)
    ax.set_ylim(0, 112)
    ax.set_ylabel("Percentage (%)")
    ax.set_xlabel("Router / Controller Variant (N=126)")
    ax.set_title("(f) Center Comparison vs. KFCong Baseline", pad=5)
    ax.grid(axis="y", linestyle="--", alpha=0.30)
    ax.legend(loc="upper right", fontsize=5.6, ncol=2, frameon=True, framealpha=0.92)

    save_fig(fig, "fig4_temporal_dynamics_24h")


# ------------------------------------------------------------------
# Figure 5: Scalability (N=60..500) & 5-Axis Overhead
# ------------------------------------------------------------------
def plot_fig5(df):
    ov = pd.read_csv(os.path.join(PKG_DIR, "tables", "table_overhead_5axis.csv"))
    scale_ov = ov[ov["group"] == "Scale_SnW"].sort_values("nodes")

    Ns = [60, 126, 250, 500]
    scale_map = {60: ("s3_scale_60", "s3_scale_60"), 126: ("s1_b10m_t300", "s2_control_ablation"),
                 250: ("s3_scale_250", "s3_scale_250"), 500: ("s3_scale_500", "s3_scale_500")}

    fig, axes = plt.subplots(2, 2, figsize=(7.16, 4.75))
    fig.subplots_adjust(left=0.08, right=0.92, bottom=0.11, top=0.91, wspace=0.33, hspace=0.40)

    # (a) Field Alive % across Stock, Static, SRL, M2-Mob
    ax = axes[0, 0]

    ctrl_styles = [
        ("M2-Mob", "ManagedSprayAndWaitRouter", True, COL_M2MOB, "o", "-"),
        ("M2-SRL", "ManagedSnWSrlRouter", False, COL_SRL, "^", "-."),
        ("Static", "ManagedSnWStaticRouter", False, COL_STATIC, "s", "--"),
        ("Stock",  "SprayAndWaitRouter", True, COL_STOCK, "D", ":"),
    ]
    x_idx = np.arange(len(Ns))
    for lbl, rname, is_main, col, mk, ls in ctrl_styles:
        means, cis = [], []
        for N in Ns:
            st = scale_map[N][0] if is_main else scale_map[N][1]
            vals = df[(df["stage_dir"] == st) & (df["router"] == rname)]["field_alive_pct"].to_numpy()
            means.append(float(np.mean(vals)))
            cis.append(ci95_half(vals))
        ax.errorbar(x_idx, means, yerr=cis, fmt=mk, linestyle=ls, color=col,
                    ecolor=col, capsize=2.2, markersize=4.5, label=lbl, zorder=4)

    ax.set_xticks(x_idx)
    ax.set_xticklabels(["60", "126", "250", "500"])
    ax.set_xlim(-0.3, 3.35)
    ax.set_ylim(0, 105)
    ax.set_ylabel("Surviving Field Nodes (%)")
    ax.set_xlabel("Network Size (Total Nodes N)")
    ax.set_title("(a) 24-Hour Field Node Survival vs. Scale", pad=6)
    ax.grid(True, linestyle="--", alpha=0.30)
    ax.legend(loc="lower left", fontsize=6.2, ncol=2, frameon=True)

    # (b) CPU Execution Cost (JVM host) with 95% CIs across n=19 seeds
    ax = axes[0, 1]
    for col, ci_col, lbl, c, mk, ls in [
        ("cpu_mean_us", "cpu_mean_ci95", "Mean", COL_M2MOB, "o", "-"),
        ("cpu_p95_us", "cpu_p95_ci95", "p95", COL_SRL, "s", "--"),
        ("cpu_p99_us", "cpu_p99_ci95", "p99", COL_VERM, "^", ":"),
    ]:
        yvals = scale_ov[col].to_numpy()
        ycis = scale_ov[ci_col].to_numpy() if ci_col in scale_ov.columns else None
        ax.errorbar(x_idx, yvals, yerr=ycis, fmt=mk, linestyle=ls, color=c, ecolor=c,
                    capsize=2.2, markersize=4.3, label=lbl, zorder=3)
    ax.set_xticks(x_idx)
    ax.set_xticklabels(["60", "126", "250", "500"])
    ax.set_xlim(-0.3, 3.35)
    ax.set_ylim(0, 72)
    ax.set_ylabel("Decision Time (µs, JVM Host)")
    ax.set_xlabel("Network Size (Total Nodes N)")
    ax.set_title("(b) Decision Execution Latency vs. Scale", pad=6)
    ax.grid(True, linestyle="--", alpha=0.30)
    ax.legend(loc="upper left", fontsize=6.3, frameon=True)

    # (c) Per-Node RAM State & Application-Level Control Ratio (with 95% CIs)
    ax = axes[1, 0]
    ax2 = ax.twinx()
    ax2.spines["top"].set_visible(False)
    ram = scale_ov["agent_state_kb_per_node"].to_numpy()
    ram_ci = scale_ov["agent_state_kb_ci95"].to_numpy() if "agent_state_kb_ci95" in scale_ov.columns else None
    cpay = scale_ov["ctrl_payload_pct"].to_numpy()
    cpay_ci = scale_ov["ctrl_payload_ci95"].to_numpy() if "ctrl_payload_ci95" in scale_ov.columns else None
    l1 = ax.errorbar(x_idx, ram, yerr=ram_ci, fmt="o-", color=COL_M2MOB, ecolor=COL_M2MOB,
                     capsize=2.2, markersize=4.5, label="Agent RAM State (KB)")
    l2 = ax2.errorbar(x_idx, cpay, yerr=cpay_ci, fmt="s-", color=COL_VERM, ecolor=COL_VERM,
                      capsize=2.2, markersize=4.2, label="App. Control / Payload (%)")
    ax.set_xticks(x_idx)
    ax.set_xticklabels(["60", "126", "250", "500"])
    ax.set_xlim(-0.3, 3.35)
    ax.set_ylim(0, 46)
    ax2.set_ylim(0, 4.5)
    ax.set_ylabel("Agent State (KB / node)", color=COL_M2MOB)
    ax2.set_ylabel("App. Control / Payload (%)", color=COL_VERM)
    ax.set_xlabel("Network Size (Total Nodes N)")
    ax.set_title("(c) Memory Footprint & App. Control Ratio", pad=6)
    ax.grid(True, linestyle="--", alpha=0.30)
    ax.legend([l1, l2], ["Agent RAM State (KB)", "App. Control / Payload (%)"],
              loc="upper left", fontsize=6.0, frameon=True)

    # (d) Simulator Field Energy Decomposition at N=126
    ax = axes[1, 1]
    e_rows = []
    for sub_lbl, m_r, s_r in [
        ("SnW", "ManagedSprayAndWaitRouter", "SprayAndWaitRouter"),
        ("PRoPHETv2", "ManagedProphetV2Router", "ProphetV2Router"),
        ("MaxProp", "ManagedMaxPropRouter", "MaxPropRouter"),
        ("Epidemic", "ManagedEpidemicRouter", "EpidemicRouter"),
    ]:
        for c_lbl, rname in [("Stock", s_r), ("M2-Mob", m_r)]:
            rw = ov[(ov["stage_dir"] == "s1_b10m_t300") & (ov["router"] == rname)].iloc[0]
            scan_n = rw["scan_energy_J"] / 120.0
            disc_n = (rw["field_energy_per_node_J"] - rw["data_tx_per_node_J"] - scan_n - rw["ctrl_tx_energy_J"] / 120.0)
            dtx_n = rw["data_tx_per_node_J"]
            ctx_n = rw["ctrl_tx_energy_J"] / 120.0
            e_rows.append((sub_lbl, c_lbl, scan_n, max(0.0, disc_n), dtx_n, ctx_n, rw["ctrl_energy_pct"]))

    xpos = []
    cur = 0.0
    for _ in range(4):
        xpos.extend([cur, cur + 0.80])
        cur += 1.95
    xpos = np.array(xpos)
    scans = np.array([r[2] for r in e_rows])
    discs = np.array([r[3] for r in e_rows])
    dtxs = np.array([r[4] for r in e_rows])
    ctxs = np.array([r[5] for r in e_rows])

    ax.bar(xpos, scans, width=0.68, color="#B0BEC5", edgecolor="#222", linewidth=0.4, label="Idle Scan")
    ax.bar(xpos, discs, width=0.68, bottom=scans, color=COL_SKY, edgecolor="#222", linewidth=0.4, label="Discovery")
    ax.bar(xpos, dtxs, width=0.68, bottom=scans + discs, color=COL_M2MOB, edgecolor="#222", linewidth=0.4, label="Data TX/RX")
    # Control TX (<1.1 J/node) is tiny; annotate Share % cleanly above M2-Mob bars below top legend
    for i, r in enumerate(e_rows):
        if r[1] == "M2-Mob":
            tot = r[2] + r[3] + r[4] + r[5]
            ax.text(xpos[i], tot + 130, f"Ctrl\n{r[6]:.3f}%", ha="center", va="bottom",
                    fontsize=5.5, color=COL_VERM, fontweight="bold")
    ax.set_xticks(xpos)
    ax.set_xticklabels(["St", "M2"] * 4, fontsize=6.4)
    for si, lbl in enumerate(["SnW", "PRoPHETv2", "MaxProp", "Epidemic"]):
        ax.text(0.5 * (xpos[2 * si] + xpos[2 * si + 1]), -0.135, lbl,
                transform=ax.get_xaxis_transform(), ha="center", va="top",
                fontsize=6.6, fontweight="bold")
    ax.set_ylim(0, 8450)
    ax.set_ylabel("Energy per Field Node (J)")
    ax.set_title("(d) Modeled Energy Split (Option E1, N=126)", pad=6)
    ax.grid(axis="y", linestyle="--", alpha=0.30)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.00), fontsize=5.8, ncol=3, frameon=True)

    save_fig(fig, "fig5_scalability_and_overhead")


# ------------------------------------------------------------------
# Figure 6: Mechanism Ablation & Leave-One-Out Attribution (SnW Center)
# ------------------------------------------------------------------
def plot_fig6(df):
    arms = [
        ("Static (M0_STATIC)", "s2_control_ablation", "ManagedSnWStaticRouter", COL_STATIC),
        ("M2-SRL (Rules Only)", "s2_control_ablation", "ManagedSnWSrlRouter", COL_SRL),
        ("Variant: BufferOnly", "s2_control_ablation", "ManagedSnWBufferOnlyRouter", COL_SKY),
        ("Variant: EnergyOnly", "s2_control_ablation", "ManagedSnWEnergyOnlyRouter", COL_PURPLE),
        ("Variant: ReplicaOnly", "s2_control_ablation", "ManagedSnWReplicaOnlyRouter", "#33A02C"),
        ("LOO: NoEnergyFloor", "s2b_mech_ablation", "ManagedSnWNoEnergyFloorRouter", COL_VERM),
        ("LOO: NoPeerBackpress.", "s2b_mech_ablation", "ManagedSnWNoPeerBackpressureRouter", "#A65628"),
        ("LOO: NoDenseClusterCap", "s2b_mech_ablation", "ManagedSnWNoDenseClusterCapRouter", "#999933"),
        ("LOO: NoShortContactCap", "s2b_mech_ablation", "ManagedSnWNoShortContactCapRouter", "#882255"),
        ("Full M2-Mob (JOINT)", "s1_b10m_t300", "ManagedSprayAndWaitRouter", COL_M2MOB),
    ]

    f3b = pd.read_csv(os.path.join(PKG_DIR, "tables", "table_F3b_leave_one_out_mechanism.csv"))
    f3 = pd.read_csv(os.path.join(PKG_DIR, "tables", "table_F3_policy_variants.csv"))
    sig_lookup = {}
    for tbl in (f3, f3b):
        for _, r in tbl.iterrows():
            comp_key = r["comparison"].replace("M2-Mob vs ", "")
            sig_lookup[(comp_key, r["metric"])] = r["sig_holm"]

    fig = plt.figure(figsize=(7.16, 4.45))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.12, 1.0], height_ratios=[1.0, 1.0],
                          left=0.21, right=0.98, bottom=0.16, top=0.88, wspace=0.48, hspace=0.42)
    ax_surv = fig.add_subplot(gs[0, 0])
    ax_bulk = fig.add_subplot(gs[1, 0], sharey=ax_surv)
    ax_prof = fig.add_subplot(gs[:, 1])

    y = np.arange(len(arms))
    full_alive = float(df[(df["stage_dir"] == "s1_b10m_t300") & (df["router"] == "ManagedSprayAndWaitRouter")]["field_alive_end"].mean())
    full_bulk = float(df[(df["stage_dir"] == "s1_b10m_t300") & (df["router"] == "ManagedSprayAndWaitRouter")]["bulk_deliv_pct"].mean())

    ax_surv.axvline(full_alive, color=COL_M2MOB, linestyle="--", linewidth=0.9, alpha=0.75)
    ax_bulk.axvline(full_bulk, color=COL_M2MOB, linestyle="--", linewidth=0.9, alpha=0.75)

    p_stacks = np.zeros((len(arms), 6))
    for i, (lbl, st, rname, col) in enumerate(arms):
        sdf = df[(df["stage_dir"] == st) & (df["router"] == rname)]
        av = sdf["field_alive_end"].to_numpy()
        bv = sdf["bulk_deliv_pct"].to_numpy()
        am, aci = float(np.mean(av)), ci95_half(av)
        bm, bci = float(np.mean(bv)), ci95_half(bv)

        ax_surv.errorbar(am, y[i], xerr=aci, fmt="o", markersize=4.2, color=col, ecolor=col, capsize=2.0, zorder=4)
        ax_bulk.errorbar(bm, y[i], xerr=bci, fmt="s", markersize=4.0, color=col, ecolor=col, capsize=2.0, zorder=4)

        ax_surv.text(am + aci + 1.8, y[i], f"{am:.1f}", va="center", fontsize=6.0, color=col)
        ax_bulk.text(bm + bci + 0.14, y[i], f"{bm:.2f}%", va="center", fontsize=6.0, color=col)

        p_stacks[i, 0] = 100.0 * float(sdf["profile_0_frac"].mean())
        p_stacks[i, 1] = 100.0 * float(sdf["profile_1_frac"].mean())
        p_stacks[i, 2] = 100.0 * float(sdf["profile_2_frac"].mean())
        p_stacks[i, 3] = 100.0 * float(sdf["profile_3_frac"].mean())
        p_stacks[i, 4] = 100.0 * float(sdf["profile_4_frac"].mean())
        p_stacks[i, 5] = 100.0 * float(sdf["profile_5_frac"].mean())

    ax_surv.set_yticks(y)
    ax_surv.set_yticklabels([a[0] for a in arms], fontsize=6.6)
    ax_surv.set_xlim(44, 122)
    ax_surv.set_xlabel("Field Nodes Alive at 24 h (/120)")
    ax_surv.set_title("(a) Survival Attribution (Mean ± 95% CI)", pad=6)
    ax_surv.grid(True, linestyle="--", alpha=0.30)
    ax_surv.axhline(1.5, color="#CCCCCC", linewidth=0.7)
    ax_surv.axhline(4.5, color="#CCCCCC", linewidth=0.7)
    ax_surv.axhline(8.5, color="#CCCCCC", linewidth=0.7)

    ax_bulk.set_xlim(70.5, 85.8)
    ax_bulk.set_xlabel("Bulk Delivery (%)")
    ax_bulk.set_title("(b) Bulk Delivery Attribution (Mean ± 95% CI)", pad=6)
    ax_bulk.grid(True, linestyle="--", alpha=0.30)
    ax_bulk.axhline(1.5, color="#CCCCCC", linewidth=0.7)
    ax_bulk.axhline(4.5, color="#CCCCCC", linewidth=0.7)
    ax_bulk.axhline(8.5, color="#CCCCCC", linewidth=0.7)

    # Panel (c): Stacked horizontal profile share with P3 and P4 cleanly separated + explicit row labels
    short_labels = [
        "Static", "M2-SRL", "BufferOnly", "EnergyOnly", "ReplicaOnly",
        "NoEnergyFloor", "NoPeerBp.", "NoDenseCap", "NoShortCap", "Full M2-Mob",
    ]
    prof_cols = [COL_VERM, COL_SRL, COL_M2MOB, "#A8C6DF", COL_PURPLE, COL_STATIC]
    prof_lbls = [
        "P0 (Hold, L=1)", "P1 (Throt, L=2)", "P2 (Cap, L=4)",
        "P3 (Agile Nom, L=6)", "P4 (Static Nom, L=6)", "P5 (Boost, L=8)",
    ]
    left = np.zeros(len(arms))
    for pk in range(6):
        ax_prof.barh(y, p_stacks[:, pk], left=left, height=0.66, color=prof_cols[pk],
                     edgecolor="#222222", linewidth=0.35, label=prof_lbls[pk], zorder=3)
        left += p_stacks[:, pk]

    ax_prof.set_yticks(y)
    ax_prof.set_yticklabels(short_labels, fontsize=6.2)
    ax_prof.set_xlim(0, 100)
    ax_prof.set_xlabel("Executed Profile Mix (%)")
    ax_prof.set_title("(c) Profile Shares (TTD Lookahead: 0.00%)", pad=6)
    ax_prof.grid(axis="x", linestyle="--", alpha=0.30, zorder=0)
    ax_prof.axhline(1.5, color="#666666", linewidth=0.6, linestyle=":")
    ax_prof.axhline(4.5, color="#666666", linewidth=0.6, linestyle=":")
    ax_prof.axhline(8.5, color="#666666", linewidth=0.6, linestyle=":")
    ax_prof.legend(loc="upper center", bbox_to_anchor=(0.45, -0.13), ncol=2, frameon=True, fontsize=5.8)

    fig.suptitle("Controlled Mechanism Attribution on Spray-and-Wait (N=126, B=10M/30M, TTL=300m, n=19)",
                 y=0.97, fontweight="bold")
    save_fig(fig, "fig6_mechanism_ablation_attribution")


def main():
    df = pd.read_csv(os.path.join(PKG_DIR, "data", "runs_master_suite24h.csv"))
    plot_fig1(df)
    plot_fig2(df)
    plot_fig3(df)
    plot_fig4(df)
    plot_fig5(df)
    plot_fig6(df)
    print(f"All 6 figures exported to {FIG_DIR}")


if __name__ == "__main__":
    main()
