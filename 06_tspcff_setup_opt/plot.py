#!/usr/bin/python
# -*- coding: utf-8 -*-
# Plot the optimal setup time results of the TSPCFF (results/TSPCFF_setup_opt.dat)
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import sys

Title = sys.argv[1] if len(sys.argv) > 1 else "TSPCFF optimal setup time"

# columns : clk_slope(ns) ldcap(ff) tsetup(ns) tprop(ns) sum(ns) evals
tab = np.atleast_2d(np.genfromtxt('results/TSPCFF_setup_opt.dat', skip_header=1))
tab = tab[tab[:, 2] > -0.5]          # drop failed points

slopes = np.unique(tab[:, 0])
loads  = np.unique(tab[:, 1])

# print a readable table
print("\nCK slope(ps)  load(fF)  Tsetup(ps)  Tprop(ps)  Tsetup+Tprop(ps)")
for r in tab:
    print("%10.0f %9.2f %11.2f %10.2f %16.2f" % (r[0]*1e3, r[1], r[2]*1e3, r[3]*1e3, r[4]*1e3))

if len(tab) == 1:
    sys.exit(0)                      # single point : nothing to plot

colors = [plt.get_cmap("Blues")(v) for v in np.linspace(0.35, 0.95, len(slopes))]
fig, axs = plt.subplots(1, 3, figsize=(16, 4.8))
for col, s in zip(colors, slopes):
    sel = tab[tab[:, 0] == s]
    sel = sel[np.argsort(sel[:, 1])]
    lab = "CK slope %g ps" % (s * 1e3)
    axs[0].plot(sel[:, 1], sel[:, 2] * 1e3, 'o-', color=col, label=lab)
    axs[1].plot(sel[:, 1], sel[:, 3] * 1e3, 'o-', color=col, label=lab)
    axs[2].plot(sel[:, 1], sel[:, 4] * 1e3, 'o-', color=col, label=lab)
axs[0].set_ylabel("Optimal Tsetup (ps)")
axs[1].set_ylabel("Tprop at optimum (ps)")
axs[2].set_ylabel("Tsetup + Tprop (ps)")
for a, t in zip(axs, ["Optimal setup time", "CK->Q at optimal setup", "Tsetup + Tprop (min)"]):
    a.set_xlabel("Load capacitor (fF)")
    a.set_title(t)
    a.grid(True, alpha=0.3)
axs[0].legend(fontsize=8)
fig.suptitle(Title)
plt.tight_layout()
plt.show()
