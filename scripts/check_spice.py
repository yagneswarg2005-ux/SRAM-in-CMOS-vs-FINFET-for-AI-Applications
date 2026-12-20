#!/usr/bin/env python3
"""Check the functional measurements from the generic ngspice SRAM demo."""
import argparse
import math
import re
from pathlib import Path

CHECKS = {
    "q_write1": lambda x: x >= 0.8,
    "qb_write1": lambda x: x <= 0.2,
    "read1_diff": lambda x: x >= 0.05,
    "q_after_read1": lambda x: x >= 0.8,
    "q_write0": lambda x: x <= 0.2,
    "qb_write0": lambda x: x >= 0.8,
    "read0_diff": lambda x: x <= -0.05,
    "q_after_read0": lambda x: x <= 0.2,
}


def check_log(text):
    results = {}
    for label, condition in CHECKS.items():
        match = re.search(r"^\s*" + re.escape(label) + r"\s*=\s*([-+0-9.eE]+)", text, re.MULTILINE)
        if match is None:
            raise ValueError(f"Missing measurement: {label}")
        value = float(match.group(1))
        if not math.isfinite(value) or not condition(value):
            raise ValueError(f"FAIL {label}: {value:g} V")
        results[label] = value
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    try:
        results = check_log(args.log.read_text(errors="replace"))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    for label, value in results.items():
        print(f"PASS {label:18} {value:+.6f} V")
    print(f"RESULT: PASS ({len(results)} generic 6T SRAM checks)")


if __name__ == "__main__":
    main()
