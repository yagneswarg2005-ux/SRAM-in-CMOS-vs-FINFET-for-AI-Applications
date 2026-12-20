# Data audit and interpretation

The historical CSV tables and original report are preserved. This document resolves inconsistencies without altering the author's original reported values.

## Evidence hierarchy

| Artifact | Evidence |
|---|---|
| Performance_Comparison.csv | Original reported numeric values (approximately rounded) |
| Improvement_Summary.csv | Historical derived and narrative comparison |
| Project_Report_Summary.md / comparison_summary.md | Author's historical technical narrative; some claims are not independently reproducible |
| New Python audit and chart | Arithmetic recomputed from the numerical CSV |
| Generic ngspice experiment | Independent educational 6T bitcell functional simulation using level-1 MOS models and ideal peripherals; **not CMOS 90 nm or FinFET 18 nm characterization** |
| Synthetic CSV fixture | Software regression-only test data |

The repository does not contain foundry models, Cadence library files, netlists, measured layout dimensions, raw Spectre traces or corner/Monte Carlo outputs. Do not claim the original transistor-level comparison has been independently reproduced.

## Corrections and qualified derived proxies

**Percentage change:** (FinFET − CMOS) / CMOS × 100. Negative latency and power values in the original CSV represent reductions. The original numeric percentages are consistent with rounding.

**Power ratio:** 18.5 / 0.46 ≈ 40.22. The reported average-power values also equal their stated leakage plus dynamic components for each technology.

| Quantity | Planar CMOS | FinFET | Interpretation |
|---|---:|---:|---|
| Reciprocal of reported read time | 0.4167 MHz | 0.7143 MHz | 1 / time in microseconds; only a reciprocal-latency proxy, **not measured Fmax or maximum read rate** |
| Average power × read latency | 44.4 pJ | 0.644 pJ | Proxy assuming the average power applies over that interval; **not measured energy per access** |
| Ideal cell density from reported area | 22,124 cells/mm² | 555,556 cells/mm² | 1,000,000 µm² / cell area; no layout evidence or peripheral overhead included |

The historical frequency row lists 416.7 MHz and 714.3 MHz. If derived solely from the given microsecond read times, the correct values are 0.4167 MHz and 0.7143 MHz (416.7 kHz and 714.3 kHz). A complete memory cycle can differ from read latency, so even this reciprocal is not a performance guarantee.

The historical energy-per-bit row reports 44.4 pJ and 1.1 pJ. The measurement definition is unavailable; using the narrower power-times-read-latency proxy gives 44.4 pJ and 0.644 pJ instead. Do not substitute either for measured energy without the integration window and current trace.

The historical density row expressed 22.1 and 555.6 cells per mm²; those numbers correspond approximately to thousands of cells/mm² if the reported cell areas are used. Actual macro density cannot be inferred without layout and the overhead from decoding, sensing, precharge, write drivers, routing and redundancy.

## Scope of technology comparison

The compared implementations differ simultaneously in nominal feature size (90 nm vs 18 nm), supply voltage (1.8 V vs 0.8 V), model parameters and potentially transistor sizing and loads. Therefore the reported changes combine several effects. They do not isolate planar-vs-FinFET geometry.

The historical reports also include projected MB-scale memory power/capacity, thermal, carbon and cost figures, estimated noise margin, variability and area claims. These are retained as historical narrative, **not verified here**. A defensible array comparison requires an actual bitcell and peripheral model, number of banks/rows/columns, read/write duty cycle, leakage distribution, clock frequency, temperature, area and interconnect model.

## Reproduction checklist

- Obtain permission to publish PDK-independent netlist or documented schematic and device sizing.
- Record exact model, PVT corner, VDD, loads, pulse stimulus and timing thresholds for each case.
- Export current and voltage traces with units and a clearly defined measurement interval.
- Measure read/write delay, standalone sense-amplifier delay, hold/read SNM, write margin and static/dynamic energy with appropriate tests.
- Provide repeated trials or corner statistics. Keep generic MOS demonstration separate from technology comparisons.
