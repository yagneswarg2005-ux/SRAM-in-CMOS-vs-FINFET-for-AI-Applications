#!/usr/bin/env python3
"""Audit and summarize the repository's reported SRAM comparison data.

No Spectre run is performed. The original CSV remains unchanged.
"""
import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "docs/Tables/Performance_Comparison.csv"
KEY_METRICS = (
    "Read Time", "Write Time", "Sense Amplifier Delay",
    "Average Power Consumption", "Leakage Power", "Dynamic Power",
)
EXPECTED_UNITS = {
    "Read Time": "microseconds", "Write Time": "microseconds",
    "Sense Amplifier Delay": "microseconds", "Average Power Consumption": "microwatts",
    "Leakage Power": "microwatts", "Dynamic Power": "microwatts",
    "Cell Area": "square micrometers", "Operating Frequency": "MHz",
    "Energy per Bit": "picojoules", "Supply Voltage": "volts",
}


def load_reported(path=DEFAULT_CSV):
    """Read numeric inputs without substituting sample values."""
    metrics = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name = row["Metric"].strip()
            if not name or name in metrics:
                raise ValueError(f"Empty or duplicate metric: {name!r}")
            cmos, finfet = float(row["CMOS_90nm"]), float(row["FinFET_18nm"])
            if not all(math.isfinite(x) and x > 0 for x in (cmos, finfet)):
                raise ValueError(f"{name}: expected positive, finite values")
            unit = row["Unit"].strip()
            if name in EXPECTED_UNITS and unit != EXPECTED_UNITS[name]:
                raise ValueError(f"{name}: expected {EXPECTED_UNITS[name]}, got {unit}")
            change = 100 * (finfet - cmos) / cmos
            reported = float(row["Improvement_Percentage"].strip().rstrip("%"))
            if not math.isfinite(reported):
                raise ValueError(f"{name}: non-finite reported percentage")
            metrics[name] = {
                "cmos": cmos, "finfet": finfet, "unit": unit,
                "change_pct": round(change, 6), "cmos_to_finfet_ratio": round(cmos / finfet, 6),
                "reported_change_pct": reported,
            }
    missing = set(EXPECTED_UNITS) - metrics.keys()
    if missing:
        raise ValueError(f"Missing required metrics: {sorted(missing)}")
    return metrics


def audit(metrics):
    """Check arithmetic integrity and explicitly flag interpretation problems."""
    issues = []
    for name, m in metrics.items():
        if abs(m["change_pct"] - m["reported_change_pct"]) > 0.15:
            issues.append(f"{name}: reported percentage differs from recalculated value")
    for tech in ("cmos", "finfet"):
        total = metrics["Average Power Consumption"][tech]
        components = metrics["Leakage Power"][tech] + metrics["Dynamic Power"][tech]
        if not math.isclose(total, components, abs_tol=0.01, rel_tol=0.002):
            issues.append(f"{tech}: leakage plus dynamic power does not match average power")

    derived = {}
    for tech in ("cmos", "finfet"):
        read_us = metrics["Read Time"][tech]
        p_uw = metrics["Average Power Consumption"][tech]
        area_um2 = metrics["Cell Area"][tech]
        derived[tech] = {
            "reciprocal_read_latency_MHz": round(1 / read_us, 6),
            "power_times_read_latency_pJ": round(p_uw * read_us, 6),
            "ideal_cell_density_per_mm2": round(1_000_000 / area_um2, 2),
        }
    warnings = [
        "Historical operating-frequency row is not a measured Fmax. Reciprocal of read latency in us yields MHz (about 0.417 and 0.714 MHz), not 416.7 and 714.3 MHz.",
        "Historical energy per bit lacks its measurement window; Pavg times read latency is only a proxy, not measured energy per access.",
        "Cell area is a historical value without layout evidence. Ideal density assumes no peripheral area, routing, or redundancy.",
        "Different VDD, nodes, models, sizing and stimuli confound attribution to transistor topology alone.",
        "Raw Spectre waveforms, schematics/netlists, PDK model settings, PVT and Monte Carlo outputs are not supplied.",
    ]
    return {"arithmetic_issues": issues, "interpretation_warnings": warnings,
            "derived_proxies_not_measurements": derived}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--output", type=Path, help="Write audit JSON")
    args = parser.parse_args()
    metrics = load_reported(args.csv)
    report = {"source": str(args.csv), "evidence": "historical reported values", "metrics": metrics, **audit(metrics)}
    for name in KEY_METRICS:
        m = metrics[name]
        print(f"{name:27} {m['cmos']:8g} -> {m['finfet']:8g} {m['unit']:12} ({m['change_pct']:+.1f}%)")
    for issue in report["arithmetic_issues"]:
        print("ARITHMETIC ISSUE:", issue)
    for warning in report["interpretation_warnings"]:
        print("NOTE:", warning)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return int(bool(report["arithmetic_issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
