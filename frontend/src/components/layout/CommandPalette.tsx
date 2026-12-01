import { useEffect, useMemo, useRef, useState, type ComponentType } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import * as DialogPrimitive from "@radix-ui/react-dialog";
import {
  Activity, Archive, ArrowRight, FilePlus2, FileText, GraduationCap, KanbanSquare, LayoutDashboard, LayoutTemplate,
  Library, Mail, MessagesSquare, Moon, Search, Settings, Sun, Target, Upload, UserRound,
} from "lucide-react";
import { api, type Paginated } from "@/lib/api";
import { useTheme } from "@/lib/auth";
import type { ResumeSummary } from "@/lib/types";
import { cn, relativeTime } from "@/lib/utils";

type Command = { id: string; label: string; hint?: string; group: string; icon: ComponentType<{ className?: string }>; run: () => void; keywords?: string };

/** Global ⌘K / Ctrl+K palette: jump to pages and resumes, or run common actions. */
export function CommandPalette({ open, onOpenChange }: { open: boolean; onOpenChange: (v: boolean) => void }) {
  const navigate = useNavigate();
  const { resolved, setTheme } = useTheme();
  const [query, setQuery] = useState("");
  const [index, setIndex] = useState(0);
  const listRef = useRef<HTMLUListElement>(null);
  const resumes = useQuery({
    queryKey: ["resumes", "palette"],
    queryFn: () => api.get<Paginated<ResumeSummary>>("/resumes/?page_size=50&ordering=updated"),
    enabled: open,
    staleTime: 30_000,
  });

  useEffect(() => {
    if (open) {
      setQuery("");
      setIndex(0);
    }
  }, [open]);

  const go = (to: string) => () => navigate(to);
  const commands = useMemo<Command[]>(() => {
    const base: Command[] = [
      { id: "new", label: "Create a new resume", group: "Actions", icon: FilePlus2, run: go("/app/resumes?new=1"), keywords: "add start blank" },
      { id: "example", label: "Start from an example resume", group: "Actions", icon: Library, run: go("/app/examples"), keywords: "sample profession" },
      { id: "import", label: "Import a PDF, DOCX or LinkedIn profile", group: "Actions", icon: Upload, run: go("/app/resumes?upload=1"), keywords: "upload linkedin" },
      { id: "theme", label: resolved === "dark" ? "Switch to light theme" : "Switch to dark theme", group: "Actions", icon: resolved === "dark" ? Sun : Moon, run: () => setTheme(resolved === "dark" ? "light" : "dark"), keywords: "dark light mode appearance" },
      { id: "dash", label: "Dashboard", group: "Go to", icon: LayoutDashboard, run: go("/app") },
      { id: "resumes", label: "Resumes", group: "Go to", icon: FileText, run: go("/app/resumes") },
      { id: "templates", label: "Templates", group: "Go to", icon: LayoutTemplate, run: go("/app/templates") },
      { id: "health", label: "Health check", group: "Go to", icon: Activity, run: go("/app/analysis"), keywords: "score ats analysis" },
      { id: "match", label: "Job match", group: "Go to", icon: Target, run: go("/app/job-match"), keywords: "keywords description tailor" },
      { id: "letters", label: "Cover letters", group: "Go to", icon: Mail, run: go("/app/cover-letters") },
      { id: "apps", label: "Applications", group: "Go to", icon: KanbanSquare, run: go("/app/applications"), keywords: "tracker board" },
      { id: "interview", label: "Interview practice", group: "Go to", icon: MessagesSquare, run: go("/app/interview") },
      { id: "skills", label: "Skill planner", group: "Go to", icon: GraduationCap, run: go("/app/skills") },
      { id: "vault", label: "Document vault", group: "Go to", icon: Archive, run: go("/app/vault"), keywords: "exports files downloads" },
      { id: "profile", label: "Career profile", group: "Go to", icon: UserRound, run: go("/app/profile") },
      { id: "settings", label: "Settings & privacy", group: "Go to", icon: Settings, run: go("/app/settings"), keywords: "account password" },
    ];
    const docs: Command[] = (resumes.data?.results ?? []).map((r) => ({
      id: `r${r.id}`,
      label: r.title,
      hint: `${r.target_role ? `${r.target_role} · ` : ""}edited ${relativeTime(r.updated_at)}`,
      group: "Resumes",
      icon: FileText,
      run: go(`/app/resumes/${r.id}`),
      keywords: r.target_role,
    }));
    return [...base, ...docs];
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resumes.data, resolved]);

  const q = query.trim().toLowerCase();
  const filtered = q
    ? commands.filter((c) => `${c.label} ${c.keywords ?? ""} ${c.group}`.toLowerCase().includes(q))
    : commands.filter((c) => c.group !== "Resumes" || commands.indexOf(c) < commands.findIndex((x) => x.group === "Resumes") + 6);
  const active = Math.min(index, Math.max(0, filtered.length - 1));

  useEffect(() => {
    listRef.current?.querySelector(`[data-index="${active}"]`)?.scrollIntoView({ block: "nearest" });
  }, [active]);

  const run = (c?: Command) => {
    if (!c) return;
    onOpenChange(false);
    c.run();
  };

  let lastGroup = "";
  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="fixed inset-0 z-50 bg-[var(--overlay)] data-[state=open]:animate-fade-in" />
        <DialogPrimitive.Content
          className="fixed left-1/2 top-[14vh] z-50 w-[calc(100vw-2rem)] max-w-xl -translate-x-1/2 overflow-hidden rounded-xl border border-line bg-surface shadow-[var(--shadow-pop)] data-[state=open]:animate-[fade-up_.18s_ease]"
          aria-describedby={undefined}
        >
          <DialogPrimitive.Title className="sr-only">Command palette</DialogPrimitive.Title>
          <div className="flex items-center gap-3 border-b border-line px-4">
            <Search className="size-4 text-faint" aria-hidden />
            <input
              autoFocus
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setIndex(0);
              }}
              onKeyDown={(e) => {
                if (e.key === "ArrowDown") {
                  e.preventDefault();
                  setIndex((i) => Math.min(i + 1, filtered.length - 1));
                } else if (e.key === "ArrowUp") {
                  e.preventDefault();
                  setIndex((i) => Math.max(i - 1, 0));
                } else if (e.key === "Enter") {
                  e.preventDefault();
                  run(filtered[active]);
                }
              }}
              placeholder="Search pages, resumes and actions…"
              className="h-12 flex-1 bg-transparent text-[15px] outline-none placeholder:text-faint"
              aria-label="Search commands"
              role="combobox"
              aria-expanded
              aria-controls="command-list"
              aria-activedescendant={filtered[active] ? `cmd-${filtered[active].id}` : undefined}
            />
            <span className="kbd">Esc</span>
          </div>
          <ul ref={listRef} id="command-list" role="listbox" className="scrollbar-thin max-h-[min(60vh,420px)] overflow-y-auto p-1.5">
            {filtered.length === 0 && <li className="px-3 py-10 text-center text-sm text-muted">No matches for “{query}”.</li>}
            {filtered.map((c, i) => {
              const header = c.group !== lastGroup ? c.group : null;
              lastGroup = c.group;
              return (
                <li key={c.id} role="presentation">
                  {header && <p className="eyebrow px-2.5 pb-1 pt-3 first:pt-1.5">{header}</p>}
                  <button
                    id={`cmd-${c.id}`}
                    role="option"
                    aria-selected={i === active}
                    data-index={i}
                    onMouseMove={() => setIndex(i)}
                    onClick={() => run(c)}
                    className={cn("flex w-full items-center gap-3 rounded-md px-2.5 py-2 text-left text-sm", i === active ? "bg-surface-3 text-fg" : "text-fg-2")}
                  >
                    <c.icon className="size-4 shrink-0 text-muted" />
                    <span className="min-w-0 flex-1 truncate">{c.label}</span>
                    {c.hint && <span className="hidden truncate text-xs text-faint sm:block">{c.hint}</span>}
                    {i === active && <ArrowRight className="size-3.5 shrink-0 text-muted" />}
                  </button>
                </li>
              );
            })}
          </ul>
          <div className="flex items-center gap-4 border-t border-line bg-surface-2 px-4 py-2 text-[11px] text-muted">
            <span className="flex items-center gap-1"><span className="kbd">↑</span><span className="kbd">↓</span> navigate</span>
            <span className="flex items-center gap-1"><span className="kbd">↵</span> open</span>
          </div>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}

export function useCommandShortcut(setOpen: (fn: (v: boolean) => boolean) => void) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((v) => !v);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [setOpen]);
}
