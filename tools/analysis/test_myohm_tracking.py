# SPDX-License-Identifier: Apache-2.0
"""Synthetic checks for longitudinal localized bioimpedance tracking.

Run: python3 -m unittest tools/analysis/test_myohm_tracking.py
"""
from __future__ import annotations

import csv
import io
import json
import math
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import myohm_tracking as mt  # noqa: E402


def _geomspace(start: float, stop: float, count: int) -> list[float]:
    ratio = (stop / start) ** (1.0 / (count - 1))
    return [start * (ratio**i) for i in range(count)]


def _cole_z(freq_hz: float, r0: float, rinf: float, fc_hz: float, alpha: float = 0.25) -> complex:
    jw_tau = 1j * (freq_hz / fc_hz)
    return rinf + (r0 - rinf) / (1.0 + jw_tau ** (1.0 - alpha))


def _write_sweep_csv(
    path: Path,
    *,
    r0: float = 90.0,
    rinf: float = 40.0,
    fc_hz: float = 50_000.0,
    alpha: float = 0.25,
    freqs: list[float] | None = None,
    n_sweeps: int = 5,
    drift_first: float = 0.0,
    drift_last: float = 0.0,
    web_schema: bool = False,
    metadata: dict[str, str] | None = None,
) -> Path:
    freqs = freqs or _geomspace(4_000.0, 198_000.0, 48)
    meta = metadata or {}
    meta_cols = list(meta.keys())
    if web_schema:
        base_cols = [
            "run_id",
            "frequency_hz",
            "magnitude_ohm",
            "phase_deg",
            "repetition",
            "valid",
        ]
    else:
        base_cols = ["sweep", "freq_hz", "mag_ohm", "phase_deg"]

    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=base_cols + meta_cols)
        writer.writeheader()
        for sweep in range(n_sweeps):
            gain = 1.0
            if sweep == 0:
                gain += drift_first
            if sweep == n_sweeps - 1:
                gain += drift_last
            for freq in freqs:
                z = _cole_z(freq, r0, rinf, fc_hz, alpha) * gain
                mag = abs(z)
                phase = math.degrees(math.atan2(z.imag, z.real))
                if web_schema:
                    row = {
                        "run_id": "run-1",
                        "frequency_hz": f"{freq:.6f}",
                        "magnitude_ohm": f"{mag:.6f}",
                        "phase_deg": f"{phase:.6f}",
                        "repetition": sweep,
                        "valid": "true",
                    }
                else:
                    row = {
                        "sweep": sweep,
                        "freq_hz": f"{freq:.6f}",
                        "mag_ohm": f"{mag:.6f}",
                        "phase_deg": f"{phase:.6f}",
                    }
                row.update(meta)
                writer.writerow(row)
    return path


class SweepExtractionTests(unittest.TestCase):
    def test_extracts_interpolated_50khz_from_log_sweep(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_sweep_csv(Path(tmp) / "m.csv", r0=90.0, rinf=40.0, fc_hz=50_000.0)
            rec = mt.extract_measurement(path)
            self.assertEqual(rec["quality_flag"], "clean")
            self.assertEqual(rec["sweeps_kept"], [0, 1, 2, 3, 4])
            self.assertTrue(rec["interpolated"])
            true_z = _cole_z(50_000.0, 90.0, 40.0, 50_000.0, 0.25)
            true_pha = math.degrees(math.atan2(-true_z.imag, true_z.real))
            self.assertAlmostEqual(rec["metrics"]["r50_ohm"], true_z.real, places=1)
            self.assertAlmostEqual(rec["metrics"]["xc50_ohm"], -true_z.imag, places=1)
            self.assertAlmostEqual(rec["metrics"]["pha50_deg"], true_pha, places=1)

    def test_extracts_exact_50khz_without_interpolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            freqs = [5_000.0, 10_000.0, 25_000.0, 50_000.0, 100_000.0]
            path = _write_sweep_csv(Path(tmp) / "exact.csv", freqs=freqs)
            rec = mt.extract_measurement(path)
            self.assertFalse(rec["interpolated"])
            true_z = _cole_z(50_000.0, 90.0, 40.0, 50_000.0, 0.25)
            self.assertAlmostEqual(rec["metrics"]["r50_ohm"], true_z.real, places=4)
            self.assertAlmostEqual(rec["metrics"]["xc50_ohm"], -true_z.imag, places=4)

    def test_target_frequency_outside_span_returns_no_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            freqs = [5_000.0, 10_000.0, 20_000.0]
            path = _write_sweep_csv(Path(tmp) / "low.csv", freqs=freqs)
            rec = mt.extract_measurement(path, target_hz=50_000.0)
            self.assertEqual(rec["metrics"], {})
            self.assertIsNone(rec["interpolated"])

    def test_trims_initial_and_final_settling_sweeps(self):
        with tempfile.TemporaryDirectory() as tmp:
            p_init = _write_sweep_csv(Path(tmp) / "init.csv", drift_first=0.05)
            r_init = mt.extract_measurement(p_init)
            self.assertEqual(r_init["quality_flag"], "trimmed_initial")
            self.assertEqual(r_init["sweeps_kept"], [1, 2, 3, 4])

            p_end = _write_sweep_csv(Path(tmp) / "end.csv", drift_last=-0.05)
            r_end = mt.extract_measurement(p_end)
            self.assertEqual(r_end["quality_flag"], "trimmed_final")
            self.assertEqual(r_end["sweeps_kept"], [0, 1, 2, 3])

    def test_flags_non_five_sweep_count_as_needs_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_sweep_csv(Path(tmp) / "three.csv", n_sweeps=3)
            rec = mt.extract_measurement(path)
            self.assertEqual(rec["quality_flag"], "needs_review")
            self.assertEqual(rec["sweeps_kept"], [0, 1, 2])

    def test_web_csv_filters_invalid_rows_and_rejects_multiple_run_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_sweep_csv(
                Path(tmp) / "web.csv",
                web_schema=True,
                metadata={"subject_code": "S01", "muscle": "biceps_femoris", "side": "right"},
            )
            lines = path.read_text(encoding="utf-8").splitlines()
            lines[1] = lines[1].replace(",true,", ",false,")
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")

            rec = mt.extract_measurement(path)
            self.assertEqual(rec["metadata"]["subject_code"], "S01")
            self.assertEqual(rec["metadata"]["muscle"], "biceps_femoris")
            self.assertIn("pha50_deg", rec["metrics"])

            lines[2] = lines[2].replace("run-1,", "run-2,", 1)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "multiple run_id"):
                mt.extract_measurement(path)

    def test_cole_summary_attached_only_when_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_sweep_csv(Path(tmp) / "m.csv")
            ok = mt.extract_measurement(
                path,
                cole_summary={"accepted": True, "Re": 90.0, "Ri": 72.0, "fc_hz": 50_000.0},
            )
            self.assertTrue(ok["cole_accepted"])
            self.assertAlmostEqual(ok["metrics"]["re_ohm"], 90.0)
            self.assertAlmostEqual(ok["metrics"]["ri_ohm"], 72.0)
            self.assertAlmostEqual(ok["metrics"]["ri_re_ratio"], 0.8)
            self.assertAlmostEqual(ok["metrics"]["fc_hz"], 50_000.0)

            bad = mt.extract_measurement(
                path,
                cole_summary={"accepted": False, "Re": 90.0, "Ri": 72.0, "fc_hz": 50_000.0},
            )
            self.assertFalse(bad["cole_accepted"])
            self.assertNotIn("re_ohm", bad["metrics"])
            self.assertIn("pha50_deg", bad["metrics"])


class BaselineAndMdcTests(unittest.TestCase):
    def test_baseline_requires_at_least_three_clean_records(self):
        recs = [
            {"quality_flag": "clean", "metrics": {"pha50_deg": 7.0, "r50_ohm": 60.0}},
            {"quality_flag": "clean", "metrics": {"pha50_deg": 7.4, "r50_ohm": 62.0}},
        ]
        res = mt.compute_baseline(recs)
        self.assertFalse(res["ready"])
        self.assertEqual(res["reason"], "insufficient_baselines")

    def test_baseline_computes_median_and_excludes_flagged_and_contusion(self):
        recs = [
            {"quality_flag": "clean", "metrics": {"pha50_deg": 7.0, "r50_ohm": 60.0}},
            {"quality_flag": "trimmed_initial", "metrics": {"pha50_deg": 7.2, "r50_ohm": 61.0}},
            {"quality_flag": "clean", "metrics": {"pha50_deg": 7.6, "r50_ohm": 64.0}},
            {"quality_flag": "needs_review", "metrics": {"pha50_deg": 2.0, "r50_ohm": 30.0}},
            {
                "quality_flag": "clean",
                "metadata": {"site_condition": "contusion"},
                "metrics": {"pha50_deg": 4.0, "r50_ohm": 45.0},
            },
        ]
        res = mt.compute_baseline(recs)
        self.assertTrue(res["ready"])
        self.assertEqual(res["n_eligible"], 3)
        self.assertEqual(res["n_excluded"], 2)
        self.assertAlmostEqual(res["metrics"]["pha50_deg"]["median"], 7.2)
        self.assertAlmostEqual(res["metrics"]["r50_ohm"]["median"], 61.0)
        self.assertAlmostEqual(res["metrics"]["pha50_deg"]["iqr"], 0.3)

    def test_mdc95_matches_exact_repositioning_formula(self):
        # Differences d = [+0.2, -0.2, +0.2, -0.2] -> sum(d^2)=0.16, SEM=sqrt(0.16/8)=sqrt(0.02)
        pairs = [
            ({"pha50_deg": 7.0}, {"pha50_deg": 7.2}),
            ({"pha50_deg": 7.2}, {"pha50_deg": 7.0}),
            ({"pha50_deg": 7.1}, {"pha50_deg": 7.3}),
            ({"pha50_deg": 7.3}, {"pha50_deg": 7.1}),
        ]
        res = mt.compute_mdc95(pairs, metrics=("pha50_deg",))
        self.assertTrue(res["ready"])
        stats = res["metrics"]["pha50_deg"]
        expected_sem = math.sqrt(0.16 / 8.0)
        expected_mdc = mt.Z_95 * math.sqrt(2.0) * expected_sem
        self.assertAlmostEqual(stats["sem"], expected_sem, places=10)
        self.assertAlmostEqual(stats["mdc95"], expected_mdc, places=10)
        self.assertAlmostEqual(stats["mean_bias"], 0.0, places=10)
        self.assertTrue(stats["low_sample_warning"])

    def test_mdc95_clears_low_sample_warning_at_ten_pairs(self):
        pairs = [({"pha50_deg": 7.0}, {"pha50_deg": 7.1}) for _ in range(10)]
        res = mt.compute_mdc95(pairs, metrics=("pha50_deg",))
        self.assertFalse(res["metrics"]["pha50_deg"]["low_sample_warning"])

    def test_compare_to_baseline_flags_changes_exceeding_mdc95(self):
        baseline = {"metrics": {"pha50_deg": {"median": 7.5}, "r50_ohm": {"median": 60.0}}}
        mdc = {"metrics": {"pha50_deg": {"mdc95": 0.4}, "r50_ohm": {"mdc95": 3.0}}}
        current = {
            "quality_flag": "clean",
            "metadata": {"site_condition": "normal", "hours_since_exercise": "48"},
            "metrics": {"pha50_deg": 6.7, "r50_ohm": 58.5},
        }
        comp = mt.compare_to_baseline(current, baseline, mdc95=mdc)
        pha = comp["metrics"]["pha50_deg"]
        r50 = comp["metrics"]["r50_ohm"]
        self.assertAlmostEqual(pha["delta"], -0.8)
        self.assertAlmostEqual(pha["mdc_ratio"], -2.0)
        self.assertTrue(pha["exceeds_mdc95"])
        self.assertEqual(pha["direction"], "decrease")
        self.assertFalse(r50["exceeds_mdc95"])
        self.assertEqual(r50["direction"], "within_mdc")
        self.assertEqual(comp["hours_since_exercise"], 48.0)


class BilateralAsymmetryTests(unittest.TestCase):
    def test_computes_symmetric_percent_asymmetry_and_shift_from_baseline(self):
        right = {
            "metadata": {"muscle": "biceps_femoris", "electrode_spacing_mm": "100"},
            "metrics": {"pha50_deg": 6.0, "xc50_ohm": 8.0},
        }
        left = {
            "metadata": {"muscle": "biceps_femoris", "electrode_spacing_mm": "100"},
            "metrics": {"pha50_deg": 7.0, "xc50_ohm": 10.0},
        }
        base_asym = {"metrics": {"pha50_deg": {"asymmetry_pct": -2.0}}}
        res = mt.compute_bilateral_asymmetry(right, left, baseline_asymmetry=base_asym)
        pha = res["metrics"]["pha50_deg"]
        expected_pct = 100.0 * (6.0 - 7.0) / 6.5
        self.assertAlmostEqual(pha["asymmetry_pct"], expected_pct, places=6)
        self.assertAlmostEqual(pha["delta_asymmetry_pct"], expected_pct - (-2.0), places=6)
        self.assertEqual(pha["higher_side"], "left")

    def test_rejects_mismatched_muscle_or_electrode_spacing(self):
        r1 = {"metadata": {"muscle": "adductors", "electrode_spacing_mm": "100"}, "metrics": {"pha50_deg": 7.0}}
        l1 = {"metadata": {"muscle": "biceps_femoris", "electrode_spacing_mm": "100"}, "metrics": {"pha50_deg": 7.0}}
        with self.assertRaisesRegex(ValueError, "different muscles"):
            mt.compute_bilateral_asymmetry(r1, l1)

        r2 = {"metadata": {"muscle": "adductors", "electrode_spacing_mm": "75"}, "metrics": {"pha50_deg": 7.0}}
        l2 = {"metadata": {"muscle": "adductors", "electrode_spacing_mm": "100"}, "metrics": {"pha50_deg": 7.0}}
        with self.assertRaisesRegex(ValueError, "different electrode spacings"):
            mt.compute_bilateral_asymmetry(r2, l2)


class ManifestAndCliTests(unittest.TestCase):
    def test_track_manifest_end_to_end_deduplicates_baseline_attempts(self):
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            rows = []

            # Three baseline days for right & left, plus repositioning attempt 2 on day 1 & day 2.
            for day, r0_r, r0_l in [(1, 90.0, 90.5), (2, 91.0, 91.0), (3, 89.5, 90.0)]:
                for side, r0 in [("right", r0_r), ("left", r0_l)]:
                    f = tmp / f"b{day}_{side}_a1.csv"
                    _write_sweep_csv(f, r0=r0, rinf=40.0, fc_hz=50_000.0)
                    rows.append(
                        {
                            "file": f.name,
                            "subject_code": "P07",
                            "muscle": "biceps_femoris",
                            "side": side,
                            "electrode_spacing_mm": "100",
                            "session_id": f"pre-{day}",
                            "session_type": "baseline",
                            "attempt": "1",
                            "hours_since_exercise": "48",
                            "site_condition": "normal",
                            "cole_json": "",
                        }
                    )
                    if day in (1, 2) and side == "right":
                        f2 = tmp / f"b{day}_{side}_a2.csv"
                        _write_sweep_csv(f2, r0=r0 + 0.6, rinf=40.2, fc_hz=50_000.0)
                        rows.append(
                            {
                                "file": f2.name,
                                "subject_code": "P07",
                                "muscle": "biceps_femoris",
                                "side": side,
                                "electrode_spacing_mm": "100",
                                "session_id": f"pre-{day}",
                                "session_type": "baseline",
                                "attempt": "2",
                                "hours_since_exercise": "48",
                                "site_condition": "normal",
                                "cole_json": "",
                            }
                        )

            # Follow-up 24 h post-match: right side drops R0 and Xc (alpha/rinf change), left steady.
            f_post_r = tmp / "post24_right.csv"
            _write_sweep_csv(f_post_r, r0=75.0, rinf=46.0, fc_hz=45_000.0)
            cole_r = tmp / "post24_right_cole.json"
            cole_r.write_text(
                json.dumps({"accepted": True, "Re": 75.0, "Ri": 118.9, "fc_hz": 45_000.0}),
                encoding="utf-8",
            )
            f_post_l = tmp / "post24_left.csv"
            _write_sweep_csv(f_post_l, r0=90.2, rinf=40.0, fc_hz=50_000.0)

            rows.append(
                {
                    "file": f_post_r.name,
                    "subject_code": "P07",
                    "muscle": "biceps_femoris",
                    "side": "right",
                    "electrode_spacing_mm": "100",
                    "session_id": "match1-24h",
                    "session_type": "post_match",
                    "attempt": "1",
                    "hours_since_exercise": "24",
                    "site_condition": "soreness",
                    "cole_json": cole_r.name,
                }
            )
            rows.append(
                {
                    "file": f_post_l.name,
                    "subject_code": "P07",
                    "muscle": "biceps_femoris",
                    "side": "left",
                    "electrode_spacing_mm": "100",
                    "session_id": "match1-24h",
                    "session_type": "post_match",
                    "attempt": "1",
                    "hours_since_exercise": "24",
                    "site_condition": "normal",
                    "cole_json": "",
                }
            )

            manifest = tmp / "manifest.csv"
            with manifest.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                writer.writerows(rows)

            report = mt.track_manifest(manifest)
            r_base = report["baselines"]["P07|biceps_femoris|right|100"]
            self.assertTrue(r_base["ready"])
            # 3 baseline sessions, not 5 (repositioning attempt 2 deduplicated).
            self.assertEqual(r_base["n_eligible"], 3)

            mdc = report["mdc95_by_muscle_spacing"]["biceps_femoris|100"]
            self.assertTrue(mdc["ready"])
            self.assertEqual(mdc["metrics"]["pha50_deg"]["n_pairs"], 2)

            post_r = next(c for c in report["comparisons"] if c["site"].endswith("|right|100"))
            self.assertTrue(post_r["metrics"]["pha50_deg"]["exceeds_mdc95"])
            self.assertEqual(post_r["metrics"]["pha50_deg"]["direction"], "decrease")
            self.assertEqual(post_r["site_condition"], "soreness")

            post_asym = next(
                b for b in report["bilateral_asymmetry"] if b["session_id"] == "match1-24h"
            )
            self.assertEqual(post_asym["metrics"]["pha50_deg"]["higher_side"], "left")
            self.assertIn("delta_asymmetry_pct", post_asym["metrics"]["pha50_deg"])

    def test_cli_extract_and_track_emit_valid_json(self):
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            csv_path = _write_sweep_csv(tmp / "single.csv")
            out_path = tmp / "out.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                mt.main(["extract", str(csv_path)])
            parsed = json.loads(buf.getvalue())
            self.assertEqual(parsed["quality_flag"], "clean")
            self.assertIn("pha50_deg", parsed["metrics"])

            mt.main(["extract", str(csv_path), "--out", str(out_path)])
            self.assertTrue(out_path.exists())
            self.assertEqual(json.loads(out_path.read_text(encoding="utf-8"))["quality_flag"], "clean")


if __name__ == "__main__":
    unittest.main()
