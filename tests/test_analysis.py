"""Self-checking tests for the reported-data audit and trace measurement."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_results as analysis
from extract_metrics import read_trace, measure
from plot_results import render, DEFAULT_OUTPUT
from check_spice import check_log

FIXTURE = ROOT / "tests/fixtures/synthetic_trace.csv"


class ReportedDataTests(unittest.TestCase):
    def test_percentages_and_power_components(self):
        result = analysis.audit(analysis.load_reported())
        self.assertEqual(result["arithmetic_issues"], [])

    def test_read_and_power_reduction(self):
        m = analysis.load_reported()
        self.assertAlmostEqual(m["Read Time"]["change_pct"], -41.666667, places=5)
        self.assertAlmostEqual(m["Average Power Consumption"]["change_pct"], -97.513514, places=5)

    def test_proxies_use_correct_units(self):
        r = analysis.audit(analysis.load_reported())["derived_proxies_not_measurements"]
        self.assertAlmostEqual(r["cmos"]["reciprocal_read_latency_MHz"], 0.416667, places=6)
        self.assertAlmostEqual(r["finfet"]["power_times_read_latency_pJ"], 0.644, places=6)
        self.assertAlmostEqual(r["finfet"]["ideal_cell_density_per_mm2"], 555555.56, places=2)

    def test_chart_reproducibility(self):
        self.assertEqual(render(analysis.load_reported()), DEFAULT_OUTPUT.read_text(encoding="utf-8"))

    def test_detect_changed_reported_percentage(self):
        metrics = analysis.load_reported()
        metrics["Read Time"]["reported_change_pct"] = 0
        self.assertTrue(analysis.audit(metrics)["arithmetic_issues"])


class WaveformTests(unittest.TestCase):
    def test_interpolated_delay_and_trapezoidal_integration(self):
        # Synthetic fixture: 1 V fixed supply, trigger crosses at 0.5 us,
        # response crosses at 1.5 us; 3 us window, 2 uA average current.
        m = measure(read_trace(FIXTURE), 1.0)
        self.assertAlmostEqual(m["delay_us"], 1.0)
        self.assertAlmostEqual(m["window_energy_pj"], 6.0)
        self.assertAlmostEqual(m["window_average_power_uw"], 2.0)

    def test_falling_response_and_linear_interpolation(self):
        samples = [(0, 0, 1, 1e-6), (1e-6, 1, 1, 2e-6), (2e-6, 1, 0, 3e-6)]
        m = measure(samples, 1.0, response_edge="fall")
        self.assertAlmostEqual(m["delay_us"], 1.0)
        self.assertAlmostEqual(m["window_energy_pj"], 4.0)

    def test_missing_response_is_error(self):
        samples = [(0, 0, 0, 1e-6), (1e-6, 1, 0, 1e-6)]
        with self.assertRaisesRegex(ValueError, "No response"):
            measure(samples, 1.0)

    def test_non_monotonic_time_is_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "invalid.csv"
            f.write_text("time_s,trigger_v,response_v,supply_current_a\n0,0,0,0\n0,1,1,1\n")
            with self.assertRaisesRegex(ValueError, "strictly increasing"):
                read_trace(f)

    def test_no_trigger_is_error(self):
        with self.assertRaisesRegex(ValueError, "No trigger"):
            measure([(0, 0, 0, 0), (1, 0, 1, 0)], 1.0)


class SpiceLogTests(unittest.TestCase):
    def test_checks_require_all_measurements(self):
        with self.assertRaisesRegex(ValueError, "Missing measurement"):
            check_log("q_write1 = 1.0\n")

    def test_reject_failed_measurement(self):
        with self.assertRaisesRegex(ValueError, "FAIL q_write1"):
            check_log("q_write1 = 0.1\n")

    def test_valid_measurements(self):
        log = """q_write1 = 1.0
qb_write1 = 0.01
read1_diff = 0.2
q_after_read1 = 1.0
q_write0 = 0.01
qb_write0 = 1.0
read0_diff = -0.3
q_after_read0 = 0.01
"""
        self.assertEqual(len(check_log(log)), 8)


if __name__ == "__main__":
    unittest.main()
