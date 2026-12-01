import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Archive, ArchiveRestore, Copy, FilePlus2, FileText, LayoutGrid, Library, List, MoreHorizontal, Pencil, Search, Trash2, Upload as UploadIcon,
} from "lucide-react";
import { toast } from "sonner";
import { api, type Paginated } from "@/lib/api";
import type { ResumeSummary, Template, Upload } from "@/lib/types";
import { cn, relativeTime } from "@/lib/utils";
import { PageHeader, SectionLabel } from "@/components/ui/Layout";
import { Badge, EmptyState, ErrorState, Skeleton } from "@/components/ui/Feedback";
import { Button, LinkButton } from "@/components/ui/Button";
import { Field, Input, Select } from "@/components/ui/Form";
import { Dialog, Dropdown, DropdownContent, DropdownItem, DropdownSeparator, DropdownTrigger, useConfirm } from "@/components/ui/Overlay";
import { UploadDropzone } from "@/components/resume/UploadDropzone";
import { ScaledPreview } from "@/components/resume/ResumePreview";
import { useUser } from "@/lib/auth";

type View = "grid" | "list";

function readView(): View {
  try {
    return localStorage.getItem("infyro-resume-view") === "list" ? "list" : "grid";
  } catch {
    return "grid";
  }
}

function useDebounced<T>(value: T, ms = 250) {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = window.setTimeout(() => setV(value), ms);
    return () => window.clearTimeout(t);
  }, [value, ms]);
  return v;
}

export default function Resumes() {
  const [params, setParams] = useSearchParams();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("active");
  const [template, setTemplate] = useState("");
  const [ordering, setOrdering] = useState("updated");
  const [view, setViewState] = useState<View>(readView);
  const [createOpen, setCreateOpen] = useState(params.get("new") === "1");
  const [uploadOpen, setUploadOpen] = useState(params.get("upload") === "1");
  const [rename, setRename] = useState<ResumeSummary | null>(null);
  const [dup, setDup] = useState<ResumeSummary | null>(null);
  const qc = useQueryClient();
  const confirm = useConfirm();
  const q = useDebounced(search);

  useEffect(() => {
    if (params.get("new")) setCreateOpen(true);
    if (params.get("upload")) setUploadOpen(true);
    if (params.get("new") || params.get("upload")) setParams({}, { replace: true });
  }, [params, setParams]);

  const setView = (v: View) => {
    setViewState(v);
    try {
      localStorage.setItem("infyro-resume-view", v);
    } catch {
      /* preference just won't persist */
    }
  };

  const qs = new URLSearchParams({ page_size: "100", with_content: "1", ordering });
  if (status === "archived") qs.set("status", "archived");
  else if (status !== "active") qs.set("status", status);
  if (q) qs.set("q", q);
  if (template) qs.set("template", template);
  const list = useQuery({
    queryKey: ["resumes", "list", qs.toString()],
    queryFn: () => api.get<Paginated<ResumeSummary>>(`/resumes/?${qs}`),
    placeholderData: keepPreviousData,
  });
  const uploads = useQuery({ queryKey: ["uploads"], queryFn: () => api.get<Paginated<Upload>>("/uploads/?page_size=6") });
  const templates = useQuery({ queryKey: ["templates"], queryFn: () => api.get<Template[]>("/templates/") });

  const patch = useMutation({
    mutationFn: ({ id, body }: { id: number; body: Record<string, unknown> }) => api.patch(`/resumes/${id}/`, body),
    onSuccess: (_d, v) => {
      if ("status" in v.body) toast.success(v.body.status === "archived" ? "Archived" : "Restored");
      qc.invalidateQueries({ queryKey: ["resumes"] });
    },
  });
  const remove = useMutation({
    mutationFn: (id: number) => api.del(`/resumes/${id}/`),
    onSuccess: () => {
      toast.success("Resume deleted");
      qc.invalidateQueries({ queryKey: ["resumes"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  const tName = (slug: string) => templates.data?.find((t) => t.slug === slug)?.name ?? slug;
  const filtered = !!(q || template || status !== "active");
  const results = list.data?.results ?? [];

  const actions = (r: ResumeSummary) => (
    <Dropdown>
      <DropdownTrigger asChild>
        <button className="relative z-10 rounded-md p-1.5 text-muted transition hover:bg-surface-3 hover:text-fg" aria-label={`Actions for ${r.title}`}>
          <MoreHorizontal className="size-4" />
        </button>
      </DropdownTrigger>
      <DropdownContent>
        <DropdownItem icon={<Pencil />} onSelect={() => setRename(r)}>Rename & target role</DropdownItem>
        <DropdownItem icon={<Copy />} onSelect={() => setDup(r)}>Duplicate for a role</DropdownItem>
        {r.status === "archived" ? (
          <DropdownItem icon={<ArchiveRestore />} onSelect={() => patch.mutate({ id: r.id, body: { status: "draft" } })}>Restore</DropdownItem>
        ) : (
          <DropdownItem icon={<Archive />} onSelect={() => patch.mutate({ id: r.id, body: { status: "archived" } })}>Archive</DropdownItem>
        )}
        <DropdownSeparator />
        <DropdownItem
          danger
          icon={<Trash2 />}
          onSelect={async () => {
            if (await confirm({ title: `Delete “${r.title}”?`, description: "The resume, its versions and its analysis reports will be permanently deleted. Exported files in your vault are kept until you delete them.", confirmLabel: "Delete resume" }))
              remove.mutate(r.id);
          }}
        >
          Delete
        </DropdownItem>
      </DropdownContent>
    </Dropdown>
  );

  return (
    <div>
      <PageHeader
        title="Resumes"
        description="Keep a general resume plus role-specific copies. Every export, analysis and application records the exact version used."
        actions={
          <>
            <Button variant="secondary" icon={<UploadIcon />} onClick={() => setUploadOpen(true)}>Import</Button>
            <Button icon={<FilePlus2 />} onClick={() => setCreateOpen(true)}>New resume</Button>
          </>
        }
      />

      <div className="mb-6 flex flex-col gap-3 lg:flex-row lg:items-center">
        <div className="relative lg:w-72">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-faint" />
          <Input aria-label="Search resumes" placeholder="Search title or role" value={search} onChange={(e) => setSearch(e.target.value)} className="pl-9" />
        </div>
        <div className="flex flex-wrap items-center gap-2 lg:ml-auto">
          <Select aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)} className="w-auto">
            <option value="active">Active</option>
            <option value="draft">Drafts</option>
            <option value="ready">Ready</option>
            <option value="archived">Archived</option>
            <option value="all">All</option>
          </Select>
          <Select aria-label="Template" value={template} onChange={(e) => setTemplate(e.target.value)} className="w-auto">
            <option value="">All templates</option>
            {templates.data?.map((t) => <option key={t.slug} value={t.slug}>{t.name}</option>)}
          </Select>
          <Select aria-label="Sort by" value={ordering} onChange={(e) => setOrdering(e.target.value)} className="w-auto">
            <option value="updated">Recently edited</option>
            <option value="created">Recently created</option>
            <option value="title">Title A–Z</option>
            <option value="oldest">Least recently edited</option>
          </Select>
          <div className="flex rounded-md border border-line bg-surface p-0.5" role="radiogroup" aria-label="View">
            {([["grid", LayoutGrid], ["list", List]] as const).map(([v, Icon]) => (
              <button
                key={v}
                role="radio"
                aria-checked={view === v}
                aria-label={`${v} view`}
                onClick={() => setView(v)}
                className={cn("rounded-[5px] p-1.5 transition-colors", view === v ? "bg-surface-3 text-fg" : "text-muted hover:text-fg")}
              >
                <Icon className="size-4" />
              </button>
            ))}
          </div>
        </div>
      </div>

      {list.isLoading ? (
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-[300px] rounded-md" />)}</div>
      ) : list.error ? (
        <ErrorState error={list.error} onRetry={() => list.refetch()} />
      ) : results.length === 0 ? (
        <EmptyState
          icon={<FileText />}
          title={filtered ? "Nothing matches those filters" : "Create your first resume"}
          description={filtered ? "Try a different search, status or template." : "Start from guided sections, adapt an example for your profession, or import an existing PDF, Word file or LinkedIn profile."}
          action={
            filtered ? (
              <Button variant="secondary" onClick={() => { setSearch(""); setTemplate(""); setStatus("active"); }}>Clear filters</Button>
            ) : (
              <>
                <Button icon={<FilePlus2 />} onClick={() => setCreateOpen(true)}>New resume</Button>
                <LinkButton to="/app/examples" variant="secondary" icon={<Library />}>Examples</LinkButton>
              </>
            )
          }
        />
      ) : view === "grid" ? (
        <div className={cn("grid gap-x-6 gap-y-8 transition-opacity sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4", list.isFetching && "opacity-70")}>
          {results.map((r) => (
            <div key={r.id} className="group relative">
              <Link to={`/app/resumes/${r.id}`} className="block" aria-label={`Open ${r.title}`}>
                <div className="overflow-hidden rounded-md border border-line bg-bg-subtle px-6 pt-6 transition group-hover:border-line-strong">
                  <div className="h-[210px] overflow-hidden">
                    <div className="transition duration-300 group-hover:-translate-y-1">{r.content && <ScaledPreview content={r.content} style={r.style} showBreaks={false} />}</div>
                  </div>
                </div>
              </Link>
              <div className="mt-3 flex items-start gap-2">
                <div className="min-w-0 flex-1">
                  <Link to={`/app/resumes/${r.id}`} className="block truncate text-[14px] font-medium hover:underline">{r.title}</Link>
                  <p className="truncate text-xs text-muted">{r.target_role || "No target role"} · {relativeTime(r.updated_at)}</p>
                </div>
                {actions(r)}
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-1.5">
                <Badge tone={r.status === "ready" ? "success" : r.status === "archived" ? "warning" : "neutral"}>{r.status}</Badge>
                <Badge>{tName(r.template)}</Badge>
                {r.latest_score && <Badge tone="brand">Quality {r.latest_score.quality_score}</Badge>}
                {r.source === "upload" && <Badge>imported</Badge>}
                {r.source === "example" && <Badge>from example</Badge>}
              </div>
              <div className="mt-2.5 flex items-center gap-2" title={`${r.completion.percent}% complete`}>
                <div className="h-1 flex-1 overflow-hidden rounded-full bg-surface-3">
                  <div className="h-full rounded-full bg-ink" style={{ width: `${r.completion.percent}%` }} />
                </div>
                <span className="font-mono text-[11px] text-muted">{r.completion.percent}%</span>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className={cn("overflow-x-auto rounded-lg border border-line bg-surface transition-opacity", list.isFetching && "opacity-70")}>
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="border-b border-line bg-surface-2 text-xs text-muted">
              <tr>
                <th className="px-4 py-2.5 font-medium">Title</th>
                <th className="px-4 py-2.5 font-medium">Template</th>
                <th className="px-4 py-2.5 font-medium">Status</th>
                <th className="px-4 py-2.5 font-medium">Complete</th>
                <th className="px-4 py-2.5 font-medium">Quality</th>
                <th className="px-4 py-2.5 font-medium">Edited</th>
                <th className="w-10 px-2 py-2.5"><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {results.map((r) => (
                <tr key={r.id} className="transition-colors hover:bg-surface-2">
                  <td className="px-4 py-3">
                    <Link to={`/app/resumes/${r.id}`} className="font-medium hover:underline">{r.title}</Link>
                    <p className="text-xs text-muted">{r.target_role || "No target role"}</p>
                  </td>
                  <td className="px-4 py-3 text-fg-2">{tName(r.template)}</td>
                  <td className="px-4 py-3"><Badge tone={r.status === "ready" ? "success" : "neutral"}>{r.status}</Badge></td>
                  <td className="px-4 py-3 font-mono text-xs">{r.completion.percent}%</td>
                  <td className="px-4 py-3 font-mono text-xs">{r.latest_score ? <Link className="hover:underline" to={`/app/reports/${r.latest_score.report_id}`}>{r.latest_score.quality_score}</Link> : "—"}</td>
                  <td className="whitespace-nowrap px-4 py-3 text-xs text-muted">{relativeTime(r.updated_at)}</td>
                  <td className="px-2 py-3">{actions(r)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {uploads.data && uploads.data.results.length > 0 && (
        <section className="mt-14">
          <SectionLabel>Recent imports</SectionLabel>
          <ul className="card divide-y divide-line">
            {uploads.data.results.map((u) => (
              <li key={u.id}>
                <Link to={`/app/uploads/${u.id}`} className="flex items-center gap-3 px-4 py-3 transition-colors hover:bg-surface-2">
                  <UploadIcon className="size-4 text-muted" />
                  <span className="min-w-0 flex-1 truncate text-sm font-medium">{u.original_name}</span>
                  <UploadStatus u={u} />
                  <span className="hidden text-xs text-muted sm:block">{relativeTime(u.created_at)}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      <CreateDialog open={createOpen} onOpenChange={setCreateOpen} templates={templates.data ?? []} onImport={() => { setCreateOpen(false); setUploadOpen(true); }} />
      <Dialog open={uploadOpen} onOpenChange={setUploadOpen} title="Import a resume" description="Upload a PDF or Word file — or your LinkedIn profile PDF. You review the extracted sections before a new resume is created.">
        <UploadDropzone onDone={() => setUploadOpen(false)} />
        <details className="mt-4 rounded-md border border-line bg-surface-2 px-3.5 py-3 text-[13px]">
          <summary className="cursor-pointer font-medium">Importing from LinkedIn</summary>
          <ol className="mt-2 list-decimal space-y-1 pl-5 text-muted">
            <li>Open your LinkedIn profile on a computer.</li>
            <li>Click <strong className="text-fg-2">More</strong> (or <strong className="text-fg-2">Resources</strong>) → <strong className="text-fg-2">Save to PDF</strong>.</li>
            <li>Upload the downloaded <span className="font-mono">Profile.pdf</span> here. We recognise its layout automatically.</li>
          </ol>
        </details>
      </Dialog>
      {rename && <RenameDialog resume={rename} onClose={() => setRename(null)} />}
      {dup && <DuplicateDialog resume={dup} onClose={() => setDup(null)} />}
    </div>
  );
}

export function UploadStatus({ u }: { u: Upload }) {
  const map: Record<Upload["status"], [string, "neutral" | "brand" | "success" | "warning" | "danger"]> = {
    pending: ["Queued", "neutral"], processing: ["Processing", "brand"], parsed: ["Ready to review", "success"],
    needs_review: ["Needs review", "warning"], failed: ["Failed", "danger"],
  };
  const [label, tone] = map[u.status];
  return <Badge tone={tone} dot>{u.imported_resume ? "Imported" : label}</Badge>;
}

function CreateDialog({ open, onOpenChange, templates, onImport }: { open: boolean; onOpenChange: (v: boolean) => void; templates: Template[]; onImport: () => void }) {
  const user = useUser();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const fresher = ["student", "fresher"].includes(user.profile.experience_level);
  const [form, setForm] = useState({ title: "", target_role: user.profile.preferred_roles[0] ?? "", template: fresher ? "launch" : "clarity", layout: fresher ? "fresher" : "standard" });
  const create = useMutation({
    mutationFn: () => api.post<{ id: number }>("/resumes/", { ...form, title: form.title.trim() || `${form.target_role.trim() || "General"} resume` }),
    onSuccess: (r) => {
      qc.invalidateQueries({ queryKey: ["resumes"] });
      onOpenChange(false);
      navigate(`/app/resumes/${r.id}`);
    },
  });
  const chosen = templates.find((t) => t.slug === form.template);
  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title="New resume"
      description="We'll pre-fill your name and email. Everything can be changed later."
      size="lg"
      footer={
        <>
          <Button variant="secondary" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button loading={create.isPending} onClick={() => create.mutate()}>Create & open editor</Button>
        </>
      }
    >
      <div className="grid gap-6 sm:grid-cols-[1fr_180px]">
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); create.mutate(); }}>
          <Field label="Title" hint="Only you see this — e.g. “Data Analyst — general”.">{(id) => <Input id={id} value={form.title} maxLength={120} onChange={(e) => setForm({ ...form, title: e.target.value })} autoFocus />}</Field>
          <Field label="Target role (optional)">{(id) => <Input id={id} value={form.target_role} maxLength={120} onChange={(e) => setForm({ ...form, target_role: e.target.value })} />}</Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Template">{(id) => <Select id={id} value={form.template} onChange={(e) => setForm({ ...form, template: e.target.value })}>{templates.map((t) => <option key={t.slug} value={t.slug}>{t.name} — {t.category}</option>)}</Select>}</Field>
            <Field label="Section order">{(id) => <Select id={id} value={form.layout} onChange={(e) => setForm({ ...form, layout: e.target.value })}><option value="standard">Experience first</option><option value="fresher">Education & projects first</option></Select>}</Field>
          </div>
          <button type="submit" hidden />
        </form>
        <div className="hidden sm:block" aria-hidden>
          {chosen && <ScaledPreview content={{ personal: { full_name: user.full_name, headline: form.target_role, email: user.email, phone: "", location: "", links: [], show_email: true, show_phone: true, show_location: true }, sections: [] }} style={chosen.style} showBreaks={false} />}
          <p className="mt-2 text-center text-xs text-muted">{chosen?.name}</p>
        </div>
      </div>
      <div className="mt-6 grid gap-2 border-t border-line pt-4 sm:grid-cols-2">
        <Link to="/app/examples" onClick={() => onOpenChange(false)} className="flex items-center gap-3 rounded-md border border-line p-3 text-sm transition hover:border-line-strong">
          <Library className="size-4 text-muted" />
          <span><span className="block font-medium">Start from an example</span><span className="text-xs text-muted">Written for 9 professions</span></span>
        </Link>
        <button onClick={onImport} className="flex items-center gap-3 rounded-md border border-line p-3 text-left text-sm transition hover:border-line-strong">
          <UploadIcon className="size-4 text-muted" />
          <span><span className="block font-medium">Import instead</span><span className="text-xs text-muted">PDF, Word or LinkedIn profile</span></span>
        </button>
      </div>
    </Dialog>
  );
}

function RenameDialog({ resume, onClose }: { resume: ResumeSummary; onClose: () => void }) {
  const qc = useQueryClient();
  const [title, setTitle] = useState(resume.title);
  const [role, setRole] = useState(resume.target_role);
  const save = useMutation({
    mutationFn: () => api.patch(`/resumes/${resume.id}/`, { title: title.trim(), target_role: role.trim() }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["resumes"] });
      toast.success("Saved");
      onClose();
    },
  });
  return (
    <Dialog open onOpenChange={(v) => !v && onClose()} title="Rename resume" size="sm"
      footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button disabled={!title.trim()} loading={save.isPending} onClick={() => save.mutate()}>Save</Button></>}>
      <div className="space-y-4">
        <Field label="Title" error={!title.trim() ? "A title is required." : undefined}>{(id) => <Input id={id} value={title} maxLength={120} onChange={(e) => setTitle(e.target.value)} invalid={!title.trim()} />}</Field>
        <Field label="Target role">{(id) => <Input id={id} value={role} maxLength={120} onChange={(e) => setRole(e.target.value)} />}</Field>
      </div>
    </Dialog>
  );
}

function DuplicateDialog({ resume, onClose }: { resume: ResumeSummary; onClose: () => void }) {
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [title, setTitle] = useState(`${resume.title} (copy)`);
  const [role, setRole] = useState(resume.target_role);
  const dup = useMutation({
    mutationFn: () => api.post<{ id: number }>(`/resumes/${resume.id}/duplicate/`, { title: title.trim(), target_role: role.trim() }),
    onSuccess: (r) => {
      qc.invalidateQueries({ queryKey: ["resumes"] });
      toast.success("Copy created");
      onClose();
      navigate(`/app/resumes/${r.id}`);
    },
  });
  return (
    <Dialog open onOpenChange={(v) => !v && onClose()} title="Duplicate for a role" description="Tailor the copy for a specific job while the original stays unchanged." size="sm"
      footer={<><Button variant="secondary" onClick={onClose}>Cancel</Button><Button disabled={!title.trim()} loading={dup.isPending} onClick={() => dup.mutate()} icon={<Copy />}>Duplicate</Button></>}>
      <div className="space-y-4">
        <Field label="New title">{(id) => <Input id={id} value={title} maxLength={120} onChange={(e) => setTitle(e.target.value)} />}</Field>
        <Field label="Target role">{(id) => <Input id={id} value={role} maxLength={120} onChange={(e) => setRole(e.target.value)} placeholder="e.g. Backend Engineer at Acme" />}</Field>
      </div>
    </Dialog>
  );
}
