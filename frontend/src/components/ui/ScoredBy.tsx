import { Tooltip } from "./Overlay";

const MODEL_NAMES: Record<string, string> = {
  m1: "section model",
  m2: "requirement model",
  m3: "skill tagger",
  m4: "skill embeddings",
  m5: "bullet scorer",
  m6: "STAR detector",
  m7: "parse-confidence model",
  m8: "spelling checker",
  m9: "entry tagger",
  m10: "evidence matcher",
  m11: "rewrite picker",
  m12: "answer specificity model",
  m13: "role reader",
};

/**
 * Shows which engine produced a score: Infyro's in-house models (with versions) or the
 * documented rules. Every finding still carries its own evidence and reason.
 */
export function ScoredBy({ models, rulesVersion, className }: { models?: Record<string, string> | null; rulesVersion?: string; className?: string }) {
  const entries = Object.entries(models ?? {}).filter(([, v]) => v);
  const label = entries.length
    ? `Scored by: Infyro models ${entries.map(([k, v]) => `${MODEL_NAMES[k] ?? k} v${v}`).join(" · ")}${rulesVersion ? ` + rules ${rulesVersion}` : ""}`
    : `Scored by: rules${rulesVersion ? ` ${rulesVersion}` : ""}`;
  const tip = entries.length
    ? "Some decisions came from Infyro's in-house models, trained by Infyro without third-party AI. Each one fell back to the rules wherever the model wasn't confident."
    : "Every decision came from the documented rule-based checks.";
  return (
    <Tooltip content={tip}>
      <span tabIndex={0} className={`inline-flex items-center gap-1.5 rounded border border-line bg-surface-2 px-2 py-0.5 font-mono text-[11px] text-muted ${className ?? ""}`}>
        <span className={`size-1.5 rounded-full ${entries.length ? "bg-brand-500" : "bg-faint"}`} aria-hidden />
        {label}
      </span>
    </Tooltip>
  );
}
