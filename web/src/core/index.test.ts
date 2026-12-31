import { describe, expect, it } from "vitest";
import {
  DEFAULT_CONFIG,
  MUSCLE_OPTIONS,
  exportCsv,
  exportJson,
  exportFilteredJson,
  filterPoints,
  formatSiteSummary,
  loadHistory,
  normalizeSite,
  phaseAngleAtFrequency,
  saveHistory,
  simulateMeasurement,
  summarize,
  summarizeByFrequency,
  validateConfig,
  type MeasurementPoint,
} from "./index";

describe("core measurement model", () => {
  it("accepts firmware boundaries and rejects invalid values", () => {
    expect(() =>
      validateConfig({ startHz: 1, endHz: 2, points: 2, repetitions: 1 }),
    ).not.toThrow();
    expect(() =>
      validateConfig({ startHz: 1, endHz: 2, points: 100, repetitions: 10 }),
    ).not.toThrow();
    for (const config of [
      { startHz: 0, endHz: 2, points: 2, repetitions: 1 },
      { startHz: 2, endHz: 2, points: 2, repetitions: 1 },
      { startHz: 1, endHz: 2, points: 1, repetitions: 1 },
      { startHz: 1, endHz: 2, points: 101, repetitions: 1 },
      { startHz: 1, endHz: 2, points: 2.5, repetitions: 1 },
      { startHz: 1, endHz: 2, points: 2, repetitions: 0 },
      { startHz: 1, endHz: 2, points: 2, repetitions: Number.NaN },
    ])
      expect(() => validateConfig(config)).toThrow();
  });

  it("simulates deterministically in repetition-major order with signed phase", () => {
    const first = simulateMeasurement(
      { ...DEFAULT_CONFIG, points: 3, repetitions: 2 },
      "rc",
    );
    const second = simulateMeasurement(
      { ...DEFAULT_CONFIG, points: 3, repetitions: 2 },
      "rc",
    );
    expect(first.points).toEqual(second.points);
    expect(first.source).toBe("simulation");
    expect(
      first.points.map(({ repetition, index }) => [repetition, index]),
    ).toEqual([
      [0, 0],
      [0, 1],
      [0, 2],
      [1, 0],
      [1, 1],
      [1, 2],
    ]);
    expect(first.points[0].phase).toBeLessThan(0);
    expect(first.points[0].reactance).toBeLessThan(0);
  });

  it("reports validity and maximum sample CV grouped by actual frequency", () => {
    const point = (
      index: number,
      repetition: number,
      magnitude: number,
      valid = true,
    ): MeasurementPoint => ({
      frequency: 100 + index,
      magnitude,
      phase: 0,
      resistance: magnitude,
      reactance: 0,
      index,
      repetition,
      valid,
    });
    expect(
      summarize([
        point(0, 0, 10),
        point(1, 0, 20),
        point(0, 1, 12),
        point(1, 1, 20),
        point(1, 2, 999, false),
      ]),
    ).toEqual({
      validCount: 4,
      invalidCount: 1,
      maxCvPercent: (Math.sqrt(2) / 11) * 100,
    });
    expect(summarize([point(0, 0, 10)])).toEqual({
      validCount: 1,
      invalidCount: 0,
      maxCvPercent: null,
    });
  });

  it("neutralizes spreadsheet formulas in device and site identifiers without changing raw JSON or numeric phase", () => {
    const run = simulateMeasurement({ ...DEFAULT_CONFIG, points: 2, repetitions: 1 }, "rc");
    for (const serial of ["=1+1", "+1+1", "-1+1", "@SUM(1)", "  =1+1", "\t=1+1"]) {
      const record = { ...run, serial };
      expect(exportCsv(record)).toContain(`,'${serial},`);
      expect(JSON.parse(exportJson(record)).serial).toBe(serial);
    }
    const withFormulaSite = {
      ...run,
      site: { subjectCode: "=CMD", sessionId: "+pre-1", muscle: "adductors" as const },
    };
    expect(exportCsv(withFormulaSite)).toContain(",'=CMD,adductors,,,'+pre-1,");
    expect(JSON.parse(exportJson(withFormulaSite)).site.subjectCode).toBe("=CMD");
    expect(exportCsv({ ...run, serial: "board-01" })).toContain(",board-01,");
    expect(exportCsv(run)).toContain(`,${run.points[0].phase},`);
  });

  it("exports portable CSV with appended site columns and lossless JSON", () => {
    const run = simulateMeasurement(
      { startHz: 10, endHz: 100, points: 2, repetitions: 1 },
      "resistor",
    );
    expect(exportCsv(run)).toMatch(
      /^run_id,started_at,source,simulation_pattern,serial,frequency_hz,magnitude_ohm,phase_deg,resistance_ohm,reactance_ohm,repetition,index,valid,subject_code,muscle,side,electrode_spacing_mm,session_id,session_type,attempt,hours_since_exercise,site_condition\n/,
    );
    expect(exportCsv(run)).toContain(",simulation,resistor,,");
    expect(exportCsv(run).trim().split("\n")).toHaveLength(3);
    expect(JSON.parse(exportJson(run))).toEqual(run);

    const tagged = {
      ...run,
      site: {
        subjectCode: "S07",
        muscle: "biceps_femoris" as const,
        side: "right" as const,
        electrodeSpacingMm: 100,
        sessionId: "m1-48h",
        sessionType: "post_match" as const,
        attempt: 1,
        hoursSinceExercise: 48,
        siteCondition: "soreness" as const,
      },
    };
    expect(exportCsv(tagged)).toContain(",S07,biceps_femoris,right,100,m1-48h,post_match,1,48,soreness\n");
    expect(JSON.parse(exportJson(tagged)).site).toEqual(tagged.site);
  });

  it("includes adductors, biceps femoris and semitendinosus in the muscle catalog", () => {
    const ids = MUSCLE_OPTIONS.map((m) => m.id);
    expect(ids).toContain("adductors");
    expect(ids).toContain("biceps_femoris");
    expect(ids).toContain("semitendinosus");
  });

  it("normalizes and formats optional measurement site metadata", () => {
    expect(normalizeSite(undefined)).toBeUndefined();
    expect(normalizeSite({ subjectCode: "   ", attempt: 0, hoursSinceExercise: -1 })).toBeUndefined();
    const cleaned = normalizeSite({
      subjectCode: " S04 ",
      muscle: "semitendinosus",
      side: "left",
      electrodeSpacingMm: 100,
      sessionId: " pre-2 ",
      sessionType: "baseline",
      attempt: 2,
      hoursSinceExercise: 48,
      siteCondition: "contusion",
    });
    expect(cleaned).toEqual({
      subjectCode: "S04",
      muscle: "semitendinosus",
      side: "left",
      electrodeSpacingMm: 100,
      sessionId: "pre-2",
      sessionType: "baseline",
      attempt: 2,
      hoursSinceExercise: 48,
      siteCondition: "contusion",
    });
    expect(formatSiteSummary(cleaned)).toBe(
      "S04 · Semitendinoso · Izq. · 100 mm · pre-2 · Basal · #2 · 48 h · Contusión / golpe",
    );
  });

  it("estimates positive 50 kHz phase angle by exact match or log-frequency interpolation", () => {
    const rcRun = simulateMeasurement(DEFAULT_CONFIG, "rc");
    const interp = phaseAngleAtFrequency(rcRun.points, 50_000);
    expect(interp).not.toBeNull();
    expect(interp!.interpolated).toBe(true);
    // Analytical RC model at 50 kHz: Rs=100, Rp=400, C=10 nF
    const wRc = 2 * Math.PI * 50_000 * 400 * 10e-9;
    const expectedR = 100 + 400 / (1 + wRc ** 2);
    const expectedXc = (400 * wRc) / (1 + wRc ** 2);
    const expectedPha = (Math.atan2(expectedXc, expectedR) * 180) / Math.PI;
    expect(interp!.phaseAngleDeg).toBeCloseTo(expectedPha, 1);
    expect(interp!.resistance).toBeCloseTo(expectedR, 0);

    const exactPoint: MeasurementPoint = {
      frequency: 50_000,
      magnitude: 100,
      phase: -7.5,
      resistance: 100 * Math.cos((-7.5 * Math.PI) / 180),
      reactance: 100 * Math.sin((-7.5 * Math.PI) / 180),
      repetition: 0,
      index: 0,
      valid: true,
    };
    const exact = phaseAngleAtFrequency([exactPoint], 50_000);
    expect(exact).not.toBeNull();
    expect(exact!.interpolated).toBe(false);
    expect(exact!.phaseAngleDeg).toBeCloseTo(7.5, 5);

    const resistorRun = simulateMeasurement(DEFAULT_CONFIG, "resistor");
    expect(phaseAngleAtFrequency(resistorRun.points, 50_000)!.phaseAngleDeg).toBeCloseTo(0, 6);

    const lowRange = simulateMeasurement(
      { startHz: 4_000, endHz: 20_000, points: 5, repetitions: 1 },
      "rc",
    );
    expect(phaseAngleAtFrequency(lowRange.points, 50_000)).toBeNull();
  });

  it("builds one statistical row per frequency and filters raw rows", () => {
    const run = simulateMeasurement({ startHz: 10, endHz: 100, points: 2, repetitions: 3 }, "resistor");
    const rows = summarizeByFrequency(run.points);
    expect(rows).toHaveLength(2);
    expect(rows[0]).toMatchObject({ frequency: 10, count: 3, validCount: 3 });
    expect(rows[0].magnitudeSd).toBeGreaterThan(0);
    const filtered = filterPoints(run.points, { repetition: 1, minHz: 50, validity: "valid" });
    expect(filtered).toHaveLength(1);
    expect(filtered[0]).toMatchObject({ repetition: 1, index: 1 });
    expect(exportCsv(run, filtered).trim().split("\n")).toHaveLength(2);
    expect(JSON.parse(exportFilteredJson(run, filtered)).points).toEqual(filtered);
  });

  it("loads versioned history with or without site metadata and treats quota errors as recoverable", () => {
    const legacyRun = simulateMeasurement({ startHz: 10, endHz: 100, points: 2, repetitions: 1 }, "rc");
    const taggedRun = { ...legacyRun, id: "tagged-1", site: { subjectCode: "S01", muscle: "adductors" as const } };
    let stored = "";
    const storage = { getItem: () => stored || null, setItem: (_key: string, value: string) => { stored = value; } };
    expect(saveHistory(storage, [legacyRun, taggedRun])).toBe(true);
    expect(loadHistory(storage)).toEqual([legacyRun, taggedRun]);
    stored = JSON.stringify({ version: 999, runs: [legacyRun] });
    expect(loadHistory(storage)).toEqual([]);
    expect(saveHistory({ setItem: () => { throw new DOMException("full", "QuotaExceededError"); } }, [legacyRun])).toBe(false);
  });
});
