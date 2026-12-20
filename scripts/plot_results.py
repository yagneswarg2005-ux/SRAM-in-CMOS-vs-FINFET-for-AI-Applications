#!/usr/bin/env python3
"""Create a reproducible, dependency-free SVG comparison from the reported CSV."""
import argparse
from pathlib import Path
from xml.sax.saxutils import escape

from analyze_results import DEFAULT_CSV, ROOT, load_reported

DEFAULT_OUTPUT = ROOT / "results/figures/reported_comparison.svg"
PANELS = (
    (32, "Latency", "Microseconds (us)", (
        ("Read Time", "Read time"), ("Write Time", "Write time"),
        ("Sense Amplifier Delay", "Sense amplifier delay"))),
    (570, "Power", "Microwatts (uW)", (
        ("Average Power Consumption", "Average power"), ("Leakage Power", "Leakage power"),
        ("Dynamic Power", "Dynamic power"))),
)


def render(metrics):
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="510" viewBox="0 0 1100 510" role="img" aria-labelledby="title desc">',
        '<title id="title">Reported SRAM latency and power comparison</title>',
        '<desc id="desc">Paired bars compare 90 nm planar CMOS and 18 nm FinFET. Each pair is normalized to its CMOS value; absolute values are labeled.</desc>',
        '<rect width="1100" height="510" rx="18" fill="#f4f7fb"/>',
        '<g font-family="Arial, Helvetica, sans-serif">',
        '<text x="32" y="39" font-size="25" font-weight="bold" fill="#13263d">6T SRAM | Reported comparison</text>',
        '<text x="32" y="63" font-size="14" fill="#475569">90 nm planar CMOS at 1.8 V vs 18 nm FinFET at 0.8 V</text>',
        '<rect x="765" y="26" width="16" height="16" rx="3" fill="#3866a5"/>',
        '<text x="788" y="39" font-size="13" fill="#24364a">CMOS</text>',
        '<rect x="875" y="26" width="16" height="16" rx="3" fill="#008579"/>',
        '<text x="898" y="39" font-size="13" fill="#24364a">FinFET</text>',
    ]
    for x, title, unit, rows in PANELS:
        lines.extend([
            f'<rect x="{x}" y="83" width="498" height="363" rx="12" fill="white" stroke="#d7e0eb"/>',
            f'<text x="{x+22}" y="117" font-size="20" font-weight="bold" fill="#13263d">{title}</text>',
            f'<text x="{x+22}" y="137" font-size="12" fill="#475569">{unit}</text>',
        ])
        for i, (key, label) in enumerate(rows):
            y = 167 + 92 * i
            m = metrics[key]
            c, f = m["cmos"], m["finfet"]
            reduction = -m["change_pct"]
            # Scale within each pair (CMOS baseline = 100% for this data).
            maximum = max(c, f)
            for offset, value, color in ((14, c, "#3866a5"), (40, f, "#008579")):
                width = 282 * value / maximum
                lines.append(f'<rect x="{x+22}" y="{y+offset}" width="{width:.2f}" height="19" rx="3" fill="{color}"/>')
                lines.append(f'<text x="{x+315}" y="{y+offset+14}" font-size="14" font-weight="bold" fill="#24364a">{value:g}</text>')
            lines.append(f'<text x="{x+22}" y="{y}" font-size="14" font-weight="bold" fill="#13263d">{escape(label)}</text>')
            lines.append(f'<text x="{x+475}" y="{y}" text-anchor="end" font-size="14" font-weight="bold" fill="#00766b">{reduction:.1f}% lower</text>' if reduction >= 0 else f'<text x="{x+475}" y="{y}" text-anchor="end" font-size="14" font-weight="bold" fill="#9a3412">{-reduction:.1f}% higher</text>')
    lines.extend([
        '<text x="32" y="473" font-size="13" fill="#475569">Bars use a separate baseline for each metric; compare the two technologies within a pair.</text>',
        '<text x="32" y="492" font-size="13" fill="#475569">Source: repository historical CSV. Raw Spectre evidence is not included; these are not new measurements.</text>',
        '</g>', '</svg>',
    ])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(load_reported(args.csv)), encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
