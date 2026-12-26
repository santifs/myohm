# SPDX-License-Identifier: Apache-2.0
"""Longitudinal localized bioimpedance tracking for Myohm sweeps.

Computes per-site metrics at 50 kHz (R, Xc, |Z|, phase angle) — plus optional
Cole parameters when supplied — along with:

1. Individual baseline per (subject, muscle, side, electrode spacing) as the
   median of >= 3 clean baseline measurements.
2. Minimal Detectable Change at 95 % confidence (MDC95) from electrode
   repositioning pairs taken in the same rested session:
   SEM = sqrt(sum((x2 - x1)^2) / (2 * n)), MDC95 = z_0.975 * sqrt(2) * SEM.
3. Longitudinal change against the personal baseline (absolute, percent and
   multiples of MDC95).
4. Same-session bilateral (right vs. left) asymmetry for matching muscle and
   electrode spacing, with optional shift against baseline asymmetry.

Research and monitoring statistics only; this tool does not diagnose medical
conditions or predict injuries. Uses the Python standard library only.

Usage:
  python3 myohm_tracking.py extract measurement.csv [--freq 50000]
  python3 myohm_tracking.py track manifest.csv [--out report.json]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

REF_BAND = (5_000.0, 10_000.0)
MAD_FACTOR = 2.0
MIN_REL = 0.01
RESIDUAL_OK = 0.005
ROW_LIMITS = {"freq_hz": (3_000.0, 250_000.0), "mag_ohm": (5.0, 500.0), "phase_deg": (-30.0, 5.0)}
Z_95 = 1.959963984540054

DEFAULT_TARGET_HZ = 50_000.0
EXACT_FREQ_REL_TOL = 0.005
METRICS_50KHZ = ("r50_ohm", "xc50_ohm", "z50_ohm", "pha50_deg")
METRICS_COLE = ("re_ohm", "ri_ohm", "ri_re_ratio", "fc_hz")
ALL_METRICS = METRICS_50KHZ + METRICS_COLE

METADATA_FIELDS = (
    "subject_code",
    "muscle",
    "side",
    "electrode_spacing_mm",
    "session_id",
    "session_type",
    "attempt",
    "hours_since_exercise",
    "site_condition",
)

COLUMN_ALIASES = {
    "repetition": "sweep",
    "rep": "sweep",
    "repetition_index": "sweep",
    "frequency_hz": "freq_hz",
    "magnitude_ohm": "mag_ohm",
}


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        num = float(text)
    except ValueError:
        return None
    return num if math.isfinite(num) else None


def _to_int(value: Any) -> int | None:
    num = _to_float(value)
    if num is None or not num.is_integer():
        return None
    return int(num)


def _norm_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _norm_lower(value: Any) -> str | None:
    text = _norm_str(value)
    return text.lower() if text is not None else None


def _quantile(sorted_vals: Sequence[float], q: float) -> float:
    """Linear-interpolated quantile matching pandas/numpy default."""
    n = len(sorted_vals)
    if n == 1:
        return float(sorted_vals[0])
    pos = q * (n - 1)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(sorted_vals[lo])
    frac = pos - lo
    return float(sorted_vals[lo] + frac * (sorted_vals[hi] - sorted_vals[lo]))


def _iqr(values: Sequence[float]) -> float:
    ordered = sorted(values)
    return _quantile(ordered, 0.75) - _quantile(ordered, 0.25)


def load_sweep_csv(path: Path) -> tuple[list[dict[str, float]], list[int], dict[str, Any]]:
    """Load one measurement CSV with the same filters and guards as myohm_spectra."""
    rows: list[dict[str, float]] = []
    input_sweeps: set[int] = set()
    run_ids: set[str] = set()
    metadata: dict[str, Any] = {}

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            return [], [], metadata
        for raw in reader:
            rec = {COLUMN_ALIASES.get(k, k): v for k, v in raw.items() if k is not None}
            run_id = _norm_str(rec.get("run_id"))
            if run_id is not None:
                run_ids.add(run_id)
                if len(run_ids) > 1:
                    raise ValueError(
                        "Select one measurement per file; CSV contains multiple run_id values"
                    )
            for field in METADATA_FIELDS:
                if field not in metadata:
                    val = _norm_str(rec.get(field))
                    if val is not None:
                        metadata[field] = val

            if "valid" in rec and str(rec["valid"]).strip().lower() not in ("true", "1"):
                continue

            sweep = _to_int(rec.get("sweep"))
            if sweep is not None:
                input_sweeps.add(sweep)

            freq = _to_float(rec.get("freq_hz"))
            mag = _to_float(rec.get("mag_ohm"))
            phase = _to_float(rec.get("phase_deg"))
            if sweep is None or freq is None or mag is None or phase is None:
                continue

            phase = (phase + 180.0) % 360.0 - 180.0
            if not (
                ROW_LIMITS["freq_hz"][0] <= freq <= ROW_LIMITS["freq_hz"][1]
                and ROW_LIMITS["mag_ohm"][0] <= mag <= ROW_LIMITS["mag_ohm"][1]
                and ROW_LIMITS["phase_deg"][0] <= phase <= ROW_LIMITS["phase_deg"][1]
            ):
                continue

            rows.append({"sweep": float(sweep), "freq_hz": freq, "mag_ohm": mag, "phase_deg": phase})

    return rows, sorted(input_sweeps), metadata


def select_sweeps(
    rows: Sequence[Mapping[str, float]],
    input_sweeps: Sequence[int] | None = None,
) -> tuple[list[int], str]:
    """Repeat-sweep consistency filter matching tools/analysis/myohm_spectra.py."""
    sweeps = (
        list(input_sweeps)
        if input_sweeps is not None
        else sorted({int(r["sweep"]) for r in rows})
    )
    if not sweeps:
        return [], "needs_review"

    by_sweep: dict[int, list[float]] = {s: [] for s in sweeps}
    for row in rows:
        freq = row["freq_hz"]
        if REF_BAND[0] <= freq <= REF_BAND[1]:
            s = int(row["sweep"])
            if s in by_sweep:
                by_sweep[s].append(row["mag_ohm"])

    values: list[float | None] = [
        statistics.median(by_sweep[s]) if by_sweep[s] else None for s in sweeps
    ]
    finite = [v for v in values if v is not None]
    if not finite:
        return [], "needs_review"
    if len(sweeps) != 5:
        return [s for s, v in zip(sweeps, values) if v is not None], "needs_review"

    med = statistics.median(finite)
    mad = statistics.median([abs(v - med) for v in finite])
    threshold = max(MAD_FACTOR * mad, MIN_REL * med)
    outliers = [i for i, v in enumerate(values) if v is None or abs(v - med) > threshold]
    if not outliers:
        rel_sd = statistics.pstdev(finite) / med if med else 0.0
        return sweeps, "noisy_kept_all" if rel_sd > 0.01 else "clean"

    kept = [s for i, s in enumerate(sweeps) if i not in outliers]
    n = len(sweeps)
    leading = outliers == list(range(len(outliers)))
    trailing = outliers == list(range(n - len(outliers), n))
    if kept and (leading or trailing) and len(outliers) <= 3:
        return kept, "trimmed_" + ("initial" if leading else "final")

    kept_vals = [values[i] for i in range(n) if i not in outliers and values[i] is not None]
    if kept_vals:
        kept_mean = statistics.mean(kept_vals)
        kept_rel_sd = statistics.pstdev(kept_vals) / kept_mean if kept_mean else 0.0
        if any(v is None for v in values) or kept_rel_sd < RESIDUAL_OK:
            return kept, "trimmed_dispersed"

    return sweeps, "noisy_kept_all"


def aggregate_spectrum(
    rows: Sequence[Mapping[str, float]],
    kept_sweeps: Sequence[int],
) -> list[dict[str, float]]:
    """Aggregate kept sweeps to median |Z|, phase, R, Xc and PhA per frequency."""
    kept_set = set(kept_sweeps)
    by_freq: dict[float, tuple[list[float], list[float]]] = {}
    for row in rows:
        if int(row["sweep"]) not in kept_set:
            continue
        mags, phases = by_freq.setdefault(row["freq_hz"], ([], []))
        mags.append(row["mag_ohm"])
        phases.append(row["phase_deg"])

    spectrum: list[dict[str, float]] = []
    for freq in sorted(by_freq):
        mags, phases = by_freq[freq]
        mag = statistics.median(mags)
        phase = statistics.median(phases)
        phi = math.radians(phase)
        r_ohm = mag * math.cos(phi)
        xc_ohm = -mag * math.sin(phi)
        pha_deg = math.degrees(math.atan2(xc_ohm, r_ohm))
        spectrum.append(
            {
                "freq_hz": freq,
                "mag_ohm": mag,
                "phase_deg": phase,
                "r_ohm": r_ohm,
                "xc_ohm": xc_ohm,
                "pha_deg": pha_deg,
            }
        )
    return spectrum


def extract_at_frequency(
    spectrum: Sequence[Mapping[str, float]],
    target_hz: float = DEFAULT_TARGET_HZ,
    exact_rel_tol: float = EXACT_FREQ_REL_TOL,
) -> dict[str, Any] | None:
    """Extract R, Xc, |Z| and PhA at target_hz via exact match or log-frequency interpolation.

    Returns None when target_hz lies outside the measured frequency span.
    Phase angle (pha_deg) is positive for capacitive loads (atan2(Xc, R)).
    """
    if target_hz <= 0 or not spectrum:
        return None
    ordered = sorted(spectrum, key=lambda p: p["freq_hz"])
    closest = min(ordered, key=lambda p: abs(p["freq_hz"] - target_hz))
    if abs(closest["freq_hz"] - target_hz) / target_hz <= exact_rel_tol:
        return {
            "target_hz": target_hz,
            "source_freq_hz": closest["freq_hz"],
            "interpolated": False,
            "r_ohm": closest["r_ohm"],
            "xc_ohm": closest["xc_ohm"],
            "z_ohm": closest["mag_ohm"],
            "pha_deg": closest["pha_deg"],
        }

    if target_hz < ordered[0]["freq_hz"] or target_hz > ordered[-1]["freq_hz"]:
        return None

    lo = ordered[0]
    hi = ordered[-1]
    for prev, nxt in zip(ordered, ordered[1:]):
        if prev["freq_hz"] <= target_hz <= nxt["freq_hz"]:
            lo, hi = prev, nxt
            break

    log_span = math.log(hi["freq_hz"]) - math.log(lo["freq_hz"])
    if log_span <= 0:
        return None
    weight = (math.log(target_hz) - math.log(lo["freq_hz"])) / log_span
    r_ohm = lo["r_ohm"] + weight * (hi["r_ohm"] - lo["r_ohm"])
    xc_ohm = lo["xc_ohm"] + weight * (hi["xc_ohm"] - lo["xc_ohm"])
    z_ohm = math.hypot(r_ohm, xc_ohm)
    pha_deg = math.degrees(math.atan2(xc_ohm, r_ohm))
    return {
        "target_hz": target_hz,
        "source_freq_hz": target_hz,
        "bracket_hz": [lo["freq_hz"], hi["freq_hz"]],
        "interpolated": True,
        "r_ohm": r_ohm,
        "xc_ohm": xc_ohm,
        "z_ohm": z_ohm,
        "pha_deg": pha_deg,
    }


def extract_measurement(
    path: Path,
    target_hz: float = DEFAULT_TARGET_HZ,
    cole_summary: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Load a Myohm CSV, run sweep QC and extract 50 kHz (and optional Cole) metrics."""
    rows, input_sweeps, metadata = load_sweep_csv(path)
    kept, quality_flag = select_sweeps(rows, input_sweeps)
    spectrum = aggregate_spectrum(rows, kept)
    point = extract_at_frequency(spectrum, target_hz=target_hz)

    metrics: dict[str, float] = {}
    if point is not None:
        metrics = {
            "r50_ohm": point["r_ohm"],
            "xc50_ohm": point["xc_ohm"],
            "z50_ohm": point["z_ohm"],
            "pha50_deg": point["pha_deg"],
        }

    cole_accepted: bool | None = None
    if cole_summary is not None:
        cole_accepted = bool(cole_summary.get("accepted"))
        if cole_accepted:
            re_val = _to_float(cole_summary.get("Re", cole_summary.get("R0")))
            ri_val = _to_float(cole_summary.get("Ri"))
            fc_val = _to_float(cole_summary.get("fc_hz"))
            if re_val is not None:
                metrics["re_ohm"] = re_val
            if ri_val is not None:
                metrics["ri_ohm"] = ri_val
            if re_val is not None and ri_val is not None and re_val > 0:
                metrics["ri_re_ratio"] = ri_val / re_val
            if fc_val is not None:
                metrics["fc_hz"] = fc_val

    return {
        "file": str(path),
        "quality_flag": quality_flag,
        "sweeps_kept": kept,
        "target_hz": target_hz,
        "interpolated": point["interpolated"] if point is not None else None,
        "cole_accepted": cole_accepted,
        "metadata": metadata,
        "metrics": metrics,
    }


def _metric_value(record: Mapping[str, Any], metric: str) -> float | None:
    source = record.get("metrics", record)
    if not isinstance(source, Mapping):
        return None
    return _to_float(source.get(metric))


def _record_field(record: Mapping[str, Any], key: str) -> Any:
    if key in record and record[key] is not None:
        return record[key]
    meta = record.get("metadata")
    if isinstance(meta, Mapping):
        return meta.get(key)
    return None


def compute_baseline(
    records: Sequence[Mapping[str, Any]],
    metrics: Sequence[str] = ALL_METRICS,
    min_baselines: int = 3,
    exclude_flagged: bool = True,
    exclude_contusion: bool = True,
) -> dict[str, Any]:
    """Compute personal baseline as the median of >= min_baselines clean records."""
    if min_baselines < 1:
        raise ValueError("min_baselines must be >= 1")

    eligible: list[Mapping[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for idx, rec in enumerate(records):
        qflag = _norm_lower(rec.get("quality_flag"))
        cond = _norm_lower(_record_field(rec, "site_condition"))
        if exclude_flagged and qflag == "needs_review":
            excluded.append({"index": idx, "reason": "quality_needs_review"})
            continue
        if exclude_contusion and cond in ("contusion", "impact", "hematoma"):
            excluded.append({"index": idx, "reason": f"site_condition:{cond}"})
            continue
        eligible.append(rec)

    if len(eligible) < min_baselines:
        return {
            "ready": False,
            "n_eligible": len(eligible),
            "n_excluded": len(excluded),
            "min_required": min_baselines,
            "reason": "insufficient_baselines",
            "excluded": excluded,
            "metrics": {},
        }

    metric_stats: dict[str, dict[str, Any]] = {}
    for metric in metrics:
        vals = [v for rec in eligible if (v := _metric_value(rec, metric)) is not None]
        if len(vals) < min_baselines:
            continue
        metric_stats[metric] = {
            "median": statistics.median(vals),
            "iqr": _iqr(vals),
            "min": min(vals),
            "max": max(vals),
            "n": len(vals),
        }

    return {
        "ready": bool(metric_stats),
        "n_eligible": len(eligible),
        "n_excluded": len(excluded),
        "min_required": min_baselines,
        "reason": None if metric_stats else "no_metrics_with_sufficient_baselines",
        "excluded": excluded,
        "metrics": metric_stats,
    }


def compute_mdc95(
    pairs: Sequence[tuple[Mapping[str, Any], Mapping[str, Any]]],
    metrics: Sequence[str] = ALL_METRICS,
    min_pairs: int = 2,
) -> dict[str, Any]:
    """Compute test-retest SEM and MDC95 from electrode repositioning pairs."""
    if min_pairs < 2:
        raise ValueError("min_pairs must be >= 2")

    out_metrics: dict[str, dict[str, Any]] = {}
    for metric in metrics:
        diffs: list[float] = []
        all_vals: list[float] = []
        for first, second in pairs:
            v1 = _metric_value(first, metric)
            v2 = _metric_value(second, metric)
            if v1 is None or v2 is None:
                continue
            diffs.append(v2 - v1)
            all_vals.extend((v1, v2))

        n = len(diffs)
        if n < min_pairs:
            continue
        sem = math.sqrt(sum(d * d for d in diffs) / (2.0 * n))
        mdc95 = Z_95 * math.sqrt(2.0) * sem
        grand_mean = statistics.mean(all_vals)
        mdc95_pct = (100.0 * mdc95 / abs(grand_mean)) if grand_mean != 0 else None
        out_metrics[metric] = {
            "n_pairs": n,
            "mean_bias": statistics.mean(diffs),
            "sd_diff": statistics.stdev(diffs),
            "sem": sem,
            "mdc95": mdc95,
            "mdc95_pct": mdc95_pct,
            "low_sample_warning": n < 10,
        }

    return {
        "ready": bool(out_metrics),
        "n_pairs_input": len(pairs),
        "min_pairs": min_pairs,
        "metrics": out_metrics,
    }


def compare_to_baseline(
    current: Mapping[str, Any],
    baseline: Mapping[str, Any],
    mdc95: Mapping[str, Any] | None = None,
    metrics: Sequence[str] = ALL_METRICS,
) -> dict[str, Any]:
    """Compare one measurement against a personal baseline and optional MDC95."""
    base_metrics = baseline.get("metrics", baseline)
    mdc_metrics = mdc95.get("metrics", mdc95) if isinstance(mdc95, Mapping) else {}
    compared: dict[str, dict[str, Any]] = {}

    for metric in metrics:
        cur_val = _metric_value(current, metric)
        base_entry = base_metrics.get(metric) if isinstance(base_metrics, Mapping) else None
        base_val = (
            _to_float(base_entry.get("median"))
            if isinstance(base_entry, Mapping)
            else _to_float(base_entry)
        )
        if cur_val is None or base_val is None:
            continue
        delta = cur_val - base_val
        delta_pct = (100.0 * delta / base_val) if base_val != 0 else None

        entry: dict[str, Any] = {
            "value": cur_val,
            "baseline": base_val,
            "delta": delta,
            "delta_pct": delta_pct,
        }
        mdc_entry = mdc_metrics.get(metric) if isinstance(mdc_metrics, Mapping) else None
        mdc_val = (
            _to_float(mdc_entry.get("mdc95"))
            if isinstance(mdc_entry, Mapping)
            else _to_float(mdc_entry)
        )
        if mdc_val is not None and mdc_val > 0:
            exceeds = abs(delta) > mdc_val
            entry["mdc95"] = mdc_val
            entry["mdc_ratio"] = delta / mdc_val
            entry["exceeds_mdc95"] = exceeds
            if not exceeds:
                entry["direction"] = "within_mdc"
            else:
                entry["direction"] = "increase" if delta > 0 else "decrease"
        compared[metric] = entry

    return {
        "quality_flag": current.get("quality_flag"),
        "site_condition": _record_field(current, "site_condition"),
        "hours_since_exercise": _to_float(_record_field(current, "hours_since_exercise")),
        "metrics": compared,
    }


def compute_bilateral_asymmetry(
    right: Mapping[str, Any],
    left: Mapping[str, Any],
    metrics: Sequence[str] = ALL_METRICS,
    baseline_asymmetry: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute right-vs-left asymmetry for matching muscle and electrode spacing.

    Uses symmetric percentage difference: 100 * (right - left) / mean(right, left).
    Positive values indicate higher right-side values; negative values indicate
    higher left-side values.
    """
    r_muscle = _norm_lower(_record_field(right, "muscle"))
    l_muscle = _norm_lower(_record_field(left, "muscle"))
    if r_muscle and l_muscle and r_muscle != l_muscle:
        raise ValueError(f"Cannot compare different muscles: {r_muscle} vs {l_muscle}")

    r_spacing = _to_float(_record_field(right, "electrode_spacing_mm"))
    l_spacing = _to_float(_record_field(left, "electrode_spacing_mm"))
    if r_spacing is not None and l_spacing is not None and r_spacing != l_spacing:
        raise ValueError(
            f"Cannot compare different electrode spacings: {r_spacing} mm vs {l_spacing} mm"
        )

    base_asym_metrics = (
        baseline_asymmetry.get("metrics", baseline_asymmetry)
        if isinstance(baseline_asymmetry, Mapping)
        else {}
    )

    compared: dict[str, dict[str, Any]] = {}
    for metric in metrics:
        r_val = _metric_value(right, metric)
        l_val = _metric_value(left, metric)
        if r_val is None or l_val is None:
            continue
        diff = r_val - l_val
        avg = 0.5 * (r_val + l_val)
        asym_pct = (100.0 * diff / avg) if avg != 0 else None
        if diff > 0:
            higher = "right"
        elif diff < 0:
            higher = "left"
        else:
            higher = "equal"

        entry: dict[str, Any] = {
            "right": r_val,
            "left": l_val,
            "diff": diff,
            "asymmetry_pct": asym_pct,
            "abs_asymmetry_pct": abs(asym_pct) if asym_pct is not None else None,
            "higher_side": higher,
        }
        base_entry = base_asym_metrics.get(metric) if isinstance(base_asym_metrics, Mapping) else None
        base_pct = (
            _to_float(base_entry.get("asymmetry_pct"))
            if isinstance(base_entry, Mapping)
            else _to_float(base_entry)
        )
        if asym_pct is not None and base_pct is not None:
            entry["baseline_asymmetry_pct"] = base_pct
            entry["delta_asymmetry_pct"] = asym_pct - base_pct
        compared[metric] = entry

    return {
        "muscle": r_muscle or l_muscle,
        "electrode_spacing_mm": r_spacing if r_spacing is not None else l_spacing,
        "right_condition": _record_field(right, "site_condition"),
        "left_condition": _record_field(left, "site_condition"),
        "metrics": compared,
    }


def _site_key(record: Mapping[str, Any]) -> tuple[str, str, str, str]:
    return (
        _norm_str(_record_field(record, "subject_code")) or "unknown",
        _norm_lower(_record_field(record, "muscle")) or "unknown",
        _norm_lower(_record_field(record, "side")) or "unknown",
        _norm_str(_record_field(record, "electrode_spacing_mm")) or "unknown",
    )


def _pair_reposition_records(
    records: Sequence[Mapping[str, Any]],
) -> list[tuple[Mapping[str, Any], Mapping[str, Any]]]:
    """Pair attempt 1 & 2 records within the same subject/muscle/side/spacing/session."""
    grouped: dict[tuple[str, str, str, str, str], list[Mapping[str, Any]]] = {}
    for rec in records:
        stype = _norm_lower(_record_field(rec, "session_type"))
        attempt = _to_int(_record_field(rec, "attempt"))
        session_id = _norm_str(_record_field(rec, "session_id"))
        if session_id is None:
            continue
        if stype != "reposition" and attempt is None:
            continue
        key = (*_site_key(rec), session_id)
        grouped.setdefault(key, []).append(rec)

    pairs: list[tuple[Mapping[str, Any], Mapping[str, Any]]] = []
    for items in grouped.values():
        ordered = sorted(items, key=lambda r: (_to_int(_record_field(r, "attempt")) or 0))
        if len(ordered) >= 2:
            pairs.append((ordered[0], ordered[1]))
    return pairs


def track_manifest(
    manifest_path: Path,
    target_hz: float = DEFAULT_TARGET_HZ,
    min_baselines: int = 3,
    min_mdc_pairs: int = 2,
) -> dict[str, Any]:
    """Run longitudinal tracking across all measurements listed in a manifest CSV.

    Manifest CSV requires a `file` column (relative to manifest_path.parent or
    absolute). Optional metadata columns override values in the measurement CSV:
    subject_code, muscle, side, electrode_spacing_mm, session_id, session_type,
    attempt, hours_since_exercise, site_condition, cole_json.
    """
    base_dir = manifest_path.parent
    records: list[dict[str, Any]] = []

    with manifest_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rel_file = _norm_str(row.get("file"))
            if not rel_file:
                continue
            meas_path = Path(rel_file)
            if not meas_path.is_absolute():
                meas_path = base_dir / meas_path

            cole_summary = None
            cole_rel = _norm_str(row.get("cole_json"))
            if cole_rel:
                cole_path = Path(cole_rel)
                if not cole_path.is_absolute():
                    cole_path = base_dir / cole_path
                cole_summary = json.loads(cole_path.read_text(encoding="utf-8"))

            rec = extract_measurement(meas_path, target_hz=target_hz, cole_summary=cole_summary)
            for field in METADATA_FIELDS:
                val = _norm_str(row.get(field))
                if val is not None:
                    rec["metadata"][field] = val
            records.append(rec)

    reposition_pairs = _pair_reposition_records(records)
    by_muscle_spacing: dict[tuple[str, str], list[tuple[Mapping[str, Any], Mapping[str, Any]]]] = {}
    for first, second in reposition_pairs:
        key = (
            _norm_lower(_record_field(first, "muscle")) or "unknown",
            _norm_str(_record_field(first, "electrode_spacing_mm")) or "unknown",
        )
        by_muscle_spacing.setdefault(key, []).append((first, second))

    mdc_by_site_type = {
        f"{muscle}|{spacing}": compute_mdc95(pairs, min_pairs=min_mdc_pairs)
        for (muscle, spacing), pairs in sorted(by_muscle_spacing.items())
    }
    global_mdc = compute_mdc95(reposition_pairs, min_pairs=min_mdc_pairs) if reposition_pairs else None

    by_site: dict[tuple[str, str, str, str], list[dict[str, Any]]] = {}
    for rec in records:
        by_site.setdefault(_site_key(rec), []).append(rec)

    baselines: dict[str, dict[str, Any]] = {}
    comparisons: list[dict[str, Any]] = []
    for key, site_records in sorted(by_site.items()):
        key_str = "|".join(key)
        raw_base = [
            r for r in site_records if _norm_lower(_record_field(r, "session_type")) == "baseline"
        ]
        # Avoid double-counting repositioning attempts from the same baseline session.
        base_recs: list[dict[str, Any]] = []
        seen_base_sessions: dict[str, dict[str, Any]] = {}
        for rec in sorted(raw_base, key=lambda r: _to_int(_record_field(r, "attempt")) or 0):
            sid = _norm_str(_record_field(rec, "session_id"))
            if sid is None:
                base_recs.append(rec)
            elif sid not in seen_base_sessions:
                seen_base_sessions[sid] = rec
                base_recs.append(rec)

        baseline = compute_baseline(base_recs, min_baselines=min_baselines)
        baselines[key_str] = baseline

        muscle_spacing_key = f"{key[1]}|{key[3]}"
        site_mdc = mdc_by_site_type.get(muscle_spacing_key)
        effective_mdc = site_mdc if (site_mdc and site_mdc["ready"]) else global_mdc

        if baseline["ready"]:
            for rec in site_records:
                stype = _norm_lower(_record_field(rec, "session_type"))
                if stype in ("baseline", "reposition"):
                    continue
                comp = compare_to_baseline(rec, baseline, mdc95=effective_mdc)
                comparisons.append(
                    {
                        "site": key_str,
                        "session_id": _record_field(rec, "session_id"),
                        "session_type": _record_field(rec, "session_type"),
                        "file": rec["file"],
                        **comp,
                    }
                )

    # Same-session bilateral asymmetries (primary attempt per side).
    bilateral_groups: dict[tuple[str, str, str, str], dict[str, dict[str, Any]]] = {}
    for rec in sorted(records, key=lambda r: _to_int(_record_field(r, "attempt")) or 0):
        side = _norm_lower(_record_field(rec, "side"))
        session_id = _norm_str(_record_field(rec, "session_id"))
        if side not in ("right", "left") or session_id is None:
            continue
        bkey = (
            _norm_str(_record_field(rec, "subject_code")) or "unknown",
            _norm_lower(_record_field(rec, "muscle")) or "unknown",
            _norm_str(_record_field(rec, "electrode_spacing_mm")) or "unknown",
            session_id,
        )
        bilateral_groups.setdefault(bkey, {}).setdefault(side, rec)

    bilateral: list[dict[str, Any]] = []
    for (subj, muscle, spacing, session_id), sides in sorted(bilateral_groups.items()):
        if "right" not in sides or "left" not in sides:
            continue
        base_r = baselines.get(f"{subj}|{muscle}|right|{spacing}")
        base_l = baselines.get(f"{subj}|{muscle}|left|{spacing}")
        base_asym = None
        if base_r and base_r["ready"] and base_l and base_l["ready"]:
            base_r_med = {m: s["median"] for m, s in base_r["metrics"].items()}
            base_l_med = {m: s["median"] for m, s in base_l["metrics"].items()}
            base_asym = compute_bilateral_asymmetry(base_r_med, base_l_med)

        asym = compute_bilateral_asymmetry(
            sides["right"], sides["left"], baseline_asymmetry=base_asym
        )
        bilateral.append(
            {
                "subject_code": subj,
                "session_id": session_id,
                "session_type": _record_field(sides["right"], "session_type"),
                **asym,
            }
        )

    return {
        "target_hz": target_hz,
        "n_measurements": len(records),
        "mdc95_by_muscle_spacing": mdc_by_site_type,
        "mdc95_global": global_mdc,
        "baselines": baselines,
        "comparisons": comparisons,
        "bilateral_asymmetry": bilateral,
    }


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ext = sub.add_parser("extract", help="extract 50 kHz metrics from one measurement CSV")
    p_ext.add_argument("measurement", type=Path)
    p_ext.add_argument("--freq", type=float, default=DEFAULT_TARGET_HZ)
    p_ext.add_argument("--cole-json", type=Path, help="optional myohm_spectra.py JSON summary")
    p_ext.add_argument("--out", type=Path, help="write JSON output to this file")

    p_trk = sub.add_parser("track", help="run longitudinal tracking on a manifest CSV")
    p_trk.add_argument("manifest", type=Path)
    p_trk.add_argument("--freq", type=float, default=DEFAULT_TARGET_HZ)
    p_trk.add_argument("--min-baselines", type=int, default=3)
    p_trk.add_argument("--min-mdc-pairs", type=int, default=2)
    p_trk.add_argument("--out", type=Path, help="write JSON report to this file")

    args = parser.parse_args(argv)
    if args.command == "extract":
        cole_summary = (
            json.loads(args.cole_json.read_text(encoding="utf-8")) if args.cole_json else None
        )
        result = extract_measurement(args.measurement, target_hz=args.freq, cole_summary=cole_summary)
    else:
        result = track_manifest(
            args.manifest,
            target_hz=args.freq,
            min_baselines=args.min_baselines,
            min_mdc_pairs=args.min_mdc_pairs,
        )

    text = json.dumps(result, indent=2, allow_nan=False)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
