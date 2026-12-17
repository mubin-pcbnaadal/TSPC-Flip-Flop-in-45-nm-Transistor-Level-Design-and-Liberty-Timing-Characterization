#!/usr/bin/python
# -*- coding: utf-8 -*-
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import sys

# Get the title from the command line (given by the Makefile)
Title = sys.argv[1] if len(sys.argv) > 1 else "INV cell_rise"

# Read results from the simulation
tab = np.genfromtxt('results/INV_cell_rise.dat', skip_header=1)

# Loop on each input slope
for islope in range(0, 7):
    # Get one dimensional array
    ltab = tab[islope]
    # Get the slope value
    label = "input slope " + str(ltab[0]) + " ns"
    # Get the list of pairs (load_cap, cell_rise)
    ltab = np.delete(ltab, 0)
    # Extract the load_cap values
    xtab = ltab[0::2]
    # Extract the cell_rise values
    ytab = ltab[1::2]
    plt.plot(xtab, ytab, 'o-', label=label)

## Title and labels
plt.title(Title)
plt.xlabel('Load capacitor (ff)')
plt.ylabel(r'Cell rise propagation time (ns)')
plt.grid(True, alpha=0.3)
# Legend
legend = plt.legend(loc='upper left', shadow=True)
# No max-slope line for propagation times
#plt.axhline(y=0.20, hold=None)
#plt.axhline(y=0.20)
# and annotate the line
#plt.annotate("max allowed transition",xy=(12, 0.20))

plt.show()
