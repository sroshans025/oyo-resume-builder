import { useState } from "react";
import { Link } from "react-router-dom";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { ArrowRight, Check, CircleAlert, CornerDownRight, ExternalLink, Loader2, TriangleAlert, X } from "lucide-react";
import { api } from "@/lib/api";
import type { KeywordResult, LiveScore } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Badge, Callout, ErrorState, ScoreRing, Skeleton } from "@/components/ui/Feedback";
import { Button } from "@/components/ui/Button";
import { Field, Textarea } from "@/components/ui/Form";

const SEVERITY_TONE = { high: "danger", medium: "warning", low: "neutral", info: "neutral" } as const;

export function useLiveScore(resumeId: number, revision: number, enabled = true) {
  return useQuery({
    queryKey: ["score", resumeId, revision],
    queryFn: () => api.get<LiveScore>(`/resumes/${resumeId}/score/`),
    enabled,
    placeholderData: keepPreviousData,
    staleTime: Infinity,
  });
}

export function ReviewPanel({
  resumeId,
  score,
  saving,
  onGoToSection,
  onRunFullCheck,
  fullCheckPending,
}: {
  resumeId: number;
  score: ReturnType<typeof useLiveScore>;
  saving: boolean;
  onGoToSection: (title: string | null) => void;
  onRunFullCheck: () => void;
  fullCheckPending: boolean;
}) {
  if (score.error) return <ErrorState error={score.error} onRetry={() => score.refetch()} />;
  const d = score.data;
  if (!d)
    return (
      <div className="space-y-4" aria-busy>
        <Skeleton className="h-32 w-full rounded-lg" />
        <Skeleton className="h-48 w-full rounded-lg" />
      </div>
    );
  const atsFails = d.ats.checks.filter((c) => c.status !== "pass");
  return (
    <div className="space-y-8">
      <section className="grid grid-cols-3 gap-3">
        {[
          { label: "Quality", value: d.quality_score, sub: `${d.finding_count} finding${d.finding_count === 1 ? "" : "s"}` },
          { label: "ATS", value: d.ats.score, sub: `${atsFails.length ? `${atsFails.length} to fix` : "all clear"}` },
          { label: "Complete", value: d.completion.percent, sub: `${Object.values(d.completion.checks).filter(Boolean).length}/${Object.keys(d.completion.checks).length} basics` },
        ].map((m) => (
          <div key={m.label} className="rounded-lg border border-line bg-surface p-3 text-center">
            <ScoreRing score={m.value} size={76} />
            <p className="mt-2 text-[13px] font-medium">{m.label}</p>
            <p className="text-[11.5px] text-muted">{m.sub}</p>
          </div>
        ))}
      </section>
      <p className="-mt-5 flex items-center gap-1.5 text-[11.5px] text-muted">
        {saving || score.isFetching ? <Loader2 className="size-3 animate-spin" /> : <span className="size-1.5 rounded-full bg-success" />}
        {saving ? "Saving — scores refresh after save" : score.isFetching ? "Updating…" : "Live: updates every time your draft saves"}
      </p>

      <section>
        <h2 className="mb-3 text-[15px] font-semibold">ATS compatibility</h2>
        <ul className="divide-y divide-line rounded-lg border border-line bg-surface">
          {d.ats.checks.map((c) => (
            <li key={c.id} className="flex gap-3 px-3.5 py-3">
              <span
                className={cn(
                  "mt-0.5 grid size-5 shrink-0 place-items-center rounded-full",
                  c.status === "pass" ? "bg-emerald-100 text-success dark:bg-emerald-400/15" : c.status === "warn" ? "bg-amber-100 text-warning dark:bg-amber-400/15" : "bg-red-100 text-danger dark:bg-red-400/15",
                )}
                aria-label={c.status}
              >
                {c.status === "pass" ? <Check className="size-3" /> : c.status === "warn" ? <TriangleAlert className="size-3" /> : <X className="size-3" />}
              </span>
              <span className="min-w-0">
                <span className="block text-[13.5px] font-medium">{c.label}</span>
                <span className="block text-[12.5px] leading-relaxed text-muted">{c.detail}</span>
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-2 text-[11.5px] text-faint">{d.ats.formula} Conservative checks for common parsing problems — not a simulation of any specific system.</p>
      </section>

      <section>
        <div className="mb-3 flex items-baseline justify-between gap-2">
          <h2 className="text-[15px] font-semibold">Top suggestions</h2>
          {d.finding_count > d.findings.length && <span className="text-xs text-muted">showing {d.findings.length} of {d.finding_count}</span>}
        </div>
        {d.findings.length === 0 ? (
          <Callout tone="success" title="No issues found">Nice work — the rules didn't flag anything in this draft.</Callout>
        ) : (
          <ul className="space-y-2">
            {d.findings.map((f) => (
              <li key={f.id} className="rounded-lg border border-line bg-surface p-3.5">
                <div className="flex items-start gap-2">
                  <Badge tone={SEVERITY_TONE[f.severity]}>{f.severity}</Badge>
                  <p className="min-w-0 flex-1 text-[13.5px] font-medium leading-snug">{f.title}</p>
                </div>
                <p className="mt-1.5 text-[12.5px] leading-relaxed text-muted">{f.recommendation || f.explanation}</p>
                {f.evidence[0] && <p className="mt-1.5 truncate border-l-2 border-line pl-2 text-[12px] italic text-faint">“{f.evidence[0]}”</p>}
                {f.section && (
                  <button onClick={() => onGoToSection(f.section)} className="mt-2 inline-flex items-center gap-1 text-[12px] font-medium text-brand-fg hover:underline">
                    <CornerDownRight className="size-3" /> Go to {f.section}
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
        {d.strengths.length > 0 && (
          <div className="mt-5">
            <p className="eyebrow mb-2">Strengths</p>
            <ul className="space-y-1">
              {d.strengths.map((s) => (
                <li key={s} className="flex gap-2 text-[13px] text-fg-2"><Check className="mt-0.5 size-3.5 shrink-0 text-success" /> {s}</li>
              ))}
            </ul>
          </div>
        )}
      </section>

      <div className="rounded-lg border border-line bg-surface-2 p-4">
        <p className="text-[13.5px] font-medium">Save a full health report</p>
        <p className="mt-1 text-[12.5px] text-muted">Stores a versioned report with every finding, category scores and the scoring formula — useful to track progress.</p>
        <Button size="sm" variant="secondary" className="mt-3" loading={fullCheckPending} onClick={onRunFullCheck} iconRight={<ArrowRight />}>
          Run full health check
        </Button>
      </div>
      <span className="sr-only">Resume {resumeId}</span>
    </div>
  );
}

const STATUS_STYLE = {
  demonstrated: { label: "Proven", cls: "border-emerald-600/25 bg-emerald-50 text-emerald-900 dark:bg-emerald-400/10 dark:text-emerald-200", icon: Check },
  partial: { label: "Listed only", cls: "border-amber-600/25 bg-amber-50 text-amber-900 dark:bg-amber-400/10 dark:text-amber-200", icon: CircleAlert },
  verify: { label: "Related", cls: "border-line bg-surface-2 text-fg-2", icon: CircleAlert },
  not_found: { label: "Missing", cls: "border-red-600/25 bg-red-50 text-red-900 dark:bg-red-400/10 dark:text-red-200", icon: X },
} as const;

export function TailorPanel({ resumeId, revision }: { resumeId: number; revision: number }) {
  const storageKey = `infyro-jd-${resumeId}`;
  const [draft, setDraft] = useState(() => {
    try {
      return localStorage.getItem(storageKey) ?? "";
    } catch {
      return "";
    }
  });
  const [submitted, setSubmitted] = useState(draft.trim().length >= 40 ? draft : "");
  const q = useQuery({
    queryKey: ["keywords", resumeId, revision, submitted],
    queryFn: () => api.post<KeywordResult>(`/resumes/${resumeId}/keywords/`, { job_description: submitted }),
    enabled: submitted.trim().length >= 40,
    placeholderData: keepPreviousData,
    staleTime: Infinity,
    meta: { silent: true },
  });
  const analyse = () => {
    setSubmitted(draft);
    try {
      localStorage.setItem(storageKey, draft);
    } catch {
      /* storage unavailable: the analysis still runs */
    }
  };
  const d = q.data;
  const groups = d ? (["not_found", "partial", "verify", "demonstrated"] as const).map((s) => ({ s, items: d.keywords.filter((k) => k.status === s) })) : [];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-[15px] font-semibold">Tailor to a job</h2>
        <p className="mt-1 text-[13px] leading-relaxed text-muted">
          Paste a job description to see which of its skills and keywords your resume proves, only lists, or misses. Results refresh as you edit.
        </p>
      </div>
      <Field label="Job description" hint={draft.trim().length < 40 ? "Paste at least a few lines (40+ characters)." : `${draft.trim().split(/\s+/).length} words`}>
        {(id, desc) => <Textarea id={id} aria-describedby={desc} rows={7} value={draft} onChange={(e) => setDraft(e.target.value)} placeholder="Paste the full job posting here…" maxLength={20000} />}
      </Field>
      <div className="flex flex-wrap gap-2">
        <Button onClick={analyse} disabled={draft.trim().length < 40} loading={q.isFetching && !d}>Check keywords</Button>
        {submitted && <Button variant="ghost" onClick={() => { setDraft(""); setSubmitted(""); try { localStorage.removeItem(storageKey); } catch { /* ignore */ } }}>Clear</Button>}
      </div>

      {q.error && <Callout tone="danger">{(q.error as any).friendly ?? "Couldn't analyse that job description."}</Callout>}

      {d && (
        <div className="space-y-6 border-t border-line pt-6">
          <div className="flex items-center gap-4">
            <ScoreRing score={d.match_score} size={84} />
            <div className="min-w-0">
              <p className="eyebrow">Match estimate</p>
              <p className="mt-1 text-[15px] font-medium">{d.role_title || "This role"}</p>
              <p className="text-[12.5px] text-muted">
                {d.missing_required.length ? `${d.missing_required.length} required skill${d.missing_required.length === 1 ? "" : "s"} not found` : "No required skills missing"}
                {q.isFetching && " · updating…"}
              </p>
            </div>
          </div>
          {d.keywords.length === 0 ? (
            <Callout tone="info">We couldn't recognise specific skills in this posting. Try pasting the requirements section.</Callout>
          ) : (
            groups.filter((g) => g.items.length).map((g) => {
              const meta = STATUS_STYLE[g.s];
              return (
                <div key={g.s}>
                  <p className="eyebrow mb-2">{meta.label} · {g.items.length}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {g.items.map((k) => (
                      <span key={k.term} className={cn("inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[12.5px]", meta.cls)}>
                        <meta.icon className="size-3" aria-hidden />
                        {k.term}
                        {k.kind === "required" && <span className="font-mono text-[9.5px] uppercase opacity-60">req</span>}
                      </span>
                    ))}
                  </div>
                </div>
              );
            })
          )}
          {d.checklist.length > 0 && (
            <div>
              <p className="eyebrow mb-2">Suggested edits — only if true</p>
              <ul className="space-y-2">
                {d.checklist.slice(0, 5).map((c) => (
                  <li key={c.id} className="rounded-md border border-line bg-surface p-3 text-[13px]">
                    <p className="font-medium">{c.text}</p>
                    {c.detail && <p className="mt-0.5 text-[12.5px] text-muted">{c.detail}</p>}
                  </li>
                ))}
              </ul>
            </div>
          )}
          <Link to={`/app/job-match?resume=${resumeId}`} className="inline-flex items-center gap-1 text-[13px] font-medium text-brand-fg hover:underline">
            Open the full job match report <ExternalLink className="size-3.5" />
          </Link>
          <p className="text-[11.5px] text-faint">“Proven” means the skill appears in an experience or project entry; “Listed only” means it's only in your skills list. Estimates, not predictions.</p>
        </div>
      )}
    </div>
  );
}
