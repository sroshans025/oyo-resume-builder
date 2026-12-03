import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { CSSProperties, ReactNode } from "react";
import type { Item, ResumeContent, Section, TemplateStyle } from "@/lib/types";
import { cn } from "@/lib/utils";

/*
 * Browser rendition of backend/apps/resumes/renderers.py. Sizes below are the
 * renderer's point values converted at 96 dpi, so line wrapping and page count
 * track the exported PDF closely. Keep the two in sync.
 */
const PT = 96 / 72;
const MM = 96 / 25.4;
export const PAGE_SIZES = { a4: { w: 794, h: 1123, label: "A4" }, letter: { w: 816, h: 1056, label: "US Letter" } } as const;
/** @deprecated kept for older imports; prefer PAGE_SIZES[style.page_size]. */
export const PAGE_W = PAGE_SIZES.a4.w;
export const PAGE_H = PAGE_SIZES.a4.h;

const METRICS = {
  compact: { base: 9.6, leading: 1.28, margin: 14, sectionGap: 9, itemGap: 4 },
  comfortable: { base: 10.2, leading: 1.36, margin: 17, sectionGap: 12, itemGap: 6 },
  spacious: { base: 10.6, leading: 1.45, margin: 19, sectionGap: 15, itemGap: 8 },
} as const;
const FONTS = {
  sans: 'Arial, "Liberation Sans", "Helvetica Neue", Helvetica, sans-serif',
  serif: '"Times New Roman", "Liberation Serif", Times, serif',
};
const INK = "#0b1220";
const BODY = "#1e293b";
const MUTED = "#475569";

export const DEFAULT_STYLE: TemplateStyle = {
  font: "sans", accent: "#1f2937", heading: "caps-rule", density: "comfortable", align: "left", name_size: 22,
  header: "stacked", date_align: "inline", font_scale: 1, page_size: "a4", name_case: "normal", bullet: "dot",
};
const BULLETS = { dot: "•", dash: "–", square: "▪" } as const;

export function withDefaults(style?: Partial<TemplateStyle> | null): TemplateStyle {
  return { ...DEFAULT_STYLE, ...(style ?? {}) } as TemplateStyle;
}

/** Smallest text scale the one-page fit will use before it lets the resume spill. */
export const FIT_FLOOR = 0.6;
const FIT_STEP = 0.03;

/** Style with the text scaled by `factor` (and compact spacing once it shrinks a lot). Mirrors fit_style() in renderers.py. */
export function shrunkStyle(style: TemplateStyle, factor: number): TemplateStyle {
  if (factor >= 1) return style;
  return { ...style, font_scale: (style.font_scale || 1) * factor, density: factor < 0.88 ? "compact" : style.density };
}

/**
 * Keeps a resume on one page: shrinks the text step by step until the rendered
 * document is no taller than `maxHeight` px. Attach `ref` to the element that wraps the document.
 */
export function useFitOnePage(content: ResumeContent, rawStyle: Partial<TemplateStyle> | undefined, maxHeight: number) {
  const ref = useRef<HTMLDivElement>(null);
  const base = withDefaults(rawStyle);
  const [fit, setFit] = useState(1);
  const seen = useRef<unknown[]>([]);
  const styleKey = JSON.stringify(base);

  useLayoutEffect(() => {
    const inputs = [content, styleKey, maxHeight];
    const changed = inputs.some((v, i) => v !== seen.current[i]);
    seen.current = inputs;
    if (changed && fit !== 1) {
      setFit(1);
      return;
    }
    const el = ref.current;
    if (el && el.scrollHeight > maxHeight + 1 && fit > FIT_FLOOR) setFit(Math.max(FIT_FLOOR, +(fit - FIT_STEP).toFixed(2)));
  }, [content, styleKey, maxHeight, fit]);

  return { ref, style: shrunkStyle(base, fit), fit };
}

function mix(hex: string, other: string, t: number) {
  const a = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const b = [1, 3, 5].map((i) => parseInt(other.slice(i, i + 2), 16));
  return `#${a.map((x, i) => Math.round(x + (b[i] - x) * t).toString(16).padStart(2, "0")).join("")}`;
}

function dateRange(item: Item) {
  const end = item.current ? "Present" : item.end;
  if (item.start && end) return `${item.start} – ${end}`;
  return item.start || end || "";
}

export function itemHeading(type: string, it: Item): [string, string, string] {
  switch (type) {
    case "experience":
    case "volunteering":
      return [it.role, [it.organization, it.location].filter(Boolean).join(" · "), dateRange(it)];
    case "education": {
      const degree = [it.degree, it.field].filter(Boolean).join(", ");
      return [degree || it.institution, [degree ? it.institution : "", it.location, it.grade].filter(Boolean).join(" · "), dateRange(it)];
    }
    case "projects":
      return [it.name, [it.role, (it.tools || []).join(", ")].filter(Boolean).join(" · "), dateRange(it)];
    case "certifications":
      return [it.name, [it.issuer, it.credential_id].filter(Boolean).join(" · "), it.date];
    case "languages":
      return [it.language, it.proficiency, ""];
    case "publications":
      return [it.title, it.publisher, it.date];
    case "references":
      return [
        it.name,
        [[it.title, it.organization].filter(Boolean).join(", "), it.relationship, it.email, it.phone].filter(Boolean).join(" · "),
        "",
      ];
    default:
      return [it.title, it.organization || it.subtitle, it.date];
  }
}

export function sectionHasContent(s: Section) {
  if (s.type === "summary" || s.type === "custom") return !!s.data.text?.trim();
  if (s.type === "skills") return !!s.data.groups?.some((g) => g.skills.length);
  return !!s.data.items?.length;
}

const displayUrl = (url: string) => url.replace(/^https?:\/\//, "").replace(/\/$/, "");

export function ResumeDocument({
  content,
  style: rawStyle,
  highlightKey,
  className,
  print = false,
}: {
  content: ResumeContent;
  style?: Partial<TemplateStyle>;
  highlightKey?: string | null;
  className?: string;
  /** Print mode drops the page padding; @page margins provide it instead. */
  print?: boolean;
}) {
  const style = withDefaults(rawStyle);
  const m = METRICS[style.density] ?? METRICS.comfortable;
  const scale = style.font_scale || 1;
  const base = m.base * scale;
  const lead = base * m.leading;
  const pad = m.margin * MM;
  const band = style.header === "band";
  const split = style.header === "split";
  const center = style.align === "center" && style.header === "stacked";
  const tinted = style.heading === "tint";
  const ruled = style.heading !== "bold" && !tinted;
  const upperHeadings = style.heading !== "bold" && style.heading !== "underline";
  const fontFamily = FONTS[style.font] ?? FONTS.sans;
  const p = content.personal;
  const contact = [
    p.show_email !== false && p.email,
    p.show_phone !== false && p.phone,
    p.show_location !== false && p.location,
    ...p.links.filter((l) => l.url).map((l) => displayUrl(l.url)),
  ].filter(Boolean) as string[];
  const nameSize = style.name_size * Math.sqrt(scale);
  const sz = (pt: number) => pt * PT;

  const name = (
    <h1 style={{ fontSize: sz(nameSize), lineHeight: 1.2, fontWeight: 700, color: band ? "#fff" : INK, letterSpacing: 0, textTransform: style.name_case === "upper" ? "uppercase" : undefined }}>
      {p.full_name || <span style={{ color: band ? "rgba(255,255,255,.6)" : "#cbd5e1" }}>Your name</span>}
    </h1>
  );
  const headline = p.headline && (
    <p style={{ fontSize: sz(base + 1.4), lineHeight: `${sz(lead + 2)}px`, marginTop: sz(1), color: band ? mix(style.accent, "#ffffff", 0.82) : style.accent }}>
      {p.headline}
    </p>
  );
  let header: ReactNode;
  if (split) {
    header = (
      <>
        <div className="grid items-end" style={{ gridTemplateColumns: "60% 40%" }}>
          <div>
            {name}
            {headline}
          </div>
          <div className="text-right" style={{ fontSize: sz(base - 0.6), lineHeight: `${sz(lead)}px`, color: MUTED }}>
            {contact.map((c) => (
              <div key={c} className="break-words">{c}</div>
            ))}
          </div>
        </div>
        <div style={{ height: 0.6 * PT, background: style.accent, marginTop: sz(6) }} />
      </>
    );
  } else {
    const contactLine = contact.length > 0 && (
      <p style={{ fontSize: sz(base - 0.6), lineHeight: `${sz(lead)}px`, marginTop: sz(3), color: band ? mix(style.accent, "#ffffff", 0.9) : MUTED }}>
        {contact.join("  ·  ")}
      </p>
    );
    header = band ? (
      <div style={{ background: style.accent, margin: print ? `0 0 0` : `${-pad}px ${-pad}px 0`, padding: `${11 * MM}px ${pad}px ${8 * MM}px` }}>
        {name}
        {headline}
        {contactLine}
      </div>
    ) : (
      <div className={cn(center && "text-center")}>
        {name}
        {headline}
        {contactLine}
        {style.header === "rule" && <div style={{ height: 2.2 * PT, background: style.accent, marginTop: sz(7) }} />}
      </div>
    );
  }

  const vars: CSSProperties = {
    fontFamily,
    fontSize: sz(base),
    lineHeight: `${sz(lead)}px`,
    padding: print ? 0 : pad,
    color: BODY,
  };

  return (
    <article className={cn("resume-doc bg-white", className)} style={vars} aria-label="Resume preview" data-template-font={style.font}>
      <header style={{ paddingBottom: sz(4) }}>{header}</header>
      {content.sections.filter((s) => s.visible && sectionHasContent(s)).map((s) => (
        <section
          key={s.key}
          data-section={s.key}
          className={cn("relative transition-[background-color,box-shadow] duration-300", highlightKey === s.key && "bg-[#2a5fd908] shadow-[0_0_0_4px_#2a5fd908,0_0_0_5px_#2a5fd933]")}
          style={{ breakInside: "auto" }}
        >
          <h2
            style={{
              fontWeight: 700,
              color: style.heading === "bold" ? INK : style.accent,
              fontSize: sz(base + 1),
              lineHeight: `${sz(lead + 1)}px`,
              ...(tinted
                ? { marginTop: sz(m.sectionGap + 3), padding: `${sz(2)}px ${sz(4)}px`, background: mix(style.accent, "#ffffff", 0.88), marginBottom: sz(5) }
                : { paddingTop: sz(m.sectionGap), marginBottom: ruled ? sz(2) : sz(3) }),
              letterSpacing: 0,
              textTransform: upperHeadings ? "uppercase" : undefined,
              breakAfter: "avoid",
            }}
          >
            {s.title}
          </h2>
          {ruled && (
            <div
              style={{
                height: (({ "accent-bar": 1.4, underline: 0.9 } as Record<string, number>)[style.heading] ?? 0.6) * PT,
                background: style.accent,
                margin: `${sz(1)}px 0 ${sz(4)}px`,
              }}
            />
          )}
          <SectionBody section={s} gap={sz(m.itemGap * scale)} rightDates={style.date_align === "right"} bullet={sz(base)} glyph={BULLETS[style.bullet] ?? "•"} />
        </section>
      ))}
    </article>
  );
}

function SectionBody({ section: s, gap, rightDates, bullet, glyph }: { section: Section; gap: number; rightDates: boolean; bullet: number; glyph: string }) {
  if (s.type === "summary" || s.type === "custom") return <p className="whitespace-pre-line">{s.data.text}</p>;
  if (s.type === "skills")
    return (
      <div>
        {s.data.groups?.filter((g) => g.skills.length).map((g) => (
          <p key={g.id}>
            {g.name && <strong style={{ color: INK }}>{g.name}: </strong>}
            {g.skills.join(", ")}
          </p>
        ))}
      </div>
    );
  return (
    <div>
      {s.data.items?.map((it) => {
        const [primary, secondary, date] = itemHeading(s.type, it);
        const bullets = (it.bullets || []).filter((b: string) => b.trim());
        return (
          <div key={it.id} style={{ paddingTop: gap, breakInside: "avoid" }}>
            {rightDates && date ? (
              <p className="flex items-baseline justify-between gap-3">
                <strong style={{ color: INK }}>{primary}</strong>
                <span className="shrink-0 text-right" style={{ color: MUTED }}>{date}</span>
              </p>
            ) : (
              <p>
                <strong style={{ color: INK }}>{primary}</strong>
                {date && <span style={{ color: MUTED }}>{primary ? "  ·  " : ""}{date}</span>}
              </p>
            )}
            {secondary && <p style={{ fontStyle: "italic", color: MUTED }}>{secondary}</p>}
            {it.details && <p>{it.details}</p>}
            {it.description && <p>{it.description}</p>}
            {bullets.length > 0 && (
              <ul style={{ paddingLeft: 11 * PT }}>
                {bullets.map((b: string, i: number) => (
                  <li key={i} className="relative" style={{ listStyle: "none" }}>
                    <span className="absolute" style={{ left: -11 * PT, fontSize: bullet }} aria-hidden>
                      {glyph}
                    </span>
                    {b}
                  </li>
                ))}
              </ul>
            )}
            {it.link && <p style={{ fontStyle: "italic", color: MUTED }}>{it.link}</p>}
          </div>
        );
      })}
    </div>
  );
}

/**
 * Scales the page to fit its container and overlays page-break guides,
 * so users can see when content spills onto a new page.
 */
export function ScaledPreview({
  content,
  style,
  highlightKey,
  onPages,
  showBreaks = true,
  maxScale = 1,
  className,
}: {
  content: ResumeContent;
  style?: Partial<TemplateStyle>;
  highlightKey?: string | null;
  onPages?: (n: number) => void;
  showBreaks?: boolean;
  maxScale?: number;
  className?: string;
}) {
  const page = PAGE_SIZES[withDefaults(style).page_size] ?? PAGE_SIZES.a4;
  const wrap = useRef<HTMLDivElement>(null);
  const [scale, setScale] = useState(0.5);
  const [height, setHeight] = useState<number>(page.h);
  // Always one page: the text shrinks until the resume fits.
  const { ref: doc, style: fitted } = useFitOnePage(content, style, page.h);

  useLayoutEffect(() => {
    const el = wrap.current;
    if (!el) return;
    const measure = () => setScale(Math.min(maxScale, el.clientWidth / page.w));
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, [maxScale, page.w]);

  useEffect(() => {
    const el = doc.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setHeight(Math.max(page.h, el.scrollHeight)));
    ro.observe(el);
    return () => ro.disconnect();
  }, [page.h, doc]);

  const pages = Math.max(1, Math.ceil((height - 2) / page.h));
  useEffect(() => {
    onPages?.(pages);
  }, [pages, onPages]);

  return (
    <div ref={wrap} className={cn("w-full", className)}>
      <div style={{ height: pages * page.h * scale }} className="relative">
        <div
          className="paper absolute left-0 top-0 origin-top-left overflow-hidden rounded-[2px]"
          style={{ width: page.w, minHeight: pages * page.h, transform: `scale(${scale})` }}
        >
          <div ref={doc}>
            <ResumeDocument content={content} style={fitted} highlightKey={highlightKey} />
          </div>
          {showBreaks &&
            Array.from({ length: pages - 1 }).map((_, i) => (
              <div key={i} className="pointer-events-none absolute inset-x-0 flex items-center" style={{ top: (i + 1) * page.h }} aria-hidden>
                <div className="h-0 flex-1 border-t border-dashed border-[#c23a2b]/60" />
                <span className="mx-2 rounded-sm bg-[#c23a2b] px-2 py-0.5 font-mono text-[12px] text-white">page {i + 2}</span>
                <div className="h-0 flex-1 border-t border-dashed border-[#c23a2b]/60" />
              </div>
            ))}
        </div>
      </div>
    </div>
  );
}
