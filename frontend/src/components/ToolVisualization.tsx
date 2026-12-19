"use client";

import type { ReactElement, ReactNode } from "react";

export type VizSeries = {
  name: string;
  points: Array<{ x: number | string; y: number }>;
  color?: string;
  dashed?: boolean;
};

export type VizSpec =
  | { type: "line_chart"; title?: string; x_label?: string; y_label?: string; series: VizSeries[] }
  | { type: "bar_chart"; title?: string; x_label?: string; y_label?: string; series: VizSeries[] }
  | { type: "scatter_plot"; title?: string; x_label?: string; y_label?: string; series: VizSeries[] }
  | {
      type: "vector_diagram";
      title?: string;
      vectors: Array<{
        label: string;
        fx: number;
        fy: number;
        color?: string;
      }>;
      origin: [number, number];
    }
  | {
      type: "beam_diagram";
      title?: string;
      length: number;
      supports: Array<{ type: string; x: number; reaction: number }>;
      loads: Array<{ x: number; force: number; downward: boolean }>;
      shear: Array<{ x: number; v: number }>;
      moment: Array<{ x: number; m: number }>;
    }
  | {
      type: "circuit_diagram";
      mode: "series" | "parallel";
      source_voltage: number;
      resistors: Array<{ value: number; voltage_drop: number; current: number }>;
      total_resistance: number;
      total_current: number;
    }
  | {
      type: "truss_diagram";
      joints: Record<string, [number, number]>;
      members: Array<{ label: string; force: number; tension: boolean }>;
      reactions: Record<string, [number, number]>;
      load: { joint: string; force: [number, number] };
    }
  | {
      type: "free_body_diagram";
      forces: Array<{ label: string; fx: number; fy: number; x: number; y: number }>;
      resultant: { fx: number; fy: number; magnitude: number; direction_deg: number };
      origin: [number, number];
    }
  | {
      type: "dependency_tree";
      tokens: string[];
      edges: Array<{ dependent: string; head: string; relation: string }>;
    }
  | {
      type: "syntax_tree";
      tree: { label: string; children?: { label: string; children?: ReactNode[]; leaf?: string }[]; leaf?: string };
    }
  | {
      type: "timeline";
      segments: Array<{ start: number; end: number; label: string }>;
    }
  | {
      type: "waveform_spectrogram";
      waveform: Array<{ t: number; a: number }>;
      spectrum: Array<{ f: number; a: number }>;
      formants: number[];
      pitch_hz: number;
    }
  | {
      type: "articulation_diagram";
      segment: string;
      place: string;
      manner: string;
      voicing: string;
    }
  | {
      type: "vowel_diagram";
      segment: string;
      height: string;
      backness: string;
      rounded: string;
    };

const WIDTH = 420;
const HEIGHT = 220;
const MARGIN = 40;

function scale(
  values: number[],
  outMin: number,
  outMax: number
): (v: number) => number {
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  return (v) => outMin + ((v - min) / range) * (outMax - outMin);
}

export function ToolVisualization({ spec }: { spec: VizSpec }): ReactElement | null {
  switch (spec.type) {
    case "line_chart":
      return <LineChart spec={spec} />;
    case "bar_chart":
      return <BarChart spec={spec} />;
    case "scatter_plot":
      return <ScatterPlot spec={spec} />;
    case "vector_diagram":
      return <VectorDiagram spec={spec} />;
    case "beam_diagram":
      return <BeamDiagram spec={spec} />;
    case "circuit_diagram":
      return <CircuitDiagram spec={spec} />;
    case "truss_diagram":
      return <TrussDiagram spec={spec} />;
    case "free_body_diagram":
      return <FreeBodyDiagram spec={spec} />;
    case "dependency_tree":
      return <DependencyTree spec={spec} />;
    case "syntax_tree":
      return <SyntaxTree spec={spec} />;
    case "timeline":
      return <Timeline spec={spec} />;
    case "waveform_spectrogram":
      return <WaveformSpectrogram spec={spec} />;
    case "articulation_diagram":
      return <ArticulationDiagram spec={spec} />;
    case "vowel_diagram":
      return <VowelDiagram spec={spec} />;
    default:
      return null;
  }
}

function LineChart({ spec }: { spec: Extract<VizSpec, { type: "line_chart" }> }) {
  const allX = spec.series.flatMap((s) =>
    s.points.map((p) => (typeof p.x === "number" ? p.x : 0))
  );
  const allY = spec.series.flatMap((s) => s.points.map((p) => p.y));
  const sx = scale(allX, MARGIN, WIDTH - MARGIN);
  const sy = scale(allY, HEIGHT - MARGIN, MARGIN);

  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      {spec.title && <h4 className="text-xs font-semibold text-ink mb-2">{spec.title}</h4>}
      <svg width={WIDTH} height={HEIGHT} className="max-w-full h-auto" role="img" aria-label={spec.title || "Line chart"}>
        <line x1={MARGIN} y1={HEIGHT - MARGIN} x2={WIDTH - MARGIN} y2={HEIGHT - MARGIN} stroke="var(--color-muted-secondary)" strokeWidth={1} />
        <line x1={MARGIN} y1={HEIGHT - MARGIN} x2={MARGIN} y2={MARGIN} stroke="var(--color-muted-secondary)" strokeWidth={1} />
        {spec.series.map((series, si) => {
          const color = series.color || `hsl(${(si * 60) % 360}, 70%, 50%)`;
          const path = series.points
            .map((p, i) => {
              const x = sx(typeof p.x === "number" ? p.x : i);
              const y = sy(p.y);
              return `${i === 0 ? "M" : "L"}${x},${y}`;
            })
            .join(" ");
          return (
            <path
              key={si}
              d={path}
              fill="none"
              stroke={color}
              strokeWidth={2}
              strokeDasharray={series.dashed ? "4,4" : undefined}
            />
          );
        })}
      </svg>
    </div>
  );
}

function BarChart({ spec }: { spec: Extract<VizSpec, { type: "bar_chart" }> }) {
  const allY = spec.series.flatMap((s) => s.points.map((p) => p.y));
  const sy = scale(allY, HEIGHT - MARGIN, MARGIN + 20);

  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      {spec.title && <h4 className="text-xs font-semibold text-ink mb-2">{spec.title}</h4>}
      <svg width={WIDTH} height={HEIGHT} className="max-w-full h-auto" role="img" aria-label={spec.title || "Bar chart"}>
        <line x1={MARGIN} y1={HEIGHT - MARGIN} x2={WIDTH - MARGIN} y2={HEIGHT - MARGIN} stroke="var(--color-muted-secondary)" strokeWidth={1} />
        <line x1={MARGIN} y1={HEIGHT - MARGIN} x2={MARGIN} y2={MARGIN} stroke="var(--color-muted-secondary)" strokeWidth={1} />
        {spec.series[0]?.points.map((p, i) => {
          const x = MARGIN + (i + 0.5) * ((WIDTH - 2 * MARGIN) / Math.max(spec.series[0]!.points.length, 1));
          const barW = ((WIDTH - 2 * MARGIN) / Math.max(spec.series[0]!.points.length, 1)) * 0.6;
          const y = sy(p.y);
          return (
            <rect
              key={i}
              x={x - barW / 2}
              y={y}
              width={barW}
              height={HEIGHT - MARGIN - y}
              fill={spec.series[0]?.color || "var(--color-blue)"}
            />
          );
        })}
      </svg>
    </div>
  );
}

function ScatterPlot({ spec }: { spec: Extract<VizSpec, { type: "scatter_plot" }> }) {
  const allX = spec.series.flatMap((s) => s.points.map((p) => Number(p.x)));
  const allY = spec.series.flatMap((s) => s.points.map((p) => p.y));
  const sx = scale(allX, MARGIN, WIDTH - MARGIN);
  const sy = scale(allY, HEIGHT - MARGIN, MARGIN);

  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      {spec.title && <h4 className="text-xs font-semibold text-ink mb-2">{spec.title}</h4>}
      <svg width={WIDTH} height={HEIGHT} className="max-w-full h-auto" role="img" aria-label={spec.title || "Scatter plot"}>
        <line x1={MARGIN} y1={HEIGHT - MARGIN} x2={WIDTH - MARGIN} y2={HEIGHT - MARGIN} stroke="var(--color-muted-secondary)" strokeWidth={1} />
        <line x1={MARGIN} y1={HEIGHT - MARGIN} x2={MARGIN} y2={MARGIN} stroke="var(--color-muted-secondary)" strokeWidth={1} />
        {spec.series.map((series, si) => {
          const color = series.color || `hsl(${(si * 60) % 360}, 70%, 50%)`;
          return series.points.map((p, i) => (
            <circle
              key={`${si}-${i}`}
              cx={sx(Number(p.x))}
              cy={sy(p.y)}
              r={3}
              fill={color}
            />
          ));
        })}
      </svg>
    </div>
  );
}

function VectorDiagram({ spec }: { spec: Extract<VizSpec, { type: "vector_diagram" }> }) {
  const { origin, vectors } = spec;
  const [ox, oy] = origin;
  const allFx = vectors.map((v) => v.fx);
  const allFy = vectors.map((v) => v.fy);
  const maxF = Math.max(...allFx.map(Math.abs), ...allFy.map(Math.abs), 1);
  const scaleF = Math.min(WIDTH, HEIGHT) / 2 / maxF * 0.6;

  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      {spec.title && <h4 className="text-xs font-semibold text-ink mb-2">{spec.title}</h4>}
      <svg width={WIDTH} height={HEIGHT} className="max-w-full h-auto" role="img" aria-label={spec.title || "Vector diagram"}>
        <line x1={ox} y1={0} x2={ox} y2={HEIGHT} stroke="var(--color-border)" strokeWidth={1} />
        <line x1={0} y1={oy} x2={WIDTH} y2={oy} stroke="var(--color-border)" strokeWidth={1} />
        {vectors.map((v, i) => {
          const color = v.color || `hsl(${(i * 80) % 360}, 70%, 50%)`;
          const endX = ox + v.fx * scaleF;
          const endY = oy - v.fy * scaleF;
          return (
            <g key={i}>
              <line x1={ox} y1={oy} x2={endX} y2={endY} stroke={color} strokeWidth={2} markerEnd="url(#arrow)" />
              <text x={endX} y={endY - 8} fontSize="10" fill={color} textAnchor="middle">{v.label}</text>
            </g>
          );
        })}
        <defs>
          <marker id="arrow" markerWidth="10" markerHeight="7" refX="0" refY="3.5" orient="auto">
            <polygon points="0 0, 10 3.5, 0 7" fill="currentColor" />
          </marker>
        </defs>
      </svg>
    </div>
  );
}

function BeamDiagram({ spec }: { spec: Extract<VizSpec, { type: "beam_diagram" }> }) {
  const { length, supports, loads } = spec;
  const scaleX = (WIDTH - 2 * MARGIN) / length;

  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      {spec.title && <h4 className="text-xs font-semibold text-ink mb-2">{spec.title}</h4>}
      <svg width={WIDTH} height={HEIGHT} className="max-w-full h-auto" role="img" aria-label={spec.title || "Beam diagram"}>
        {/* Beam */}
        <line x1={MARGIN} y1={HEIGHT / 2} x2={WIDTH - MARGIN} y2={HEIGHT / 2} stroke="var(--color-ink)" strokeWidth={4} />
        {/* Supports */}
        {supports.map((s, i) => (
          <g key={i}>
            <line
              x1={MARGIN + s.x * scaleX}
              y1={HEIGHT / 2}
              x2={MARGIN + s.x * scaleX}
              y2={HEIGHT / 2 + 20}
              stroke="var(--color-ink)"
              strokeWidth={2}
            />
            <line
              x1={MARGIN + s.x * scaleX - 6}
              y1={HEIGHT / 2 + 20}
              x2={MARGIN + s.x * scaleX + 6}
              y2={HEIGHT / 2 + 20}
              stroke="var(--color-ink)"
              strokeWidth={2}
            />
          </g>
        ))}
        {/* Loads */}
        {loads.map((ld, i) => (
          <g key={i}>
            <line
              x1={MARGIN + ld.x * scaleX}
              y1={HEIGHT / 2 - 20}
              x2={MARGIN + ld.x * scaleX}
              y2={HEIGHT / 2}
              stroke="var(--color-danger)"
              strokeWidth={2}
              markerEnd="url(#arrow)"
            />
            <text x={MARGIN + ld.x * scaleX} y={HEIGHT / 2 - 28} fontSize="10" fill="var(--color-danger)" textAnchor="middle">{ld.force} N</text>
          </g>
        ))}
        <defs>
          <marker id="arrow" markerWidth="8" markerHeight="6" refX="0" refY="3" orient="auto">
            <polygon points="0 0, 8 3, 0 6" fill="currentColor" />
          </marker>
        </defs>
      </svg>
    </div>
  );
}

function CircuitDiagram({ spec }: { spec: Extract<VizSpec, { type: "circuit_diagram" }> }) {
  const { mode, source_voltage, resistors, total_resistance, total_current } = spec;

  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      <h4 className="text-xs font-semibold text-ink mb-2">{mode.charAt(0).toUpperCase() + mode.slice(1)} Circuit</h4>
      <svg width={WIDTH} height={HEIGHT} className="max-w-full h-auto" role="img" aria-label="Circuit diagram">
        <rect x={MARGIN} y={HEIGHT / 2 - 50} width={WIDTH - 2 * MARGIN} height={100} fill="none" stroke="var(--color-ink)" strokeWidth={2} />
        <circle cx={MARGIN + 30} cy={HEIGHT / 2} r={12} fill="none" stroke="var(--color-ink)" strokeWidth={2} />
        <text x={MARGIN + 30} y={HEIGHT / 2 + 4} fontSize="10" textAnchor="middle">V</text>
        <text x={MARGIN + 15} y={HEIGHT / 2 - 60} fontSize="10" fill="var(--color-muted)">{source_voltage} V</text>
        {resistors.map((r, i) => {
          const x = MARGIN + 80 + i * ((WIDTH - 2 * MARGIN - 160) / Math.max(resistors.length, 1));
          return (
            <g key={i}>
              <line x1={x - 20} y1={HEIGHT / 2} x2={x + 20} y2={HEIGHT / 2} stroke="var(--color-ink)" strokeWidth={2} />
              <text x={x} y={HEIGHT / 2 + 20} fontSize="10" textAnchor="middle">{r.value} Ω</text>
            </g>
          );
        })}
      </svg>
      <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
        <div><span className="font-semibold">R_eq:</span> <span>{total_resistance.toFixed(2)} Ω</span></div>
        <div><span className="font-semibold">I_total:</span> <span>{total_current.toFixed(3)} A</span></div>
      </div>
    </div>
  );
}

function TrussDiagram({ spec }: { spec: Extract<VizSpec, { type: "truss_diagram" }> }) {
  const { joints, members } = spec;
  const xs = Object.values(joints).map((j) => j[0]);
  const ys = Object.values(joints).map((j) => j[1]);
  const sx = scale(xs, MARGIN, WIDTH - MARGIN);
  const sy = scale(ys, MARGIN, HEIGHT - MARGIN);

  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      <h4 className="text-xs font-semibold text-ink mb-2">Truss — Method of Joints</h4>
      <svg width={WIDTH} height={HEIGHT} className="max-w-full h-auto" role="img" aria-label="Truss diagram">
        {members.map((m) => {
          const [x1, y1] = joints[m.label[0]] ?? [0, 0];
          const [x2, y2] = joints[m.label[1]] ?? [0, 0];
          const color = m.tension ? "var(--color-success)" : "var(--color-danger)";
          return (
            <line
              key={m.label}
              x1={sx(x1)}
              y1={HEIGHT - sy(y1)}
              x2={sx(x2)}
              y2={HEIGHT - sy(y2)}
              stroke={color}
              strokeWidth={3}
            />
          );
        })}
        {Object.entries(joints).map(([name, [x, y]]) => (
          <g key={name}>
            <circle cx={sx(x)} cy={HEIGHT - sy(y)} r={6} fill="var(--color-ink)" />
            <text x={sx(x)} y={HEIGHT - sy(y) - 10} fontSize="10" textAnchor="middle">{name}</text>
          </g>
        ))}
      </svg>
      <div className="mt-2 text-xs">
        {members.map((m) => (
          <div key={m.label} className="flex justify-between">
            <span>{m.label}: {m.force.toFixed(1)} N</span>
            <span className={m.tension ? "text-success" : "text-danger"}>
              {m.tension ? "Tension" : "Compression"}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

function FreeBodyDiagram({ spec }: { spec: Extract<VizSpec, { type: "free_body_diagram" }> }) {
  const { forces, origin } = spec;
  const [ox, oy] = origin;
  const maxF = Math.max(...forces.map((f) => Math.hypot(f.fx, f.fy)), 1);
  const scaleF = Math.min(WIDTH, HEIGHT) / 2 / maxF * 0.5;

  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      <h4 className="text-xs font-semibold text-ink mb-2">Free-Body Diagram</h4>
      <svg width={WIDTH} height={HEIGHT} className="max-w-full h-auto" role="img" aria-label="Free-body diagram">
        <circle cx={ox} cy={oy} r={8} fill="var(--color-ink)" />
        {forces.map((f, i) => {
          const color = `hsl(${(i * 70) % 360}, 70%, 50%)`;
          const endX = ox + f.fx * scaleF;
          const endY = oy - f.fy * scaleF;
          return (
            <g key={i}>
              <line x1={ox} y1={oy} x2={endX} y2={endY} stroke={color} strokeWidth={2} markerEnd="url(#arrow)" />
              <text x={endX} y={endY - 8} fontSize="10" fill={color} textAnchor="middle">{f.label}</text>
            </g>
          );
        })}
        <defs>
          <marker id="arrow" markerWidth="10" markerHeight="7" refX="0" refY="3.5" orient="auto">
            <polygon points="0 0, 10 3.5, 0 7" fill="currentColor" />
          </marker>
        </defs>
      </svg>
    </div>
  );
}

function DependencyTree({ spec }: { spec: Extract<VizSpec, { type: "dependency_tree" }> }) {
  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      <h4 className="text-xs font-semibold text-ink mb-2">Dependency Tree</h4>
      <div className="text-sm space-y-1 text-ink">
        {spec.edges.map((e, i) => (
          <div key={i} className="flex items-center gap-2">
            <span>{e.dependent}</span>
            <span className="text-muted">→</span>
            <span>{e.head}</span>
            <span className="text-muted text-xs">({e.relation})</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function SyntaxTree({ spec }: { spec: Extract<VizSpec, { type: "syntax_tree" }> }) {
  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      <h4 className="text-xs font-semibold text-ink mb-2">Constituency Parse Tree</h4>
      <div className="font-mono text-xs text-ink">{JSON.stringify(spec.tree, null, 2)}</div>
    </div>
  );
}

function Timeline({ spec }: { spec: Extract<VizSpec, { type: "timeline" }> }) {
  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      <h4 className="text-xs font-semibold text-ink mb-2">Timeline</h4>
      <div className="text-sm space-y-1 text-ink">
        {spec.segments.map((s, i) => (
          <div key={i} className="flex justify-between">
            <span>{s.label}</span>
            <span className="text-muted">{s.start.toFixed(1)}s – {s.end.toFixed(1)}s</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function WaveformSpectrogram({ spec }: { spec: Extract<VizSpec, { type: "waveform_spectrogram" }> }) {
  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      <h4 className="text-xs font-semibold text-ink mb-2">Waveform and Spectrum</h4>
      <div className="grid gap-4 text-sm">
        <div className="flex justify-between">
          <span>Estimated pitch:</span>
          <span className="font-mono">{spec.pitch_hz.toFixed(1)} Hz</span>
        </div>
        <div className="flex justify-between">
          <span>Formants:</span>
          <span className="font-mono">{spec.formants.map((f) => f.toFixed(1)).join(", ")} Hz</span>
        </div>
      </div>
    </div>
  );
}

function ArticulationDiagram({ spec }: { spec: Extract<VizSpec, { type: "articulation_diagram" }> }) {
  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      <h4 className="text-xs font-semibold text-ink mb-2">Articulation: /{spec.segment}/</h4>
      <div className="text-sm space-y-1 text-ink">
        <div className="flex justify-between"><span>Place:</span> <span>{spec.place}</span></div>
        <div className="flex justify-between"><span>Manner:</span> <span>{spec.manner}</span></div>
        <div className="flex justify-between"><span>Voicing:</span> <span>{spec.voicing}</span></div>
      </div>
    </div>
  );
}

function VowelDiagram({ spec }: { spec: Extract<VizSpec, { type: "vowel_diagram" }> }) {
  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-3">
      <h4 className="text-xs font-semibold text-ink mb-2">Vowel: /{spec.segment}/</h4>
      <div className="text-sm space-y-1 text-ink">
        <div className="flex justify-between"><span>Height:</span> <span>{spec.height}</span></div>
        <div className="flex justify-between"><span>Backness:</span> <span>{spec.backness}</span></div>
        <div className="flex justify-between"><span>Rounding:</span> <span>{spec.rounded}</span></div>
      </div>
    </div>
  );
}
