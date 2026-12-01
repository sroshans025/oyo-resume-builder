import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { DndContext, KeyboardSensor, PointerSensor, closestCenter, useSensor, useSensors, type DragEndEvent } from "@dnd-kit/core";
import { SortableContext, arrayMove, sortableKeyboardCoordinates, useSortable, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import {
  Activity, AlertCircle, ArrowLeft, Check, Copy, Download, Eye, EyeOff, FileDown, FileText, GripVertical, History,
  Loader2, MoreHorizontal, PenLine, Plus, Printer, Share2, Sparkles, Target, Trash2, UserRound,
} from "lucide-react";
import { toast } from "sonner";
import { api, ApiError, downloadUrl } from "@/lib/api";
import type { Resume, ResumeContent, ResumeDesign, Section, SectionType, Template, Version } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Button, IconButton } from "@/components/ui/Button";
import { Badge, Callout, ErrorState, FullPageLoader } from "@/components/ui/Feedback";
import { Dropdown, DropdownContent, DropdownItem, DropdownLabel, DropdownSeparator, DropdownTrigger, useConfirm } from "@/components/ui/Overlay";
import { PAGE_SIZES, ScaledPreview, withDefaults } from "@/components/resume/ResumePreview";
import { PersonalEditor, SECTION_LABELS, SectionEditor, emptySection, type OpenAI } from "@/components/resume/SectionEditors";
import { AIStudio, type StudioContext, type StudioMode } from "@/components/resume/AIStudio";
import { DesignPanel } from "@/components/resume/DesignPanel";
import { ReviewPanel, TailorPanel, useLiveScore } from "@/components/resume/ReviewPanel";
import { SaveIndicator, ShareDialog, TitleEditor, VersionsDrawer, type SaveState } from "@/components/resume/EditorParts";

const PERSONAL = "__personal";
type Panel = "content" | "design" | "review" | "tailor";
const PANELS: { id: Panel; label: string }[] = [
  { id: "content", label: "Content" },
  { id: "design", label: "Design" },
  { id: "review", label: "Review" },
  { id: "tailor", label: "Tailor" },
];

function itemCount(s: Section) {
  if (s.type === "summary" || s.type === "custom") return s.data.text?.trim() ? null : 0;
  if (s.type === "skills") return s.data.groups?.reduce((n, g) => n + g.skills.length, 0) ?? 0;
  return s.data.items?.length ?? 0;
}

export default function ResumeEditor() {
  const { id } = useParams();
  const rid = Number(id);
  const qc = useQueryClient();
  const navigate = useNavigate();
  const confirm = useConfirm();
  const q = useQuery({ queryKey: ["resume", rid], queryFn: () => api.get<Resume>(`/resumes/${rid}/`), refetchOnWindowFocus: false });
  const templates = useQuery({ queryKey: ["templates"], queryFn: () => api.get<Template[]>("/templates/") });

  const [content, setContent] = useState<ResumeContent | null>(null);
  const [design, setDesign] = useState<ResumeDesign>({});
  const [revision, setRevision] = useState(0);
  const [saveState, setSaveState] = useState<SaveState>("saved");
  const [savedAt, setSavedAt] = useState<string | null>(null);
  const [active, setActive] = useState<string>(PERSONAL);
  const [panel, setPanel] = useState<Panel>("content");
  const [pages, setPages] = useState(1);
  const [mobileView, setMobileView] = useState<"edit" | "preview">("edit");
  const [railOpen, setRailOpen] = useState(false);
  const [studio, setStudio] = useState<{ open: boolean; mode: StudioMode; ctx: StudioContext }>({ open: false, mode: "bullet", ctx: {} });
  const [versionsOpen, setVersionsOpen] = useState(false);
  const [shareOpen, setShareOpen] = useState(false);
  const [fieldError, setFieldError] = useState<ApiError | null>(null);
  const timer = useRef<number | undefined>(undefined);
  const designTimer = useRef<number | undefined>(undefined);
  const latest = useRef<{ content: ResumeContent | null; revision: number }>({ content: null, revision: 0 });
  const pending = useRef(false);
  const panelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (q.data && content === null) {
      setContent(q.data.content);
      setDesign(q.data.design ?? {});
      setRevision(q.data.revision);
      setSavedAt(q.data.updated_at);
    }
  }, [q.data, content]);
  latest.current = { content, revision };

  const save = useCallback(
    async (force = false) => {
      window.clearTimeout(timer.current);
      pending.current = false;
      const { content: c, revision: r } = latest.current;
      if (!c) return;
      setSaveState("saving");
      try {
        const res = await api.put<{ revision: number; updated_at: string }>(`/resumes/${rid}/content/`, { revision: r, content: c, force });
        setRevision(res.revision);
        latest.current.revision = res.revision;
        setSavedAt(res.updated_at);
        setFieldError(null);
        setSaveState((s) => (s === "saving" ? "saved" : s));
        qc.invalidateQueries({ queryKey: ["resumes"] });
      } catch (e) {
        const err = e as ApiError;
        if (err.status === 409) setSaveState("conflict");
        else {
          setSaveState("error");
          if (err.status === 400) setFieldError(err);
        }
      }
    },
    [rid, qc],
  );

  const update = (next: ResumeContent) => {
    setContent(next);
    setSaveState("dirty");
    pending.current = true;
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => save(), 1200);
  };

  useEffect(() => {
    const handler = (e: BeforeUnloadEvent) => {
      if (saveState === "dirty" || saveState === "saving" || saveState === "error") {
        e.preventDefault();
        e.returnValue = "";
      }
    };
    const keys = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        save();
      }
    };
    window.addEventListener("beforeunload", handler);
    window.addEventListener("keydown", keys);
    return () => {
      window.removeEventListener("beforeunload", handler);
      window.removeEventListener("keydown", keys);
    };
  }, [saveState, save]);
  useEffect(
    () => () => {
      window.clearTimeout(timer.current);
      window.clearTimeout(designTimer.current);
    },
    [],
  );

  const patchMeta = useMutation({
    mutationFn: (body: Partial<Pick<Resume, "title" | "template" | "target_role" | "status" | "design">>) => api.patch<Resume>(`/resumes/${rid}/`, body),
    onSuccess: (r) => {
      qc.setQueryData<Resume>(["resume", rid], (old) => (old ? { ...old, ...r, content: old.content } : old));
      qc.invalidateQueries({ queryKey: ["resumes"] });
    },
  });

  const changeDesign = (next: ResumeDesign) => {
    setDesign(next);
    window.clearTimeout(designTimer.current);
    designTimer.current = window.setTimeout(() => patchMeta.mutate({ design: next }), 350);
  };
  const changeTemplate = (slug: string) => {
    if (slug === q.data?.template) return;
    // A new template brings its own look; keep only the page-size preference.
    const next: ResumeDesign = design.page_size ? { page_size: design.page_size } : {};
    setDesign(next);
    window.clearTimeout(designTimer.current);
    patchMeta.mutate({ template: slug, design: next });
  };

  const exportFile = useMutation({
    mutationFn: async (format: "pdf" | "docx") => {
      if (saveState !== "saved") await save();
      return api.post<{ url: string; page_count: number; version: Version }>(`/resumes/${rid}/export/`, { format });
    },
    onSuccess: (r, format) => {
      downloadUrl(r.url);
      toast.success(`${format === "pdf" ? "PDF" : "Word document"} ready — saved as version ${r.version.number}`, {
        description: format === "pdf" ? `${r.page_count} page${r.page_count === 1 ? "" : "s"}. A copy is in your document vault.` : "A copy is in your document vault.",
      });
      qc.invalidateQueries({ queryKey: ["versions", rid] });
    },
  });

  const healthCheck = useMutation({
    mutationFn: async () => {
      if (saveState !== "saved") await save();
      return api.post<{ id: number }>("/reports/health/", { resume_id: rid });
    },
    onSuccess: (r) => navigate(`/app/reports/${r.id}`),
  });

  const duplicate = useMutation({
    mutationFn: async () => {
      if (saveState !== "saved") await save();
      return api.post<{ id: number }>(`/resumes/${rid}/duplicate/`, { title: `${q.data?.title ?? "Resume"} (copy)`, target_role: q.data?.target_role ?? "" });
    },
    onSuccess: (r) => {
      toast.success("Copy created — you're now editing the copy");
      qc.invalidateQueries({ queryKey: ["resumes"] });
      setContent(null);
      navigate(`/app/resumes/${r.id}`);
    },
  });

  const score = useLiveScore(rid, revision, !!content);

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 4 } }), useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }));
  const onDragEnd = (e: DragEndEvent) => {
    if (!content || !e.over || e.active.id === e.over.id) return;
    const from = content.sections.findIndex((s) => s.key === e.active.id);
    const to = content.sections.findIndex((s) => s.key === e.over!.id);
    update({ ...content, sections: arrayMove(content.sections, from, to) });
  };

  const openAI: OpenAI = (mode, ctx) => setStudio({ open: true, mode, ctx: { ...ctx, resumeId: rid, targetRole: q.data?.target_role } });
  const select = (key: string) => {
    setActive(key);
    setPanel("content");
    setMobileView("edit");
    setRailOpen(false);
    panelRef.current?.scrollTo({ top: 0 });
  };
  const goToSection = (title: string | null) => {
    const match = content?.sections.find((s) => s.title.toLowerCase() === (title ?? "").toLowerCase());
    select(match ? match.key : PERSONAL);
  };

  const template = useMemo(() => templates.data?.find((t) => t.slug === q.data?.template), [templates.data, q.data?.template]);
  const style = useMemo(() => withDefaults({ ...(template?.style ?? q.data?.style), ...design }), [template, q.data?.style, design]);

  // Leaving the editor (or switching resume via the palette, which reuses this
  // component) must not drop edits still waiting for the autosave debounce.
  useEffect(() => {
    setContent(null);
    setActive(PERSONAL);
    return () => {
      const { content: c, revision: r } = latest.current;
      if (!pending.current || !c) return;
      pending.current = false;
      window.clearTimeout(timer.current);
      api
        .put(`/resumes/${rid}/content/`, { revision: r, content: c })
        .then(() => qc.invalidateQueries({ queryKey: ["resumes"] }))
        .catch(() => toast.error("Your last edits couldn't be saved", { description: "Reopen the resume to check its latest saved state." }));
    };
  }, [rid, qc]);

  if (q.isLoading || (!content && !q.error)) return <FullPageLoader />;
  if (q.error) return <div className="p-6"><ErrorState error={q.error} onRetry={() => q.refetch()} /></div>;
  const resume = q.data!;
  const c = content!;
  const activeSection = c.sections.find((s) => s.key === active);
  const presentTypes = new Set(c.sections.map((s) => s.type));
  const addable = (Object.keys(SECTION_LABELS) as SectionType[]).filter((t) => t === "custom" || !presentTypes.has(t));
  const completion = score.data?.completion.percent;

  return (
    <div className="flex min-h-[calc(100dvh-3.5rem)] flex-col lg:h-[calc(100dvh-3.5rem)]">
      {/* Toolbar */}
      <div className="no-print z-10 shrink-0 border-b border-line bg-surface">
        <div className="flex items-center gap-1.5 px-3 py-2 sm:px-4">
          <IconButton label="Back to resumes" onClick={() => navigate("/app/resumes")}>
            <ArrowLeft className="size-4" />
          </IconButton>
          <TitleEditor value={resume.title} onSave={(title) => patchMeta.mutate({ title })} />
          <Badge tone={resume.status === "ready" ? "success" : "neutral"} className="hidden md:inline-flex">{resume.status}</Badge>
          <span className="mx-1 hidden h-4 w-px bg-line sm:block" aria-hidden />
          <SaveIndicator state={saveState} savedAt={savedAt} onRetry={() => save()} />
          <div className="ml-auto flex items-center gap-1.5">
            <Button variant="ghost" size="sm" icon={<Sparkles className="text-brand-fg" />} onClick={() => openAI("bullet", {})} className="hidden md:inline-flex">
              Writing Studio
            </Button>
            <Button variant="ghost" size="sm" icon={<History />} onClick={() => setVersionsOpen(true)} className="hidden sm:inline-flex">
              Versions
            </Button>
            <Button variant="secondary" size="sm" icon={<Share2 />} onClick={() => setShareOpen(true)} className="hidden sm:inline-flex">
              Share
            </Button>
            <Dropdown>
              <DropdownTrigger asChild>
                <Button size="sm" icon={exportFile.isPending ? <Loader2 className="animate-spin" /> : <Download />}>Export</Button>
              </DropdownTrigger>
              <DropdownContent className="w-60">
                <DropdownLabel>{PAGE_SIZES[style.page_size].label} · {pages} page{pages > 1 ? "s" : ""}</DropdownLabel>
                <DropdownItem icon={<FileDown />} onSelect={() => exportFile.mutate("pdf")}>PDF — text-selectable</DropdownItem>
                <DropdownItem icon={<FileText />} onSelect={() => exportFile.mutate("docx")}>Word (.docx)</DropdownItem>
                <DropdownSeparator />
                <DropdownItem icon={<Printer />} onSelect={async () => { if (saveState !== "saved") await save(); window.open(`/app/resumes/${rid}/print`, "_blank", "noopener"); }}>
                  Print…
                </DropdownItem>
              </DropdownContent>
            </Dropdown>
            <Dropdown>
              <DropdownTrigger asChild>
                <IconButton label="More actions"><MoreHorizontal className="size-4" /></IconButton>
              </DropdownTrigger>
              <DropdownContent className="w-56">
                <DropdownItem icon={<Sparkles />} onSelect={() => openAI("bullet", {})}>Writing Studio</DropdownItem>
                <DropdownItem icon={<History />} onSelect={() => setVersionsOpen(true)}>Version history</DropdownItem>
                <DropdownItem icon={<Share2 />} onSelect={() => setShareOpen(true)}>Share…</DropdownItem>
                <DropdownItem icon={<Copy />} onSelect={() => duplicate.mutate()}>Duplicate</DropdownItem>
                <DropdownSeparator />
                <DropdownItem icon={<Activity />} onSelect={() => healthCheck.mutate()}>Save a full health report</DropdownItem>
                <DropdownItem icon={<Target />} onSelect={() => navigate(`/app/job-match?resume=${rid}`)}>Full job match</DropdownItem>
                <DropdownSeparator />
                <DropdownItem icon={<Check />} onSelect={() => patchMeta.mutate({ status: resume.status === "ready" ? "draft" : "ready" })}>
                  Mark as {resume.status === "ready" ? "draft" : "ready"}
                </DropdownItem>
              </DropdownContent>
            </Dropdown>
          </div>
        </div>
        {saveState === "conflict" && (
          <div className="border-t border-amber-600/25 bg-amber-50 px-4 py-2.5 text-sm text-amber-950 dark:bg-amber-400/10 dark:text-amber-100">
            <div className="flex flex-wrap items-center gap-3">
              <AlertCircle className="size-4" />
              <span className="flex-1">This resume changed in another tab or device. Your latest edits aren't saved yet.</span>
              <Button
                size="xs"
                variant="secondary"
                onClick={async () => {
                  if (await confirm({ title: "Discard your unsaved edits?", description: "The latest saved version will be loaded.", confirmLabel: "Reload" })) {
                    setContent(null);
                    q.refetch();
                    setSaveState("saved");
                  }
                }}
              >
                Reload latest
              </Button>
              <Button size="xs" onClick={() => save(true)}>Keep mine & overwrite</Button>
            </div>
          </div>
        )}
        {fieldError && saveState === "error" && (
          <div className="border-t border-red-600/20 bg-red-50 px-4 py-2 text-sm text-red-900 dark:bg-red-400/10 dark:text-red-100">Couldn't save: {fieldError.friendly}</div>
        )}
        <div className="flex border-t border-line lg:hidden" role="tablist" aria-label="Editor view">
          {(["edit", "preview"] as const).map((v) => (
            <button
              key={v}
              role="tab"
              aria-selected={mobileView === v}
              onClick={() => setMobileView(v)}
              className={cn("flex-1 py-2 text-sm capitalize transition-colors", mobileView === v ? "border-b-[1.5px] border-fg font-medium text-fg" : "text-muted")}
            >
              {v}
            </button>
          ))}
        </div>
      </div>

      <div className="grid min-h-0 flex-1 lg:grid-cols-[228px_minmax(0,1fr)_minmax(0,1.02fr)]">
        {/* Section rail */}
        <aside id="section-rail" className={cn("min-h-0 overflow-y-auto border-line bg-bg-subtle p-3 scrollbar-thin lg:block lg:border-r", mobileView === "edit" && railOpen ? "block border-b" : "hidden")} aria-label="Sections">
          <div className="mb-3 rounded-md border border-line bg-surface px-3 py-2.5">
            <div className="flex items-baseline justify-between text-[12px]">
              <span className="font-medium">Completeness</span>
              <span className="font-mono text-muted">{completion ?? "—"}%</span>
            </div>
            <div className="mt-2 h-1 overflow-hidden rounded-full bg-surface-3">
              <div className="h-full rounded-full bg-ink transition-[width] duration-500" style={{ width: `${completion ?? 0}%` }} />
            </div>
          </div>
          <button
            onClick={() => select(PERSONAL)}
            className={cn(
              "mb-1 flex w-full items-center gap-2 rounded-md px-2.5 py-2 text-[13.5px] transition-colors",
              active === PERSONAL && panel === "content" ? "bg-surface font-medium text-fg shadow-xs ring-1 ring-line" : "text-fg-2 hover:bg-surface-3/70",
            )}
          >
            <UserRound className="size-4 text-muted" /> Personal details
          </button>
          <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={onDragEnd}>
            <SortableContext items={c.sections.map((s) => s.key)} strategy={verticalListSortingStrategy}>
              <ul className="space-y-px">
                {c.sections.map((s) => (
                  <SortableSection
                    key={s.key}
                    section={s}
                    active={active === s.key && panel === "content"}
                    onSelect={() => select(s.key)}
                    onToggle={() => update({ ...c, sections: c.sections.map((x) => (x.key === s.key ? { ...x, visible: !x.visible } : x)) })}
                  />
                ))}
              </ul>
            </SortableContext>
          </DndContext>
          <Dropdown>
            <DropdownTrigger asChild>
              <Button variant="ghost" size="sm" className="mt-2 w-full justify-start text-muted" icon={<Plus />}>Add section</Button>
            </DropdownTrigger>
            <DropdownContent align="start" className="w-56">
              {addable.map((t) => (
                <DropdownItem
                  key={t}
                  onSelect={() => {
                    const s = emptySection(t);
                    update({ ...c, sections: [...c.sections, s] });
                    select(s.key);
                  }}
                >
                  {SECTION_LABELS[t]}
                </DropdownItem>
              ))}
            </DropdownContent>
          </Dropdown>
          <p className="mt-4 px-1 text-[11px] leading-relaxed text-faint">Drag to reorder (or focus the handle, press space, then use arrow keys). Hidden sections stay saved but aren't exported.</p>
        </aside>

        {/* Panel */}
        <section className={cn("flex min-h-0 min-w-0 flex-col lg:flex", mobileView === "edit" ? "flex" : "hidden")} aria-label="Editor">
          <div className="shrink-0 border-b border-line px-4 pt-3 sm:px-6">
            <div role="tablist" aria-label="Editor panels" className="-mb-px flex gap-1">
              {PANELS.map((p) => (
                <button
                  key={p.id}
                  role="tab"
                  aria-selected={panel === p.id}
                  onClick={() => setPanel(p.id)}
                  className={cn(
                    "flex items-center gap-1.5 border-b-[1.5px] px-2.5 pb-2.5 pt-1 text-[13.5px] transition-colors",
                    panel === p.id ? "border-fg font-medium text-fg" : "border-transparent text-muted hover:text-fg",
                  )}
                >
                  {p.id === "content" && <PenLine className="size-3.5" />}
                  {p.label}
                  {p.id === "review" && score.data && (
                    <span className="rounded bg-surface-3 px-1 font-mono text-[10.5px] text-muted">{score.data.ats.score}</span>
                  )}
                </button>
              ))}
            </div>
          </div>
          {panel === "content" && (
            <div className="flex shrink-0 items-center gap-2 border-b border-line px-3 py-2 lg:hidden">
              <div className="scrollbar-thin flex min-w-0 flex-1 gap-1.5 overflow-x-auto">
                {[{ key: PERSONAL, title: "Personal" }, ...c.sections].map((s) => (
                  <button
                    key={s.key}
                    onClick={() => select(s.key)}
                    className={cn("shrink-0 rounded-full border px-3 py-1 text-[12.5px] transition-colors", active === s.key ? "border-fg bg-fg text-bg" : "border-line bg-surface text-fg-2")}
                  >
                    {s.title}
                  </button>
                ))}
              </div>
              <Button size="xs" variant="secondary" aria-expanded={railOpen} aria-controls="section-rail" onClick={() => setRailOpen((v) => !v)}>
                {railOpen ? "Done" : "Manage"}
              </Button>
            </div>
          )}
          <div ref={panelRef} className="scrollbar-thin min-h-0 flex-1 overflow-y-auto px-4 py-6 sm:px-6">
            <div key={`${panel}-${active}`} className="mx-auto max-w-[640px] animate-fade-up">
              {panel === "content" &&
                (active === PERSONAL ? (
                  <>
                    <h2 className="display mb-1 text-[28px]">Personal details</h2>
                    <p className="mb-6 text-sm text-muted">The contact block at the top of your resume.</p>
                    <PersonalEditor value={c.personal} onChange={(personal) => update({ ...c, personal })} errors={(k) => fieldError?.field(`content.${k}`) ?? fieldError?.field(k)} />
                  </>
                ) : activeSection ? (
                  <>
                    <div className="mb-6 flex items-start justify-between gap-2">
                      <h2 className="display text-[28px] leading-tight">{activeSection.title || SECTION_LABELS[activeSection.type]}</h2>
                      <Button
                        size="xs"
                        variant="ghost"
                        icon={<Trash2 />}
                        className="text-muted hover:text-danger"
                        onClick={async () => {
                          if (await confirm({ title: `Remove “${activeSection.title}”?`, description: "The section and its entries will be removed from the draft. Saved versions keep a copy.", confirmLabel: "Remove section" })) {
                            update({ ...c, sections: c.sections.filter((s) => s.key !== activeSection.key) });
                            setActive(PERSONAL);
                          }
                        }}
                      >
                        Remove
                      </Button>
                    </div>
                    <SectionEditor section={activeSection} openAI={openAI} onChange={(s) => update({ ...c, sections: c.sections.map((x) => (x.key === s.key ? s : x)) })} />
                  </>
                ) : null)}
              {panel === "design" && (
                <DesignPanel
                  templates={templates.data ?? []}
                  templateSlug={resume.template}
                  design={design}
                  style={style}
                  content={c}
                  onTemplate={changeTemplate}
                  onDesign={changeDesign}
                />
              )}
              {panel === "review" && (
                <ReviewPanel
                  resumeId={rid}
                  score={score}
                  saving={saveState === "dirty" || saveState === "saving"}
                  onGoToSection={goToSection}
                  onRunFullCheck={() => healthCheck.mutate()}
                  fullCheckPending={healthCheck.isPending}
                />
              )}
              {panel === "tailor" && <TailorPanel resumeId={rid} revision={revision} />}
            </div>
          </div>
        </section>

        {/* Preview */}
        <section className={cn("min-h-0 overflow-y-auto border-line bg-surface-3/60 scrollbar-thin lg:block lg:border-l", mobileView === "preview" ? "block" : "hidden")} aria-label="Live preview">
          <div className="sticky top-0 z-[1] flex items-center justify-between gap-2 border-b border-line bg-surface-3/90 px-4 py-2 text-xs backdrop-blur sm:px-6">
            <span className="text-muted">
              {template?.name ?? "Template"} · {PAGE_SIZES[style.page_size].label}
            </span>
            <Badge tone={pages > 2 ? "warning" : "neutral"}>
              {pages} page{pages > 1 ? "s" : ""}
            </Badge>
          </div>
          <div className="p-4 sm:p-8">
            <div className="mx-auto max-w-[720px]">
              <ScaledPreview content={c} style={style} highlightKey={panel === "content" ? active : null} onPages={setPages} />
              {pages > 2 && <Callout tone="warning" className="mt-4">Longer than two pages. Unless you're writing an academic CV, consider trimming older or less relevant details.</Callout>}
            </div>
          </div>
        </section>
      </div>

      <AIStudio open={studio.open} onOpenChange={(o) => setStudio((s) => ({ ...s, open: o }))} mode={studio.mode} ctx={studio.ctx} />
      <VersionsDrawer
        open={versionsOpen}
        onOpenChange={setVersionsOpen}
        resumeId={rid}
        beforeAction={() => save()}
        onRestored={(r) => {
          setContent(r.content);
          setDesign(r.design ?? {});
          setRevision(r.revision);
          setSaveState("saved");
          qc.setQueryData(["resume", rid], r);
        }}
      />
      <ShareDialog open={shareOpen} onOpenChange={setShareOpen} resumeId={rid} />
    </div>
  );
}

function SortableSection({ section, active, onSelect, onToggle }: { section: Section; active: boolean; onSelect: () => void; onToggle: () => void }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id: section.key });
  const count = itemCount(section);
  return (
    <li ref={setNodeRef} style={{ transform: CSS.Transform.toString(transform), transition }} className={cn(isDragging && "relative z-10")}>
      <div
        className={cn(
          "group flex items-center rounded-md text-[13.5px] transition-colors",
          active ? "bg-surface font-medium text-fg shadow-xs ring-1 ring-line" : "text-fg-2 hover:bg-surface-3/70",
          isDragging && "bg-surface shadow-[var(--shadow-lift)] ring-1 ring-line",
          !section.visible && "opacity-60",
        )}
      >
        <button {...attributes} {...listeners} className="cursor-grab touch-none px-1.5 py-2 text-faint active:cursor-grabbing" aria-label={`Reorder ${section.title}`}>
          <GripVertical className="size-3.5" />
        </button>
        <button onClick={onSelect} className="flex min-w-0 flex-1 items-center gap-2 py-2 text-left">
          <span className="truncate">{section.title}</span>
          {count === 0 && <span className="size-1.5 shrink-0 rounded-full bg-warning" title="No content yet" aria-hidden />}
        </button>
        <button
          onClick={onToggle}
          className={cn("mr-1 rounded p-1 text-faint transition hover:bg-surface-3 hover:text-fg", section.visible && "opacity-0 group-hover:opacity-100 focus-visible:opacity-100")}
          aria-label={section.visible ? `Hide ${section.title}` : `Show ${section.title}`}
          title={section.visible ? "Hide from resume" : "Show on resume"}
        >
          {section.visible ? <Eye className="size-3.5" /> : <EyeOff className="size-3.5" />}
        </button>
      </div>
    </li>
  );
}
