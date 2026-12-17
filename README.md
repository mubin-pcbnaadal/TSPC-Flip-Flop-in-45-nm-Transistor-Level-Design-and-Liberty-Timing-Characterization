# TSPC-FlipFlop-45nm

### Transistor-level design and Liberty-style timing characterization of a True Single-Phase Clock D flip-flop in a 45 nm CMOS process

![Process](https://img.shields.io/badge/process-gpdk045%20(45%20nm)-0969da)
![Simulator](https://img.shields.io/badge/simulator-Xcelium%20%2B%20Spectre%20AMS-6e7781)
![Languages](https://img.shields.io/badge/HDL-SystemVerilog%20%7C%20Verilog--AMS-8250df)
![Status](https://img.shields.io/badge/status-pre--layout%20characterization-2da44e)

This project designs a **positive-edge TSPC (True Single-Phase Clock) D flip-flop** at transistor level in the Cadence **Generic 45 nm PDK** (`gpdk045` devices, `gsclib045` reference cells). It then **characterizes its timing the way a standard-cell library vendor does**, producing the propagation-delay and setup-time data that synthesis and static timing analysis (STA) tools read from Liberty (`.lib`) tables.

The characterization runs as **mixed-signal simulation**: a SystemVerilog testbench drives a Verilog-AMS "board" around the transistor netlist, on Cadence Xcelium with the Spectre AMS solver. Before touching the flip-flop, the measurement chain is validated on a reference inverter.

> Done as the practical project of **ICS904 / CD2IC: Cell Design for Digital Integrated Circuits** (Télécom Paris), M2 *Integrated Circuits and Systems*, Université Paris-Saclay, autumn 2026.

---

## Key results at a glance

| | Result |
|---|---|
| **TSPCFF CK→Q (rise)** | **48.5 ps** intrinsic (1 ps clock edge, no load), rising to **303 ps** at 42 fF / 100 ps clock edge |
| **Delay model** | CK→Q ≈ *t₀(clock slope)* + **4.97 ps/fF × C_load**, with t₀ from 48.5 ps to 92.9 ps |
| **Optimal setup point** | min(T_setup + T_prop) = **170.1 ps** at **T_setup ≈ 30 ps** (100 ps edges, 11 fF) |
| **Failure region** | metastable at T_setup = 10 ps (CK→Q = **860 ps**), capture fails at 0 ps |
| **Reference INV max load** | **≈ 48.8 fF** for a 200 ps max output transition |
| **INV rise/fall asymmetry** | cell_rise / cell_fall = **1.13–1.23** (loads ≥ 1.25 fF) |
| **Cross-validation** | flip-flop load slope (4.98 ps/fF) = INV cell_rise load slope (4.97 ps/fF), because both use the same 260/390 nm output inverter |
| **Simulation health** | 5 characterization runs, **0 errors**, functional self-check passed on all 49 flip-flop operating points |

<p align="center">
  <img src="docs/figures/tspcff_schematic.png" width="85%" alt="TSPC flip-flop schematic"/>
</p>

---

## Table of contents

1. [Background](#1-background)
2. [Operating conditions and characterization grid](#2-operating-conditions-and-characterization-grid)
3. [Simulation methodology](#3-simulation-methodology)
4. [Experiment 1: INV output fall transition](#4-experiment-1-inv-output-fall-transition)
5. [Experiments 2–3: INV propagation delays](#5-experiments-23-inv-propagation-delays)
6. [The TSPC flip-flop netlist](#6-the-tspc-flip-flop-netlist)
7. [Experiment 4: TSPCFF CK→Q propagation delay](#7-experiment-4-tspcff-ckq-propagation-delay)
8. [Experiment 5: TSPCFF setup-time exploration](#8-experiment-5-tspcff-setup-time-exploration)
9. [Experiment 6: automatic optimal setup search (dichotomy)](#9-experiment-6-automatic-optimal-setup-search-dichotomy)
10. [Problems met and how they were solved](#10-problems-met-and-how-they-were-solved)
11. [Repository structure](#11-repository-structure)
12. [How to reproduce](#12-how-to-reproduce)
13. [Limitations and future work](#13-limitations-and-future-work)
14. [Tools, credits and licensing](#14-tools-credits-and-licensing)

---

## 1. Background

### 1.1 Why characterize a cell?

Synthesis, STA and place-and-route tools never simulate transistors. They look up **tabulated timing models** in Liberty files, for example:

```
cell_rise (delay_template_7x7) {
  index_1 ("0.001, 0.03, 0.07, 0.1, 0.13, 0.17, 0.2");   /* input transition (ns) */
  index_2 ("0.00002, 0.00125, 0.0025, 0.005, 0.011, 0.021, 0.042"); /* load (pF) */
  values  ( ... 49 numbers ... );
}
```

Each number comes from an electrical simulation of the cell at one *(input transition, output load)* point. **Characterization** means automating those simulations, extracting the right time intervals and checking they are physically sensible. The tool can only use the cell inside the characterized range, so the range bounds (max transition, max load) are part of the result too.

### 1.2 The TSPC flip-flop

A conventional master-slave flip-flop needs two complementary clock phases. The **TSPC** flip-flop (Yuan & Svensson) works from **one clock phase**. Here an input inverter derives `CKb`, followed by three stages and an output buffer:

| Stage | Devices | While CK = 0 (CKb = 1) | On CK↑ (CKb = 0) |
|---|---|---|---|
| 1 | MP1 (gate D), MN4 (gate CKb), MN1 (gate D) | transparent: `x = !D` | MN4 off: `x` can no longer be pulled low, so it holds |
| 2 | MP2 (gate CKb), MP4 (gate x), MN2 (gate CKb) | MN2 on: `y` **precharged to 0** | MP2 on, MN2 off: `y = !x = D` |
| 3 | MP3 (gate y), MP5 (gate CKb), MN3 (gate y) | MP5 off: `Qb` held | MP5 on: `Qb = !y` |
| INV_Q | output inverter | | `Q = !Qb = D` |

It has few transistors (9 + 2 inverters) and one clock wire, which makes it fast. The cost is dynamic nodes, sensitivity to slow clock edges, and a well-defined setup window. That window is exactly what this project measures.

---

## 2. Operating conditions and characterization grid

**Fixed for every simulation**

| Parameter | Value |
|---|---|
| Process corner | Typical |
| Supply voltage | 1.1 V |
| Temperature | 25 °C |
| Transistors | `g45n1svt` / `g45p1svt` (standard-Vt), L = 45 nm |

**Bounds imposed on library users**

| Bound | Value |
|---|---|
| Max transition of a data signal | 200 ps |
| Max transition of a clock signal | 100 ps |
| Max output load | the load that produces the max output transition |

**Sweep grid (7 × 7 = 49 points per table)**

| Axis | Values |
|---|---|
| Data input transition | 1, 30, 70, 100, 130, 170, 200 ps |
| Clock transition (flip-flop) | 1, 15, 30, 45, 60, 80, 100 ps |
| Output load | 0.02, 1.25, 2.5, 5, 11, 21, 42 fF |

**Measurement thresholds:** delays are taken between **50 %** crossings. Transitions are taken between **70 % and 30 %** of VDD.

---

## 3. Simulation methodology

The bench mimics a physical lab setup (signal generators, a device under test on a board, an oscilloscope), split into three levels:

```mermaid
flowchart LR
    TB["<b>testbench.sv</b> (SystemVerilog)<br/>• loops over slopes and loads<br/>• drives logic stimuli din / clk<br/>• checks the logic function<br/>• writes results/*.dat"]
    BD["<b>board.vams</b> (Verilog-AMS)<br/>• 1.1 V ideal supply<br/>• cmos_transition ramp generators<br/>• variable load capacitor<br/>• cross() timing probes"]
    DUT["<b>DUT netlist</b> (Verilog-AMS)<br/>INV.vams / TSPCFF.vams<br/>g45n1svt / g45p1svt"]
    TB -- "logic: din, clk<br/>real: tt_val, delay_val, load" --> BD
    BD -- "electrical nodes" --> DUT
    BD -- "measured time (wreal)" --> TB
```

| Level | Language | Role |
|---|---|---|
| **testbench** | SystemVerilog (digital) | Chooses each operating point, toggles logic inputs, waits for the board to measure, checks the output against a reference model, writes one `.dat` table |
| **board** | Verilog-AMS (analog) | Turns logic edges into realistic CMOS ramps of the requested transition time (`cmos_transition`), applies the requested load (`I = C·dV/dt`, with C smoothed by `transition()` for convergence), timestamps threshold crossings with `@(cross(...))` and returns the difference as a `wreal` |
| **dut** | Verilog-AMS netlist | Transistor-level cell, using the PDK's Spectre models |

**A measurement in practice.** This is the CK→Q rise delay probe in `board.vams`:

```verilog
always @(cross(V(clk_electrical)  - power_voltage*input_threshold_pct,  +1, 1e-15, 1e-4))
   clk_cross_time    = $abstime ;          // CK rising through 50 %
always @(cross(V(dout_electrical) - power_voltage*output_threshold_pct, +1, 1e-15, 1e-4))
   output_cross_time = $abstime ;          // Q rising through 50 %
assign cell_rise = output_cross_time - clk_cross_time ;
```

The direction flag (`+1` rising, `-1` falling) selects which edge is timed. Swapping signals, thresholds and directions is all it takes to go from a transition measurement to a delay measurement, or from a rise to a fall measurement.

**Workflow per experiment:** `make template_dir` clones the previous job, then the edits are made to `board.vams` (what to measure), `testbench.sv` (stimulus, sweep, output file) and `plot.py`. After that, `make simu`, `make plot_results` and `make show_waves` (Viva waveforms) run it, and the values are sanity-checked against physics before moving on.

---

## 4. Experiment 1: INV output fall transition

> Folder: [`01_inv_fall_transition`](01_inv_fall_transition) · Liberty name: `fall_transition`

**Goal:** validate the bench on a known cell, the gsclib045-sized inverter (**NMOS 260 nm / PMOS 390 nm**), and find the **maximum output load** allowed by the 200 ps transition limit.

**Measurement:** output crossing 70 % then 30 % of VDD (both falling, `-1`) for a rising input.

<p align="center"><img src="docs/figures/inv_fall_transition.png" width="70%"/></p>

| input slope | 0.02 fF | 1.25 | 2.5 | 5 | 11 | 21 | 42 fF |
|---|---|---|---|---|---|---|---|
| 1 ps | 1.4 | 5.8 | 10.4 | 19.5 | 41.4 | 77.9 | 154.3 |
| 100 ps | 13.3 | 21.7 | 28.2 | 38.7 | 58.4 | 89.9 | 162.7 |
| 200 ps | 21.9 | 34.9 | 42.2 | 55.0 | 79.8 | 112.7 | **178.7** |

*(all values in ps; full 7 × 7 table in [`results/INV_fall_transition.dat`](01_inv_fall_transition/results/INV_fall_transition.dat))*

**Observations**
- The transition time is **almost linear in load** (≈ 3.3–3.6 ps/fF above 5 fF). That's the RC discharge of the load through the NMOS.
- The input slope matters mostly at **small loads**: when the output is faster than the input, the output edge simply follows the input ramp.
- The worst case (200 ps input, 42 fF) gives **178.7 ps < 200 ps**. Extrapolating the last segment of the worst curve gives a **max load ≈ 48.8 fF**.

---

## 5. Experiments 2–3: INV propagation delays

> Folders: [`02_inv_cell_fall`](02_inv_cell_fall), [`03_inv_cell_rise`](03_inv_cell_rise) · Liberty names: `cell_fall`, `cell_rise`

| Measurement | Start (50 %) | Stop (50 %) | Board `cross()` directions | Testbench stimulus |
|---|---|---|---|---|
| `cell_fall` | A rising | Y falling | input `+1`, output `-1` | `din`: 0 → **1** → 0 |
| `cell_rise` | A falling | Y rising | input `-1`, output `+1` | `din`: 1 → **0** → 1 (polarity reversed) |

<p align="center">
  <img src="docs/figures/inv_cell_fall.png" width="49%"/>
  <img src="docs/figures/inv_cell_rise.png" width="49%"/>
</p>

**cell_fall / cell_rise (ps)**: extract; full tables in the `results/` folders

| input slope | 0.02 fF | 5 fF | 11 fF | 21 fF | 42 fF |
|---|---|---|---|---|---|
| 1 ps | 3.5 / 3.9 | 23.9 / 29.0 | 48.1 / 58.8 | 88.5 / 108.5 | 173.3 / 212.7 |
| 100 ps | 23.4 / 29.8 | 85.3 / 97.4 | 123.8 / 141.0 | 173.6 / 198.8 | 265.0 / 309.6 |
| 200 ps | 29.1 / 42.3 | 121.8 / 140.2 | 175.0 / 199.5 | 239.4 / 272.5 | 344.7 / 394.7 |

**Observations**
- Both delays increase with load and with input slope. All values are positive and smooth, which confirms the right edges are paired.
- The input slope affects delay much more than transition time. Delay is referenced to the input's 50 % point, so a slow input directly postpones the moment the output starts switching. The load slope also grows with input slope (cell_rise: 4.97 ps/fF at 1 ps input, 6.71 ps/fF at 200 ps input), because with slow inputs the transistor is not yet fully on while it discharges the load.

<p align="center"><img src="docs/figures/inv_rise_fall_ratio.png" width="70%"/></p>

- **Rise/fall asymmetry:** `cell_rise` is **1.13–1.23 ×** `cell_fall` for every load ≥ 1.25 fF. The PMOS is 1.5 × wider than the NMOS, but hole mobility is roughly 2–3 × lower than electron mobility, so the pull-up stays weaker. At near-zero load the ratio swings from 1.11 to 1.45 depending on input slope, because the delay is dominated by the input ramp rather than by the output RC.
- **Reference number for later:** the INV `cell_rise` load sensitivity at a fast input is **4.97 ps/fF**.

---

## 6. The TSPC flip-flop netlist

> File: [`04_tspcff_cell_rise/TSPCFF.vams`](04_tspcff_cell_rise/TSPCFF.vams)

<p align="center"><img src="docs/figures/tspcff_schematic.png" width="85%"/></p>

| Element | Device | W (nm) | Connections (d, g, s) |
|---|---|---|---|
| INV_CK | INV #(WN, WP) | 145 / 215 | CK → CKb |
| MP1 | g45p1svt | 214 | x, **D**, VDD |
| MN4 | g45n1svt | 145 | x, **CKb**, a |
| MN1 | g45n1svt | 145 | a, **D**, VSS |
| MP2 | g45p1svt | 214 | b, **CKb**, VDD |
| MP4 | g45p1svt | 214 | y, **x**, b |
| MN2 | g45n1svt | 145 | y, **CKb**, VSS |
| MP3 | g45p1svt | 214 | c, **y**, VDD |
| MP5 | g45p1svt | 214 | Qb, **CKb**, c |
| MN3 | g45n1svt | 145 | Qb, **y**, VSS |
| INV_Q | INV #(WN, WP) | 260 / 390 | Qb → Q |

All lengths are 45 nm. PMOS bulks go to VDD and NMOS bulks to VSS.

**Design choices**
- **Core transistors** use the course's minimum sizes (NMOS 145 nm, PMOS 214 nm).
- The **input clock inverter and output inverter reuse the sizes of the library flip-flop `DFFQX1`** (gsclib045). I read them from its schematic: CK inverter 145 / 215 nm, Q inverter 260 / 390 nm. This makes later comparison with the library cell fair: same input clock load, same output drive.
- The `INV` module was made **parametric**, so the same module serves both inverters:

```verilog
module INV ( VDD , VSS , A , Y );
  ...
  parameter real WN = 145e-9 ;
  parameter real WP = 214e-9 ;
  g45n1svt #( .l(4.5e-08), .w(WN))  mn0 ( .d(Y) , .g(A) , .s(VSS), .b(VSS));
  g45p1svt #( .l(4.5e-08), .w(WP))  mp0 ( .d(Y) , .g(A) , .s(VDD), .b(VDD));
endmodule

INV #(.WN(145e-9), .WP(215e-9)) INV_CK (.A(CK), .Y(CKb), .VDD(VDD), .VSS(VSS));
INV #(.WN(260e-9), .WP(390e-9)) INV_Q  (.A(Qb), .Y(Q),   .VDD(VDD), .VSS(VSS));
```

---

## 7. Experiment 4: TSPCFF CK→Q propagation delay

> Folder: [`04_tspcff_cell_rise`](04_tspcff_cell_rise) · Liberty name: `cell_rise` (related pin CK)

**Board changes compared with the INV bench**
- A **second `cmos_transition` generator** for the clock (`clk_logic` → `clk_electrical`). The parameters split into `din_tt_val`/`clk_tt_val` and `din_delay_val`/`clk_delay_val`.
- The DUT becomes `TSPCFF dut (.D(din_electrical), .CK(clk_electrical), .Q(dout_electrical), ...)`.
- The probe measures **CK rising 50 % → Q rising 50 %**.

**Testbench sequence at each of the 49 points** (D transition fixed at 10 ps, no extra delays, clock transition swept 1–100 ps):

```
clk=0, d=0  → wait 10 ns
clk=1       → wait 10 ns     // store a 0
clk=0       → wait 10 ns
d=1         → wait 10 ns     // D is stable long before the edge
clk=1       → wait 10 ns     // measured edge: Q goes 0 -> 1
check Q == dout_ref, write the delay
```

The functional check uses a behavioural reference model, `always @(posedge clk) dout_ref <= din;`. **It passed at all 49 points.**

<p align="center"><img src="docs/figures/tspcff_cell_rise.png" width="70%"/></p>

| CK slope | 0.02 fF | 1.25 | 2.5 | 5 | 11 | 21 | 42 fF |
|---|---|---|---|---|---|---|---|
| 1 ps | **48.5** | 55.8 | 62.3 | 74.9 | 104.9 | 154.7 | 259.0 |
| 30 ps | 68.5 | 75.9 | 82.3 | 94.9 | 124.9 | 174.7 | 279.0 |
| 60 ps | 80.7 | 88.1 | 94.5 | 107.1 | 137.1 | 186.9 | 291.2 |
| 100 ps | 92.9 | 100.2 | 106.7 | 119.3 | 149.3 | 199.0 | **303.4** |

*(ps; full table in [`results/TSPCFF_cell_rise.dat`](04_tspcff_cell_rise/results/TSPCFF_cell_rise.dat))*

**Interpretation**
- **Intrinsic delay ≈ 48.5 ps**: roughly four gate delays in series (INV_CK → stage 2 → stage 3 → INV_Q).
- **Load sensitivity = 4.97 ps/fF, identical for every clock slope.** A linear fit above 5 fF gives 4.97–4.98 ps/fF on all seven curves.
- **The clock slope only shifts the curves:** going from a 1 ps to a 100 ps clock edge adds **44.4 ps at every load** (44.3–44.4 ps). The two effects are fully decoupled, because the load is driven only by INV_Q, which is isolated from the clock by the internal stages. A compact model is therefore:

  **CK→Q_rise ≈ t₀(t_CK) + 4.97 ps/fF · C_load**, with t₀ going from 48.5 ps (1 ps edge) to 92.9 ps (100 ps edge).

<p align="center"><img src="docs/figures/tspcff_vs_inv_load_slope.png" width="70%"/></p>

- **Independent cross-check:** the flip-flop's load slope (**4.98 ps/fF**) equals the INV `cell_rise` slope (**4.97 ps/fF**). Both cells drive the load through the **same 260/390 nm inverter**, so this is expected. The two curves are parallel and about 45 ps apart, which is the cost of the internal stages. This match ties the TSPCFF results back to the independently validated INV bench.

---

## 8. Experiment 5: TSPCFF setup-time exploration

> Folder: [`05_tspcff_setup_explore`](05_tspcff_setup_explore)

**Why setup time matters.** For two flip-flops in a pipeline, the clock period must satisfy

```
T_clk  >  T_prop(launching FF)  +  T_comb(logic)  +  T_setup(capturing FF)
```

If D arrives too close to the clock edge, the flip-flop slows down (and eventually fails). So the useful number is not "the smallest setup that still works" but the one that **minimizes T_prop + T_setup**.

**Method**
- D and CK rise at the **same logical instant**. The clock's electrical edge is delayed by `clk_delay_val`, swept **from 100 ps down to 0 ps in 10 ps steps**.
- D and CK both have **100 ps** transitions, so the gap between their 50 % crossings is exactly `clk_delay_val`, which is the setup time.
- Load: 11 fF. The loop bounds of the original sweep were reduced to this single point, as the course asks.
- A missed capture is **logged instead of aborting**: Q is checked with `dout === 1` and `-1` is written to the file.

<p align="center"><img src="docs/figures/tspcff_setup_explore.png" width="95%"/></p>

| T_setup (ps) | 100 | 90 | 80 | 70 | 60 | 50 | 40 | **30** | 20 | 10 | 0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CK→Q (ps) | 146.6 | 146.3 | 145.7 | 144.8 | 143.7 | 142.6 | 141.3 | **140.1** | 157.3 | **860.3** | fail |
| T_prop + T_setup (ps) | 246.6 | 236.3 | 225.7 | 214.8 | 203.7 | 192.6 | 181.3 | **170.1** | 177.3 | 870.3 | — |

<p align="center"><img src="docs/figures/tspcff_setup_zoom.png" width="70%"/></p>

**Interpretation**
- **Stable region (≥ 30 ps):** CK→Q stays at about 140–147 ps. That agrees with Experiment 4 at the same clock slope and load (149.3 ps, measured with a 10 ps D edge instead of 100 ps).
- Within this region CK→Q **drops slightly** as D gets closer (146.6 → 140.1 ps). A plausible reason is that `x` has had less time to settle fully low, so MP4 turns on slightly harder and stage 2 resolves a little faster.
- **Degradation (20 ps):** +17 ps. Node `x` hasn't fully discharged when CKb falls, so stage 2 evaluates slowly.
- **Metastability (10 ps):** CK→Q **explodes to 860 ps**. The internal node sits near the switching threshold and takes a long time to resolve. The final value is still correct, but far too late to be usable.
- **Failure (0 ps):** D isn't captured, and Q stays at 0.
- **Optimum:** min(T_prop + T_setup) = **170.1 ps at T_setup = 30 ps** on this 10 ps grid. Left of it, T_prop grows faster than T_setup shrinks. Right of it, every extra ps of setup adds about 1 ps to the sum. The true minimum lies between 20 and 40 ps. Experiment 6 refines it.

---

## 9. Experiment 6: automatic optimal setup search (dichotomy)

> Folder: [`06_tspcff_setup_opt`](06_tspcff_setup_opt) · **status: implemented and algorithm-checked, not yet run on the simulator**

The 10 ps sweep locates the minimum only roughly. This bench finds it to **±0.5 ps** automatically, at every *(clock slope, load)* point.

**What changes**
- `board.vams` **measures the setup time directly**, from D rising 50 % to CK rising 50 % (`setup_meas`), instead of assuming it equals `clk_delay_val`. That assumption only holds when D and CK have the same slope, which is no longer true once the clock slope is swept.
- `testbench.sv` runs a **dichotomy on the sign of the slope of F = T_prop + T_setup**:

```
lo = 0 ps, hi = 200 ps
while (hi - lo) > 0.5 ps:
    mid = (lo + hi) / 2
    run the experiment at mid            → F(mid)        (capture failed → go right)
    run the experiment at mid + 0.25 ps  → F(mid + δ)
    if F(mid + δ) < F(mid):  lo = mid    # F still decreasing → minimum on the right
    else:                    hi = mid    # F increasing       → minimum on the left
report T_setup, T_prop, F at (lo + hi) / 2
```

- About **19 simulations per point** instead of about 400 for a 0.5 ps linear sweep.
- `FULL_GRID = 0` runs one point (100 ps clock, 11 fF) to validate against Experiment 5. `FULL_GRID = 1` runs the whole 7 × 7 grid. `plot.py` then plots optimal T_setup, T_prop and their sum against load for each clock slope.
- **Algorithm check:** on a model fitted to the Experiment 5 data, the search converges to within **0.06 ps** of the true minimum (24.8 ps vs 24.86 ps) in 19 evaluations. The expected simulator result at the validation point is therefore **T_setup ≈ 25 ps, sum ≈ 167–170 ps**.

---

## 10. Problems met and how they were solved

| # | Symptom | Root cause | Fix |
|---|---|---|---|
| 1 | Tutorial run produced no file in `results/` | The template testbench writes `measurements.dat` in the job directory | Explicit names `results/<CELL>_<measure>.dat` and `mkdir -p results` (`$fopen` fails silently if the folder is missing) |
| 2 | `cell_rise` cannot be measured with the original stimulus | An inverter's output only rises on a **falling** input | Reversed `din` polarity in the testbench (start at 1, measured edge 1 → 0, reset to 1) and swapped both `cross()` directions |
| 3 | `make template_dir` failed: *"le fichier existe"* | A previous `template_dir` was still there | `rm -rf ../template_dir` before cloning |
| 4 | `*E,ACCNAME (TSPCFF.vams): Access function used as analog signal name` on port **Q** | `Q()` is the Verilog-AMS **charge access function**. `board.vams` and `cmos_transition.vams` (compiled first) had already loaded `disciplines.vams` in full mode, so the `VAMS_ELEC_DIS_ONLY` define in `TSPCFF.vams` came too late | See #5 |
| 5 | First fix attempt gave `*E,NDRDF Nature/discipline redefined "electrical"` ×14 | In `VAMS_ELEC_DIS_ONLY` mode `disciplines.vams` has no include guard, so loading it in three files redefines the natures | **Load the disciplines exactly once**, at the very top of `board.vams` (the first analog file in the compile order): `` `define VAMS_ELEC_DIS_ONLY `` + `` `include "disciplines.vams" ``. Remove the include from `cmos_transition.vams` and `TSPCFF.vams`. The port keeps its required name `Q` |
| 6 | Behavioural DFF check unusable during the setup sweep | D and CK change at the same **logical** time, so `@(posedge clk) dout_ref <= din` is a race | Check only `dout === 1'b1` after the capture edge, and log failures (`-1`) instead of `$finish` |
| 7 | Two Spectre warnings in the TSPCFF CK→Q run (`SPECTRE-16780` LTE relaxed at 262 ns in `INV_CK`) | The **1 ps** clock edge is almost a step, and the solver relaxes its local truncation error to step over it | Benign: it happens once on the fastest edge, and that row is smooth and consistent with the others |

---

## 11. Repository structure

```
TSPC-FlipFlop-45nm/
├── README.md                         ← this report
├── docs/
│   ├── figures/                      ← all report figures (generated by tools/)
│   └── lab_screenshots/              ← raw plots / viewer captures from the lab session
├── 01_inv_fall_transition/           ← tutorial: INV output fall transition
│   ├── INV.vams  board.vams  testbench.sv  plot.py
│   └── results/INV_fall_transition.dat
├── 02_inv_cell_fall/                 ← INV A↑ → Y↓ delay
├── 03_inv_cell_rise/                 ← INV A↓ → Y↑ delay
├── 04_tspcff_cell_rise/              ← TSPCFF netlist + CK→Q rise delay
│   ├── TSPCFF.vams  board.vams  testbench.sv  plot.py
│   └── results/TSPCFF_cell_rise.dat
├── 05_tspcff_setup_explore/          ← setup-time sweep 100 → 0 ps
│   └── results/TSPCFF_setup_explore.dat
├── 06_tspcff_setup_opt/              ← dichotomy search of the optimal setup (ready to run)
└── tools/
    ├── make_figures.py               ← rebuilds every plot from the .dat files
    └── draw_schematic.py             ← draws docs/figures/tspcff_schematic.png
```

**`.dat` format.** One line per input or clock slope: `slope(ns)  load₁(fF) value₁(ns)  load₂ value₂ …`. The setup files use one line per setup time: `setup(ns)  cell_rise(ns)  setup+cell_rise(ns)`, with `-1` marking a failed capture.

---

## 12. How to reproduce

### 12.1 Regenerate the figures (any machine)

```bash
pip install numpy matplotlib
python3 tools/make_figures.py     # all plots from the .dat files
python3 tools/draw_schematic.py   # the TSPCFF schematic
```

### 12.2 Re-run the simulations (Télécom Paris lab machines)

The course framework provides `Makefile`, `cmos_transition.vams`, `amsXrunControl.scs`, `probes.tcl` and `.cdsenv`. Together with the gpdk045 Spectre models, they are **not included here** because they belong to the course and to Cadence. Each numbered folder only contains the files that were written or modified for this project.

```bash
# in the course project directory, after python gpdkinit.py
cd INV_fall_transition && make template_dir && cd ..
mv template_dir MY_JOB
cp TSPC-FlipFlop-45nm/04_tspcff_cell_rise/* MY_JOB/    # sources of the job you want
cd MY_JOB
sed -i 's/^DUT_FILE=.*/DUT_FILE=TSPCFF.vams/' Makefile # for flip-flop jobs
sed -i '/`include "disciplines.vams"/d' cmos_transition.vams   # see problem #5
mkdir -p results
make simu            # Xcelium + Spectre AMS
make plot_results    # plot.py
make show_waves      # Viva waveform viewer
```

Launch Virtuoso with `/comelec/softs/bin/virtuoso &` from the project directory.

---

## 13. Limitations and future work

**Limitations of the current results**
- **Pre-layout only:** no wiring parasitics. Post-layout delays will be higher.
- One corner (typical, 1.1 V, 25 °C). A real library also needs slow/fast corners and voltage/temperature variants.
- Only the **rising** CK→Q arc is characterized. `cell_fall` (Q 1 → 0) still needs the same treatment.
- The setup exploration uses a single point (100 ps edges, 11 fF) on a 10 ps grid. The dichotomy bench (Experiment 6) is ready but hasn't been simulated yet.

**Next steps**
- [ ] Run Experiment 6: single point, then the full 7 × 7 grid → `setup_rising` table.
- [ ] TSPCFF `cell_fall` and output `rise_transition` / `fall_transition` tables.
- [ ] **Hold time** extraction, and its relation to setup time.
- [ ] Layout in Virtuoso (DRC / LVS clean) and post-layout (extracted RC) re-characterization.
- [ ] Transistor sizing **optimization** to minimize T_prop + T_setup, and comparison with the library `DFFQX1`.
- [ ] Emit a minimal `.lib` file from the `.dat` tables.

---

## 14. Tools, credits and licensing

**Tools:** Cadence Virtuoso 6.1.7 · Xcelium 21.09 (`xrun`, mixed-signal) · Spectre AMS · Viva waveform viewer · Python 3 / NumPy / Matplotlib.

**Credits:** project framework, bench architecture (`testbench` / `board` / `dut`), the `cmos_transition` generator and the TSPC topology assignment are from the ICS904 / CD2IC course by **Yves Mathieu**, Télécom Paris. The `board.vams` and `testbench.sv` files here are modified from the course templates. The TSPCFF netlist, the measurement and stimulus changes, the setup-time benches, the dichotomy search, the analysis scripts and this report are my own work.

**Licensing:** the course-derived templates remain the property of their authors. Check the course policy before making this repository public. Process models and library cells (`gpdk045`, `gsclib045`) are Cadence property and are not distributed here.

---

**Author:** Mubinur Rashid Tahjib, M2 Integrated Circuits and Systems, Université Paris-Saclay
[GitHub](https://github.com/mubin-pcbnaadal) · [LinkedIn](https://www.linkedin.com/in/mubinur-rashid-tahjib)
