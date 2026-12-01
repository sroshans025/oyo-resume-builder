import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, ArrowUpRight, CalendarClock, FilePlus2, Library, Target, Upload, Activity } from "lucide-react";
import { api, type Paginated } from "@/lib/api";
import { useUser } from "@/lib/auth";
import type { ResumeSummary, Template } from "@/lib/types";
import { daysUntil, formatDateTime, relativeTime } from "@/lib/utils";
import { Card, CardHeader, SectionLabel, Stat } from "@/components/ui/Layout";
import { Badge, ErrorState, Skeleton } from "@/components/ui/Feedback";
import { LinkButton } from "@/components/ui/Button";
import { BarList } from "@/components/ui/BarList";
import { ScaledPreview } from "@/components/resume/ResumePreview";
import { SAMPLE_RESUME } from "@/lib/sample";

interface DashboardData {
  profile: { completion: { percent: number; checks: Record<string, boolean> }; onboarding_completed: boolean; preferred_roles: string[] };
  reports: { id: number; kind: string; resume_title: string | null; job_title: string | null; quality_score: number | null; match_score: number | null; created_at: string }[];
  pipeline: Record<string, number>;
  applications_total: number;
  upcoming: { id: number; title: string; due_at: string; kind: string; application: number | null }[];
  deadlines: { id: number; company: string; role: string; deadline: string; status: string }[];
  interview: { sessions: { id: number; title: string; updated_at: string; answered: number }[] };
  skills: { plans: number; items: number; completed: number };
  next_actions: { id: string; title: string; href: string; reason: string }[];
}

const STAGES: [string, string][] = [
  ["interested", "Interested"], ["preparing", "Preparing"], ["applied", "Applied"], ["assessment", "Assessment"], ["interview", "Interview"], ["offer", "Offer"],
];

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
}

export function ResumeThumb({ r }: { r: ResumeSummary }) {
  return (
    <Link to={`/app/resumes/${r.id}`} className="group block">
      <div className="relative overflow-hidden rounded-md border border-line bg-bg-subtle px-5 pt-5 transition group-hover:border-line-strong">
        <div className="h-[180px] overflow-hidden">
          <div className="transition duration-300 group-hover:-translate-y-1">
            {r.content ? <ScaledPreview content={r.content} style={r.style} showBreaks={false} /> : <Skeleton className="h-full w-full" />}
          </div>
        </div>
      </div>
      <div className="mt-3 flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="truncate text-[14px] font-medium">{r.title}</p>
          <p className="truncate text-xs text-muted">Edited {relativeTime(r.updated_at)}</p>
        </div>
        <Badge tone={r.status === "ready" ? "success" : "neutral"}>{r.status}</Badge>
      </div>
      <div className="mt-2 flex items-center gap-2">
        <div className="h-1 flex-1 overflow-hidden rounded-full bg-surface-3">
          <div className="h-full rounded-full bg-ink" style={{ width: `${r.completion.percent}%` }} />
        </div>
        <span className="font-mono text-[11px] text-muted">{r.completion.percent}%</span>
      </div>
    </Link>
  );
}

export default function Dashboard() {
  const user = useUser();
  const q = useQuery({ queryKey: ["dashboard"], queryFn: () => api.get<DashboardData>("/dashboard/") });
  const resumes = useQuery({ queryKey: ["resumes", "dashboard"], queryFn: () => api.get<Paginated<ResumeSummary>>("/resumes/?with_content=1&page_size=4&ordering=updated") });
  const templates = useQuery({ queryKey: ["templates"], queryFn: () => api.get<Template[]>("/templates/") });
  const first = user.full_name.split(" ")[0];

  if (q.error) return <ErrorState error={q.error} onRetry={() => q.refetch()} />;
  const d = q.data;
  const list = resumes.data?.results ?? [];
  const total = resumes.data?.count ?? 0;
  const scored = list.filter((r) => r.latest_score);
  const avgCompletion = list.length ? Math.round(list.reduce((n, r) => n + r.completion.percent, 0) / list.length) : null;

  return (
    <div className="space-y-10">
      <header className="flex flex-col gap-6 border-b border-line pb-8 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="eyebrow">{new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}</p>
          <h1 className="display mt-2 text-[44px] leading-[1.02]">
            {greeting()}
            {first ? `, ${first}` : ""}.
          </h1>
          <p className="mt-2 text-[14.5px] text-muted">
            {total === 0 ? "Let's get your first resume in shape." : `You have ${total} resume${total === 1 ? "" : "s"} in progress.`}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <LinkButton to="/app/resumes?upload=1" variant="secondary" icon={<Upload />}>Import</LinkButton>
          <LinkButton to="/app/resumes?new=1" icon={<FilePlus2 />}>New resume</LinkButton>
        </div>
      </header>

      {/* Quick actions */}
      <section className="grid grid-cols-1 gap-px overflow-hidden rounded-lg border border-line bg-line sm:grid-cols-2 lg:grid-cols-4">
        {[
          { to: "/app/resumes?new=1", icon: FilePlus2, title: "Blank resume", text: "Guided sections, live preview" },
          { to: "/app/examples", icon: Library, title: "From an example", text: "9 professions to adapt" },
          { to: "/app/resumes?upload=1", icon: Upload, title: "Import", text: "PDF, Word or LinkedIn PDF" },
          { to: "/app/job-match", icon: Target, title: "Match a job", text: "Keyword & evidence check" },
        ].map((a) => (
          <Link key={a.title} to={a.to} className="group flex items-start gap-3 bg-surface p-4 transition-colors hover:bg-surface-2">
            <a.icon className="mt-0.5 size-4 text-muted transition-colors group-hover:text-fg" />
            <span className="min-w-0 flex-1">
              <span className="block text-[14px] font-medium">{a.title}</span>
              <span className="block text-[12.5px] text-muted">{a.text}</span>
            </span>
            <ArrowRight className="mt-0.5 size-4 text-faint opacity-0 transition group-hover:translate-x-0.5 group-hover:opacity-100" />
          </Link>
        ))}
      </section>

      {/* Stats */}
      <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Resumes" value={resumes.data ? total : "—"} hint="Active drafts and ready versions" to="/app/resumes" />
        <Stat label="Avg. completeness" value={avgCompletion == null ? "—" : `${avgCompletion}%`} hint="Across your recent resumes" />
        <Stat
          label="Latest quality score"
          value={scored[0]?.latest_score?.quality_score ?? "—"}
          hint={scored[0] ? scored[0].title : "Run a health check to see one"}
          to={scored[0] ? `/app/reports/${scored[0].latest_score!.report_id}` : "/app/analysis"}
        />
        <Stat label="Applications" value={d ? d.applications_total : "—"} hint="Tracked in your pipeline" to="/app/applications" />
      </section>

      {/* Recent resumes */}
      <section>
        <SectionLabel action={<Link to="/app/resumes" className="inline-flex items-center gap-1 text-xs font-medium text-muted hover:text-fg">All resumes <ArrowUpRight className="size-3.5" /></Link>}>
          Recent resumes
        </SectionLabel>
        {resumes.isLoading ? (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-[240px] rounded-md" />)}</div>
        ) : list.length === 0 ? (
          <div className="grid items-center gap-8 rounded-lg border border-dashed border-line-strong bg-surface-2/60 p-8 md:grid-cols-[1fr_220px]">
            <div>
              <h2 className="display text-[30px] leading-tight">Your first resume starts here.</h2>
              <p className="mt-2 max-w-md text-sm leading-relaxed text-muted">
                Start blank with guided sections, adapt an example from your profession, or import a PDF, Word file or LinkedIn profile.
              </p>
              <div className="mt-5 flex flex-wrap gap-2">
                <LinkButton to="/app/resumes?new=1" icon={<FilePlus2 />}>Create resume</LinkButton>
                <LinkButton to="/app/examples" variant="secondary">Browse examples</LinkButton>
              </div>
            </div>
            <div className="hidden rotate-2 md:block" aria-hidden>
              <ScaledPreview content={SAMPLE_RESUME} style={templates.data?.[0]?.style} showBreaks={false} />
            </div>
          </div>
        ) : (
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {list.map((r) => <ResumeThumb key={r.id} r={r} />)}
          </div>
        )}
      </section>

      {!d ? (
        <div className="grid gap-4 lg:grid-cols-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-48 rounded-lg" />)}</div>
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
          <div className="min-w-0 space-y-5 lg:col-span-2">
            {d.next_actions.length > 0 && (
              <Card className="overflow-hidden">
                <CardHeader title="Suggested next steps" description="Based on your saved work — nothing here happens automatically." />
                <ul className="divide-y divide-line">
                  {d.next_actions.map((a, i) => (
                    <li key={a.id}>
                      <Link to={a.href} className="group flex items-center gap-4 px-5 py-3.5 transition-colors hover:bg-surface-2">
                        <span className="font-mono text-xs text-faint">{String(i + 1).padStart(2, "0")}</span>
                        <span className="min-w-0 flex-1">
                          <span className="block text-sm font-medium">{a.title}</span>
                          <span className="block text-xs text-muted">{a.reason}</span>
                        </span>
                        <ArrowRight className="size-4 text-faint transition group-hover:translate-x-0.5 group-hover:text-fg" />
                      </Link>
                    </li>
                  ))}
                </ul>
              </Card>
            )}
            <Card>
              <CardHeader title="Recent analysis" action={<Link to="/app/analysis" className="text-xs font-medium text-muted hover:text-fg">All reports</Link>} />
              {d.reports.length === 0 ? (
                <div className="px-5 py-8 text-sm text-muted">Health checks and job matches you run will appear here.</div>
              ) : (
                <ul className="divide-y divide-line">
                  {d.reports.map((r) => (
                    <li key={r.id}>
                      <Link to={`/app/reports/${r.id}`} className="flex items-center gap-4 px-5 py-3 transition-colors hover:bg-surface-2">
                        {r.kind === "match" ? <Target className="size-4 text-muted" /> : <Activity className="size-4 text-muted" />}
                        <span className="min-w-0 flex-1">
                          <span className="block truncate text-sm font-medium">{r.kind === "match" ? `Match · ${r.job_title}` : `Health check · ${r.resume_title ?? "uploaded file"}`}</span>
                          <span className="block text-xs text-muted">{formatDateTime(r.created_at)}</span>
                        </span>
                        <span className="text-right">
                          <span className="block font-mono text-lg tabular-nums">{r.kind === "match" ? r.match_score : r.quality_score}</span>
                          <span className="block text-[10px] uppercase tracking-wide text-muted">{r.kind === "match" ? "match" : "quality"}</span>
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          </div>

          <div className="min-w-0 space-y-5">
            {d.profile.completion.percent < 100 && (
              <Card className="p-5">
                <div className="flex items-baseline justify-between">
                  <p className="text-sm font-semibold">Career profile</p>
                  <span className="font-mono text-sm tabular-nums">{d.profile.completion.percent}%</span>
                </div>
                <div className="mt-3 h-1 overflow-hidden rounded-full bg-surface-3">
                  <div className="h-full rounded-full bg-ink" style={{ width: `${d.profile.completion.percent}%` }} />
                </div>
                <p className="mt-3 text-xs leading-relaxed text-muted">A complete profile personalises summaries, interview questions and suggestions.</p>
                <LinkButton to={d.profile.onboarding_completed ? "/app/profile" : "/app/onboarding"} variant="secondary" size="sm" className="mt-4 w-full">
                  Complete profile
                </LinkButton>
              </Card>
            )}
            <Card>
              <CardHeader title="Application pipeline" description={`${d.applications_total} tracked`} action={<Link to="/app/applications" className="text-xs font-medium text-muted hover:text-fg">Open</Link>} />
              <div className="p-5">
                <BarList rows={STAGES.map(([k, l]) => ({ label: l, value: d.pipeline[k] ?? 0, to: `/app/applications?status=${k}` }))} emptyLabel="No active applications yet." />
              </div>
            </Card>
            <Card>
              <CardHeader title="Coming up" description="Next 14 days" />
              <ul className="divide-y divide-line">
                {d.deadlines.length === 0 && d.upcoming.length === 0 && <li className="px-5 py-6 text-sm text-muted">No deadlines or reminders in the next two weeks.</li>}
                {d.deadlines.map((x) => {
                  const days = daysUntil(x.deadline);
                  return (
                    <li key={`d${x.id}`}>
                      <Link to={`/app/applications?open=${x.id}`} className="flex items-center gap-3 px-5 py-3 hover:bg-surface-2">
                        <CalendarClock className="size-4 text-warning" />
                        <span className="min-w-0 flex-1">
                          <span className="block truncate text-sm font-medium">{x.company} deadline</span>
                          <span className="block truncate text-xs text-muted">{x.role}</span>
                        </span>
                        <Badge tone={days != null && days <= 3 ? "warning" : "neutral"}>{days === 0 ? "Today" : `${days}d`}</Badge>
                      </Link>
                    </li>
                  );
                })}
                {d.upcoming.map((r) => (
                  <li key={`r${r.id}`}>
                    <Link to={r.application ? `/app/applications?open=${r.application}` : "/app/applications"} className="flex items-center gap-3 px-5 py-3 hover:bg-surface-2">
                      <CalendarClock className="size-4 text-muted" />
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-sm font-medium">{r.title}</span>
                        <span className="block text-xs text-muted">{formatDateTime(r.due_at)}</span>
                      </span>
                    </Link>
                  </li>
                ))}
              </ul>
            </Card>
          </div>
        </div>
      )}

      {templates.data && (
        <section>
          <SectionLabel action={<Link to="/app/templates" className="inline-flex items-center gap-1 text-xs font-medium text-muted hover:text-fg">Gallery <ArrowUpRight className="size-3.5" /></Link>}>
            Templates
          </SectionLabel>
          <div className="scrollbar-thin flex gap-5 overflow-x-auto pb-3">
            {templates.data.map((t) => (
              <Link key={t.slug} to="/app/templates" className="group w-[130px] shrink-0">
                <div className="rounded-md border border-line bg-bg-subtle p-2 transition group-hover:border-line-strong">
                  <ScaledPreview content={SAMPLE_RESUME} style={t.style} showBreaks={false} />
                </div>
                <p className="mt-2 text-[12.5px] font-medium">{t.name}</p>
                <p className="font-mono text-[10px] text-muted">{t.category}</p>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
