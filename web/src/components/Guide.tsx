import type { MeasurementRun } from "../core";

const STEPS: [string, string][] = [
  ["Prepara el patrón", "Empieza por una resistencia conocida y después un circuito RC. Anota el valor nominal, la tolerancia y el montaje."],
  ["Conecta", "Enciende Myohm y cierra la conexión de la app móvil. Usa Chrome en Mac o Chrome/Edge en Windows, con Bluetooth activo. Comprueba serie y batería."],
  ["Configura y mide", "El preset Estándar (4–198 kHz, 48 puntos, 5 repeticiones) es un buen punto de partida. Mantén la pestaña visible. La placa determina los parámetros efectivos."],
  ["Interpreta", "Z = R + jX, R = |Z| cos(φ), X = |Z| sin(φ). La fase se recibe en grados. Nyquist representa −X: una carga capacitiva aparece arriba."],
  ["Compara", "Repite cambiando longitud o disposición de cables. Compara módulo, fase y dispersión con el patrón. Una buena repetibilidad no demuestra exactitud."],
  ["Documenta", "Exporta CSV para cálculos y JSON para conservar configuración y fragmentos crudos. El historial se guarda solo en este navegador."],
];

export default function Guide() {
  return <div className="guide">
    <ol className="guide-steps">
      {STEPS.map(([title, text], i) => <li key={title}><span className="num">{i + 1}</span><div><strong>{title}</strong><p>{text}</p></div></li>)}
    </ol>
    <div className="note">
      <strong>Sobre la simulación</strong>
      <p>Usa una resistencia de 1 kΩ o un circuito Rs + (Rp ∥ C), con Rs = 100 Ω, Rp = 400 Ω y C = 10 nF, con variación determinista entre repeticiones. No es una calibración de la PCB.</p>
    </div>
    <div className="note">
      <strong>Repetibilidad</strong>
      <p>Es el CV muestral de |Z| entre repeticiones para cada frecuencia; se muestra el máximo. Con una sola repetición no se puede estimar.</p>
    </div>
  </div>;
}

export function RawLog({ run, logs }: { run: MeasurementRun | null; logs: string[] }) {
  return <div className="card raw">
    <p className="muted small">Cada punto contiene 12 bytes: frecuencia, módulo y fase como float32 little-endian. Los fragmentos BLE se concatenan antes de interpretar los puntos.</p>
    <span className="section-label">Registro de conexión</span>
    <pre>{logs.length ? logs.join("\n") : "Todavía no hay eventos de conexión."}</pre>
    {run && <>
      <span className="section-label">Primeros fragmentos</span>
      <p className="muted small">{run.source === "simulation" ? "Simulación: no se han recibido notificaciones reales." : `${run.rawChunks.length} fragmentos recibidos.`} El JSON incluye los bytes originales.</p>
      <pre className="bytes">{run.rawChunks.slice(0, 8).map((c, i) => `${i + 1}: ${c.map((b) => b.toString(16).padStart(2, "0")).join(" ")}`).join("\n") || "—"}</pre>
    </>}
  </div>;
}
