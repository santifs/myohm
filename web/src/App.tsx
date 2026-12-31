import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowRight, Bluetooth, BookOpen, ChevronDown, Download, FlaskConical, History, MapPin, Play, SlidersHorizontal, Trash2, X } from "lucide-react";
import { BioMessClient } from "./ble";
import { DEFAULT_CONFIG, ELECTRODE_SPACINGS_MM, MAX_SWEEP_FREQUENCY_HZ, MUSCLE_OPTIONS, SESSION_TYPE_OPTIONS, SITE_CONDITION_OPTIONS, exportCsv, exportFilteredJson, exportJson, filterPoints, formatSiteSummary, loadHistory, normalizeSite, phaseAngleAtFrequency, saveHistory, simulateMeasurement, summarize, summarizeByFrequency, validateConfig } from "./core";
import type { LimbSide, MeasurementRun, MeasurementSite, MuscleSiteId, PointFilters, SessionType, SiteCondition, SweepConfig } from "./core";
import Plots from "./components/Plots";
import Guide, { RawLog } from "./components/Guide";
import Logo from "./components/Logo";

const number = (n: number) => Number.isFinite(n) ? n.toLocaleString("es-ES", { maximumFractionDigits: 3 }) : "No válido";
const khz = (hz: number) => hz >= 1000 ? `${(hz / 1000).toLocaleString("es-ES", { maximumFractionDigits: 1 })} kHz` : `${hz} Hz`;
const duration = (ms?: number) => ms == null ? "—" : ms >= 1000 ? `${(ms / 1000).toLocaleString("es-ES", { maximumFractionDigits: 1 })} s` : `${Math.round(ms)} ms`;
const PAGE_SIZE = 25;

type Mode = "none" | "ble" | "simulation";
type View = "plots" | "table" | "raw";
type PointKey = keyof MeasurementRun["points"][number];

const PRESETS: { id: string; label: string; detail: string; points: number; repetitions: number }[] = [
  { id: "quick", label: "Rápido", detail: "16 puntos × 3", points: 16, repetitions: 3 },
  { id: "standard", label: "Estándar", detail: "48 puntos × 5", points: 48, repetitions: 5 },
  { id: "fine", label: "Detallado", detail: "100 puntos × 5", points: 100, repetitions: 5 },
];

export default function App() {
  const [config, setConfig] = useState<SweepConfig>({ ...DEFAULT_CONFIG });
  const [site, setSite] = useState<MeasurementSite>({});
  const [mode, setMode] = useState<Mode>("none");
  const [device, setDevice] = useState<{ serial: string; batteryPercent: number | null; batteryMv: number | null } | null>(null);
  const [busy, setBusy] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const [error, setError] = useState("");
  const [run, setRun] = useState<MeasurementRun | null>(null);
  const [progress, setProgress] = useState<{ pct: number | null; text: string } | null>(null);
  const [pattern, setPattern] = useState<"resistor" | "rc">("rc");
  const [history, setHistory] = useState<MeasurementRun[]>(() => loadHistory(localStorage));
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [storageWarning, setStorageWarning] = useState("");
  const [view, setView] = useState<View>("plots");
  const [tableMode, setTableMode] = useState<"summary" | "raw">("summary");
  const [page, setPage] = useState(0);
  const [filters, setFilters] = useState<PointFilters>({ validity: "all" });
  const [sort, setSort] = useState<{ key: PointKey; asc: boolean }>({ key: "frequency", asc: true });
  const [siteOpen, setSiteOpen] = useState(false);
  const [advanced, setAdvanced] = useState(false);
  const [guideOpen, setGuideOpen] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [logs, setLogs] = useState<string[]>([]);
  const client = useRef<BioMessClient | null>(null);

  const log = (message: string) => setLogs((old) => [...old.slice(-49), `${new Date().toLocaleTimeString("es-ES")} · ${message}`]);
  useEffect(() => () => client.current?.disconnect(), []);

  const quality = useMemo(() => summarize(run?.points ?? []), [run]);
  const phase50 = useMemo(() => phaseAngleAtFrequency(run?.points ?? [], 50_000), [run]);
  const summary = useMemo(() => summarizeByFrequency(run?.points ?? []), [run]);
  const filtered = useMemo(() => filterPoints(run?.points ?? [], filters).sort((a, b) => (Number(a[sort.key]) - Number(b[sort.key])) * (sort.asc ? 1 : -1)), [run, filters, sort]);
  const comparedRuns = useMemo(() => selectedIds.map((id) => history.find((item) => item.id === id)).filter((item): item is MeasurementRun => Boolean(item)), [history, selectedIds]);
  const plotRuns = comparedRuns.length ? comparedRuns : run ? [run] : [];
  const supported = window.isSecureContext && "bluetooth" in navigator;
  const locked = busy || connecting;
  const maxSweepHz = mode === "simulation" ? 200_000 : MAX_SWEEP_FREQUENCY_HZ;
  const activePreset = PRESETS.find((p) => p.points === config.points && p.repetitions === config.repetitions)?.id;
  const siteSummary = formatSiteSummary(normalizeSite(site));

  function persist(next: MeasurementRun[]) {
    setHistory(next);
    setStorageWarning(saveHistory(localStorage, next) ? "" : "No hay espacio para guardar el historial. La medición sigue disponible y se puede exportar.");
  }

  async function connect() {
    setError("");
    setConnecting(true);
    const next = new BioMessClient(() => { setMode("none"); setDevice(null); log("PCB desconectada. Vuelve a conectar para medir."); });
    client.current = next;
    try {
      const info = await next.connect();
      setDevice(info);
      setMode("ble");
      log(`Conectado a ${info.serial || "Myohm"}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      next.disconnect();
    } finally {
      setConnecting(false);
    }
  }

  function disconnect() {
    client.current?.disconnect();
    client.current = null;
    setMode("none");
    setDevice(null);
    log(mode === "ble" ? "PCB desconectada." : "Modo simulado desactivado.");
  }

  function simulation() {
    client.current?.disconnect();
    client.current = null;
    setDevice(null);
    setMode("simulation");
    setError("");
    log("Modo simulado activado; sin conexión a PCB.");
  }

  async function measure() {
    setError("");
    try { validateConfig(config); } catch (e) { setError(e instanceof Error ? e.message : String(e)); setAdvanced(true); return; }
    setBusy(true);
    setProgress({ pct: null, text: "Preparando barrido…" });
    setRun(null);
    setSelectedIds([]);
    try {
      let result: MeasurementRun;
      if (mode === "simulation") {
        const start = performance.now();
        result = simulateMeasurement(config, pattern);
        result.timing = { totalMs: performance.now() - start };
      } else {
        result = await client.current!.measure(config, (_points, received, expected) => setProgress({ pct: Math.round(received / expected * 100), text: `${received} / ${expected} bytes` }));
      }
      const cleanedSite = normalizeSite(site);
      if (cleanedSite) result.site = cleanedSite;
      const siteLabel = formatSiteSummary(cleanedSite);
      result.name = siteLabel || `Medición ${new Date(result.startedAt).toLocaleString("es-ES", { dateStyle: "short", timeStyle: "short" })}`;
      result.notes = "";
      setRun(result);
      setConfig({ ...result.config });
      persist([result, ...history]);
      setPage(0);
      setView("plots");
      log(`Barrido completo: ${result.points.length} puntos · ${result.source === "ble" ? "PCB" : "simulado"}.`);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      log("Barrido fallido; no se exporta como medición completa.");
    } finally {
      setBusy(false);
      setProgress(null);
    }
  }

  function download(kind: "csv" | "json", filteredOnly = false) {
    if (!run) return;
    const content = kind === "csv" ? exportCsv(run, filteredOnly ? filtered : run.points) : filteredOnly ? exportFilteredJson(run, filtered) : exportJson(run);
    const url = URL.createObjectURL(new Blob([content], { type: kind === "csv" ? "text/csv;charset=utf-8" : "application/json" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = `myohm-${filteredOnly ? "filtrado" : "completo"}-${run.startedAt.replace(/[:.]/g, "-")}.${kind}`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function sortBy(key: PointKey) { setSort((old) => ({ key, asc: old.key === key ? !old.asc : true })); setPage(0); }
  function openRun(item: MeasurementRun) { setRun(item); setSelectedIds([]); setConfig(item.config); setView("plots"); setHistoryOpen(false); }
  function toggleCompare(id: string) { setSelectedIds((ids) => ids.includes(id) ? ids.filter((x) => x !== id) : ids.length < 2 ? [...ids, id] : [ids[1], id]); }
  function remove(id: string) { persist(history.filter((r) => r.id !== id)); setSelectedIds((ids) => ids.filter((x) => x !== id)); if (run?.id === id) setRun(null); }

  const fields: [keyof SweepConfig, string, number, number][] = [["startHz", "Desde (Hz)", 0, maxSweepHz], ["endHz", "Hasta (Hz)", 0, maxSweepHz], ["points", "Puntos", 2, 100], ["repetitions", "Repeticiones", 1, 10]];
  const belowStandardRange = config.startHz > 0 && config.startHz < DEFAULT_CONFIG.startHz;
  const statusText = mode === "ble" ? (device?.serial || "Myohm conectado") : mode === "simulation" ? "Simulación" : connecting ? "Conectando…" : "Sin conectar";
  const battery = device && device.batteryMv ? `${device.batteryPercent}% batería` : null;

  return <>
    <header className="topbar">
      <a className="brand" href="./"><Logo width={96} /><span className="brand-tag">Lab</span></a>
      <div className="topbar-actions">
        <button className={`status-pill ${mode}`} onClick={() => mode === "none" ? (supported ? void connect() : simulation()) : undefined} disabled={locked || mode !== "none"} aria-live="polite">
          <span className="dot" />{statusText}{battery && <small>{battery}</small>}
        </button>
        <button className="icon-btn" onClick={() => setHistoryOpen(true)} aria-label="Historial"><History size={18} />{history.length > 0 && <span className="badge">{history.length}</span>}</button>
        <button className="icon-btn" onClick={() => setGuideOpen(true)} aria-label="Guía de práctica"><BookOpen size={18} /></button>
      </div>
    </header>

    <main>
      {error && <div className="banner error" role="alert"><span>{error}</span><button className="icon-btn ghost" onClick={() => setError("")} aria-label="Cerrar aviso"><X size={16} /></button></div>}

      {mode === "none" && !run && !comparedRuns.length ? (
        <section className="welcome">
          <p className="eyebrow">Laboratorio de bioimpedancia</p>
          <h1>¿Cómo quieres medir hoy?</h1>
          <p className="lead">Mide un espectro de impedancia con tu placa Myohm o practica primero con un circuito simulado. Todo se queda en tu navegador.</p>
          <div className="choices">
            <button className="choice dark" onClick={connect} disabled={locked || !supported}>
              <span className="choice-icon"><Bluetooth size={24} /></span>
              <span className="choice-title">{connecting ? "Buscando placa…" : "Conectar Myohm"}</span>
              <span className="choice-sub">{supported ? "Enciende la placa y emparéjala por Bluetooth." : "Necesitas Chrome o Edge con Web Bluetooth (HTTPS o localhost)."}</span>
              <span className="choice-arrow"><ArrowRight size={18} /></span>
            </button>
            <button className="choice" onClick={simulation} disabled={locked}>
              <span className="choice-icon"><FlaskConical size={24} /></span>
              <span className="choice-title">Probar simulación</span>
              <span className="choice-sub">Una resistencia o un circuito RC virtual, sin hardware.</span>
              <span className="choice-arrow"><ArrowRight size={18} /></span>
            </button>
          </div>
          <ol className="steps">
            <li><span>1</span>Conecta o simula</li>
            <li><span>2</span>Elige el barrido</li>
            <li><span>3</span>Mide y exporta</li>
          </ol>
          {history.length > 0 && <button className="link-btn" onClick={() => setHistoryOpen(true)}><History size={16} />Ver {history.length} {history.length === 1 ? "medición guardada" : "mediciones guardadas"}</button>}
        </section>
      ) : (
        <div className="workspace">
          <aside className="setup">
            {mode === "none" ? <div className="card device">
              <div className="device-icon none"><Bluetooth size={22} /></div>
              <div className="device-text"><span className="label">Instrumento</span><strong>Sin conectar</strong></div>
              <div className="device-buttons">
                {supported && <button className="text-btn" onClick={connect} disabled={locked}>Conectar</button>}
                <button className="text-btn" onClick={simulation} disabled={locked}>Simular</button>
              </div>
            </div> : <div className="card device">
              <div className={`device-icon ${mode}`}>{mode === "ble" ? <Bluetooth size={22} /> : <FlaskConical size={22} />}</div>
              <div className="device-text">
                <span className="label">{mode === "ble" ? "Placa conectada" : "Instrumento simulado"}</span>
                <strong>{mode === "ble" ? (device?.serial || "Myohm") : "Sin hardware"}</strong>
                {mode === "ble" && <small>{battery ?? "Batería no disponible"}</small>}
              </div>
              <button className="text-btn" onClick={disconnect} disabled={locked}>{mode === "ble" ? "Desconectar" : "Salir"}</button>
            </div>}

            <form className="card" onSubmit={(e) => { e.preventDefault(); void measure(); }}>
              <h2>Barrido</h2>
              <p className="muted small">{khz(config.startHz || 0)} – {khz(config.endHz || 0)} · {config.points * config.repetitions || 0} puntos en total</p>
              <fieldset disabled={locked}>
                {mode === "simulation" && <>
                  <span className="section-label">Circuito de prueba</span>
                  <div className="segmented">
                    {(["rc", "resistor"] as const).map((value) => <button type="button" key={value} className={pattern === value ? "on" : ""} onClick={() => setPattern(value)}>{value === "resistor" ? "Resistencia 1 kΩ" : "Circuito RC"}</button>)}
                  </div>
                </>}
                <span className="section-label">Resolución</span>
                <div className="presets">
                  {PRESETS.map((p) => <button type="button" key={p.id} className={activePreset === p.id ? "on" : ""} onClick={() => setConfig((c) => ({ ...c, points: p.points, repetitions: p.repetitions }))}><strong>{p.label}</strong><small>{p.detail}</small></button>)}
                </div>
                <button type="button" className={`disclosure ${siteOpen ? "open" : ""}`} onClick={() => setSiteOpen(!siteOpen)} aria-expanded={siteOpen}><MapPin size={16} />Sitio de medición{siteSummary && <small className="disclosure-hint">{siteSummary}</small>}<ChevronDown size={16} /></button>
                {siteOpen && <div className="fields">
                  <label>Código sujeto<input type="text" placeholder="S01" value={site.subjectCode ?? ""} onChange={(e) => setSite((s) => ({ ...s, subjectCode: e.target.value }))} /></label>
                  <label>Músculo<select value={site.muscle ?? ""} onChange={(e) => {
                    const value = (e.target.value || undefined) as MuscleSiteId | undefined;
                    const suggested = MUSCLE_OPTIONS.find((m) => m.id === value)?.suggestedSpacingMm;
                    setSite((s) => ({ ...s, muscle: value, electrodeSpacingMm: s.electrodeSpacingMm ?? suggested }));
                  }}><option value="">Sin especificar</option>{MUSCLE_OPTIONS.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}</select></label>
                  <label>Lado<select value={site.side ?? ""} onChange={(e) => setSite((s) => ({ ...s, side: (e.target.value || undefined) as LimbSide | undefined }))}><option value="">—</option><option value="right">Derecha</option><option value="left">Izquierda</option></select></label>
                  <label>Separación (mm)<select value={site.electrodeSpacingMm ?? ""} onChange={(e) => setSite((s) => ({ ...s, electrodeSpacingMm: e.target.value ? Number(e.target.value) : undefined }))}><option value="">—</option>{ELECTRODE_SPACINGS_MM.map((mm) => <option key={mm} value={mm}>{mm} mm</option>)}</select></label>
                  <label>Sesión<input type="text" placeholder="pre-1" value={site.sessionId ?? ""} onChange={(e) => setSite((s) => ({ ...s, sessionId: e.target.value }))} /></label>
                  <label>Tipo<select value={site.sessionType ?? ""} onChange={(e) => setSite((s) => ({ ...s, sessionType: (e.target.value || undefined) as SessionType | undefined }))}><option value="">—</option>{SESSION_TYPE_OPTIONS.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}</select></label>
                  <label>Intento<input type="number" min={1} max={10} step={1} placeholder="1" value={site.attempt ?? ""} onChange={(e) => setSite((s) => ({ ...s, attempt: e.target.value === "" ? undefined : e.target.valueAsNumber }))} /></label>
                  <label>Horas post-ej.<input type="number" min={0} step="any" placeholder="48" value={site.hoursSinceExercise ?? ""} onChange={(e) => setSite((s) => ({ ...s, hoursSinceExercise: e.target.value === "" ? undefined : e.target.valueAsNumber }))} /></label>
                  <label className="span-2">Estado del sitio<select value={site.siteCondition ?? ""} onChange={(e) => setSite((s) => ({ ...s, siteCondition: (e.target.value || undefined) as SiteCondition | undefined }))}><option value="">—</option>{SITE_CONDITION_OPTIONS.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}</select></label>
                </div>}
                <button type="button" className={`disclosure ${advanced ? "open" : ""}`} onClick={() => setAdvanced(!advanced)} aria-expanded={advanced}><SlidersHorizontal size={16} />Ajustes avanzados<ChevronDown size={16} /></button>
                {advanced && <div className="fields">
                  {fields.map(([key, label, min, max]) => <label key={key}>{label}<input type="number" required min={min} max={max} step={min === 0 ? "any" : 1} value={Number.isNaN(config[key]) ? "" : config[key]} onChange={(e) => setConfig((c) => ({ ...c, [key]: e.target.valueAsNumber }))} /></label>)}
                </div>}
              </fieldset>
              {belowStandardRange && <p className="banner warn" role="status">Por debajo de 4 kHz puede haber más ruido y error de medida.</p>}
              {busy && progress ? (
                <div className="progress" role="status">
                  <div className="bar"><span style={{ width: progress.pct == null ? "35%" : `${progress.pct}%` }} className={progress.pct == null ? "indeterminate" : ""} /></div>
                  <span>{progress.pct != null && <strong>{progress.pct} % · </strong>}{progress.text}</span>
                </div>
              ) : (
                <button type="submit" className="primary big" disabled={locked || mode === "none"}><Play size={18} />Medir</button>
              )}
              <p className="muted small center">Mantén esta pestaña visible mientras mide.</p>
            </form>
          </aside>

          <section className="results">
            {!run && !comparedRuns.length ? (
              <div className="card empty">
                <div className="empty-art"><Logo width={120} /></div>
                <h2>{busy ? "Midiendo…" : "Listo para medir"}</h2>
                <p className="muted">{busy ? "Los resultados aparecerán al terminar el barrido." : <>Pulsa <strong>Medir</strong> y verás aquí el módulo, la fase y el diagrama de Nyquist.</>}</p>
              </div>
            ) : <>
              <div className="results-head">
                <div>
                  {run && <span className={`tag ${run.source}`}>{run.source === "simulation" ? "Simulado" : "Medición real"}</span>}
                  {comparedRuns.length > 0 && <span className="tag compare">Comparando {comparedRuns.length}</span>}
                  <h1>{comparedRuns.length > 1 ? "Comparación" : (run?.name ?? comparedRuns[0]?.name)}</h1>
                  {run && <p className="muted small">{khz(run.config.startHz)} – {khz(run.config.endHz)} · {run.config.points} puntos × {run.config.repetitions} repeticiones{run.site ? ` · ${formatSiteSummary(run.site)}` : ""}</p>}
                </div>
                {run && <div className="export">
                  <button onClick={() => download("csv")} disabled={busy}><Download size={16} />CSV</button>
                  <button onClick={() => download("json")} disabled={busy}><Download size={16} />JSON</button>
                </div>}
              </div>

              {run && <div className="kpis">
                <div className="kpi"><span>Ángulo de fase (50 kHz)</span><strong>{phase50 === null ? "—" : `${number(phase50.phaseAngleDeg)}°`}</strong><small>{phase50 === null ? "Fuera del rango barrido" : `${phase50.interpolated ? "Interpolado" : "Exacto"} · R ${number(phase50.resistance)} Ω`}</small></div>
                <div className="kpi"><span>Repetibilidad</span><strong>{quality.maxCvPercent === null ? "—" : `${number(quality.maxCvPercent)} %`}</strong><small>CV máximo de |Z|</small></div>
                <div className={`kpi ${quality.invalidCount ? "warn" : "ok"}`}><span>Puntos válidos</span><strong>{quality.validCount}<em>/{run.points.length}</em></strong><small>{quality.invalidCount ? `${quality.invalidCount} descartados` : "Todos correctos"}</small></div>
                <div className="kpi"><span>Duración</span><strong>{duration(run.timing?.totalMs)}</strong><small>{run.timing?.firstDataMs != null ? `1er dato ${duration(run.timing.firstDataMs)}` : "Barrido completo"}</small></div>
              </div>}

              <div className="segmented tabs" role="tablist">
                {([["plots", "Gráficas"], ["table", "Tabla"], ["raw", "Datos BLE"]] as const).map(([id, label]) => <button key={id} role="tab" aria-selected={view === id} className={view === id ? "on" : ""} onClick={() => setView(id)}>{label}</button>)}
              </div>

              {view === "plots" && <Plots runs={plotRuns} />}

              {view === "table" && run && <div className="card table-card">
                <div className="table-toolbar">
                  <div className="segmented small">
                    <button className={tableMode === "summary" ? "on" : ""} onClick={() => setTableMode("summary")}>Por frecuencia ({summary.length})</button>
                    <button className={tableMode === "raw" ? "on" : ""} onClick={() => setTableMode("raw")}>Crudos ({run.points.length})</button>
                  </div>
                  {tableMode === "raw" && <div className="filters">
                    <label>Rep.<select value={filters.repetition ?? ""} onChange={(e) => { setFilters({ ...filters, repetition: e.target.value === "" ? null : Number(e.target.value) }); setPage(0); }}><option value="">Todas</option>{Array.from({ length: run.config.repetitions }, (_, i) => <option key={i} value={i}>{i + 1}</option>)}</select></label>
                    <label>Hz mín.<input type="number" value={filters.minHz ?? ""} onChange={(e) => { setFilters({ ...filters, minHz: e.target.value ? Number(e.target.value) : null }); setPage(0); }} /></label>
                    <label>Hz máx.<input type="number" value={filters.maxHz ?? ""} onChange={(e) => { setFilters({ ...filters, maxHz: e.target.value ? Number(e.target.value) : null }); setPage(0); }} /></label>
                    <label>Validez<select value={filters.validity} onChange={(e) => { setFilters({ ...filters, validity: e.target.value as PointFilters["validity"] }); setPage(0); }}><option value="all">Todos</option><option value="valid">Válidos</option><option value="invalid">No válidos</option></select></label>
                    <button onClick={() => download("csv", true)}><Download size={14} />Filtrados CSV</button>
                    <button onClick={() => download("json", true)}><Download size={14} />JSON</button>
                  </div>}
                </div>
                <div className="table-scroll"><table>
                  <thead><tr>
                    {tableMode === "raw" && <th><button onClick={() => sortBy("repetition")}>Rep.</button></th>}
                    <th>{tableMode === "raw" ? <button onClick={() => sortBy("frequency")}>Hz</button> : "Hz"}</th>
                    <th>|Z| (Ω)</th><th>Fase (°)</th><th>R (Ω)</th><th>X (Ω)</th>
                    {tableMode === "summary" && <><th>σ |Z|</th><th>σ fase</th><th>Válidos</th></>}
                  </tr></thead>
                  <tbody>
                    {tableMode === "summary"
                      ? summary.map((p) => <tr key={p.frequency}><td>{number(p.frequency)}</td><td>{number(p.magnitude)}</td><td>{number(p.phase)}</td><td>{number(p.resistance)}</td><td>{number(p.reactance)}</td><td>{p.magnitudeSd == null ? "—" : number(p.magnitudeSd)}</td><td>{p.phaseSd == null ? "—" : number(p.phaseSd)}</td><td>{p.validCount}/{p.count}</td></tr>)
                      : filtered.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE).map((p, i) => <tr key={`${p.repetition}-${p.index}-${i}`} className={!p.valid ? "invalid" : ""}><td>{p.repetition + 1}</td><td>{number(p.frequency)}</td><td>{number(p.magnitude)}</td><td>{number(p.phase)}</td><td>{number(p.resistance)}</td><td>{number(p.reactance)}</td></tr>)}
                    {!(tableMode === "summary" ? summary.length : filtered.length) && <tr><td colSpan={9} className="table-empty">No hay datos para mostrar.</td></tr>}
                  </tbody>
                </table></div>
                {tableMode === "raw" && filtered.length > PAGE_SIZE && <div className="pagination">
                  <button disabled={page === 0} onClick={() => setPage(page - 1)}>Anterior</button>
                  <span>{page + 1} / {Math.ceil(filtered.length / PAGE_SIZE)} · {filtered.length} filas</span>
                  <button disabled={(page + 1) * PAGE_SIZE >= filtered.length} onClick={() => setPage(page + 1)}>Siguiente</button>
                </div>}
              </div>}
              {view === "table" && !run && <div className="card"><p className="muted">Abre una medición para ver su tabla.</p></div>}

              {view === "raw" && <RawLog run={run} logs={logs} />}
            </>}
          </section>
        </div>
      )}
    </main>

    <footer className="footer"><a href="/">Santiago Lab</a><span>·</span><a href="https://santiagofs.com" target="_blank" rel="noreferrer">santiagofs.com</a></footer>

    {historyOpen && <Sheet title="Historial" onClose={() => setHistoryOpen(false)}>
      {storageWarning && <p className="banner warn">{storageWarning}</p>}
      {history.length === 0 ? <p className="muted">Las mediciones aparecerán aquí. Se guardan solo en este navegador.</p> : <>
        <p className="muted small">Marca dos mediciones para superponerlas en las gráficas.</p>
        <div className="history-list">
          {history.map((item) => <div className={`history-item ${run?.id === item.id ? "current" : ""}`} key={item.id}>
            <label className="check"><input type="checkbox" checked={selectedIds.includes(item.id)} onChange={() => toggleCompare(item.id)} aria-label="Comparar" /></label>
            <div className="history-body">
              <input className="name" aria-label="Nombre de la sesión" value={item.name ?? ""} onChange={(e) => persist(history.map((r) => r.id === item.id ? { ...r, name: e.target.value } : r))} />
              <small>{item.source === "simulation" ? "Simulado" : "Placa"} · {khz(item.config.startHz)}–{khz(item.config.endHz)} · {item.points.length} puntos</small>
              <textarea aria-label="Notas de la sesión" placeholder="Añadir nota…" rows={1} value={item.notes ?? ""} onChange={(e) => persist(history.map((r) => r.id === item.id ? { ...r, notes: e.target.value } : r))} />
            </div>
            <div className="history-actions">
              <button className="text-btn" onClick={() => openRun(item)}>Abrir</button>
              <button className="icon-btn ghost" aria-label="Borrar sesión" onClick={() => remove(item.id)}><Trash2 size={16} /></button>
            </div>
          </div>)}
        </div>
        {selectedIds.length > 0 && <button className="primary big" onClick={() => { setView("plots"); setHistoryOpen(false); }}>Ver comparación ({selectedIds.length})</button>}
      </>}
    </Sheet>}

    {guideOpen && <Sheet title="Guía de práctica" onClose={() => setGuideOpen(false)}><Guide /></Sheet>}
  </>;
}

function Sheet({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);
  return <div className="sheet-backdrop" onClick={onClose}>
    <div className="sheet" role="dialog" aria-modal="true" aria-label={title} onClick={(e) => e.stopPropagation()}>
      <div className="sheet-head"><h2>{title}</h2><button className="icon-btn" onClick={onClose} aria-label="Cerrar"><X size={18} /></button></div>
      <div className="sheet-body">{children}</div>
    </div>
  </div>;
}
