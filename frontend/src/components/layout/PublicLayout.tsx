import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { Menu, Moon, Sun, X } from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import { Logo } from "@/components/ui/Layout";
import { Button, IconButton, LinkButton } from "@/components/ui/Button";
import { ScaledPreview } from "@/components/resume/ResumePreview";
import { useMe, useTheme } from "@/lib/auth";
import { SAMPLE_RESUME } from "@/lib/sample";
import { cn } from "@/lib/utils";

const links = [
  { to: "/features", label: "Features" },
  { to: "/templates", label: "Templates" },
  { to: "/examples", label: "Examples" },
  { to: "/pricing", label: "Pricing" },
  { to: "/about", label: "How it works" },
];

export function ThemeToggle() {
  const { resolved, setTheme } = useTheme();
  return (
    <IconButton label={resolved === "dark" ? "Switch to light theme" : "Switch to dark theme"} onClick={() => setTheme(resolved === "dark" ? "light" : "dark")}>
      {resolved === "dark" ? <Sun className="size-[17px]" /> : <Moon className="size-[17px]" />}
    </IconButton>
  );
}

export function PublicLayout() {
  const { data: user } = useMe();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();
  useEffect(() => {
    setOpen(false);
  }, [location.pathname]);
  useEffect(() => {
    const fn = () => setScrolled(window.scrollY > 8);
    fn();
    window.addEventListener("scroll", fn, { passive: true });
    return () => window.removeEventListener("scroll", fn);
  }, []);

  return (
    <div className="flex min-h-dvh flex-col">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-[60] focus:rounded-md focus:bg-surface focus:px-3 focus:py-2">
        Skip to content
      </a>
      <header
        className={cn(
          "sticky top-0 z-40 transition-[background-color,border-color]",
          scrolled || open ? "border-b border-line bg-bg/80 backdrop-blur-xl" : "border-b border-transparent",
          // The home page opens on a dark hero: render the bar with the dark tokens until the page scrolls.
          location.pathname === "/" && "-mb-16",
          location.pathname === "/" && !scrolled && !open && "dark text-fg",
        )}
      >
        <div className="mx-auto flex h-16 max-w-[1200px] items-center gap-8 px-5 sm:px-8">
          <Logo />
          <nav aria-label="Main" className="hidden items-center gap-0.5 md:flex">
            {links.map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                className={({ isActive }) => cn("rounded-md px-3 py-1.5 text-[13.5px] transition-colors", isActive ? "text-fg" : "text-muted hover:text-fg")}
              >
                {l.label}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto hidden items-center gap-1.5 md:flex">
            <ThemeToggle />
            {user ? (
              <LinkButton to="/app" size="sm">Open workspace</LinkButton>
            ) : (
              <>
                <LinkButton to="/login" variant="ghost" size="sm">Sign in</LinkButton>
                <LinkButton to="/register" size="sm">Build my resume</LinkButton>
              </>
            )}
          </div>
          <div className="ml-auto flex items-center gap-1 md:hidden">
            <ThemeToggle />
            <IconButton label={open ? "Close menu" : "Open menu"} onClick={() => setOpen((v) => !v)} aria-expanded={open}>
              {open ? <X className="size-5" /> : <Menu className="size-5" />}
            </IconButton>
          </div>
        </div>
        <AnimatePresence>
          {open && (
            <motion.nav
              aria-label="Mobile"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              className="overflow-hidden border-t border-line md:hidden"
            >
              <div className="space-y-0.5 px-5 py-3">
                {links.map((l) => (
                  <Link key={l.to} to={l.to} className="block rounded-md px-2 py-2.5 text-[15px] hover:bg-surface-3">
                    {l.label}
                  </Link>
                ))}
                <div className="grid grid-cols-2 gap-2 pt-3">
                  {user ? (
                    <LinkButton to="/app" className="col-span-2">Open workspace</LinkButton>
                  ) : (
                    <>
                      <LinkButton to="/login" variant="secondary">Sign in</LinkButton>
                      <LinkButton to="/register">Get started</LinkButton>
                    </>
                  )}
                </div>
              </div>
            </motion.nav>
          )}
        </AnimatePresence>
      </header>
      <main id="main" className="flex-1">
        <Outlet />
      </main>
      <Footer />
    </div>
  );
}

function Footer() {
  return (
    <footer className="border-t border-line">
      <div className="mx-auto grid max-w-[1200px] gap-10 px-5 py-14 sm:px-8 md:grid-cols-[1.6fr_repeat(3,1fr)]">
        <div>
          <Logo />
          <p className="mt-4 max-w-xs text-sm leading-relaxed text-muted">
            A resume builder that checks your work like a careful reader would — and never invents experience you don't have.
          </p>
        </div>
        <FooterCol title="Product" links={[["Features", "/features"], ["Templates", "/templates"], ["Examples", "/examples"], ["Pricing", "/pricing"]]} />
        <FooterCol title="Account" links={[["Sign in", "/login"], ["Create account", "/register"], ["Reset password", "/forgot-password"]]} />
        <FooterCol title="Trust" links={[["Privacy & data", "/privacy"], ["Responsible AI", "/about#responsible-ai"], ["Terms of use", "/terms"]]} />
      </div>
      <div className="border-t border-line">
        <div className="mx-auto flex max-w-[1200px] flex-col gap-2 px-5 py-5 text-xs text-muted sm:flex-row sm:justify-between sm:px-8">
          <p>© {new Date().getFullYear()} Infyro · AI Resume Builder is an Infyro product</p>
          <p>Scores are estimates, not guarantees of shortlisting, interviews or offers.</p>
        </div>
      </div>
    </footer>
  );
}

function FooterCol({ title, links }: { title: string; links: [string, string][] }) {
  return (
    <div>
      <h3 className="eyebrow">{title}</h3>
      <ul className="mt-4 space-y-2.5">
        {links.map(([label, to]) => (
          <li key={to}>
            <Link to={to} className="text-sm text-fg-2 transition hover:text-fg">
              {label}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Two-column auth layout: the form on the left, a quiet product moment on the right. */
export function AuthCard({ title, subtitle, children, footer }: { title: string; subtitle?: string; children: React.ReactNode; footer?: React.ReactNode }) {
  return (
    <div className="mx-auto grid min-h-[calc(100dvh-4rem)] max-w-[1200px] lg:grid-cols-[1fr_1fr]">
      <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-center px-5 py-12 sm:px-8">
        <div className="w-full max-w-[380px]">
          <h1 className="display text-[40px] leading-[1.05]">{title}</h1>
          {subtitle && <p className="mt-3 text-[14.5px] leading-relaxed text-muted">{subtitle}</p>}
          <div className="mt-8">{children}</div>
          {footer && <div className="mt-8 border-t border-line pt-5 text-sm text-muted">{footer}</div>}
        </div>
      </motion.div>
      <div className="relative hidden overflow-hidden border-l border-line bg-bg-subtle lg:block" aria-hidden>
        <div className="absolute inset-x-16 top-16">
          <p className="eyebrow">What you'll make</p>
          <p className="display mt-3 max-w-sm text-[28px] leading-[1.15] text-fg-2">
            One clean, honest page — checked for <em>readers</em> and <em>parsers</em> alike.
          </p>
        </div>
        <div className="absolute left-16 right-[-8%] top-60 rotate-[-2deg]">
          <ScaledPreview content={SAMPLE_RESUME} style={{ accent: "#1e3a5f", header: "split", date_align: "right" }} showBreaks={false} />
        </div>
      </div>
    </div>
  );
}

export { Button };
