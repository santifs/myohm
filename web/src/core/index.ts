export interface SweepConfig {
  startHz: number;
  endHz: number;
  points: number;
  repetitions: number;
}

export interface MeasurementPoint {
  frequency: number;
  magnitude: number;
  phase: number;
  resistance: number;
  reactance: number;
  repetition: number;
  index: number;
  valid: boolean;
}

export type MuscleSiteId =
  | "quadriceps"
  | "vastus_lateralis"
  | "hamstrings"
  | "biceps_femoris"
  | "semitendinosus"
  | "adductors"
  | "calf"
  | "tibialis"
  | "biceps"
  | "triceps"
  | "forearm"
  | "glutes"
  | "other";

export type LimbSide = "right" | "left";
export type SessionType = "baseline" | "reposition" | "post_match" | "training" | "followup";
export type SiteCondition = "normal" | "soreness" | "contusion";

export interface MeasurementSite {
  subjectCode?: string;
  muscle?: MuscleSiteId;
  side?: LimbSide;
  electrodeSpacingMm?: number;
  sessionId?: string;
  sessionType?: SessionType;
  attempt?: number;
  hoursSinceExercise?: number;
  siteCondition?: SiteCondition;
}

export interface PhaseAngleEstimate {
  targetHz: number;
  sourceFreqHz: number;
  interpolated: boolean;
  resistance: number;
  reactance: number;
  magnitude: number;
  phaseAngleDeg: number;
}

export const ELECTRODE_SPACINGS_MM = [50, 75, 100, 150] as const;

export const MUSCLE_OPTIONS: readonly {
  id: MuscleSiteId;
  label: string;
  suggestedSpacingMm?: number;
}[] = Object.freeze([
  { id: "biceps_femoris", label: "Bíceps femoral", suggestedSpacingMm: 100 },
  { id: "semitendinosus", label: "Semitendinoso", suggestedSpacingMm: 100 },
  { id: "adductors", label: "Aductores", suggestedSpacingMm: 100 },
  { id: "quadriceps", label: "Cuádriceps", suggestedSpacingMm: 100 },
  { id: "vastus_lateralis", label: "Vasto lateral", suggestedSpacingMm: 100 },
  { id: "hamstrings", label: "Isquiotibiales", suggestedSpacingMm: 100 },
  { id: "calf", label: "Gemelo", suggestedSpacingMm: 75 },
  { id: "tibialis", label: "Tibial anterior", suggestedSpacingMm: 75 },
  { id: "glutes", label: "Glúteos", suggestedSpacingMm: 150 },
  { id: "biceps", label: "Bíceps braquial", suggestedSpacingMm: 75 },
  { id: "triceps", label: "Tríceps", suggestedSpacingMm: 75 },
  { id: "forearm", label: "Antebrazo", suggestedSpacingMm: 50 },
  { id: "other", label: "Otro" },
]);

export const SESSION_TYPE_OPTIONS: readonly { id: SessionType; label: string }[] = Object.freeze([
  { id: "baseline", label: "Basal" },
  { id: "reposition", label: "Recolocación (MDC)" },
  { id: "post_match", label: "Post-partido" },
  { id: "training", label: "Entrenamiento" },
  { id: "followup", label: "Seguimiento" },
]);

export const SITE_CONDITION_OPTIONS: readonly { id: SiteCondition; label: string }[] = Object.freeze([
  { id: "normal", label: "Normal" },
  { id: "soreness", label: "Molestia / DOMS" },
  { id: "contusion", label: "Contusión / golpe" },
]);

export interface MeasurementRun {
  id: string;
  startedAt: string;
  source: "ble" | "simulation";
  config: SweepConfig;
  points: MeasurementPoint[];
  serial?: string;
  simulationPattern?: "resistor" | "rc";
  rawChunks: number[][];
  timing?: MeasurementTiming;
  name?: string;
  notes?: string;
  site?: MeasurementSite;
}

export interface MeasurementTiming {
  configMs?: number;
  firstDataMs?: number;
  receiveMs?: number;
  totalMs: number;
}

export interface FrequencySummary {
  frequency: number;
  count: number;
  validCount: number;
  magnitude: number;
  phase: number;
  resistance: number;
  reactance: number;
  magnitudeSd: number | null;
  phaseSd: number | null;
}

export interface PointFilters {
  repetition?: number | null;
  minHz?: number | null;
  maxHz?: number | null;
  validity?: "all" | "valid" | "invalid";
}

export const HISTORY_STORAGE_KEY = "biomess.history.v1";
export const HISTORY_VERSION = 1;

export const MAX_SWEEP_FREQUENCY_HZ = 198_000;

export const DEFAULT_CONFIG: Readonly<SweepConfig> = Object.freeze({
  startHz: 4_000,
  endHz: MAX_SWEEP_FREQUENCY_HZ,
  points: 48,
  repetitions: 5,
});

export function validateConfig(config: SweepConfig): void {
  const start = Math.fround(config.startHz);
  const end = Math.fround(config.endHz);
  if (!Number.isFinite(start) || start <= 0) {
    throw new RangeError("startHz must be a positive finite number");
  }
  if (!Number.isFinite(end) || end <= start) {
    throw new RangeError("endHz must be a finite number greater than startHz");
  }
  if (
    !Number.isInteger(config.points) ||
    config.points < 2 ||
    config.points > 100
  ) {
    throw new RangeError("points must be an integer from 2 to 100");
  }
  if (
    !Number.isInteger(config.repetitions) ||
    config.repetitions < 1 ||
    config.repetitions > 10
  ) {
    throw new RangeError("repetitions must be an integer from 1 to 10");
  }
}

export function simulateMeasurement(
  config: SweepConfig,
  pattern: "resistor" | "rc",
): MeasurementRun {
  validateConfig(config);
  const points: MeasurementPoint[] = [];
  const ratio = config.endHz / config.startHz;

  for (let repetition = 0; repetition < config.repetitions; repetition += 1) {
    for (let index = 0; index < config.points; index += 1) {
      const frequency = config.startHz * ratio ** (index / (config.points - 1));
      const repetitionScale =
        1 + (repetition - (config.repetitions - 1) / 2) * 0.004;
      let resistance: number;
      let reactance: number;
      if (pattern === "resistor") {
        resistance = 1_000 * repetitionScale;
        reactance = 0;
      } else {
        const seriesResistance = 100;
        const parallelResistance = 400;
        const capacitance = 10e-9;
        const omegaRc =
          2 * Math.PI * frequency * parallelResistance * capacitance;
        resistance =
          (seriesResistance + parallelResistance / (1 + omegaRc ** 2)) *
          repetitionScale;
        reactance =
          ((-parallelResistance * omegaRc) / (1 + omegaRc ** 2)) *
          repetitionScale;
      }
      const magnitude = Math.hypot(resistance, reactance);
      const phase = (Math.atan2(reactance, resistance) * 180) / Math.PI;
      points.push({
        frequency,
        magnitude,
        phase,
        resistance,
        reactance,
        repetition,
        index,
        valid: true,
      });
    }
  }

  return {
    id: globalThis.crypto?.randomUUID?.() ?? `sim-${Date.now()}`,
    startedAt: new Date().toISOString(),
    source: "simulation",
    config: { ...config },
    points,
    simulationPattern: pattern,
    rawChunks: [],
  };
}

export function summarize(points: MeasurementPoint[]): {
  validCount: number;
  invalidCount: number;
  maxCvPercent: number | null;
} {
  const valid = points.filter(
    (point) => point.valid && Number.isFinite(point.magnitude),
  );
  const groups = new Map<number, number[]>();
  for (const point of valid) {
    const values = groups.get(point.frequency) ?? [];
    values.push(point.magnitude);
    groups.set(point.frequency, values);
  }

  let maxCvPercent: number | null = null;
  for (const values of groups.values()) {
    if (values.length < 2) continue;
    const mean = values.reduce((sum, value) => sum + value, 0) / values.length;
    if (mean === 0) continue;
    const variance =
      values.reduce((sum, value) => sum + (value - mean) ** 2, 0) /
      (values.length - 1);
    const cv = (Math.sqrt(variance) / Math.abs(mean)) * 100;
    maxCvPercent = maxCvPercent === null ? cv : Math.max(maxCvPercent, cv);
  }

  return {
    validCount: valid.length,
    invalidCount: points.length - valid.length,
    maxCvPercent,
  };
}

function mean(values: number[]): number {
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}

function sampleSd(values: number[]): number | null {
  if (values.length < 2) return null;
  const average = mean(values);
  return Math.sqrt(
    values.reduce((sum, value) => sum + (value - average) ** 2, 0) /
      (values.length - 1),
  );
}

export function summarizeByFrequency(points: MeasurementPoint[]): FrequencySummary[] {
  const groups = new Map<number, MeasurementPoint[]>();
  for (const point of points) {
    const group = groups.get(point.frequency) ?? [];
    group.push(point);
    groups.set(point.frequency, group);
  }
  return [...groups.entries()]
    .sort(([a], [b]) => a - b)
    .map(([frequency, group]) => {
      const valid = group.filter((point) =>
        point.valid && [point.magnitude, point.phase, point.resistance, point.reactance]
          .every(Number.isFinite),
      );
      const values = (key: keyof MeasurementPoint) =>
        valid.map((point) => point[key] as number);
      return {
        frequency,
        count: group.length,
        validCount: valid.length,
        magnitude: valid.length ? mean(values("magnitude")) : Number.NaN,
        phase: valid.length ? mean(values("phase")) : Number.NaN,
        resistance: valid.length ? mean(values("resistance")) : Number.NaN,
        reactance: valid.length ? mean(values("reactance")) : Number.NaN,
        magnitudeSd: sampleSd(values("magnitude")),
        phaseSd: sampleSd(values("phase")),
      };
    });
}

export function filterPoints(points: MeasurementPoint[], filters: PointFilters): MeasurementPoint[] {
  return points.filter((point) =>
    (filters.repetition == null || point.repetition === filters.repetition) &&
    (filters.minHz == null || point.frequency >= filters.minHz) &&
    (filters.maxHz == null || point.frequency <= filters.maxHz) &&
    (filters.validity === undefined || filters.validity === "all" ||
      (filters.validity === "valid" ? point.valid : !point.valid)),
  );
}

export function normalizeSite(site?: MeasurementSite | null): MeasurementSite | undefined {
  if (!site) return undefined;
  const out: MeasurementSite = {};
  const subjectCode = site.subjectCode?.trim();
  if (subjectCode) out.subjectCode = subjectCode;
  if (site.muscle) out.muscle = site.muscle;
  if (site.side) out.side = site.side;
  if (site.electrodeSpacingMm != null && Number.isFinite(site.electrodeSpacingMm) && site.electrodeSpacingMm > 0) {
    out.electrodeSpacingMm = site.electrodeSpacingMm;
  }
  const sessionId = site.sessionId?.trim();
  if (sessionId) out.sessionId = sessionId;
  if (site.sessionType) out.sessionType = site.sessionType;
  if (site.attempt != null && Number.isInteger(site.attempt) && site.attempt >= 1) {
    out.attempt = site.attempt;
  }
  if (site.hoursSinceExercise != null && Number.isFinite(site.hoursSinceExercise) && site.hoursSinceExercise >= 0) {
    out.hoursSinceExercise = site.hoursSinceExercise;
  }
  if (site.siteCondition) out.siteCondition = site.siteCondition;
  return Object.keys(out).length ? out : undefined;
}

export function formatSiteSummary(site?: MeasurementSite): string {
  if (!site) return "";
  const parts: string[] = [];
  if (site.subjectCode) parts.push(site.subjectCode);
  if (site.muscle) {
    const label = MUSCLE_OPTIONS.find((m) => m.id === site.muscle)?.label ?? site.muscle;
    parts.push(label);
  }
  if (site.side) parts.push(site.side === "right" ? "Der." : "Izq.");
  if (site.electrodeSpacingMm) parts.push(`${site.electrodeSpacingMm} mm`);
  if (site.sessionId) parts.push(site.sessionId);
  if (site.sessionType) {
    const label = SESSION_TYPE_OPTIONS.find((s) => s.id === site.sessionType)?.label ?? site.sessionType;
    parts.push(label);
  }
  if (site.attempt != null) parts.push(`#${site.attempt}`);
  if (site.hoursSinceExercise != null) parts.push(`${site.hoursSinceExercise} h`);
  if (site.siteCondition && site.siteCondition !== "normal") {
    const label = SITE_CONDITION_OPTIONS.find((c) => c.id === site.siteCondition)?.label ?? site.siteCondition;
    parts.push(label);
  }
  return parts.join(" · ");
}

function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

export function phaseAngleAtFrequency(
  points: MeasurementPoint[],
  targetHz = 50_000,
  exactRelTol = 0.005,
): PhaseAngleEstimate | null {
  if (!Number.isFinite(targetHz) || targetHz <= 0) return null;
  const groups = new Map<number, { r: number[]; x: number[] }>();
  for (const point of points) {
    if (
      !point.valid ||
      !Number.isFinite(point.frequency) ||
      point.frequency <= 0 ||
      !Number.isFinite(point.resistance) ||
      !Number.isFinite(point.reactance)
    ) {
      continue;
    }
    const bucket = groups.get(point.frequency) ?? { r: [], x: [] };
    bucket.r.push(point.resistance);
    bucket.x.push(point.reactance);
    groups.set(point.frequency, bucket);
  }
  const spectrum = [...groups.entries()]
    .sort(([a], [b]) => a - b)
    .map(([frequency, bucket]) => ({
      frequency,
      resistance: median(bucket.r),
      reactance: median(bucket.x),
    }));
  if (!spectrum.length) return null;

  const closest = spectrum.reduce((best, item) =>
    Math.abs(item.frequency - targetHz) < Math.abs(best.frequency - targetHz) ? item : best,
  );
  if (Math.abs(closest.frequency - targetHz) / targetHz <= exactRelTol) {
    const magnitude = Math.hypot(closest.resistance, closest.reactance);
    const phaseAngleDeg = (Math.atan2(-closest.reactance, closest.resistance) * 180) / Math.PI;
    return {
      targetHz,
      sourceFreqHz: closest.frequency,
      interpolated: false,
      resistance: closest.resistance,
      reactance: closest.reactance,
      magnitude,
      phaseAngleDeg,
    };
  }

  if (targetHz < spectrum[0].frequency || targetHz > spectrum[spectrum.length - 1].frequency) {
    return null;
  }

  let lo = spectrum[0];
  let hi = spectrum[spectrum.length - 1];
  for (let i = 0; i < spectrum.length - 1; i += 1) {
    if (spectrum[i].frequency <= targetHz && targetHz <= spectrum[i + 1].frequency) {
      lo = spectrum[i];
      hi = spectrum[i + 1];
      break;
    }
  }
  const logSpan = Math.log(hi.frequency) - Math.log(lo.frequency);
  if (logSpan <= 0) return null;
  const weight = (Math.log(targetHz) - Math.log(lo.frequency)) / logSpan;
  const resistance = lo.resistance + weight * (hi.resistance - lo.resistance);
  const reactance = lo.reactance + weight * (hi.reactance - lo.reactance);
  const magnitude = Math.hypot(resistance, reactance);
  const phaseAngleDeg = (Math.atan2(-reactance, resistance) * 180) / Math.PI;
  return {
    targetHz,
    sourceFreqHz: targetHz,
    interpolated: true,
    resistance,
    reactance,
    magnitude,
    phaseAngleDeg,
  };
}

function csvCell(value: string | number | boolean): string {
  // Device-provided identifiers are untrusted spreadsheet input. Preserve raw
  // identifiers in JSON while preventing formula interpretation in CSV readers.
  const raw = String(value);
  const text = typeof value === "string" && /^[\s]*[=+@-]|^[\t\r\n]/.test(raw)
    ? `'${raw}` : raw;
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function exportCsv(run: MeasurementRun, points = run.points): string {
  const site = run.site;
  const header = [
    "run_id",
    "started_at",
    "source",
    "simulation_pattern",
    "serial",
    "frequency_hz",
    "magnitude_ohm",
    "phase_deg",
    "resistance_ohm",
    "reactance_ohm",
    "repetition",
    "index",
    "valid",
    "subject_code",
    "muscle",
    "side",
    "electrode_spacing_mm",
    "session_id",
    "session_type",
    "attempt",
    "hours_since_exercise",
    "site_condition",
  ];
  const rows = points.map((point) =>
    [
      run.id,
      run.startedAt,
      run.source,
      run.simulationPattern ?? "",
      run.serial ?? "",
      point.frequency,
      point.magnitude,
      point.phase,
      point.resistance,
      point.reactance,
      point.repetition,
      point.index,
      point.valid,
      site?.subjectCode ?? "",
      site?.muscle ?? "",
      site?.side ?? "",
      site?.electrodeSpacingMm ?? "",
      site?.sessionId ?? "",
      site?.sessionType ?? "",
      site?.attempt ?? "",
      site?.hoursSinceExercise ?? "",
      site?.siteCondition ?? "",
    ]
      .map(csvCell)
      .join(","),
  );
  return `${header.join(",")}\n${rows.join("\n")}\n`;
}

export function exportJson(run: MeasurementRun): string {
  return JSON.stringify(run, null, 2);
}

export function exportFilteredJson(run: MeasurementRun, points: MeasurementPoint[]): string {
  return JSON.stringify({ ...run, points, rawChunks: [] }, null, 2);
}

interface StoredHistory { version: number; runs: MeasurementRun[] }

export function loadHistory(storage: Pick<Storage, "getItem">): MeasurementRun[] {
  try {
    const raw = storage.getItem(HISTORY_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as Partial<StoredHistory>;
    if (parsed.version !== HISTORY_VERSION || !Array.isArray(parsed.runs)) return [];
    return parsed.runs.filter((run): run is MeasurementRun =>
      Boolean(run && typeof run.id === "string" && Array.isArray(run.points) && run.config),
    );
  } catch {
    return [];
  }
}

export function saveHistory(storage: Pick<Storage, "setItem">, runs: MeasurementRun[]): boolean {
  try {
    storage.setItem(HISTORY_STORAGE_KEY, JSON.stringify({ version: HISTORY_VERSION, runs }));
    return true;
  } catch {
    return false;
  }
}
