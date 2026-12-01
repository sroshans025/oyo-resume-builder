import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import { Link, type LinkProps } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

/**
 * primary  – ink (the default call to action)
 * brand    – cobalt, for the single most important action on marketing surfaces
 * secondary/outline/ghost/subtle – progressively quieter
 * danger   – destructive
 * dark     – alias of primary, kept for older call sites
 */
type Variant = "primary" | "brand" | "secondary" | "outline" | "ghost" | "danger" | "subtle" | "dark";
type Size = "xs" | "sm" | "md" | "lg";

const base =
  "inline-flex items-center justify-center gap-2 whitespace-nowrap font-medium select-none transition-[background,color,border-color,box-shadow,transform] duration-150 ease-out disabled:pointer-events-none disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2 active:scale-[0.985] [&_svg]:shrink-0";

const variants: Record<Variant, string> = {
  primary: "bg-ink text-ink-fg hover:bg-ink-hover shadow-xs",
  dark: "bg-ink text-ink-fg hover:bg-ink-hover shadow-xs",
  brand: "bg-brand-500 text-white hover:bg-brand-600 shadow-xs",
  secondary: "bg-surface text-fg border border-line shadow-xs hover:border-line-strong hover:bg-surface-2",
  outline: "border border-line-strong text-fg hover:bg-surface-3",
  ghost: "text-fg-2 hover:bg-surface-3 hover:text-fg",
  danger: "bg-danger text-white hover:brightness-95 shadow-xs",
  subtle: "bg-surface-3 text-fg hover:bg-bg-subtle dark:hover:bg-surface-2",
};
const sizes: Record<Size, string> = {
  xs: "h-7 px-2.5 text-xs rounded-md [&_svg]:size-3.5",
  sm: "h-8 px-3 text-[13px] rounded-md [&_svg]:size-4",
  md: "h-9 px-3.5 text-sm rounded-md [&_svg]:size-4",
  lg: "h-11 px-5 text-[15px] rounded-lg [&_svg]:size-4",
};

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
  icon?: ReactNode;
  iconRight?: ReactNode;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "primary", size = "md", loading, icon, iconRight, className, children, disabled, type = "button", ...props },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      className={cn(base, variants[variant], sizes[size], className)}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading ? <Loader2 className="animate-spin" aria-hidden /> : icon}
      {children}
      {iconRight}
    </button>
  );
});

export function LinkButton({
  variant = "primary",
  size = "md",
  className,
  icon,
  iconRight,
  children,
  ...props
}: LinkProps & { variant?: Variant; size?: Size; icon?: ReactNode; iconRight?: ReactNode }) {
  return (
    <Link className={cn(base, variants[variant], sizes[size], className)} {...props}>
      {icon}
      {children}
      {iconRight}
    </Link>
  );
}

export const IconButton = forwardRef<
  HTMLButtonElement,
  ButtonHTMLAttributes<HTMLButtonElement> & { label: string; size?: "sm" | "md" }
>(function IconButton({ label, className, children, size = "md", ...props }, ref) {
  return (
    <button
      ref={ref}
      type="button"
      aria-label={label}
      title={label}
      className={cn(
        "inline-flex shrink-0 items-center justify-center rounded-md text-muted transition hover:bg-surface-3 hover:text-fg disabled:pointer-events-none disabled:opacity-40",
        size === "sm" ? "size-7" : "size-8",
        className,
      )}
      {...props}
    >
      {children}
    </button>
  );
});
