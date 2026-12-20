# 6T SRAM: CMOS vs FinFET for AI Hardware

[![SRAM regression](https://github.com/yagneswarg2005-ux/SRAM-in-CMOS-vs-FINFET-for-AI-Applications/actions/workflows/sram-regression.yml/badge.svg?branch=main)](https://github.com/yagneswarg2005-ux/SRAM-in-CMOS-vs-FINFET-for-AI-Applications/actions/workflows/sram-regression.yml)
![Circuit analysis](https://img.shields.io/badge/EDA-Cadence%20Virtuoso-234E76)
![Open simulation](https://img.shields.io/badge/SPICE-ngspice-008579)
![Python](https://img.shields.io/badge/Analysis-Python-3866A5)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

**A transistor-level memory design case study exploring speed, power and scaling of a 6T SRAM cell and its peripheral circuits for AI hardware.** Compares reported Cadence Virtuoso / Spectre results for planar 90 nm CMOS at 1.8 V and 18 nm FinFET at 0.8 V.

[Technical report](docs/Project_Report_Summary.md) · [Reported data](docs/Tables/Performance_Comparison.csv) · [Data audit](docs/data_notes.md) · [Run the open demonstration](#quick-start)

## Results at a glance

| Read latency | Write latency | Average power |
|:---:|:---:|:---:|
| **41.7% lower** | **61.3% lower** | **97.5% lower** |
| 2.4 → 1.4 µs | 3.1 → 1.2 µs | 18.5 → 0.46 µW |

![Comparison chart generated from historical project data](results/figures/reported_comparison.svg)

These numbers are **historical project-reported values** from the included CSV, not independent measurements from the new open simulation. They compare two implementations at different technology nodes and supply voltages, so the improvement cannot be attributed solely to FinFET device geometry.

## Circuit architecture

```mermaid
flowchart LR
    CTRL["Control: WL, precharge, write enable, sense enable"]
    PRE["Bitline precharge / equalize"]
    WD["Differential write driver"]
    CELL["6T SRAM cell\n2 cross-coupled CMOS inverters\n2 access devices"]
    SA["Latch-based sense amplifier"]
    CTRL --> PRE
    CTRL --> WD
    CTRL -->|wordline| CELL
    CTRL --> SA
    DATA["Data in"] --> WD
    WD --> BL["BL and BLB"]
    PRE --> BL
    BL <--> CELL
    BL --> SA --> OUT["Data out"]
```

| Block | Function |
|---|---|
| 6T bitcell | Stores one bit using two cross-coupled inverters and two wordline-controlled access transistors |
| Precharge / equalizer | Initializes the complementary bitlines before a read |
| Write driver | Drives BL and BLB to opposite values to change stored state |
| Sense amplifier | Resolves a small differential bitline signal into a digital result |

The original project report describes all four blocks. The separate open circuit demonstration models the 6T bitcell using generic MOS devices and ideal-switch peripherals; its readout is the differential bitline voltage rather than a modeled latch sense amplifier.

## Reported comparison

| Metric | Planar CMOS 90 nm | FinFET 18 nm | Recalculated change |
|---|---:|---:|---:|
| Read time | 2.4 µs | 1.4 µs | −41.7% |
| Write time | 3.1 µs | 1.2 µs | −61.3% |
| Sense amplifier delay | 0.8 µs | 0.3 µs | −62.5% |
| Average power | 18.5 µW | 0.46 µW | −97.5% |
| Leakage power | 12.3 µW | 0.18 µW | −98.5% |
| Dynamic power | 6.2 µW | 0.28 µW | −95.5% |

The reported average power ratio is **40.2×**. This is relevant to the design trade-offs of AI accelerator scratchpads, weight buffers and activation buffers, but does not directly predict array-level power, throughput, energy per inference or capacity.

## Quick start

Python 3.10+ is sufficient for the data analysis; no third-party Python packages required.

```bash
python -m unittest discover -s tests -v
python scripts/analyze_results.py --output build/audit.json
python scripts/plot_results.py
```

Run the generic, non-PDK 6T cell proof-of-concept with [ngspice](https://ngspice.sourceforge.io/) installed:

```bash
mkdir -p build
ngspice -b -o build/sram_demo.log spice/generic_6t_demo.cir
python scripts/check_spice.py build/sram_demo.log
```

**Verified on 20 December 2026:** [GitHub Actions](https://github.com/yagneswarg2005-ux/SRAM-in-CMOS-vs-FINFET-for-AI-Applications/actions/runs/50624725438) passed all 13 Python regression tests and eight generic SPICE checks. The simulation exercises write-1, read-1, write-0 and read-0, including checks on complementary storage nodes, differential readout and state retention after reads. Download the `sram-analysis` artifact from that run to inspect the log, waveform, audit and generated chart. It exports a time-series file (`build/generic_6t_trace.dat`) for waveform inspection. These checks concern **only the generic demonstration**, not 90 nm or 18 nm foundry technology.

### Measure new waveform exports

Export a transient measurement window to CSV; provide the fixed supply voltage and trigger/response edges.

```bash
python scripts/extract_metrics.py --trace tests/fixtures/synthetic_trace.csv --vdd 1
```

The included fixture is synthetic and tests the measurement code. The tool measures threshold-crossing delay by linear interpolation and supply-window energy/power by trapezoidal integration. See [measurement instructions](docs/measurement_guide.md) for the input format and limitations.

## Repository map

| Path | Contents |
|---|---|
| [docs/Project_Report_Summary.md](docs/Project_Report_Summary.md) | Original technical report, preserved with scope note |
| [docs/Tables/](docs/Tables/) | Original historical comparison tables |
| [docs/data_notes.md](docs/data_notes.md) | Unit corrections, evidence audit and derived proxies |
| [results/figures/reported_comparison.svg](results/figures/reported_comparison.svg) | Reproducible chart of reported values |
| [spice/generic_6t_demo.cir](spice/generic_6t_demo.cir) | Open 6T SRAM simulation with ideal peripherals |
| [scripts/analyze_results.py](scripts/analyze_results.py) | Arithmetic and evidence audit |
| [scripts/extract_metrics.py](scripts/extract_metrics.py) | CSV waveform measurement |
| [scripts/plot_results.py](scripts/plot_results.py) | Chart generator using the actual reported CSV |
| [scripts/check_spice.py](scripts/check_spice.py) | Self-checking ngspice measurement parser |
| [tests/](tests/) | Regression tests and synthetic waveform fixture |

## Evidence and next steps

The original PDK models, Cadence libraries, netlists, raw Spectre waveforms, PVT/Monte Carlo sweeps and layouts are not committed. The [analysis notes](docs/data_notes.md) explicitly address the historical frequency unit error, unverified energy-per-bit and density estimates, and extrapolation limits.

For a stronger technology comparison, next steps are publishing permitted waveform exports and exact stimuli/measurement thresholds; characterizing hold/read SNM, write margin and PVT corners; using matched load and peripheral assumptions; and estimating array-level energy and area from verified data.

## Author

**Yagneswarg** — VLSI / semiconductor device and circuit design

[GitHub profile](https://github.com/yagneswarg2005-ux) · [Issues and technical feedback](../../issues) · [MIT license](LICENSE)
