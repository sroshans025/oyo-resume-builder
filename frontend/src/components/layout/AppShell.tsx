import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as Popover from "@radix-ui/react-popover";
import {
  Activity, Archive, Bell, BookUser, Building2, CheckCheck, ChevronsUpDown, FilePlus2, FileText, FolderGit2,
  GraduationCap, KanbanSquare, LayoutDashboard, LayoutTemplate, Library, LogOut, Mail, Menu, MessagesSquare, Monitor,
  Moon, Search, Settings, Shield, Sun, Target, UserRound, X,
} from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import { toast } from "sonner";
import { api, type Paginated } from "@/lib/api";
import { useAuthActions, useTheme, useUser } from "@/lib/auth";
import type { Notification } from "@/lib/types";
import { cn, relativeTime } from "@/lib/utils";
import { Logo } from "@/components/ui/Layout";
import { Dropdown, DropdownContent, DropdownItem, DropdownLabel, DropdownSeparator, DropdownTrigger } from "@/components/ui/Overlay";
import { IconButton, LinkButton } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Feedback";
import { AIStatusPill } from "@/components/resume/AIStatusPill";
import { CommandPalette, useCommandShortcut } from "./CommandPalette";

type NavItem = { to: string; label: string; icon: React.ComponentType<{ className?: string }>; end?: boolean };

const groups: { label: string; items: NavItem[] }[] = [
  {
    label: "",
    items: [
      { to: "/app", label: "Dashboard", icon: LayoutDashboard, end: true },
      { to: "/app/resumes", label: "Resumes", icon: FileText },
      { to: "/app/templates", label: "Templates", icon: LayoutTemplate },
      { to: "/app/examples", label: "Examples", icon: Library },
    ],
  },
  {
    label: "Improve",
    items: [
      { to: "/app/analysis", label: "Health & ATS check", icon: Activity },
      { to: "/app/job-match", label: "Job match", icon: Target },
      { to: "/app/cover-letters", label: "Cover letters", icon: Mail },
    ],
  },
  {
    label: "Job search",
    items: [
      { to: "/app/applications", label: "Applications", icon: KanbanSquare },
      { to: "/app/interview", label: "Interview practice", icon: MessagesSquare },
      { to: "/app/skills", label: "Skill planner", icon: GraduationCap },
      { to: "/app/portfolio", label: "Portfolio", icon: FolderGit2 },
    ],
  },
  {
    label: "Library",
    items: [
      { to: "/app/vault", label: "Document vault", icon: Archive },
      { to: "/app/shared", label: "Shared with me", icon: BookUser },
    ],
  },
];

function SidebarNav({ onNavigate }: { onNavigate?: () => void }) {
  const user = useUser();
  const extra: NavItem[] = [];
  if (user.role === "coordinator" || user.role === "admin") extra.push({ to: "/app/institution", label: "Institution", icon: Building2 });
  if (user.role === "admin") extra.push({ to: "/app/admin", label: "Admin console", icon: Shield });
  const all = extra.length ? [...groups, { label: "Manage", items: extra }] : groups;
  return (
    <nav aria-label="Workspace" className="space-y-5">
      {all.map((g) => (
        <div key={g.label || "main"}>
          {g.label && <p className="eyebrow mb-1.5 px-2.5 text-[10px] text-faint">{g.label}</p>}
          <ul className="space-y-px">
            {g.items.map((item) => (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  end={item.end}
                  onClick={onNavigate}
                  className={({ isActive }) =>
                    cn(
                      "group flex items-center gap-2.5 rounded-md px-2.5 py-[7px] text-[13.5px] transition-colors",
                      isActive ? "bg-surface font-medium text-fg shadow-xs ring-1 ring-line" : "text-fg-2 hover:bg-surface-3/70 hover:text-fg",
                    )
                  }
                >
                  {({ isActive }) => (
                    <>
                      <item.icon className={cn("size-4", isActive ? "text-fg" : "text-faint group-hover:text-fg-2")} />
                      {item.label}
                    </>
                  )}
                </NavLink>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </nav>
  );
}

function Notifications() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const { data } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => api.get<Paginated<Notification> & { unread: number }>("/notifications/?page_size=15"),
    refetchInterval: 60_000,
  });
  const readAll = useMutation({
    mutationFn: () => api.post("/notifications/read-all/"),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });
  const markRead = useMutation({
    mutationFn: (id: number) => api.patch(`/notifications/${id}/`, { read: true }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["notifications"] }),
  });
  const unread = data?.unread ?? 0;
  return (
    <Popover.Root open={open} onOpenChange={setOpen}>
      <Popover.Trigger asChild>
        <button
          className="relative inline-flex size-8 items-center justify-center rounded-md text-muted transition hover:bg-surface-3 hover:text-fg"
          aria-label={unread ? `Notifications, ${unread} unread` : "Notifications"}
        >
          <Bell className="size-[17px]" />
          {unread > 0 && (
            <span className="absolute right-1 top-1 grid min-w-3.5 place-items-center rounded-full bg-clay px-0.5 font-mono text-[9px] leading-[14px] text-white">
              {unread > 9 ? "9+" : unread}
            </span>
          )}
        </button>
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          align="end"
          sideOffset={8}
          className="z-50 w-[min(380px,calc(100vw-2rem))] rounded-lg border border-line bg-surface shadow-[var(--shadow-pop)] data-[state=open]:animate-[fade-up_.15s_ease]"
        >
          <div className="flex items-center justify-between border-b border-line px-4 py-3">
            <p className="text-sm font-semibold">Notifications</p>
            <button className="inline-flex items-center gap-1 text-xs font-medium text-muted hover:text-fg disabled:opacity-40" disabled={!unread} onClick={() => readAll.mutate()}>
              <CheckCheck className="size-3.5" /> Mark all read
            </button>
          </div>
          <ul className="scrollbar-thin max-h-[360px] overflow-y-auto">
            {!data?.results.length && <li className="px-4 py-10 text-center text-sm text-muted">You're all caught up. Reminders you set will appear here.</li>}
            {data?.results.map((n) => (
              <li key={n.id}>
                <button
                  className={cn("flex w-full gap-3 border-b border-line px-4 py-3 text-left transition last:border-0 hover:bg-surface-2", !n.read && "bg-brand-soft/40")}
                  onClick={() => {
                    if (!n.read) markRead.mutate(n.id);
                    setOpen(false);
                    if (n.link) navigate(n.link);
                  }}
                >
                  <span className={cn("mt-1.5 size-1.5 shrink-0 rounded-full", n.read ? "bg-transparent" : "bg-brand-500")} aria-hidden />
                  <span className="min-w-0">
                    <span className="block text-sm font-medium">{n.title}</span>
                    {n.body && <span className="mt-0.5 block truncate text-xs text-muted">{n.body}</span>}
                    <span className="mt-1 block text-[11px] text-faint">{relativeTime(n.created_at)}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
          <div className="border-t border-line px-4 py-2.5 text-right">
            <Link to="/app/settings?tab=notifications" onClick={() => setOpen(false)} className="text-xs font-medium text-muted hover:text-fg">
              Notification preferences
            </Link>
          </div>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}

function initialsOf(name: string, email: string) {
  return (name || email).split(/\s+/).map((p) => p[0]).slice(0, 2).join("").toUpperCase();
}

function AccountMenu() {
  const user = useUser();
  const { logout } = useAuthActions();
  const { theme, setTheme } = useTheme();
  const navigate = useNavigate();
  return (
    <Dropdown>
      <DropdownTrigger asChild>
        <button className="flex w-full items-center gap-2.5 rounded-md p-1.5 text-left transition hover:bg-surface-3/70" aria-label="Account menu">
          <span className="grid size-8 shrink-0 place-items-center rounded-full bg-ink font-mono text-[11px] font-medium text-ink-fg">
            {initialsOf(user.full_name, user.email)}
          </span>
          <span className="min-w-0 flex-1">
            <span className="block truncate text-[13px] font-medium">{user.full_name || "Your account"}</span>
            <span className="block truncate text-[11.5px] text-muted">{user.email}</span>
          </span>
          <ChevronsUpDown className="size-3.5 shrink-0 text-faint" />
        </button>
      </DropdownTrigger>
      <DropdownContent className="w-60" align="start">
        <DropdownItem icon={<UserRound />} onSelect={() => navigate("/app/profile")}>Career profile</DropdownItem>
        <DropdownItem icon={<Settings />} onSelect={() => navigate("/app/settings")}>Account & privacy</DropdownItem>
        <DropdownSeparator />
        <DropdownLabel>Theme</DropdownLabel>
        {(["light", "dark", "system"] as const).map((t) => (
          <DropdownItem key={t} icon={t === "light" ? <Sun /> : t === "dark" ? <Moon /> : <Monitor />} onSelect={() => setTheme(t)}>
            <span className="flex-1 capitalize">{t}</span>
            {theme === t && <span className="size-1.5 rounded-full bg-fg" aria-label="selected" />}
          </DropdownItem>
        ))}
        <DropdownSeparator />
        <DropdownItem
          icon={<LogOut />}
          onSelect={async () => {
            await logout();
            toast.success("Signed out");
            navigate("/login");
          }}
        >
          Sign out
        </DropdownItem>
      </DropdownContent>
    </Dropdown>
  );
}

function SidebarBody({ onNavigate, onSearch }: { onNavigate?: () => void; onSearch: () => void }) {
  return (
    <>
      <div className="space-y-2 px-3 pb-3">
        <LinkButton to="/app/resumes?new=1" onClick={onNavigate} className="w-full justify-start" icon={<FilePlus2 />}>
          New resume
        </LinkButton>
        <button
          onClick={onSearch}
          className="flex h-8 w-full items-center gap-2 rounded-md border border-line bg-surface px-2.5 text-[13px] text-muted shadow-xs transition hover:border-line-strong hover:text-fg"
        >
          <Search className="size-3.5" />
          <span className="flex-1 text-left">Search…</span>
          <span className="kbd">{navigator.platform?.includes("Mac") ? "⌘" : "Ctrl"} K</span>
        </button>
      </div>
      <div className="scrollbar-thin flex-1 overflow-y-auto px-3 pb-4 pt-2">
        <SidebarNav onNavigate={onNavigate} />
      </div>
    </>
  );
}

export function AppShell() {
  const user = useUser();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const location = useLocation();
  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);
  useCommandShortcut(setPaletteOpen);
  const fullBleed = /^\/app\/resumes\/\d+/.test(location.pathname);
  const openSearch = () => {
    setMobileOpen(false);
    setPaletteOpen(true);
  };

  return (
    <div className="min-h-dvh bg-bg">
      <a href="#app-main" className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-[60] focus:rounded-md focus:bg-surface focus:px-3 focus:py-2">
        Skip to content
      </a>
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[240px] flex-col border-r border-line bg-bg-subtle lg:flex">
        <div className="flex h-14 items-center px-4">
          <Logo to="/app" />
        </div>
        <SidebarBody onSearch={openSearch} />
        <div className="border-t border-line p-2">
          <AccountMenu />
        </div>
      </aside>

      <AnimatePresence>
        {mobileOpen && (
          <>
            <motion.div
              className="fixed inset-0 z-40 bg-[var(--overlay)] lg:hidden"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileOpen(false)}
            />
            <motion.aside
              className="fixed inset-y-0 left-0 z-50 flex w-[280px] flex-col border-r border-line bg-bg-subtle lg:hidden"
              initial={{ x: -300 }}
              animate={{ x: 0 }}
              exit={{ x: -300 }}
              transition={{ type: "spring", damping: 32, stiffness: 320 }}
              aria-label="Navigation"
            >
              <div className="flex h-14 items-center justify-between px-4">
                <Logo to="/app" />
                <IconButton label="Close navigation" onClick={() => setMobileOpen(false)}>
                  <X className="size-5" />
                </IconButton>
              </div>
              <SidebarBody onNavigate={() => setMobileOpen(false)} onSearch={openSearch} />
              <div className="border-t border-line p-2">
                <AccountMenu />
              </div>
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      <div className="lg:pl-[240px]">
        <header className="no-print sticky top-0 z-20 border-b border-line bg-bg/90 backdrop-blur-md">
          <div className="flex h-14 items-center gap-2 px-4 sm:px-6">
            <IconButton label="Open navigation" className="lg:hidden" onClick={() => setMobileOpen(true)}>
              <Menu className="size-5" />
            </IconButton>
            <Logo to="/app" compact className="lg:hidden" />
            {user.is_demo && <Badge tone="warning" className="hidden sm:inline-flex">Demo account · sample data</Badge>}
            <div className="ml-auto flex items-center gap-1.5">
              <IconButton label="Search" className="lg:hidden" onClick={openSearch}>
                <Search className="size-[17px]" />
              </IconButton>
              <AIStatusPill />
              <Notifications />
            </div>
          </div>
        </header>
        <main id="app-main" className={cn(fullBleed ? "" : "mx-auto max-w-[1240px] px-4 py-7 sm:px-8 lg:py-10")}>
          <motion.div key={location.pathname} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.22, ease: [0.2, 0.7, 0.2, 1] }}>
            <Outlet />
          </motion.div>
        </main>
      </div>
      <CommandPalette open={paletteOpen} onOpenChange={setPaletteOpen} />
    </div>
  );
}
