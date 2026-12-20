#!/usr/bin/env python3
"""Measure delay and supply energy from a documented transient CSV export.

Input columns: time_s, trigger_v, response_v, supply_current_a.
Current must be positive for current drawn from the stated fixed VDD supply.
The file must already be clipped to one measurement window.
"""
import argparse
import csv
import json
import math
from pathlib import Path

COLUMNS = ("time_s", "trigger_v", "response_v", "supply_current_a")


def read_trace(path):
    samples = []
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or not set(COLUMNS) <= set(reader.fieldnames):
            raise ValueError(f"Expected CSV columns: {', '.join(COLUMNS)}")
        for number, row in enumerate(reader, 2):
            try:
                sample = tuple(float(row[name]) for name in COLUMNS)
            except (TypeError, ValueError):
                raise ValueError(f"Invalid numeric sample on line {number}") from None
            if not all(math.isfinite(x) for x in sample):
                raise ValueError(f"Non-finite sample on line {number}")
            if samples and sample[0] <= samples[-1][0]:
                raise ValueError("time_s must be strictly increasing")
            samples.append(sample)
    if len(samples) < 2:
        raise ValueError("At least two samples are required")
    return samples


def crossing_times(samples, column, threshold, edge):
    for a, b in zip(samples, samples[1:]):
        va, vb = a[column], b[column]
        crosses = (va < threshold <= vb) if edge == "rise" else (va > threshold >= vb)
        if crosses:
            yield a[0] + (threshold - va) * (b[0] - a[0]) / (vb - va)


def measure(samples, vdd, trigger_edge="rise", response_edge="rise", threshold_fraction=0.5):
    if not math.isfinite(vdd) or vdd <= 0:
        raise ValueError("VDD must be positive and finite")
    if not math.isfinite(threshold_fraction) or not 0 < threshold_fraction < 1:
        raise ValueError("Threshold fraction must be between 0 and 1")
    if trigger_edge not in ("rise", "fall") or response_edge not in ("rise", "fall"):
        raise ValueError("Edges must be rise or fall")
    threshold = vdd * threshold_fraction
    trigger = next(crossing_times(samples, 1, threshold, trigger_edge), None)
    if trigger is None:
        raise ValueError("No trigger crossing in measurement window")
    response = next((x for x in crossing_times(samples, 2, threshold, response_edge) if x >= trigger), None)
    if response is None:
        raise ValueError("No response crossing after trigger")
    # Trapezoidal integration of P(t)=VDD*I(t) over the entire exported window.
    energy_j = math.fsum(vdd * (a[3] + b[3]) * (b[0] - a[0]) / 2
                         for a, b in zip(samples, samples[1:]))
    elapsed = samples[-1][0] - samples[0][0]
    return {
        "samples": len(samples), "vdd_v": vdd, "threshold_v": threshold,
        "trigger_time_s": trigger, "response_time_s": response,
        "delay_us": (response - trigger) * 1e6,
        "window_duration_us": elapsed * 1e6,
        "window_energy_pj": energy_j * 1e12,
        "window_average_power_uw": energy_j / elapsed * 1e6,
        "trigger_edge": trigger_edge, "response_edge": response_edge,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--vdd", type=float, required=True)
    parser.add_argument("--trigger-edge", choices=["rise", "fall"], default="rise")
    parser.add_argument("--response-edge", choices=["rise", "fall"], default="rise")
    parser.add_argument("--threshold-fraction", type=float, default=0.5)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = measure(read_trace(args.trace), args.vdd, args.trigger_edge,
                         args.response_edge, args.threshold_fraction)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Measurement failed: {exc}\n")
    result["source"] = str(args.trace)
    payload = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8")
    print(payload, end="")


if __name__ == "__main__":
    main()
