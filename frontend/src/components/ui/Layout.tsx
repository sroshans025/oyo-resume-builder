import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";

/** The mark: a resume with a wrench and a rising arrow. Transparent background; a lighter copy is used in the dark theme. */
export function LogoMark({ className }: { className?: string }) {
  return (
    <>
      <img src="/brand/logo-mark.png" alt="" aria-hidden="true" draggable={false} className={cn("object-contain dark:hidden", className)} />
      <img src="/brand/logo-mark-dark.png" alt="" aria-hidden="true" draggable={false} className={cn("hidden object-contain dark:block", className)} />
    </>
  );
}

/** Logo: the mark beside the plain name. The compact form is the mark alone. */
export function Logo({ className, to = "/", compact }: { className?: string; to?: string; compact?: boolean; variant?: "light" | "dark" }) {
  return (
    <Link to={to} className={cn("inline-flex shrink-0 items-center gap-2.5", className)} aria-label="AI Resume Builder — home">
      <LogoMark className="size-11" />
      {!compact && <span className="text-[19px] font-semibold leading-none tracking-[-0.02em] text-fg">AI Resume Builder</span>}
    </Link>
  );
}

export function PageHeader({
  title,
  description,
  actions,
  eyebrow,
  crumbs,
}: {
  title: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  eyebrow?: ReactNode;
  crumbs?: { label: string; to?: string }[];
}) {
  return (
    <div className="mb-7 flex flex-col gap-4 border-b border-line pb-6 md:flex-row md:items-end md:justify-between">
      <div className="min-w-0">
        {crumbs && (
          <nav aria-label="Breadcrumb" className="mb-3">
            <ol className="flex flex-wrap items-center gap-1 text-xs text-muted">
              {crumbs.map((c, i) => (
                <li key={i} className="flex items-center gap-1">
                  {c.to ? (
                    <Link to={c.to} className="hover:text-fg">
                      {c.label}
                    </Link>
                  ) : (
                    <span aria-current="page" className="text-fg-2">
                      {c.label}
                    </span>
                  )}
                  {i < crumbs.length - 1 && <ChevronRight className="size-3" aria-hidden />}
                </li>
              ))}
            </ol>
          </nav>
        )}
        {eyebrow && <p className="eyebrow mb-2">{eyebrow}</p>}
        <h1 className="display text-[34px] leading-[1.05] sm:text-[40px]">{title}</h1>
        {description && <p className="mt-2.5 max-w-2xl text-[14.5px] leading-relaxed text-muted">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function Card({ className, children, as: As = "div", ...rest }: { className?: string; children: ReactNode; as?: any } & Record<string, any>) {
  return (
    <As className={cn("card", className)} {...rest}>
      {children}
    </As>
  );
}

export function CardHeader({ title, description, action, className }: { title: ReactNode; description?: ReactNode; action?: ReactNode; className?: string }) {
  return (
    <div className={cn("flex items-start justify-between gap-3 border-b border-line px-5 py-3.5", className)}>
      <div className="min-w-0">
        <h2 className="text-[14px] font-semibold">{title}</h2>
        {description && <p className="mt-0.5 text-[12.5px] text-muted">{description}</p>}
      </div>
      {action}
    </div>
  );
}

export function Stat({ label, value, hint, to, className }: { label: string; value: ReactNode; hint?: ReactNode; to?: string; className?: string }) {
  const body = (
    <>
      <p className="eyebrow">{label}</p>
      <p className="mt-3 font-mono text-[28px] font-medium leading-none tracking-tight tabular-nums">{value}</p>
      {hint && <p className="mt-2 text-xs text-muted">{hint}</p>}
    </>
  );
  return to ? (
    <Link to={to} className={cn("card block p-4 transition hover:border-line-strong", className)}>
      {body}
    </Link>
  ) : (
    <div className={cn("card p-4", className)}>{body}</div>
  );
}

/** Small mono section label with a hairline, used to structure dense pages. */
export function SectionLabel({ children, action, className }: { children: ReactNode; action?: ReactNode; className?: string }) {
  return (
    <div className={cn("mb-3 flex items-center gap-3", className)}>
      <h2 className="eyebrow shrink-0">{children}</h2>
      <span className="h-px flex-1 bg-line" aria-hidden />
      {action}
    </div>
  );
}
