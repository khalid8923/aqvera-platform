"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import type { ReactElement } from "react";
import { useAuth } from "@/components/AuthContext";
import { Dialog } from "@/components/Dialog";
import { Button } from "@/components/Button";
import { Badge } from "@/components/Badge";
import { Alert } from "@/components/Alert";
import { EmptyState } from "@/components/EmptyState";
import { ListSkeleton } from "@/components/Skeleton";
import { Field, inputClasses } from "@/components/Field";
import { cn } from "@/lib/cn";
import {
  ArrowLeftIcon,
  AtomIcon,
  BriefcaseIcon,
  CalculatorIcon,
  ChartIcon,
  ChevronRightIcon,
  CodeIcon,
  CoinsIcon,
  DnaIcon,
  FlaskIcon,
  GlobeIcon,
  LanguagesIcon,
  SearchIcon,
  SparkIcon,
  type IconProps,
} from "@/components/Icons";
import { ToolVisualization, type VizSpec } from "@/components/ToolVisualization";
import type {
  Conversation,
  ToolCapability,
  ToolCatalogResponse,
  ToolDomain,
  ToolExecuteResponse,
  ToolField,
  ToolLevel,
  ToolResultRead,
} from "@/lib/types";

type IconComponent = (props: IconProps) => ReactElement;

const DOMAIN_META: Record<
  ToolDomain,
  { label: string; icon: IconComponent; tile: string; text: string }
> = {
  programming: {
    label: "Programming",
    icon: CodeIcon,
    tile: "bg-blue-light/60 text-blue-deep",
    text: "text-blue-deep",
  },
  statistics: {
    label: "Probability & Statistics",
    icon: ChartIcon,
    tile: "bg-blue-light/40 text-blue-text",
    text: "text-blue-text",
  },
  mathematics: {
    label: "Mathematics",
    icon: CalculatorIcon,
    tile: "bg-surface-secondary text-ink",
    text: "text-ink",
  },
  physics: {
    label: "Physics",
    icon: AtomIcon,
    tile: "bg-blue-light/50 text-blue-deep",
    text: "text-blue-deep",
  },
  chemistry: {
    label: "Chemistry",
    icon: FlaskIcon,
    tile: "bg-orange-light/70 text-orange-deep",
    text: "text-orange-deep",
  },
  biology: {
    label: "Biology",
    icon: DnaIcon,
    tile: "bg-blue-light/30 text-blue-text",
    text: "text-blue-text",
  },
  engineering: {
    label: "Engineering & Applied Technology",
    icon: BriefcaseIcon,
    tile: "bg-surface-secondary text-ink",
    text: "text-ink",
  },
  economics: {
    label: "Economics, Business & Finance",
    icon: CoinsIcon,
    tile: "bg-orange-light/70 text-orange-deep",
    text: "text-orange-deep",
  },
  earth_sciences: {
    label: "Earth & Environmental Sciences",
    icon: GlobeIcon,
    tile: "bg-green-light/60 text-green-deep",
    text: "text-green-deep",
  },
  linguistics: {
    label: "Linguistics & Language Sciences",
    icon: LanguagesIcon,
    tile: "bg-purple-light/60 text-purple-deep",
    text: "text-purple-deep",
  },
};

const LEVEL_LABEL: Record<ToolLevel, string> = {
  core: "Core",
  advanced: "Advanced",
  expert: "Expert",
};

const LEVELS: ToolLevel[] = ["core", "advanced", "expert"];

function formatCell(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "number") {
    if (!Number.isFinite(value)) return value > 0 ? "∞" : "−∞";
    return String(value);
  }
  if (typeof value === "string") return value;
  if (Array.isArray(value)) {
    return value.every((item) => typeof item !== "object" || item === null)
      ? value.map((item) => formatCell(item)).join(", ")
      : JSON.stringify(value);
  }
  return JSON.stringify(value);
}

function initialValue(field: ToolField): unknown {
  if (field.default !== undefined && field.default !== null) {
    return Array.isArray(field.default) ? [...field.default] : field.default;
  }
  if (field.type === "boolean") return false;
  if (field.type === "multiselect") return [];
  return "";
}

function buildInitialValues(tool: ToolCapability): Record<string, unknown> {
  const values: Record<string, unknown> = {};
  for (const field of tool.fields) {
    values[field.name] = initialValue(field);
  }
  return values;
}

function isEmptyValue(value: unknown): boolean {
  return (
    value === "" ||
    value === null ||
    value === undefined ||
    (Array.isArray(value) && value.length === 0)
  );
}

function validateInputs(
  tool: ToolCapability,
  values: Record<string, unknown>
): Record<string, string> {
  const errors: Record<string, string> = {};
  for (const field of tool.fields) {
    const value = values[field.name];
    if (field.required && isEmptyValue(value)) {
      errors[field.name] = "This field is required.";
      continue;
    }
    if (field.type === "number" && !isEmptyValue(value)) {
      const numeric = Number(value);
      if (!Number.isFinite(numeric)) {
        errors[field.name] = "Enter a valid number.";
      } else if (field.min !== undefined && numeric < field.min) {
        errors[field.name] = `Enter a value of at least ${field.min}.`;
      } else if (field.max !== undefined && numeric > field.max) {
        errors[field.name] = `Enter a value of at most ${field.max}.`;
      }
    }
  }
  return errors;
}

function coerceValues(
  tool: ToolCapability,
  values: Record<string, unknown>
): Record<string, unknown> {
  const payload: Record<string, unknown> = {};
  for (const field of tool.fields) {
    const value = values[field.name];
    if (field.type === "number") {
      payload[field.name] = isEmptyValue(value) ? "" : Number(value);
    } else if (field.type === "multiselect") {
      payload[field.name] = Array.isArray(value) ? value : [];
    } else if (field.type === "boolean") {
      payload[field.name] = Boolean(value);
    } else {
      payload[field.name] = value ?? "";
    }
  }
  return payload;
}

async function responseErrorMessage(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: unknown };
    if (typeof data.detail === "string" && data.detail.trim()) return data.detail;
  } catch {
    // Fall through to the status-based message.
  }
  if (response.status === 401) return "Your demo session expired. Reload this page to reconnect.";
  if (response.status === 404) return "This tool or conversation could not be found.";
  if (response.status >= 500) return "The tool service is temporarily unavailable.";
  return `The tool request failed (${response.status}).`;
}

function readableToolId(toolId: string): string {
  return toolId
    .replace(/^(prog|stat|math|phys|chem|bio)-/, "")
    .replace(/-/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

export function ToolResultView({ result }: { result: ToolExecuteResponse }) {
  const output = result.output ?? {};

  if (result.status === "unavailable") {
    return (
      <Alert tone="info" title="Execution is unavailable">
        <p>
          {result.unavailable_reason ||
            result.error_message ||
            "This tool requires an execution environment that is not currently available."}
        </p>
      </Alert>
    );
  }

  if (result.status === "error") {
    return (
      <Alert tone="error" title="The calculation could not run">
        <p>{result.error_message || "Check the inputs and try again."}</p>
      </Alert>
    );
  }

  return (
    <div aria-live="polite" className="space-y-4">
      <div className="rounded-xl border border-border bg-surface p-4 sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-muted">
            <SparkIcon size={14} className="text-orange-deep" />
            Result
          </span>
          <span className="flex flex-wrap items-center gap-2">
            {result.execution_time_ms !== undefined ? (
              <span className="text-xs text-muted">{result.execution_time_ms.toFixed(0)} ms</span>
            ) : null}
            <Badge tone={result.persisted ? "warm" : "outline"}>
              {result.persisted ? "Saved to conversation" : "Standalone result"}
            </Badge>
          </span>
        </div>

        {output.summary ? (
          <p className="mt-3 font-editorial text-lg font-semibold leading-snug text-ink">
            {output.summary}
          </p>
        ) : null}

        {output.formula ? (
          <p className="mt-3 overflow-x-auto rounded-md border border-border bg-surface-secondary px-3 py-2 font-mono text-xs leading-relaxed text-ink">
            {output.formula}
          </p>
        ) : null}

        {output.steps && output.steps.length > 0 ? (
          <div className="mt-4">
            <h4 className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              Working
            </h4>
            <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm leading-relaxed text-ink">
              {output.steps.map((step, index) => (
                <li key={`${index}-${step}`}>{step}</li>
              ))}
            </ol>
          </div>
        ) : null}

        {output.table &&
        Array.isArray(output.table.columns) &&
        output.table.columns.length > 0 &&
        Array.isArray(output.table.rows) &&
        output.table.rows.length > 0 ? (
          <div className="mt-4 overflow-x-auto rounded-lg border border-border">
            <table className="min-w-full border-collapse text-left text-sm">
              <thead className="bg-surface-secondary">
                <tr>
                  {output.table.columns.map((column, index) => (
                    <th
                      key={`${index}-${String(column)}`}
                      scope="col"
                      className="whitespace-nowrap border-b border-border px-3 py-2 text-xs font-semibold uppercase tracking-[0.08em] text-muted"
                    >
                      {String(column)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {output.table.rows.map((row, rowIndex) => (
                  <tr key={rowIndex} className="border-b border-border last:border-b-0">
                    {row.map((cell, cellIndex) => (
                      <td
                        key={cellIndex}
                        className="border-b border-border px-3 py-2 align-top text-ink last:border-b-0"
                      >
                        {formatCell(cell)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}

        {output.data && Object.keys(output.data).length > 0 ? (
          <div className="mt-4">
            <h4 className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
              Values
            </h4>
            <dl className="mt-2 grid gap-x-6 gap-y-2 sm:grid-cols-2">
              {Object.entries(output.data).map(([key, value]) => (
                <div key={key} className="flex items-baseline justify-between gap-3 border-b border-border/60 pb-1.5">
                  <dt className="text-xs text-muted">{key.replace(/_/g, " ")}</dt>
                  <dd className="text-right font-mono text-xs text-ink">{formatCell(value)}</dd>
                </div>
              ))}
            </dl>
          </div>
        ) : null}

        {output.assumptions && output.assumptions.length > 0 ? (
          <div className="mt-4 rounded-md bg-surface-secondary p-3">
            <h4 className="text-xs font-semibold text-ink">Assumptions</h4>
            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs leading-relaxed text-muted">
              {output.assumptions.map((assumption, index) => (
                <li key={`${index}-${assumption}`}>{assumption}</li>
              ))}
            </ul>
          </div>
        ) : null}

        {output.warnings && output.warnings.length > 0 ? (
          <div className="mt-3 rounded-md border border-orange/40 bg-orange-light/50 p-3">
            <h4 className="text-xs font-semibold text-orange-deep">Limitations</h4>
            <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs leading-relaxed text-ink">
              {output.warnings.map((warning, index) => (
                <li key={`${index}-${warning}`}>{warning}</li>
              ))}
            </ul>
          </div>
        ) : null}

        {result.visualization_data ? (
          <div className="mt-4">
            <ToolVisualization spec={result.visualization_data as unknown as VizSpec} />
          </div>
        ) : null}
      </div>
    </div>
  );
}

function ToolFieldInput({
  field,
  value,
  error,
  onChange,
}: {
  field: ToolField;
  value: unknown;
  error?: string;
  onChange: (value: unknown) => void;
}) {
  const id = `tool-field-${field.name}`;

  if (field.type === "boolean") {
    return (
      <label className="flex items-start gap-3 rounded-md border border-border bg-surface px-3 py-3 text-sm text-ink sm:col-span-2">
        <input
          type="checkbox"
          checked={Boolean(value)}
          onChange={(event) => onChange(event.target.checked)}
          className="mt-0.5 h-4 w-4 rounded border-border text-blue focus:ring-2 focus:ring-blue/40"
        />
        <span>
          <span className="font-medium">{field.label}</span>
          {field.description ? (
            <span className="mt-0.5 block text-xs text-muted">{field.description}</span>
          ) : null}
        </span>
      </label>
    );
  }

  if (field.type === "multiselect") {
    const selected = Array.isArray(value) ? (value as string[]) : [];
    return (
      <fieldset className="sm:col-span-2">
        <legend className="text-sm font-medium text-ink">
          {field.label}
          {field.required ? <span className="ml-0.5 text-orange-deep">*</span> : null}
        </legend>
        <div className="mt-2 flex flex-wrap gap-2">
          {(field.options ?? []).map((option) => {
            const checked = selected.includes(option.value);
            return (
              <label
                key={option.value}
                className={cn(
                  "inline-flex cursor-pointer items-center gap-2 rounded-md border px-3 py-2 text-sm",
                  checked
                    ? "border-blue bg-blue-light/40 text-ink"
                    : "border-border bg-surface text-muted"
                )}
              >
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={(event) => {
                    const next = event.target.checked
                      ? [...selected, option.value]
                      : selected.filter((item) => item !== option.value);
                    onChange(next);
                  }}
                  className="h-4 w-4 rounded border-border text-blue focus:ring-2 focus:ring-blue/40"
                />
                {option.label}
              </label>
            );
          })}
        </div>
        {field.description ? <p className="mt-1.5 text-xs text-muted">{field.description}</p> : null}
        {error ? (
          <p className="mt-1.5 text-xs font-medium text-orange-deep">
            <span className="sr-only">Error: </span>
            {error}
          </p>
        ) : null}
      </fieldset>
    );
  }

  const isTextarea =
    field.type === "code" ||
    field.type === "dataset" ||
    field.type === "sql" ||
    field.type === "json" ||
    field.type === "textarea" ||
    Boolean(field.rows);

  if (field.type === "select") {
    return (
      <Field id={id} label={field.label} hint={field.description} error={error} required={field.required}>
        {(props) => (
          <select
            {...props}
            value={String(value ?? "")}
            onChange={(event) => onChange(event.target.value)}
            className={inputClasses}
          >
            {field.required ? null : <option value="">Select…</option>}
            {(field.options ?? []).map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        )}
      </Field>
    );
  }

  if (isTextarea) {
    return (
      <Field
        id={id}
        label={field.label}
        hint={field.description}
        error={error}
        required={field.required}
        className="sm:col-span-2"
      >
        {(props) => (
          <textarea
            {...props}
            value={String(value ?? "")}
            onChange={(event) => onChange(event.target.value)}
            rows={field.rows ?? 4}
            placeholder={field.placeholder}
            className={cn(inputClasses, "font-mono text-xs leading-relaxed")}
          />
        )}
      </Field>
    );
  }

  return (
    <Field id={id} label={field.label} hint={field.description} error={error} required={field.required}>
      {(props) => (
        <input
          {...props}
          type={field.type === "number" ? "number" : "text"}
          value={String(value ?? "")}
          onChange={(event) => onChange(event.target.value)}
          placeholder={field.placeholder}
          min={field.min}
          max={field.max}
          step={field.step ?? (field.type === "number" ? "any" : undefined)}
          inputMode={field.type === "number" ? "decimal" : undefined}
          className={inputClasses}
        />
      )}
    </Field>
  );
}

export function ToolBrowser({
  conversationId = null,
  onExecuted,
  className,
}: {
  conversationId?: number | null;
  onExecuted?: (result: ToolExecuteResponse, tool: ToolCapability) => void;
  className?: string;
}) {
  const { apiFetch } = useAuth();
  const [catalog, setCatalog] = useState<ToolCatalogResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [query, setQuery] = useState("");
  const [domain, setDomain] = useState<ToolDomain | "all">("all");
  const [level, setLevel] = useState<ToolLevel | "all">("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<ToolExecuteResponse | null>(null);
  const [resultError, setResultError] = useState("");
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [targetConversation, setTargetConversation] = useState<number | null>(null);

  const fetchCatalog = useCallback(async () => {
    const response = await apiFetch("/api/tools/catalog");
    if (!response.ok) throw new Error(await responseErrorMessage(response));
    return (await response.json()) as ToolCatalogResponse;
  }, [apiFetch]);

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        const data = await fetchCatalog();
        if (!cancelled) {
          setCatalog(data);
          setLoadError("");
        }
      } catch (error) {
        if (!cancelled) {
          setLoadError(
            error instanceof Error
              ? error.message
              : "We could not load the academic tool catalog. Check your connection and try again."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [fetchCatalog]);

  async function retryLoadCatalog() {
    setLoading(true);
    setLoadError("");
    try {
      const data = await fetchCatalog();
      setCatalog(data);
      setLoadError("");
    } catch (error) {
      setLoadError(
        error instanceof Error
          ? error.message
          : "We could not load the academic tool catalog. Check your connection and try again."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (typeof conversationId === "number") return;
    let cancelled = false;
    void (async () => {
      try {
        const response = await apiFetch("/api/conversations");
        if (!response.ok) return;
        const data = (await response.json()) as Conversation[];
        if (!cancelled) setConversations(data);
      } catch {
        // Saving is optional; standalone execution still works.
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, conversationId]);

  const selectedTool = useMemo(
    () => catalog?.tools.find((tool) => tool.id === selectedId) ?? null,
    [catalog, selectedId]
  );

  const filteredTools = useMemo(() => {
    if (!catalog) return [];
    const needle = query.trim().toLowerCase();
    return catalog.tools.filter((tool) => {
      if (domain !== "all" && tool.domain !== domain) return false;
      if (level !== "all" && tool.difficulty !== level) return false;
      if (!needle) return true;
      return [tool.name, tool.description, tool.category, tool.id]
        .join(" ")
        .toLowerCase()
        .includes(needle);
    });
  }, [catalog, domain, level, query]);

  const grouped = useMemo(
    () =>
      LEVELS.map((levelName) => ({
        level: levelName,
        tools: filteredTools.filter((tool) => tool.difficulty === levelName),
      })).filter((group) => group.tools.length > 0),
    [filteredTools]
  );

  function chooseTool(tool: ToolCapability) {
    setSelectedId(tool.id);
    setValues(buildInitialValues(tool));
    setFieldErrors({});
    setResult(null);
    setResultError("");
  }

  function backToList() {
    setSelectedId(null);
    setFieldErrors({});
    setResult(null);
    setResultError("");
  }

  function updateValue(name: string, value: unknown) {
    setValues((current) => ({ ...current, [name]: value }));
    setFieldErrors((current) => {
      if (!current[name]) return current;
      const next = { ...current };
      delete next[name];
      return next;
    });
  }

  async function runTool() {
    if (!selectedTool || running) return;
    if (!selectedTool.available) {
      setResultError(
        selectedTool.unavailable_reason ||
          "This tool requires an execution environment that is not currently available."
      );
      return;
    }
    const errors = validateInputs(selectedTool, values);
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) {
      setResultError("Some inputs need attention before this tool can run.");
      return;
    }

    setRunning(true);
    setResultError("");
    try {
      const effectiveConversation = conversationId ?? targetConversation;
      const response = await apiFetch("/api/tools/execute", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          tool_id: selectedTool.id,
          input: coerceValues(selectedTool, values),
          conversation_id: effectiveConversation ?? undefined,
        }),
      });
      if (!response.ok) {
        setResult(null);
        setResultError(await responseErrorMessage(response));
        return;
      }
      const data = (await response.json()) as ToolExecuteResponse;
      setResult(data);
      onExecuted?.(data, selectedTool);
    } catch {
      setResult(null);
      setResultError(
        "We could not reach the tool service. Check your connection and try again."
      );
    } finally {
      setRunning(false);
    }
  }

  if (loading) {
    return (
      <div className={cn("space-y-4", className)} aria-busy="true">
        <p className="sr-only" role="status">
          Loading academic tools…
        </p>
        <div className="rounded-xl border border-border bg-surface p-4">
          <div className="h-10 animate-pulse rounded-md bg-surface-secondary motion-reduce:animate-none" />
        </div>
        <ListSkeleton count={6} />
      </div>
    );
  }

  if (loadError) {
    return (
      <div className={className}>
        <Alert tone="error" title="Academic tools unavailable">
          <p>{loadError}</p>
          <div className="mt-4">
            <Button variant="secondary" onClick={retryLoadCatalog}>
              Try again
            </Button>
          </div>
        </Alert>
      </div>
    );
  }

  if (selectedTool) {
    const Icon = DOMAIN_META[selectedTool.domain]?.icon ?? CalculatorIcon;
    return (
      <div className={cn("space-y-5", className)}>
        <div>
          <Button variant="ghost" size="sm" onClick={backToList} className="-ml-2">
            <ArrowLeftIcon size={16} />
            All tools
          </Button>
        </div>

        <div className="rounded-xl border border-border bg-surface p-5">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
            <span
              className={cn(
                "flex h-12 w-12 shrink-0 items-center justify-center rounded-lg",
                DOMAIN_META[selectedTool.domain]?.tile ?? "bg-surface-secondary text-ink"
              )}
            >
              <Icon size={22} />
            </span>
            <div className="min-w-0 flex-1">
              <h2 className="font-editorial text-xl font-semibold text-ink">{selectedTool.name}</h2>
              <p className="mt-1 text-xs text-muted">
                {DOMAIN_META[selectedTool.domain]?.label ?? selectedTool.domain} ·{" "}
                {selectedTool.category.replace(/-/g, " ")}
              </p>
              <p className="mt-2 text-sm leading-relaxed text-muted">{selectedTool.description}</p>
              <div className="mt-3 flex flex-wrap gap-2">
                <Badge tone={selectedTool.difficulty === "expert" ? "warm" : "neutral"}>
                  {LEVEL_LABEL[selectedTool.difficulty]}
                </Badge>
                <Badge tone="outline">{selectedTool.id}</Badge>
                {selectedTool.available ? null : <Badge tone="warm">Unavailable</Badge>}
              </div>
            </div>
          </div>

          {selectedTool.available ? null : (
            <Alert tone="info" title="Execution is unavailable" className="mt-4">
              <p>
                {selectedTool.unavailable_reason ||
                  "This tool requires an execution environment that is not currently available."}
              </p>
            </Alert>
          )}
        </div>

        <form
          className="rounded-xl border border-border bg-surface p-5"
          onSubmit={(event) => {
            event.preventDefault();
            void runTool();
          }}
        >
          <div className="grid gap-4 sm:grid-cols-2">
            {selectedTool.fields.map((field) => (
              <ToolFieldInput
                key={field.name}
                field={field}
                value={values[field.name]}
                error={fieldErrors[field.name]}
                onChange={(value) => updateValue(field.name, value)}
              />
            ))}
          </div>

          {typeof conversationId !== "number" ? (
            <div className="mt-4 border-t border-border pt-4">
              <Field
                id="tool-conversation"
                label="Save result to a conversation"
                hint="Saved results stay attached to that conversation. Choose “Do not save” for a one-off calculation."
              >
                {(props) => (
                  <select
                    {...props}
                    value={targetConversation ?? ""}
                    onChange={(event) =>
                      setTargetConversation(event.target.value ? Number(event.target.value) : null)
                    }
                    className={inputClasses}
                  >
                    <option value="">Do not save</option>
                    {conversations.map((conversation) => (
                      <option key={conversation.id} value={conversation.id}>
                        {conversation.title}
                      </option>
                    ))}
                  </select>
                )}
              </Field>
            </div>
          ) : null}

          <div className="mt-5 flex flex-col-reverse gap-3 border-t border-border pt-4 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-xs leading-relaxed text-muted">
              Deterministic server-side calculation. Results include formulas, values, and stated
              assumptions.
            </p>
            <div className="flex flex-wrap gap-2">
              <Button type="button" variant="secondary" onClick={() => setValues(buildInitialValues(selectedTool))}>
                Reset defaults
              </Button>
              <Button type="submit" loading={running} disabled={!selectedTool.available}>
                Run tool
              </Button>
            </div>
          </div>
        </form>

        {resultError ? (
          <Alert tone="error" title="Tool could not run">
            <p>{resultError}</p>
          </Alert>
        ) : null}

        {result ? <ToolResultView result={result} /> : null}
      </div>
    );
  }

  return (
    <div className={cn("space-y-5", className)}>
      <div className="rounded-xl border border-border bg-surface p-4">
        <div className="grid gap-3 sm:grid-cols-2">
          <Field id="tool-search" label="Search tools">
            {(props) => (
              <div className="relative">
                <SearchIcon
                  size={17}
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
                />
                <input
                  {...props}
                  type="search"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  placeholder="Search by name, category, or concept"
                  className={`${inputClasses} pl-9`}
                />
              </div>
            )}
          </Field>

          <div className="grid grid-cols-2 gap-3">
            <Field id="tool-domain" label="Domain">
              {(props) => (
                <select
                  {...props}
                  value={domain}
                  onChange={(event) => setDomain(event.target.value as ToolDomain | "all")}
                  className={inputClasses}
                >
                  <option value="all">All domains</option>
                  {(catalog?.domains ?? []).map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.label}
                    </option>
                  ))}
                </select>
              )}
            </Field>
            <Field id="tool-level" label="Level">
              {(props) => (
                <select
                  {...props}
                  value={level}
                  onChange={(event) => setLevel(event.target.value as ToolLevel | "all")}
                  className={inputClasses}
                >
                  <option value="all">All levels</option>
                  {LEVELS.map((levelName) => (
                    <option key={levelName} value={levelName}>
                      {LEVEL_LABEL[levelName]}
                    </option>
                  ))}
                </select>
              )}
            </Field>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
          <p className="text-xs text-muted" aria-live="polite">
            {filteredTools.length} of {catalog?.tools.length ?? 0} tools
          </p>
          {query || domain !== "all" || level !== "all" ? (
            <Button
              variant="link"
              size="sm"
              onClick={() => {
                setQuery("");
                setDomain("all");
                setLevel("all");
              }}
            >
              Clear filters
            </Button>
          ) : null}
        </div>
      </div>

      {grouped.length === 0 ? (
        <EmptyState
          icon={<SearchIcon size={22} />}
          title="No tools match those filters"
          description="Try a different search term, domain, or level."
          action={
            <Button
              variant="secondary"
              onClick={() => {
                setQuery("");
                setDomain("all");
                setLevel("all");
              }}
            >
              Clear filters
            </Button>
          }
        />
      ) : (
        grouped.map((group) => (
          <section key={group.level} aria-labelledby={`tool-level-${group.level}`} className="space-y-2">
            <div className="flex items-center justify-between">
              <h2
                id={`tool-level-${group.level}`}
                className="text-xs font-semibold uppercase tracking-[0.14em] text-ink"
              >
                {LEVEL_LABEL[group.level]}
              </h2>
              <span className="text-xs text-muted">{group.tools.length} tools</span>
            </div>
            <ul className="overflow-hidden rounded-xl border border-border bg-surface">
              {group.tools.map((tool) => {
                const Icon = DOMAIN_META[tool.domain]?.icon ?? CalculatorIcon;
                return (
                  <li key={tool.id} className="border-b border-border last:border-b-0">
                    <button
                      type="button"
                      onClick={() => chooseTool(tool)}
                      className="flex w-full items-start gap-3 px-4 py-3.5 text-left transition-colors hover:bg-surface-secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-blue"
                    >
                      <span
                        className={cn(
                          "mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-md",
                          DOMAIN_META[tool.domain]?.tile ?? "bg-surface-secondary text-ink"
                        )}
                      >
                        <Icon size={17} />
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="flex flex-wrap items-center gap-2">
                          <span className="font-medium text-ink">{tool.name}</span>
                          <span className="text-[11px] uppercase tracking-[0.1em] text-muted">
                            {DOMAIN_META[tool.domain]?.label ?? tool.domain}
                          </span>
                          {tool.available ? null : <Badge tone="warm">Unavailable</Badge>}
                        </span>
                        <span className="mt-0.5 block text-sm leading-relaxed text-muted line-clamp-2">
                          {tool.description}
                        </span>
                      </span>
                      <ChevronRightIcon size={16} className="mt-2 shrink-0 text-muted" />
                    </button>
                  </li>
                );
              })}
            </ul>
          </section>
        ))
      )}
    </div>
  );
}

export function ToolLauncher({
  open,
  onClose,
  conversationId = null,
  onExecuted,
}: {
  open: boolean;
  onClose: () => void;
  conversationId?: number | null;
  onExecuted?: (result: ToolExecuteResponse, tool: ToolCapability) => void;
}) {
  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Academic tools"
      description="Search 320 deterministic calculators across programming, statistics, mathematics, physics, chemistry, biology, engineering, economics, earth sciences, and linguistics. Tools show formulas, units, and assumptions; code-execution tools stay unavailable until an approved Docker sandbox is running."
      size="xl"
    >
      <ToolBrowser conversationId={conversationId} onExecuted={onExecuted} />
    </Dialog>
  );
}

export function ToolResultsPanel({
  conversationId,
  refreshKey = 0,
}: {
  conversationId: number;
  refreshKey?: number;
}) {
  const { apiFetch } = useAuth();
  const [results, setResults] = useState<ToolResultRead[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    void (async () => {
      setLoading(true);
      setError("");
      try {
        const response = await apiFetch(
          `/api/tools/results?conversation_id=${conversationId}&limit=20`
        );
        if (!response.ok) throw new Error("Tool results could not be loaded.");
        const data = (await response.json()) as ToolResultRead[];
        if (!cancelled) setResults(data);
      } catch {
        if (!cancelled) setError("Saved tool results could not be loaded.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, conversationId, refreshKey]);

  if (loading) return null;
  if (error) return <p className="text-xs text-muted">{error}</p>;
  if (results.length === 0) return null;

  return (
    <details className="rounded-lg border border-border bg-surface px-4 py-3">
      <summary className="cursor-pointer text-sm font-medium text-ink">
        Saved tool results in this conversation ({results.length})
      </summary>
      <ul className="mt-3 space-y-3">
        {results.map((item) => (
          <li key={item.id} className="rounded-md border border-border bg-surface-secondary/50 p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs font-semibold text-ink">{readableToolId(item.tool_id)}</span>
              <span className="flex items-center gap-2">
                <Badge tone={item.status === "success" ? "neutral" : "warm"}>
                  {item.status === "success" ? "Completed" : item.status}
                </Badge>
                <span className="text-[11px] text-muted">
                  {new Date(item.created_at).toLocaleString()}
                </span>
              </span>
            </div>
            {item.output?.summary ? (
              <>
                <p className="mt-1.5 text-sm leading-relaxed text-ink">{item.output.summary}</p>
                {item.output.formula ? (
                  <p className="mt-2 overflow-x-auto rounded-md border border-border bg-surface-secondary px-3 py-2 font-mono text-xs leading-relaxed text-ink">
                    {item.output.formula}
                  </p>
                ) : null}
                {item.output.assumptions && item.output.assumptions.length > 0 ? (
                  <div className="mt-2 rounded-md bg-surface-secondary p-2">
                    <h4 className="text-xs font-semibold text-ink">Assumptions</h4>
                    <ul className="mt-1 list-disc space-y-1 pl-4 text-xs leading-relaxed text-muted">
                      {item.output.assumptions.map((assumption, index) => (
                        <li key={`${index}-${assumption}`}>{assumption}</li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                {item.output.warnings && item.output.warnings.length > 0 ? (
                  <div className="mt-2 rounded-md border border-orange/40 bg-orange-light/50 p-2">
                    <h4 className="text-xs font-semibold text-orange-deep">Limitations</h4>
                    <ul className="mt-1 list-disc space-y-1 pl-4 text-xs leading-relaxed text-ink">
                      {item.output.warnings.map((warning, index) => (
                        <li key={`${index}-${warning}`}>{warning}</li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                {item.visualization_data ? (
                  <div className="mt-2">
                    <ToolVisualization spec={item.visualization_data as unknown as VizSpec} />
                  </div>
                ) : null}
              </>
            ) : item.error_message ? (
              <p className="mt-1.5 text-sm leading-relaxed text-orange-deep">{item.error_message}</p>
            ) : null}
          </li>
        ))}
      </ul>
    </details>
  );
}
