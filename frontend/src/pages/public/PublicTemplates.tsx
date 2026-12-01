import { useMemo, useState, type ReactNode } from "react";
import { useQuery } from "@tanstack/react-query";
import { Check } from "lucide-react";
import { api } from "@/lib/api";
import type { Template } from "@/lib/types";
import { SAMPLE_RESUME } from "@/lib/sample";
import { ScaledPreview } from "@/components/resume/ResumePreview";
import { ErrorState, SkeletonCards } from "@/components/ui/Feedback";
import { LinkButton } from "@/components/ui/Button";
import { cn } from "@/lib/utils";

export function TemplateCard({ t, action, active }: { t: Template; action?: ReactNode; active?: boolean }) {
  return (
    <div className={cn("group flex flex-col", active && "")}>
      <div className={cn("relative rounded-lg border bg-bg-subtle p-6 transition-colors", active ? "border-fg" : "border-line group-hover:border-line-strong")}>
        <span className="absolute right-3 top-3 z-10 rounded bg-surface/90 px-1.5 py-0.5 font-mono text-[9.5px] uppercase tracking-wider text-muted">Sample</span>
        <div className="mx-auto max-w-[260px] transition duration-300 group-hover:-translate-y-1">
          <ScaledPreview content={SAMPLE_RESUME} style={t.style} showBreaks={false} />
        </div>
      </div>
      <div className="flex flex-1 flex-col pt-4">
        <div className="flex items-baseline justify-between gap-2">
          <h3 className="display text-[24px] leading-none">{t.name}</h3>
          <span className="font-mono text-[11px] text-muted">{t.category}</span>
        </div>
        <p className="mt-2 text-sm leading-relaxed text-muted">{t.description}</p>
        <p className="mt-3 flex gap-1.5 text-xs leading-relaxed text-fg-2">
          <Check className="mt-px size-3.5 shrink-0 text-success" aria-hidden /> {t.ats_notes}
        </p>
        <p className="mt-1 text-xs text-muted">Best for: {t.best_for}</p>
        {action && <div className="mt-4 flex gap-2">{action}</div>}
      </div>
    </div>
  );
}

export function useTemplateFilter(templates: Template[] | undefined) {
  const [category, setCategory] = useState("All");
  const categories = useMemo(() => ["All", ...Array.from(new Set((templates ?? []).map((t) => t.category)))], [templates]);
  const shown = (templates ?? []).filter((t) => category === "All" || t.category === category);
  const filter = (
    <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter by category">
      {categories.map((c) => (
        <button
          key={c}
          onClick={() => setCategory(c)}
          aria-pressed={category === c}
          className={cn(
            "rounded-full border px-3 py-1 text-[13px] transition-colors",
            category === c ? "border-fg bg-fg text-bg" : "border-line bg-surface text-fg-2 hover:border-line-strong",
          )}
        >
          {c}
        </button>
      ))}
    </div>
  );
  return { shown, filter };
}

export default function PublicTemplates() {
  const q = useQuery({ queryKey: ["templates"], queryFn: () => api.get<Template[]>("/templates/") });
  const { shown, filter } = useTemplateFilter(q.data);
  return (
    <div className="mx-auto max-w-[1200px] px-5 py-16 sm:px-8 lg:py-20">
      <div className="max-w-2xl">
        <p className="eyebrow">Templates</p>
        <h1 className="display mt-3 text-[52px] leading-[1.02]">Readable, ATS-safe layouts.</h1>
        <p className="mt-5 text-[15.5px] leading-relaxed text-muted">
          Every template is single-column with standard headings and real, selectable text — so it reads in the same order for people and
          parsers. Switch any time without losing content, then fine-tune colour, type, spacing and page size.
        </p>
      </div>
      <div className="mt-10">{filter}</div>
      <div className="mt-10">
        {q.isLoading ? (
          <SkeletonCards count={3} />
        ) : q.error ? (
          <ErrorState error={q.error} onRetry={() => q.refetch()} />
        ) : (
          <div className="grid gap-x-8 gap-y-14 sm:grid-cols-2 lg:grid-cols-3">
            {shown.map((t) => (
              <TemplateCard key={t.slug} t={t} action={<LinkButton to="/register" size="sm" variant="secondary">Use {t.name}</LinkButton>} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
