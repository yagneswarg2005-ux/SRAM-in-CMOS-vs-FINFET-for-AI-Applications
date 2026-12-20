# Waveform measurement and generic SPICE demonstration

## Measure a transient CSV

Use a single transaction or defined measurement window. Export these four columns, in SI units:

| Column | Definition |
|---|---|
| time_s | strictly increasing, seconds |
| trigger_v | command or stimulus signal, volts |
| response_v | output/bitcell response signal, volts |
| supply_current_a | total supplied current in amperes, positive for current drawn from VDD |

Use a fixed VDD for the window. Reverse the sign of the exported supply-source current if your simulator uses the opposite convention. Include all relevant sampled rails in the current only if they share the same voltage; multiple voltage domains need separate power integration.

```bash
python scripts/extract_metrics.py --trace my_trace.csv --vdd 0.8 --trigger-edge rise --response-edge fall --threshold-fraction 0.5 --output build/measurement.json
```

Delay = first selected response crossing at or after the first selected trigger crossing, interpolating between adjacent samples. The threshold is a fraction of VDD (default 50%). This is a generic threshold rule; choose appropriate signals and thresholds for read/write/sense characterization. Multiple operations require separate exported windows.

Energy is the trapezoidal integral of VDD × I(t) across the entire provided window. Mean power is that energy divided by elapsed time. The tool does not automatically decompose leakage/dynamic power or identify access windows, and it cannot parse native Cadence PSF.

Use the provided synthetic trace to check the tool: expected delay = 1 us, window energy = 6 pJ, window-average power = 2 uW. Those are constructed numerical values, not circuit results.

## Generic 6T simulation

`spice/generic_6t_demo.cir` implements a cross-coupled 6T memory cell with generic level-1 NMOS/PMOS models, fixed 1 V supply, explicit bitline and storage node capacitance, and ideal-switch precharge/equalization and write stimulus. No proprietary model is required. It does not model FinFET behavior, foundry PVT, actual peripheral transistor sizing, or a transistor-level sense amplifier.

| Interval (ns) | Operation |
|---|---|
| 0–10 | Precharge bitlines |
| 20–40 | Write 1 (WL high 25–35) |
| 45–55 | Precharge |
| 60–70 | Read 1 |
| 85–105 | Write 0 (WL high 90–100) |
| 110–120 | Precharge |
| 125–135 | Read 0 |

The two differential readout checks require BL − BLB ≥ 50 mV for stored 1 and ≤ −50 mV for stored 0. The storage-node checks require near-rail values after writes and confirm the cell has retained its state after each read.

The waveform output is ngspice text data (`build/generic_6t_trace.dat`) with time, Q, QB, BL, BLB, WL, precharge and write-enable voltages. It does not include supply current or conform to the measurement CSV schema.

These are basic functional checks of one idealized simulation, not SRAM stability, yield, timing or power signoff.
