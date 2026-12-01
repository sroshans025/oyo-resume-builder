import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Info } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { useMe } from "@/lib/auth";
import type { ExampleResume, Resume, Template } from "@/lib/types";
import { cn } from "@/lib/utils";
import { ScaledPreview } from "@/components/resume/ResumePreview";
import { Button, LinkButton } from "@/components/ui/Button";
import { ErrorState, Skeleton } from "@/components/ui/Feedback";
import { Select } from "@/components/ui/Form";
import { PageHeader } from "@/components/ui/Layout";

export function ExampleLibrary({ inApp }: { inApp?: boolean }) {
  const { data: user } = useMe();
  const navigate = useNavigate();
  const location = useLocation();
  const qc = useQueryClient();
  const examples = useQuery({ queryKey: ["examples"], queryFn: () => api.get<ExampleResume[]>("/examples/"), staleTime: Infinity });
  const templates = useQuery({ queryKey: ["templates"], queryFn: () => api.get<Template[]>("/templates/") });
  const [slug, setSlug] = useState<string>(() => location.hash.slice(1));
  const [template, setTemplate] = useState<string>("");
  const list = examples.data ?? [];
  const current = list.find((e) => e.slug === slug) ?? list[0];

  useEffect(() => {
    if (current) setTemplate(current.template);
  }, [current]);

  const create = useMutation({
    mutationFn: () => api.post<Resume>("/resumes/from-example/", { slug: current!.slug, template }),
    onSuccess: (r) => {
      qc.invalidateQueries({ queryKey: ["resumes"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Resume created from the example", { description: "Your name and email replaced the example's. Edit everything else to make it yours." });
      navigate(`/app/resumes/${r.id}`);
    },
  });
  const style = templates.data?.find((t) => t.slug === template)?.style;

  if (examples.error) return <ErrorState error={examples.error} onRetry={() => examples.refetch()} />;

  return (
    <div className="grid gap-8 lg:grid-cols-[260px_minmax(0,1fr)]">
      <nav aria-label="Professions" className="lg:sticky lg:top-24 lg:self-start">
        <div className="lg:hidden">
          <Select aria-label="Choose a profession" value={current?.slug ?? ""} onChange={(e) => setSlug(e.target.value)}>
            {list.map((e) => <option key={e.slug} value={e.slug}>{e.profession}</option>)}
          </Select>
        </div>
        <ul className="hidden border-t border-line lg:block">
          {examples.isLoading && Array.from({ length: 6 }).map((_, i) => <li key={i} className="border-b border-line py-3"><Skeleton className="h-4 w-2/3" /></li>)}
          {list.map((e) => (
            <li key={e.slug} className="border-b border-line">
              <button
                onClick={() => {
                  setSlug(e.slug);
                  window.history.replaceState(null, "", `#${e.slug}`);
                }}
                className={cn("group flex w-full items-baseline justify-between gap-3 py-3 text-left transition-colors", current?.slug === e.slug ? "text-fg" : "text-muted hover:text-fg")}
                aria-current={current?.slug === e.slug}
              >
                <span className={cn("text-[15px]", current?.slug === e.slug && "font-medium")}>{e.profession}</span>
                <span className="font-mono text-[10.5px] uppercase tracking-wide text-faint">{e.field}</span>
              </button>
            </li>
          ))}
        </ul>
      </nav>

      <div className="min-w-0">
        {current ? (
          <div className="grid gap-8 xl:grid-cols-[minmax(0,1fr)_260px]">
            <div className="rounded-lg border border-line bg-bg-subtle p-4 sm:p-8">
              <div className="mx-auto max-w-[620px]">
                <ScaledPreview content={current.content} style={style} showBreaks={false} />
              </div>
            </div>
            <aside className="space-y-5 xl:sticky xl:top-24 xl:self-start">
              <div>
                <p className="eyebrow">Example</p>
                <h2 className="display mt-1 text-[32px] leading-tight">{current.profession}</h2>
              </div>
              <div>
                <label className="text-[13px] font-medium" htmlFor="example-template">Template</label>
                <Select id="example-template" className="mt-1.5" value={template} onChange={(e) => setTemplate(e.target.value)}>
                  {templates.data?.map((t) => <option key={t.slug} value={t.slug}>{t.name} — {t.category}</option>)}
                </Select>
              </div>
              {inApp || user ? (
                <Button className="w-full" size="lg" loading={create.isPending} onClick={() => create.mutate()} iconRight={<ArrowRight />}>
                  Use this example
                </Button>
              ) : (
                <LinkButton to={`/register?next=${encodeURIComponent(`/app/examples#${current.slug}`)}`} className="w-full" size="lg" iconRight={<ArrowRight />}>
                  Sign up to use it
                </LinkButton>
              )}
              <p className="flex gap-2 text-xs leading-relaxed text-muted">
                <Info className="mt-px size-3.5 shrink-0" aria-hidden />
                Illustrative content for structure and tone. Your own name and email replace the example's, and contact details are cleared — replace
                every achievement with your real experience before you send it.
              </p>
            </aside>
          </div>
        ) : (
          <Skeleton className="h-[600px] w-full rounded-lg" />
        )}
      </div>
    </div>
  );
}

export default function Examples() {
  return (
    <div className="mx-auto max-w-[1200px] px-5 py-16 sm:px-8 lg:py-20">
      <div className="mb-12 max-w-2xl">
        <p className="eyebrow">Examples</p>
        <h1 className="display mt-3 text-[52px] leading-[1.02]">Resume examples, by profession.</h1>
        <p className="mt-5 text-[15.5px] leading-relaxed text-muted">
          Realistic starting points showing how strong resumes in each field are structured — what to lead with, how specific to be, and which
          sections matter. Pick one, switch the template, and make it yours.
        </p>
      </div>
      <ExampleLibrary />
    </div>
  );
}

export function AppExamples() {
  return (
    <div>
      <PageHeader title="Examples" description="Start from a profession-specific example. Your name and email replace the example's; everything else is yours to rewrite." />
      <ExampleLibrary inApp />
    </div>
  );
}
