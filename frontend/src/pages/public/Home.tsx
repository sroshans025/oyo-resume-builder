import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import * as Accordion from "@radix-ui/react-accordion";
import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, ArrowUpRight, Check, Minus, Plus, TriangleAlert } from "lucide-react";
import { LinkButton } from "@/components/ui/Button";
import { ScaledPreview } from "@/components/resume/ResumePreview";
import { api } from "@/lib/api";
import { SAMPLE_RESUME } from "@/lib/sample";
import type { ExampleResume, Template } from "@/lib/types";
import { cn } from "@/lib/utils";

const reveal = {
  initial: { opacity: 0, y: 12 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: "-80px" },
  transition: { duration: 0.5, ease: [0.2, 0.7, 0.2, 1] as const },
};

export default function Home() {
  const templates = useQuery({ queryKey: ["templates"], queryFn: () => api.get<Template[]>("/templates/") });
  return (
    <>
      <Hero templates={templates.data ?? []} />
      <TemplateRibbon templates={templates.data ?? []} />
      <Workflow />
      <FeatureIndex />
      <ExamplesStrip />
      <Principles />
      <FAQ />
      <FinalCTA />
    </>
  );
}

/* ---- Hero ------------------------------------------------------------------------------ */
const FALLBACK_STYLES = [
  { name: "Ledger", style: { accent: "#1e3a5f", header: "split", date_align: "right" } },
  { name: "Canvas", style: { accent: "#7c3a5c", header: "band", heading: "accent-bar", date_align: "right" } },
  { name: "Folio", style: { font: "serif", accent: "#44403c", heading: "bold", density: "spacious", date_align: "right" } },
] as const;

function Hero({ templates }: { templates: Template[] }) {
  const cycle = templates.length ? templates.filter((t) => ["ledger", "canvas", "folio", "meridian", "summit"].includes(t.slug)) : [];
  const slides = cycle.length ? cycle.map((t) => ({ name: t.name, style: t.style })) : FALLBACK_STYLES.map((f) => ({ ...f, style: f.style as Template["style"] }));
  const [i, setI] = useState(0);
  useEffect(() => {
    const id = window.setInterval(() => setI((n) => n + 1), 3800);
    return () => window.clearInterval(id);
  }, []);
  const slide = slides[i % slides.length];

  return (
    <section className="relative overflow-hidden border-b border-line">
      <div className="mx-auto grid max-w-[1200px] gap-14 px-5 pb-20 pt-14 sm:px-8 lg:grid-cols-[1.05fr_0.95fr] lg:gap-10 lg:pb-0 lg:pt-20">
        <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6 }} className="lg:pb-24">
          <p className="eyebrow flex items-center gap-2">
            <span className="size-1.5 rounded-full bg-brand-500" aria-hidden /> Resume builder · ATS check · Job match
          </p>
          <h1 className="display mt-6 text-[50px] leading-[0.98] text-balance sm:text-[66px] lg:text-[74px]">
            A resume that reads well
            <span className="block italic text-muted">to people and parsers.</span>
          </h1>
          <p className="mt-7 max-w-[30rem] text-[16.5px] leading-relaxed text-fg-2">
            Write with a live preview, check every page against clear ATS and quality rules, and tailor to each job
            description — with AI help that only ever works from your own facts.
          </p>
          <div className="mt-9 flex flex-wrap items-center gap-3">
            <LinkButton to="/register" size="lg" iconRight={<ArrowRight />}>Build my resume</LinkButton>
            <LinkButton to="/examples" size="lg" variant="secondary">See examples</LinkButton>
          </div>
          <ul className="mt-10 flex flex-wrap gap-x-6 gap-y-2 text-[13px] text-muted">
            {["Free to start", "PDF & Word export", "9 ATS-safe templates", "No third-party AI"].map((t) => (
              <li key={t} className="flex items-center gap-1.5">
                <Check className="size-3.5 text-success" aria-hidden /> {t}
              </li>
            ))}
          </ul>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8, delay: 0.1 }} className="relative lg:self-end" aria-hidden>
          <div className="relative mx-auto max-w-[460px] lg:mr-0 lg:translate-y-6">
            <div className="absolute -left-3 top-6 h-full w-full rotate-[-3deg] rounded-[2px] border border-line bg-surface-2" />
            <AnimatePresence mode="wait">
              <motion.div key={slide.name} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -6 }} transition={{ duration: 0.35 }} className="relative">
                <ScaledPreview content={SAMPLE_RESUME} style={slide.style} showBreaks={false} />
              </motion.div>
            </AnimatePresence>
            <div className="absolute -left-8 top-[38%] hidden rounded-md border border-line bg-surface px-3 py-2 shadow-[var(--shadow-lift)] sm:block">
              <p className="eyebrow text-[9.5px]">Template</p>
              <AnimatePresence mode="wait">
                <motion.p key={slide.name} initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="display text-[22px] leading-tight">
                  {slide.name}
                </motion.p>
              </AnimatePresence>
            </div>
            <div className="absolute -right-4 bottom-24 hidden w-[220px] rounded-md border border-line bg-surface p-3.5 shadow-[var(--shadow-lift)] sm:block">
              <p className="eyebrow text-[9.5px]">ATS check · sample</p>
              <ul className="mt-2.5 space-y-1.5 text-[12.5px]">
                <li className="flex items-center gap-2"><Check className="size-3.5 text-success" /> Standard headings</li>
                <li className="flex items-center gap-2"><Check className="size-3.5 text-success" /> Dates on every role</li>
                <li className="flex items-center gap-2"><Check className="size-3.5 text-success" /> Selectable text</li>
                <li className="flex items-center gap-2"><TriangleAlert className="size-3.5 text-warning" /> Add 2 more skills</li>
              </ul>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
}

/* ---- Templates ------------------------------------------------------------------------- */
function TemplateRibbon({ templates }: { templates: Template[] }) {
  if (!templates.length) return null;
  return (
    <section className="border-b border-line bg-bg-subtle py-16">
      <div className="mx-auto flex max-w-[1200px] items-end justify-between gap-6 px-5 sm:px-8">
        <div>
          <p className="eyebrow">Templates</p>
          <h2 className="display mt-2 text-[36px] leading-tight">Nine layouts. One rule: stay readable.</h2>
        </div>
        <Link to="/templates" className="hidden shrink-0 items-center gap-1 text-sm font-medium text-fg-2 hover:text-fg sm:inline-flex">
          All templates <ArrowUpRight className="size-4" />
        </Link>
      </div>
      <div className="scrollbar-thin mt-10 flex snap-x gap-6 overflow-x-auto px-5 pb-4 sm:px-8 xl:px-[max(2rem,calc((100vw_-_1200px)/2_+_2rem))]">
        {templates.map((t, idx) => (
          <motion.div key={t.slug} {...reveal} transition={{ ...reveal.transition, delay: idx * 0.04 }} className="w-[200px] shrink-0 snap-start">
            <Link to="/templates" className="group block">
              <div className="transition duration-300 group-hover:-translate-y-1">
                <ScaledPreview content={SAMPLE_RESUME} style={t.style} showBreaks={false} />
              </div>
              <p className="mt-3 flex items-baseline justify-between text-sm">
                <span className="font-medium">{t.name}</span>
                <span className="font-mono text-[11px] text-muted">{t.category}</span>
              </p>
            </Link>
          </motion.div>
        ))}
      </div>
    </section>
  );
}

/* ---- Workflow ---------------------------------------------------------------------------- */
const STEPS = [
  { n: "01", title: "Write", text: "Guided sections with a live, page-accurate preview. Drag to reorder, hide what doesn't fit, and autosave every change." },
  { n: "02", title: "Check", text: "A live score panel runs ATS and quality checks as you edit — each with a plain explanation and a fix." },
  { n: "03", title: "Tailor", text: "Paste a job description to see which keywords your resume proves, which it only lists, and which are missing." },
  { n: "04", title: "Send", text: "Export a text-selectable PDF or Word file, print, or share a private link with optional download." },
];

function Workflow() {
  return (
    <section className="mx-auto max-w-[1200px] px-5 py-24 sm:px-8">
      <motion.div {...reveal} className="max-w-2xl">
        <p className="eyebrow">How it works</p>
        <h2 className="display mt-2 text-[42px] leading-[1.05]">From blank page to a version you'd send today.</h2>
      </motion.div>
      <ol className="mt-14 grid gap-px overflow-hidden rounded-lg border border-line bg-line md:grid-cols-2 lg:grid-cols-4">
        {STEPS.map((s, i) => (
          <motion.li key={s.n} {...reveal} transition={{ ...reveal.transition, delay: i * 0.06 }} className="bg-surface p-6">
            <span className="font-mono text-xs text-muted">{s.n}</span>
            <h3 className="display mt-8 text-[28px]">{s.title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-muted">{s.text}</p>
          </motion.li>
        ))}
      </ol>
    </section>
  );
}

/* ---- Feature index ------------------------------------------------------------------------ */
const FEATURES: [string, string][] = [
  ["Design controls", "Accent colour, typeface, size, spacing, header style, date alignment, A4 or US Letter — per resume."],
  ["Version history", "Immutable snapshots on every export, side-by-side diffs and one-click restore."],
  ["Import anything", "PDF, Word, or your LinkedIn “Save to PDF” profile — reviewed before anything is saved."],
  ["Writing Studio", "Summaries, bullet rewrites, action verbs and proofreading. Labelled drafts you accept or ignore."],
  ["Cover letters", "Drafted from your resume and the job description, edited in place, exported with your resume."],
  ["Application tracker", "A board for every application, linked to the exact resume version and letter you sent."],
  ["Interview practice", "Questions from the job and your resume, a STAR builder and a transparent rubric."],
  ["Private sharing", "Expiring, revocable review links with comments and optional PDF download."],
];

function FeatureIndex() {
  return (
    <section className="border-y border-line bg-surface">
      <div className="mx-auto grid max-w-[1200px] gap-12 px-5 py-24 sm:px-8 lg:grid-cols-[0.8fr_1.2fr]">
        <motion.div {...reveal} className="lg:sticky lg:top-28 lg:self-start">
          <p className="eyebrow">Everything included</p>
          <h2 className="display mt-2 text-[42px] leading-[1.05]">The whole job search, in one quiet workspace.</h2>
          <p className="mt-5 max-w-sm text-[15px] leading-relaxed text-muted">
            AI Resume Builder starts with the resume and follows it through every application — without turning into a dashboard of noise.
          </p>
          <LinkButton to="/features" variant="secondary" className="mt-8" iconRight={<ArrowRight />}>Explore features</LinkButton>
        </motion.div>
        <dl className="divide-y divide-line border-y border-line">
          {FEATURES.map(([title, text], i) => (
            <motion.div key={title} {...reveal} transition={{ ...reveal.transition, delay: (i % 4) * 0.04 }} className="grid gap-2 py-5 sm:grid-cols-[180px_1fr] sm:gap-8">
              <dt className="text-[15px] font-medium">{title}</dt>
              <dd className="text-[14.5px] leading-relaxed text-muted">{text}</dd>
            </motion.div>
          ))}
        </dl>
      </div>
    </section>
  );
}

/* ---- Examples ----------------------------------------------------------------------------- */
function ExamplesStrip() {
  const q = useQuery({ queryKey: ["examples"], queryFn: () => api.get<ExampleResume[]>("/examples/"), staleTime: Infinity });
  if (!q.data?.length) return null;
  return (
    <section className="mx-auto max-w-[1200px] px-5 py-24 sm:px-8">
      <motion.div {...reveal} className="flex flex-wrap items-end justify-between gap-6">
        <div className="max-w-xl">
          <p className="eyebrow">Examples</p>
          <h2 className="display mt-2 text-[42px] leading-[1.05]">Start from a resume written for your field.</h2>
        </div>
        <LinkButton to="/examples" variant="ghost" iconRight={<ArrowUpRight />}>Browse all examples</LinkButton>
      </motion.div>
      <div className="mt-10 flex flex-wrap gap-2">
        {q.data.map((e) => (
          <Link key={e.slug} to={`/examples#${e.slug}`} className="group inline-flex items-center gap-2 rounded-full border border-line bg-surface py-2 pl-4 pr-3 text-sm transition hover:border-fg">
            {e.profession}
            <span className="font-mono text-[10.5px] text-muted">{e.field}</span>
            <ArrowRight className="size-3.5 text-faint transition group-hover:translate-x-0.5 group-hover:text-fg" />
          </Link>
        ))}
      </div>
    </section>
  );
}

/* ---- Principles ------------------------------------------------------------------------------ */
const PRINCIPLES = [
  ["Your facts, never invented", "AI drafts are labelled and checked: numbers that aren't in your input become a visible placeholder, unfamiliar skills are flagged."],
  ["Private by default", "Files are stored privately behind short-lived signed links. Share only when you choose; revoke any time."],
  ["Built in-house", "Scoring and parsing models are trained by Infyro from scratch — no third-party AI services, no downloaded models. Your data trains them only if you opt in."],
  ["Scores that explain themselves", "Every score shows its formula and evidence. None of them promise interviews or offers."],
];

function Principles() {
  return (
    <section className="bg-ink text-ink-fg">
      <div className="mx-auto max-w-[1200px] px-5 py-24 sm:px-8">
        <motion.div {...reveal} className="max-w-2xl">
          <p className="font-mono text-[11px] uppercase tracking-[0.12em] opacity-60">Principles</p>
          <h2 className="display mt-2 text-[42px] leading-[1.05] text-ink-fg">Honest by design.</h2>
        </motion.div>
        <div className="mt-14 grid gap-x-10 gap-y-10 border-t border-current/15 pt-10 sm:grid-cols-2 lg:grid-cols-4">
          {PRINCIPLES.map(([title, text], i) => (
            <motion.div key={title} {...reveal} transition={{ ...reveal.transition, delay: i * 0.05 }}>
              <span className="font-mono text-xs opacity-50">0{i + 1}</span>
              <h3 className="mt-3 text-[16px] font-medium text-ink-fg">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed opacity-70">{text}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}

/* ---- FAQ ---------------------------------------------------------------------------------------- */
export const FAQS = [
  ["Will AI Resume Builder make up achievements or skills?", "No. AI suggestions are drafts grounded in what you provide. Numbers that don't appear in your input are replaced with a visible placeholder, unfamiliar skills are flagged, and nothing is saved until you accept it."],
  ["Is it ATS-friendly?", "Every template is single-column with standard headings and real, selectable text. The built-in ATS check explains anything that commonly trips up parsers — unusual headings, missing dates, thin skills — and how to fix it."],
  ["Does a high score mean I'll get an interview?", "No. Scores are estimates of resume quality and job-description coverage based on documented rules. They don't reproduce any employer's screening system and can't predict hiring decisions."],
  ["Does my resume get sent to an AI company?", "No. Writing help comes from a built-in assistant, and scoring and parsing use models Infyro trains in-house. Nothing is sent to third-party AI services, and your content helps train Infyro's models only if you opt in under Settings → Privacy."],
  ["Can I import my existing resume or LinkedIn profile?", "Yes — upload a PDF or DOCX, or the PDF LinkedIn generates from “More → Save to PDF” on your profile. You review the extracted sections before a new resume is created; existing resumes are never overwritten."],
  ["Who can see my resume?", "Only you. You can create time-limited, revocable share links for a coach or reviewer, choose whether contact details are included, and whether the PDF can be downloaded."],
  ["Can I delete my data?", "Yes. Export everything as a ZIP or permanently delete your account from Settings. Retention exceptions (anonymised audit records, backups) are disclosed there."],
] as const;

function FAQ() {
  return (
    <section className="mx-auto grid max-w-[1200px] gap-12 px-5 py-24 sm:px-8 lg:grid-cols-[0.8fr_1.2fr]">
      <div>
        <p className="eyebrow">FAQ</p>
        <h2 className="display mt-2 text-[42px] leading-[1.05]">Questions, answered.</h2>
      </div>
      <Accordion.Root type="single" collapsible className="border-t border-line">
        {FAQS.map(([q, a]) => (
          <Accordion.Item key={q} value={q} className="border-b border-line">
            <Accordion.Header>
              <Accordion.Trigger className="group flex w-full items-center justify-between gap-4 py-5 text-left text-[15.5px] font-medium">
                {q}
                <Plus className="size-4 shrink-0 text-muted group-data-[state=open]:hidden" aria-hidden />
                <Minus className="hidden size-4 shrink-0 text-muted group-data-[state=open]:block" aria-hidden />
              </Accordion.Trigger>
            </Accordion.Header>
            <Accordion.Content className={cn("overflow-hidden pb-5 pr-8 text-[14.5px] leading-relaxed text-muted")}>{a}</Accordion.Content>
          </Accordion.Item>
        ))}
      </Accordion.Root>
    </section>
  );
}

function FinalCTA() {
  return (
    <section className="border-t border-line">
      <div className="mx-auto flex max-w-[1200px] flex-col items-start justify-between gap-8 px-5 py-20 sm:px-8 md:flex-row md:items-end">
        <h2 className="display max-w-2xl text-[48px] leading-[1.02] sm:text-[56px]">
          Your next version is <em className="text-muted">one session away.</em>
        </h2>
        <div className="flex flex-wrap gap-3">
          <LinkButton to="/register" size="lg" iconRight={<ArrowRight />}>Create free account</LinkButton>
          <LinkButton to="/templates" size="lg" variant="secondary">Browse templates</LinkButton>
        </div>
      </div>
    </section>
  );
}
