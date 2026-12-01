import { useState } from "react";
import { ArrowRight, Check, Undo2 } from "lucide-react";
import { LinkButton } from "@/components/ui/Button";
import { cn } from "@/lib/utils";

/**
 * Hero: an interactive sample resume on a colour stage. The sample shows three
 * checks the product really runs (heading names, weak openers, missing results); applying a fix rewrites the text.
 * Everything on the stage is sample content and is labelled as such.
 */
type Fix = { id: string; before: string; after: string; title: string; note: string };

const FIXES: Fix[] = [
  {
    id: "heading",
    before: "My journey",
    after: "Experience",
    title: "Non-standard heading",
    note: "Applicant tracking systems look for standard section names. “Experience” is read correctly; “My journey” may be skipped.",
  },
  {
    id: "opener",
    before: "Responsible for building weekly sales dashboards",
    after: "Built weekly sales dashboards for store managers",
    title: "Weak opening",
    note: "“Responsible for” describes a duty, not what you did. Start with the action.",
  },
  {
    id: "result",
    before: "Improved report load times",
    after: "Cut report load time by [add a real metric]",
    title: "No result stated",
    note: "Say how much it improved. The placeholder stays until you type a figure you can stand behind — nothing is invented for you.",
  },
];

export function Hero() {
  const [active, setActive] = useState("opener");
  const [applied, setApplied] = useState<Record<string, boolean>>({});
  const fixed = FIXES.filter((f) => applied[f.id]).length;
  const current = FIXES.find((f) => f.id === active) ?? FIXES[0];
  const toggle = (id: string) => setApplied((a) => ({ ...a, [id]: !a[id] }));

  const mark = (f: Fix) => {
    const done = !!applied[f.id];
    return (
      <button
        type="button"
        onClick={() => setActive(f.id)}
        aria-pressed={active === f.id}
        className={cn(
          "rounded-[2px] px-0.5 text-left transition-colors focus-visible:outline-offset-1",
          done ? "bg-[#cfe9d8]" : "bg-[#ffe27a]",
          active === f.id && "outline outline-2 outline-offset-1 outline-[#1d3fb8]",
        )}
      >
        {done ? f.after : f.before}
      </button>
    );
  };

  return (
    <section className="border-b border-line">
      <div className="mx-auto grid max-w-[1200px] items-center gap-14 px-5 pb-20 pt-12 sm:px-8 lg:min-h-[680px] lg:grid-cols-[minmax(0,0.92fr)_minmax(0,1.08fr)] lg:gap-12 lg:pb-24 lg:pt-14">
        <div className="max-w-[35rem]">
          <h1 className="display text-[46px] leading-[1.02] text-balance sm:text-[64px] lg:text-[68px]">Write a resume that gets read.</h1>
          <p className="mt-7 max-w-[31rem] text-[18px] leading-[1.6] text-fg-2">
            Build it with a live preview, check it against clear ATS and quality rules, and tailor it to each job description.
            Writing help works only from the facts you give it.
          </p>
          <div className="mt-9 flex flex-wrap items-center gap-3">
            <LinkButton to="/register" size="lg" iconRight={<ArrowRight />}>Build my resume</LinkButton>
            <LinkButton to="/examples" size="lg" variant="secondary">See examples</LinkButton>
          </div>
          <p className="mt-8 text-[14.5px] text-muted">Free to start. PDF and Word export. Nothing sent to third-party AI.</p>
        </div>

        <div className="relative lg:pr-[200px]" role="group" aria-label="Sample resume check">
          <div className="relative overflow-hidden rounded-[28px] bg-[#1d3fb8] px-5 pb-12 pt-12 sm:px-10 sm:pb-16 sm:pt-16">
            <div className="relative mx-auto w-full max-w-[310px]">
              <div aria-hidden className="absolute inset-0 -rotate-[4deg] rounded-[3px] bg-white/45" />
              <div aria-hidden className="absolute inset-0 rotate-[3deg] rounded-[3px] bg-white/70" />
              <div className="paper relative z-10 rounded-[3px] px-6 py-7 font-resume-sans text-[11.5px] leading-[1.55] text-[#1a1a1a] shadow-[0_24px_50px_-20px_rgb(0_0_0/0.6)]">
                <p className="text-[18px] font-bold leading-tight">Jordan Lee</p>
                <p className="text-[#555]">Data analyst | jordan.lee@example.com | Leeds</p>

                <p className="mt-4 border-b border-[#cfcfcf] pb-0.5 text-[10.5px] font-bold">SUMMARY</p>
                <p className="mt-1.5">Analyst with three years in retail reporting, turning messy sales data into decisions.</p>

                <p className="mt-3.5 border-b border-[#cfcfcf] pb-0.5 text-[10.5px] font-bold">{mark(FIXES[0])}</p>
                <div className="mt-1.5 flex justify-between gap-3">
                  <p className="font-bold">Data Analyst, Northfield Retail</p>
                  <p className="shrink-0 text-[#555]">2022 – Present</p>
                </div>
                <ul className="mt-1 list-disc space-y-1 pl-4">
                  <li>{mark(FIXES[1])}</li>
                  <li>{mark(FIXES[2])}</li>
                  <li>Moved monthly stock reporting from spreadsheets to a shared SQL view</li>
                </ul>

                <p className="mt-3.5 border-b border-[#cfcfcf] pb-0.5 text-[10.5px] font-bold">SKILLS</p>
                <p className="mt-1.5">Python, SQL, Tableau, Excel</p>
              </div>
            </div>
          </div>

          <aside className="relative z-20 mx-auto mt-4 w-full max-w-[340px] rounded-xl border border-line bg-surface p-4 shadow-[var(--shadow-lift)] sm:max-w-[420px] lg:absolute lg:right-0 lg:top-20 lg:mx-0 lg:mt-0 lg:w-[250px]">
            <div className="flex items-baseline justify-between gap-2">
              <h2 className="text-[14px] font-semibold">Resume check</h2>
              <p className="text-[12.5px] text-muted" aria-live="polite">{fixed} of {FIXES.length} fixed</p>
            </div>
            <p className="mt-0.5 text-[12px] text-muted">Sample resume. Select a highlight.</p>
            <ul className="mt-3 space-y-0.5">
              {FIXES.map((f) => (
                <li key={f.id}>
                  <button
                    type="button"
                    onClick={() => setActive(f.id)}
                    className={cn("flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left text-[13px] transition-colors hover:bg-surface-3", active === f.id && "bg-surface-3 font-medium")}
                  >
                    <span className={cn("grid size-4 shrink-0 place-items-center rounded-full border", applied[f.id] ? "border-success bg-success text-white" : "border-line-strong")} aria-hidden>
                      {applied[f.id] && <Check className="size-3" />}
                    </span>
                    <span className="min-w-0 flex-1 truncate">{f.title}</span>
                  </button>
                </li>
              ))}
            </ul>
            <div className="mt-3 border-t border-line pt-3" aria-live="polite">
              <p className="text-[13px] leading-relaxed text-fg-2">{current.note}</p>
              <button
                type="button"
                onClick={() => toggle(current.id)}
                className={cn(
                  "mt-3 inline-flex h-8 items-center gap-1.5 rounded-md px-3 text-[13px] font-medium transition-colors",
                  applied[current.id] ? "border border-line-strong text-fg-2 hover:bg-surface-3" : "bg-ink text-ink-fg hover:bg-ink-hover",
                )}
              >
                {applied[current.id] ? (
                  <>
                    <Undo2 className="size-3.5" aria-hidden /> Undo fix
                  </>
                ) : (
                  "Apply fix"
                )}
              </button>
            </div>
          </aside>
        </div>
      </div>
    </section>
  );
}
