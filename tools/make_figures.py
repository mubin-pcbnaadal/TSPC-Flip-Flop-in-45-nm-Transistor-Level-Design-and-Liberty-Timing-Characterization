#!/usr/bin/env python3
"""Regenerate every report figure from the simulator .dat files.

Usage (from the repository root):
    pip install numpy matplotlib
    python3 tools/make_figures.py
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "docs", "figures")
os.makedirs(FIG, exist_ok=True)

INK, MUTED, GRID = "#1f2328", "#59636e", "#d8dee4"
BLUE, ORANGE = "#0969da", "#bc4c00"
plt.rcParams.update({
    "figure.dpi": 150, "savefig.dpi": 150, "font.size": 10,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.titleweight": "bold", "axes.titlesize": 11,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "lines.linewidth": 2, "lines.markersize": 5, "legend.frameon": False,
    "savefig.facecolor": "white",
})


def seq_colors(n, cmap="Blues"):
    """One hue, light -> dark : encodes the magnitude of the swept slope."""
    return [plt.get_cmap(cmap)(v) for v in np.linspace(0.35, 0.95, n)]


def path(*p):
    return os.path.join(ROOT, *p)


def read_table(p):
    """Rows : slope(ns), then (load fF, value ns) pairs -> slopes_ps, loads_fF, values_ps."""
    tab = np.atleast_2d(np.genfromtxt(p, skip_header=1))
    return tab[:, 0] * 1e3, tab[0, 1::2], tab[:, 2::2] * 1e3


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, name))
    plt.close(fig)
    print("wrote docs/figures/" + name)


def table_plot(p, title, ylabel, name, slope_name="input slope", limit=None):
    s, c, v = read_table(p)
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for col, sl, row in zip(seq_colors(len(s)), s, v):
        ax.plot(c, row, "o-", color=col, label=f"{slope_name} {sl:g} ps")
    if limit is not None:
        ax.axhline(limit, color=MUTED, ls="--", lw=1)
        worst = v[np.argmax(s)]
        k = (worst[-1] - worst[-2]) / (c[-1] - c[-2])
        cmax = c[-1] + (limit - worst[-1]) / k
        ax.annotate(f"max transition {limit:g} ps  ->  max load ~ {cmax:.1f} fF (extrapolated)",
                    xy=(c[0], limit), xytext=(0, 5), textcoords="offset points",
                    color=INK, fontsize=9)
        ax.set_ylim(0, limit * 1.12)
    ax.set_xlabel("Load capacitance (fF)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(loc="lower right", fontsize=8)
    save(fig, name)
    return s, c, v


# ------------------------------------------------------------------ INV
table_plot(path("01_inv_fall_transition", "results", "INV_fall_transition.dat"),
           "INV - output fall transition (70% -> 30% of VDD)", "fall_transition (ps)",
           "inv_fall_transition.png", limit=200)
sf, cf, vf = table_plot(path("02_inv_cell_fall", "results", "INV_cell_fall.dat"),
                        "INV - cell_fall (A rising 50% -> Y falling 50%)",
                        "cell_fall (ps)", "inv_cell_fall.png")
sr, cr, vr = table_plot(path("03_inv_cell_rise", "results", "INV_cell_rise.dat"),
                        "INV - cell_rise (A falling 50% -> Y rising 50%)",
                        "cell_rise (ps)", "inv_cell_rise.png")

fig, ax = plt.subplots(figsize=(7.2, 4.4))
for col, sl, row in zip(seq_colors(len(sr)), sr, vr / vf):
    ax.plot(cr, row, "o-", color=col, label=f"input slope {sl:g} ps")
ax.axhline(1.0, color=MUTED, ls="--", lw=1)
ax.set_xlabel("Load capacitance (fF)")
ax.set_ylabel("cell_rise / cell_fall")
ax.set_title("INV - rise/fall delay asymmetry (PMOS weaker than NMOS)")
ax.legend(loc="upper right", fontsize=8, ncol=2)
save(fig, "inv_rise_fall_ratio.png")

# ------------------------------------------------------------------ TSPCFF CK->Q
st, ct, vt = table_plot(path("04_tspcff_cell_rise", "results", "TSPCFF_cell_rise.dat"),
                        "TSPCFF - CK->Q cell_rise (CK rising 50% -> Q rising 50%)",
                        "CK->Q cell_rise (ps)", "tspcff_cell_rise.png", slope_name="CK slope")

# INV vs TSPCFF : same output stage => same load sensitivity
fig, ax = plt.subplots(figsize=(7.2, 4.4))
kt, bt = np.polyfit(ct[3:], vt[0][3:], 1)
ki, bi = np.polyfit(cr[3:], vr[0][3:], 1)
ax.plot(ct, vt[0], "o-", color=BLUE, label=f"TSPCFF CK->Q rise, CK slope 1 ps  (slope {kt:.2f} ps/fF)")
ax.plot(cr, vr[0], "s-", color=ORANGE, label=f"INV cell_rise, input slope 1 ps  (slope {ki:.2f} ps/fF)")
ax.set_xlabel("Load capacitance (fF)")
ax.set_ylabel("Propagation time (ps)")
ax.set_title("Same output inverter (260n/390n) -> same load sensitivity")
ax.legend(loc="upper left", fontsize=9)
save(fig, "tspcff_vs_inv_load_slope.png")

# ------------------------------------------------------------------ TSPCFF setup
t = np.atleast_2d(np.genfromtxt(path("05_tspcff_setup_explore", "results",
                                     "TSPCFF_setup_explore.dat"), skip_header=1))
ok = t[:, 1] >= 0
su, tp, ts = t[:, 0] * 1e3, t[:, 1] * 1e3, t[:, 2] * 1e3
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.4))
a1.plot(su[ok], tp[ok], "o-", color=BLUE)
a1.set_title("CK->Q delay vs setup time")
a1.set_ylabel("CK->Q cell_rise (ps)")
a2.plot(su[ok], ts[ok], "o-", color=BLUE)
i = np.argmin(np.where(ok, ts, np.inf))
a2.plot(su[i], ts[i], "*", color=ORANGE, markersize=15, zorder=5)
a2.annotate(f"min {ts[i]:.1f} ps @ Tsetup = {su[i]:.0f} ps", (su[i], ts[i]),
            xytext=(12, 40), textcoords="offset points", color=INK,
            arrowprops=dict(arrowstyle="-", color=MUTED))
a2.set_title("Tprop + Tsetup (to minimise)")
a2.set_ylabel("Tprop + Tsetup (ps)")
for a in (a1, a2):
    a.set_xlabel("Setup time, D 50% -> CK 50% (ps)")
    for s_ in su[~ok]:
        a.axvline(s_, color=ORANGE, ls=":", lw=1.2)
        a.annotate("capture\nfails", xy=(s_, a.get_ylim()[1]), xytext=(4, -28),
                   textcoords="offset points", color=ORANGE, fontsize=8)
fig.suptitle("TSPCFF - setup-time exploration (CK & D slope 100 ps, load 11 fF)",
             fontweight="bold", fontsize=11)
save(fig, "tspcff_setup_explore.png")

# zoom on the useful region
fig, ax = plt.subplots(figsize=(7.2, 4.4))
m = ok & (su >= 20)
ax.plot(su[m], tp[m], "o-", color=BLUE, label="Tprop (CK->Q)")
ax.plot(su[m], ts[m], "s-", color=ORANGE, label="Tprop + Tsetup")
ax.set_xlabel("Setup time (ps)")
ax.set_ylabel("Time (ps)")
ax.set_title("TSPCFF - zoom on the valid region (Tsetup >= 20 ps)")
ax.legend(loc="upper left", fontsize=9)
save(fig, "tspcff_setup_zoom.png")
