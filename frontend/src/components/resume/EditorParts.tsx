import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, Check, CloudOff, Copy, GitCompare, Loader2, RotateCcw, Save, Share2 } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { Resume, Version } from "@/lib/types";
import { cn, formatDateTime, relativeTime } from "@/lib/utils";
import { Button, IconButton } from "@/components/ui/Button";
import { Badge, Callout, ErrorState } from "@/components/ui/Feedback";
import { Field, Input, Select, Switch } from "@/components/ui/Form";
import { Dialog, Drawer, Tooltip, useConfirm } from "@/components/ui/Overlay";

export type SaveState = "saved" | "dirty" | "saving" | "error" | "conflict";

export function TitleEditor({ value, onSave }: { value: string; onSave: (v: string) => void }) {
  const [editing, setEditing] = useState(false);
  const [v, setV] = useState(value);
  useEffect(() => {
    setV(value);
  }, [value]);
  if (!editing)
    return (
      <button onClick={() => setEditing(true)} className="max-w-[38vw] truncate rounded-md px-1.5 py-1 text-[14.5px] font-semibold transition hover:bg-surface-3" title="Rename">
        {value}
      </button>
    );
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (v.trim()) onSave(v.trim());
        setEditing(false);
      }}
    >
      <Input
        autoFocus
        value={v}
        maxLength={120}
        onChange={(e) => setV(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Escape") {
            setV(value);
            setEditing(false);
          }
        }}
        onBlur={() => {
          if (v.trim() && v !== value) onSave(v.trim());
          setEditing(false);
        }}
        className="h-8 w-56 sm:w-64"
        aria-label="Resume title"
      />
    </form>
  );
}

export function SaveIndicator({ state, savedAt, onRetry }: { state: SaveState; savedAt: string | null; onRetry: () => void }) {
  // Re-render every 30s so "Saved 2 minutes ago" stays truthful.
  const [, tick] = useState(0);
  useEffect(() => {
    const id = window.setInterval(() => tick((n) => n + 1), 30_000);
    return () => window.clearInterval(id);
  }, []);
  const map = {
    saved: { icon: <Check className="size-3.5 text-success" />, text: savedAt ? `Saved ${relativeTime(savedAt)}` : "Saved" },
    dirty: { icon: <span className="size-1.5 rounded-full bg-warning" />, text: "Editing…" },
    saving: { icon: <Loader2 className="size-3.5 animate-spin" />, text: "Saving…" },
    error: { icon: <CloudOff className="size-3.5 text-danger" />, text: "Not saved" },
    conflict: { icon: <AlertCircle className="size-3.5 text-warning" />, text: "Conflict" },
  }[state];
  return (
    <span className="hidden items-center gap-1.5 whitespace-nowrap text-xs text-muted sm:flex" role="status" aria-live="polite">
      {map.icon} {map.text}
      {state === "error" && (
        <button onClick={onRetry} className="font-medium text-brand-fg underline">
          Retry
        </button>
      )}
    </span>
  );
}

export function VersionsDrawer({
  open,
  onOpenChange,
  resumeId,
  beforeAction,
  onRestored,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  resumeId: number;
  beforeAction: () => Promise<void>;
  onRestored: (r: Resume) => void;
}) {
  const qc = useQueryClient();
  const confirm = useConfirm();
  const [label, setLabel] = useState("");
  const [compareA, setCompareA] = useState<string>("");
  const [compareB, setCompareB] = useState<string>("draft");
  const [diffOpen, setDiffOpen] = useState(false);
  const versions = useQuery({ queryKey: ["versions", resumeId], queryFn: () => api.get<Version[]>(`/resumes/${resumeId}/versions/`), enabled: open });
  const create = useMutation({
    mutationFn: async () => {
      await beforeAction();
      return api.post<Version>(`/resumes/${resumeId}/versions/`, { label });
    },
    onSuccess: (v) => {
      toast.success(`Saved version ${v.number}`);
      setLabel("");
      qc.invalidateQueries({ queryKey: ["versions", resumeId] });
    },
  });
  const restore = useMutation({
    mutationFn: (vid: number) => api.post<Resume>(`/resumes/${resumeId}/versions/${vid}/restore/`),
    onSuccess: (r) => {
      onRestored(r);
      toast.success("Version restored. Your previous draft was saved as a version.");
      qc.invalidateQueries({ queryKey: ["versions", resumeId] });
      onOpenChange(false);
    },
  });
  return (
    <Drawer open={open} onOpenChange={onOpenChange} title="Version history" description="Immutable snapshots of content and design. Exports, analyses and applications record the exact version used.">
      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          create.mutate();
        }}
      >
        <Input aria-label="Version label" value={label} onChange={(e) => setLabel(e.target.value)} placeholder="Label, e.g. Sent to Acme" maxLength={120} />
        <Button type="submit" loading={create.isPending} icon={<Save />}>
          Save version
        </Button>
      </form>
      <div className="mt-5 rounded-lg border border-line bg-surface-2 p-4">
        <p className="flex items-center gap-2 text-sm font-medium">
          <GitCompare className="size-4" /> Compare
        </p>
        <div className="mt-3 grid grid-cols-[1fr_auto_1fr] items-center gap-2">
          <Select aria-label="Older version" value={compareA} onChange={(e) => setCompareA(e.target.value)}>
            <option value="">Choose…</option>
            {versions.data?.map((v) => (
              <option key={v.id} value={v.id}>
                v{v.number} {v.label && `· ${v.label}`}
              </option>
            ))}
          </Select>
          <span className="text-xs text-muted">vs</span>
          <Select aria-label="Newer version" value={compareB} onChange={(e) => setCompareB(e.target.value)}>
            <option value="draft">Current draft</option>
            {versions.data?.map((v) => (
              <option key={v.id} value={v.id}>
                v{v.number} {v.label && `· ${v.label}`}
              </option>
            ))}
          </Select>
        </div>
        <Button
          className="mt-3"
          size="sm"
          variant="secondary"
          disabled={!compareA}
          onClick={async () => {
            await beforeAction();
            setDiffOpen(true);
          }}
        >
          Show differences
        </Button>
      </div>
      <ol className="relative mt-6 space-y-1 border-l border-line pl-5">
        {versions.isLoading && <li className="text-sm text-muted">Loading…</li>}
        {versions.data?.length === 0 && <li className="text-sm text-muted">No versions yet. Exports and analyses create them automatically.</li>}
        {versions.data?.map((v) => (
          <li key={v.id} className="group relative flex items-center gap-3 rounded-md py-2 pr-1">
            <span className="absolute -left-[25px] size-2 rounded-full border-2 border-bg bg-line-strong group-first:bg-fg" aria-hidden />
            <span className="font-mono text-xs text-muted">v{v.number}</span>
            <span className="min-w-0 flex-1">
              <span className="block truncate text-sm font-medium">{v.label || v.reason_label}</span>
              <span className="block text-xs text-muted">
                {v.reason_label} · {formatDateTime(v.created_at)}
              </span>
            </span>
            <Tooltip content="Restore into the draft">
              <IconButton
                label={`Restore version ${v.number}`}
                onClick={async () => {
                  if (await confirm({ title: `Restore version ${v.number}?`, description: "Your current draft will be saved as a version first, so nothing is lost.", confirmLabel: "Restore", tone: "primary" }))
                    restore.mutate(v.id);
                }}
              >
                <RotateCcw className="size-4" />
              </IconButton>
            </Tooltip>
          </li>
        ))}
      </ol>
      {diffOpen && compareA && <DiffDialog resumeId={resumeId} a={compareA} b={compareB} onClose={() => setDiffOpen(false)} />}
    </Drawer>
  );
}

function DiffDialog({ resumeId, a, b, onClose }: { resumeId: number; a: string; b: string; onClose: () => void }) {
  const q = useQuery({ queryKey: ["compare", resumeId, a, b], queryFn: () => api.get<any>(`/resumes/${resumeId}/compare/?a=${a}&b=${b}`) });
  return (
    <Dialog open onOpenChange={(v) => !v && onClose()} title="Compare versions" description={q.data ? `${q.data.a_label} → ${q.data.b_label}` : undefined} size="lg">
      {q.isLoading ? (
        <p className="text-sm text-muted">Comparing…</p>
      ) : q.error ? (
        <ErrorState error={q.error} />
      ) : (
        <div className="space-y-3">
          <div className="flex flex-wrap gap-2 text-xs">
            {Object.entries(q.data.summary as Record<string, number>).map(([k, n]) => (
              <Badge key={k} tone={k === "added" ? "success" : k === "removed" ? "danger" : k === "changed" ? "warning" : "neutral"}>
                {n} {k}
              </Badge>
            ))}
            {q.data.reordered && <Badge tone="brand">sections reordered</Badge>}
          </div>
          {q.data.sections
            .filter((s: any) => s.status !== "unchanged")
            .map((s: any, i: number) => (
              <div key={i} className="overflow-hidden rounded-md border border-line">
                <p className="flex items-center justify-between bg-surface-2 px-3 py-2 text-sm font-medium">
                  {s.title}
                  <Badge>{s.status}</Badge>
                </p>
                <div className="font-mono text-xs">
                  {s.lines
                    .filter((l: any) => l.op !== " ")
                    .map((l: any, j: number) => (
                      <p
                        key={j}
                        className={cn(
                          "whitespace-pre-wrap px-3 py-1",
                          l.op === "+" ? "bg-emerald-50 text-emerald-900 dark:bg-emerald-400/10 dark:text-emerald-200" : "bg-red-50 text-red-900 line-through decoration-red-400/60 dark:bg-red-400/10 dark:text-red-200",
                        )}
                      >
                        {l.op} {l.text}
                      </p>
                    ))}
                </div>
              </div>
            ))}
          {q.data.sections.every((s: any) => s.status === "unchanged") && !q.data.reordered && <p className="text-sm text-muted">No differences.</p>}
        </div>
      )}
    </Dialog>
  );
}

export function ShareDialog({ open, onOpenChange, resumeId }: { open: boolean; onOpenChange: (v: boolean) => void; resumeId: number }) {
  const [form, setForm] = useState({ scope: "view", expires_in_days: 30, recipient_email: "", include_contact: false, allow_download: true });
  const [link, setLink] = useState<string | null>(null);
  const create = useMutation({
    mutationFn: () => api.post<{ path: string }>("/share-grants/", { resume: resumeId, ...form }),
    onSuccess: (r) => setLink(window.location.origin + r.path),
  });
  return (
    <Dialog
      open={open}
      onOpenChange={(v) => {
        onOpenChange(v);
        if (!v) setLink(null);
      }}
      title="Share resume"
      description="Create a private link for a recruiter, coach or reviewer. Revoke it any time in Settings → Sharing."
    >
      {link ? (
        <div className="space-y-3">
          <Callout tone="success" title="Link created">
            This is the only time the full link is shown — copy it now.
          </Callout>
          <div className="flex gap-2">
            <Input readOnly value={link} aria-label="Share link" onFocus={(e) => e.target.select()} />
            <Button
              icon={<Copy />}
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(link);
                  toast.success("Link copied");
                } catch {
                  toast.error("Couldn't access the clipboard — select the link and copy it manually.");
                }
              }}
            >
              Copy
            </Button>
          </div>
          <Link to="/app/settings?tab=sharing" className="link text-sm">
            Manage shared links
          </Link>
        </div>
      ) : (
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            create.mutate();
          }}
        >
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Access">
              {(id) => (
                <Select id={id} value={form.scope} onChange={(e) => setForm({ ...form, scope: e.target.value })}>
                  <option value="view">View only</option>
                  <option value="comment">View and comment</option>
                </Select>
              )}
            </Field>
            <Field label="Expires after">
              {(id) => (
                <Select id={id} value={form.expires_in_days} onChange={(e) => setForm({ ...form, expires_in_days: Number(e.target.value) })}>
                  {[1, 7, 30, 90, 365].map((d) => (
                    <option key={d} value={d}>
                      {d === 365 ? "1 year" : `${d} day${d > 1 ? "s" : ""}`}
                    </option>
                  ))}
                </Select>
              )}
            </Field>
          </div>
          <Field label="Restrict to one account (optional)" hint="Only someone signed in with this email can open the link.">
            {(id) => <Input id={id} type="email" value={form.recipient_email} onChange={(e) => setForm({ ...form, recipient_email: e.target.value })} placeholder="coach@example.com" />}
          </Field>
          <div className="space-y-2 rounded-lg border border-line p-3">
            <Switch checked={form.allow_download} onCheckedChange={(v) => setForm({ ...form, allow_download: v })} label="Allow PDF download" description="Viewers can download the resume as a PDF." />
            <Switch checked={form.include_contact} onCheckedChange={(v) => setForm({ ...form, include_contact: v })} label="Include email and phone" description="Off by default — reviewers rarely need them; recruiters usually do." />
          </div>
          <div className="flex justify-end">
            <Button type="submit" loading={create.isPending} icon={<Share2 />}>
              Create link
            </Button>
          </div>
        </form>
      )}
    </Dialog>
  );
}
