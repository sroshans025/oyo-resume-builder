import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { ArrowRight, Check, ShieldCheck, Sparkles } from "lucide-react";
import { LinkButton } from "@/components/ui/Button";
import { ScaledPreview } from "@/components/resume/ResumePreview";
import { CountUp, ScoreRing, TiltCard } from "@/components/hero/Interactive";
import { NetworkCanvas } from "@/components/hero/NetworkCanvas";
import { SAMPLE_RESUME } from "@/lib/sample";
import type { Template } from "@/lib/types";

const FALLBACK_STYLES = [
  { name: "Ledger", style: { accent: "#1e3a5f", header: "split", date_align: "right" } },
  { name: "Canvas", style: { accent: "#7c3a5c", header: "band", heading: "accent-bar", date_align: "right" } },
  { name: "Folio", style: { font: "serif", accent: "#44403c", heading: "bold", density: "spacious", date_align: "right" } },
] as const;

const WORDS = ["gets past ATS.", "wins interviews.", "stands out.", "tells your story."];
const KEYWORDS = ["Python", "SQL", "Stakeholders", "A/B testing"];

export function Hero({ templates }: { templates: Template[] }) {
  const reduce = useReducedMotion();
  const cycle = templates.filter((t) => ["ledger", "canvas", "folio", "meridian", "summit"].includes(t.slug));
  const slides = cycle.length
    ? cycle.map((t) => ({ name: t.name, style: t.style }))
    : FALLBACK_STYLES.map((f) => ({ ...f, style: f.style as Template["style"] }));
  const [i, setI] = useState(0);
  const [w, setW] = useState(0);
  useEffect(() => {
    if (reduce) return;
    const a = window.setInterval(() => setI((n) => n + 1), 4200);
    const b = window.setInterval(() => setW((n) => n + 1), 2600);
    return () => {
      window.clearInterval(a);
      window.clearInterval(b);
    };
  }, [reduce]);
  const slide = slides[i % slides.length];

  // Cursor-following glow, written straight to CSS variables so it never re-renders React.
  const section = useRef<HTMLElement>(null);
  const onMove = (e: React.PointerEvent) => {
    const el = section.current;
    if (!el) return;
    const r = el.getBoundingClientRect();
    el.style.setProperty("--mx", `${e.clientX - r.left}px`);
    el.style.setProperty("--my", `${e.clientY - r.top}px`);
  };

  return (
    <section
      ref={section}
      onPointerMove={onMove}
      className="dark relative isolate overflow-hidden border-b border-line bg-[#050918] text-fg"
      style={{ ["--mx" as string]: "70%", ["--my" as string]: "30%" }}
    >
      <div className="pointer-events-none absolute inset-0 -z-10" aria-hidden>
        <div className="absolute -left-40 -top-40 size-[560px] rounded-full bg-brand-600/30 blur-[120px]" />
        <div className="absolute -right-32 top-1/3 size-[480px] rounded-full bg-cyan-glow/15 blur-[120px]" />
        <div className="grid-fade absolute inset-0" />
        <div
          className="absolute inset-0 opacity-80"
          style={{ background: "radial-gradient(520px circle at var(--mx) var(--my), rgb(79 124 255 / 0.20), transparent 60%)" }}
        />
        <NetworkCanvas className="absolute inset-0 size-full" />
      </div>

      <div className="mx-auto grid max-w-[1200px] items-center gap-14 px-5 pb-24 pt-32 sm:px-8 lg:grid-cols-[1.05fr_0.95fr] lg:gap-10 lg:pb-28 lg:pt-40">
        <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6 }}>
          <p className="glass inline-flex items-center gap-2 rounded-full py-1 pl-1.5 pr-3.5 text-[12.5px] text-fg-2">
            <span className="grid size-5 place-items-center rounded-full bg-brand-500 text-white">
              <Sparkles className="size-3" aria-hidden />
            </span>
            Built in-house · no third-party AI
          </p>
          <h1 className="display mt-7 text-[38px] leading-[1.08] sm:text-[54px] lg:text-[56px]">
            Build a resume that
            <span className="relative block min-h-[1.15em]">
              <AnimatePresence mode="wait">
                <motion.span
                  key={WORDS[w % WORDS.length]}
                  initial={reduce ? false : { opacity: 0, y: 18, filter: "blur(6px)" }}
                  animate={{ opacity: 1, y: 0, filter: "blur(0px)" }}
                  exit={reduce ? undefined : { opacity: 0, y: -18, filter: "blur(6px)" }}
                  transition={{ duration: 0.4 }}
                  className="text-shine absolute left-0 top-0 w-full pb-1"
                >
                  {WORDS[w % WORDS.length]}
                </motion.span>
              </AnimatePresence>
              <span className="invisible" aria-hidden>tells your story.</span>
            </span>
          </h1>
          <p className="mt-6 max-w-[32rem] text-[16.5px] leading-relaxed text-fg-2">
            Write with a live, page-accurate preview. Every page is checked against clear ATS and quality rules, and tailored to each
            job description — with writing help that only ever works from your own facts.
          </p>
          <div className="mt-9 flex flex-wrap items-center gap-3">
            <LinkButton to="/register" size="lg" iconRight={<ArrowRight />}>Build my resume</LinkButton>
            <LinkButton to="/examples" size="lg" variant="secondary">See examples</LinkButton>
          </div>

          <dl className="mt-12 grid max-w-md grid-cols-3 gap-6 border-t border-line pt-7">
            {[
              { n: 9, s: "", l: "ATS-safe templates" },
              { n: 3, s: "", l: "Export options" },
              { n: 0, s: "", l: "Third-party AI calls" },
            ].map((s) => (
              <div key={s.l}>
                <dt className="display text-[32px] leading-none tabular-nums text-fg">
                  <CountUp to={s.n} suffix={s.s} />
                </dt>
                <dd className="mt-2 text-[12.5px] leading-snug text-muted">{s.l}</dd>
              </div>
            ))}
          </dl>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.8, delay: 0.1 }} className="relative" aria-hidden>
          <TiltCard className="relative mx-auto max-w-[440px]">
            <div className="absolute -inset-5 rounded-[28px] bg-gradient-to-br from-brand-500/30 via-transparent to-cyan-glow/25 blur-2xl" />
            <div className="relative overflow-hidden rounded-[6px] shadow-[0_30px_80px_-20px_rgb(0_0_0/0.7)] ring-1 ring-white/10">
              <AnimatePresence mode="wait">
                <motion.div key={slide.name} initial={{ opacity: 0, x: 14 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -14 }} transition={{ duration: 0.4 }}>
                  <ScaledPreview content={SAMPLE_RESUME} style={slide.style} showBreaks={false} />
                </motion.div>
              </AnimatePresence>
            </div>

            <div className="glass absolute -left-16 top-[58%] hidden rounded-xl px-3.5 py-2.5 sm:block" style={{ transform: "translateZ(60px)", animation: reduce ? undefined : "float-y 6s ease-in-out infinite" }}>
              <p className="eyebrow text-[9.5px]">Template</p>
              <p className="display mt-0.5 text-[17px] leading-tight text-fg">{slide.name}</p>
            </div>

            <div className="glass absolute -right-5 top-[34%] hidden items-center gap-3 rounded-xl p-3 sm:flex" style={{ transform: "translateZ(80px)", animation: reduce ? undefined : "float-y 7s ease-in-out -2s infinite" }}>
              <ScoreRing value={92} />
              <div>
                <p className="eyebrow text-[9.5px]">ATS check · sample</p>
                <p className="mt-1 flex items-center gap-1.5 text-[12.5px] text-fg-2"><Check className="size-3.5 text-emerald-400" /> Standard headings</p>
                <p className="mt-0.5 flex items-center gap-1.5 text-[12.5px] text-fg-2"><Check className="size-3.5 text-emerald-400" /> Selectable text</p>
              </div>
            </div>

            <div className="glass absolute -bottom-6 left-4 hidden max-w-[300px] rounded-xl p-3 sm:block" style={{ transform: "translateZ(50px)", animation: reduce ? undefined : "float-y 8s ease-in-out -4s infinite" }}>
              <p className="eyebrow flex items-center gap-1.5 text-[9.5px]"><ShieldCheck className="size-3 text-cyan-glow" /> Keywords matched · sample</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {KEYWORDS.map((k) => (
                  <span key={k} className="rounded-full border border-brand-400/40 bg-brand-500/15 px-2 py-0.5 text-[11.5px] text-brand-200">{k}</span>
                ))}
              </div>
            </div>
          </TiltCard>
        </motion.div>
      </div>
    </section>
  );
}
