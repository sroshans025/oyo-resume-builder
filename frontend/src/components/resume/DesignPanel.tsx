import type { ReactNode } from "react";
import { Check, RotateCcw } from "lucide-react";
import type { ResumeContent, ResumeDesign, Template, TemplateStyle } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/Button";
import { ScaledPreview } from "./ResumePreview";

const SWATCHES = ["#111827", "#1e3a5f", "#1f6fe0", "#0f766e", "#3f6212", "#7c3a5c", "#9a3412", "#5b3fd6", "#44403c"];

type Option<T extends string> = { value: T; label: string; hint?: string };

function Segmented<T extends string>({ value, options, onChange, label }: { value: T; options: Option<T>[]; onChange: (v: T) => void; label: string }) {
  return (
    <div role="radiogroup" aria-label={label} className="grid auto-cols-fr grid-flow-col gap-1 rounded-md border border-line bg-surface-2 p-0.5">
      {options.map((o) => (
        <button
          key={o.value}
          role="radio"
          aria-checked={value === o.value}
          title={o.hint}
          onClick={() => onChange(o.value)}
          className={cn(
            "rounded-[5px] px-2 py-1.5 text-[12.5px] transition-colors",
            value === o.value ? "bg-surface font-medium text-fg shadow-xs ring-1 ring-line" : "text-muted hover:text-fg",
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

function Row({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return (
    <div className="space-y-2">
      <div className="flex items-baseline justify-between gap-2">
        <p className="text-[13px] font-medium">{label}</p>
        {hint && <p className="text-[11.5px] text-faint">{hint}</p>}
      </div>
      {children}
    </div>
  );
}

export function DesignPanel({
  templates,
  templateSlug,
  design,
  style,
  content,
  onTemplate,
  onDesign,
}: {
  templates: Template[];
  templateSlug: string;
  design: ResumeDesign;
  style: TemplateStyle;
  content: ResumeContent;
  onTemplate: (slug: string) => void;
  onDesign: (d: ResumeDesign) => void;
}) {
  const set = <K extends keyof TemplateStyle>(key: K, value: TemplateStyle[K]) => onDesign({ ...design, [key]: value });
  const customised = Object.keys(design).length > 0;
  const scalePct = Math.round((style.font_scale || 1) * 100);

  return (
    <div className="space-y-8">
      <section>
        <div className="mb-3 flex items-baseline justify-between">
          <h2 className="text-[15px] font-semibold">Template</h2>
          <p className="text-xs text-muted">Content is kept when you switch</p>
        </div>
        <div className="grid grid-cols-3 gap-3">
          {templates.map((t) => {
            const active = t.slug === templateSlug;
            return (
              <button
                key={t.slug}
                onClick={() => onTemplate(t.slug)}
                className="group text-left"
                aria-pressed={active}
                aria-label={`${t.name} template, ${t.category}`}
              >
                <div className={cn("relative overflow-hidden rounded-md border p-1.5 transition", active ? "border-fg ring-1 ring-fg" : "border-line hover:border-line-strong")}>
                  <div className="pointer-events-none">
                    <ScaledPreview content={content} style={active ? style : t.style} showBreaks={false} />
                  </div>
                  {active && (
                    <span className="absolute right-1.5 top-1.5 grid size-5 place-items-center rounded-full bg-ink text-ink-fg">
                      <Check className="size-3" />
                    </span>
                  )}
                </div>
                <p className="mt-1.5 truncate text-[12.5px] font-medium">{t.name}</p>
                <p className="truncate font-mono text-[10px] text-muted">{t.category}</p>
              </button>
            );
          })}
        </div>
      </section>

      <section className="space-y-6 border-t border-line pt-6">
        <div className="flex items-baseline justify-between">
          <h2 className="text-[15px] font-semibold">Customise</h2>
          <Button size="xs" variant="ghost" icon={<RotateCcw />} disabled={!customised} onClick={() => onDesign({})}>
            Reset to template
          </Button>
        </div>

        <Row label="Accent colour" hint="Headings, rules and banner">
          <div className="flex flex-wrap items-center gap-2">
            {SWATCHES.map((c) => (
              <button
                key={c}
                onClick={() => set("accent", c)}
                aria-label={`Accent ${c}`}
                aria-pressed={style.accent === c}
                className={cn("size-7 rounded-full ring-offset-2 ring-offset-[var(--surface)] transition", style.accent === c ? "ring-2 ring-fg" : "hover:scale-110")}
                style={{ background: c }}
              />
            ))}
            <label className="relative inline-flex size-7 cursor-pointer items-center justify-center overflow-hidden rounded-full border border-dashed border-line-strong text-[10px] text-muted" title="Custom colour">
              <span aria-hidden>+</span>
              <input
                type="color"
                value={style.accent}
                onChange={(e) => set("accent", e.target.value)}
                className="absolute inset-0 cursor-pointer opacity-0"
                aria-label="Custom accent colour"
              />
            </label>
            <span className="font-mono text-[11px] text-muted">{style.accent}</span>
          </div>
        </Row>

        <Row label="Typeface">
          <Segmented label="Typeface" value={style.font} onChange={(v) => set("font", v)} options={[{ value: "sans", label: "Sans serif" }, { value: "serif", label: "Serif" }]} />
        </Row>

        <Row label="Text size" hint={`${scalePct}%`}>
          <Segmented
            label="Text size"
            value={String(style.font_scale >= 1.05 ? 1.08 : style.font_scale <= 0.95 ? 0.92 : 1) as "0.92" | "1" | "1.08"}
            onChange={(v) => set("font_scale", Number(v))}
            options={[{ value: "0.92", label: "Small" }, { value: "1", label: "Medium" }, { value: "1.08", label: "Large" }]}
          />
        </Row>

        <Row label="Spacing" hint="Margins and gaps">
          <Segmented
            label="Spacing"
            value={style.density}
            onChange={(v) => set("density", v)}
            options={[{ value: "compact", label: "Compact" }, { value: "comfortable", label: "Balanced" }, { value: "spacious", label: "Airy" }]}
          />
        </Row>

        <Row label="Header">
          <Segmented
            label="Header layout"
            value={style.header}
            onChange={(v) => set("header", v)}
            options={[
              { value: "stacked", label: "Stacked", hint: "Name, headline and contact on separate lines" },
              { value: "split", label: "Split", hint: "Name left, contact details right" },
              { value: "band", label: "Banner", hint: "Colour banner behind your name" },
              { value: "rule", label: "Rule", hint: "A heavy colour rule under the header" },
            ]}
          />
          {style.header === "stacked" && (
            <Segmented label="Header alignment" value={style.align} onChange={(v) => set("align", v)} options={[{ value: "left", label: "Left" }, { value: "center", label: "Centred" }]} />
          )}
        </Row>

        <Row label="Section headings">
          <Segmented
            label="Section heading style"
            value={style.heading}
            onChange={(v) => set("heading", v)}
            options={[
              { value: "caps-rule", label: "Rule" },
              { value: "accent-bar", label: "Bar" },
              { value: "small-caps", label: "Caps" },
              { value: "tint", label: "Band", hint: "Tinted band behind each heading" },
              { value: "underline", label: "Underline" },
              { value: "bold", label: "Plain" },
            ]}
          />
        </Row>

        <Row label="Name and bullets">
          <Segmented label="Name style" value={style.name_case} onChange={(v) => set("name_case", v)} options={[{ value: "normal", label: "Name" }, { value: "upper", label: "NAME" }]} />
          <Segmented
            label="Bullet style"
            value={style.bullet}
            onChange={(v) => set("bullet", v)}
            options={[{ value: "dot", label: "• Dot" }, { value: "dash", label: "– Dash" }, { value: "square", label: "▪ Square" }]}
          />
        </Row>

        <Row label="Dates">
          <Segmented label="Date position" value={style.date_align} onChange={(v) => set("date_align", v)} options={[{ value: "inline", label: "After title" }, { value: "right", label: "Right-aligned" }]} />
        </Row>

        <Row label="Page size">
          <Segmented label="Page size" value={style.page_size} onChange={(v) => set("page_size", v)} options={[{ value: "a4", label: "A4" }, { value: "letter", label: "US Letter" }]} />
        </Row>

        <p className="text-xs leading-relaxed text-muted">
          Every option keeps a single column of real text, so changes are purely visual — PDF, Word and print exports use the same settings.
        </p>
      </section>
    </div>
  );
}
