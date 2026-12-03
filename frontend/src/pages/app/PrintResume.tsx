import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, Printer } from "lucide-react";
import { api } from "@/lib/api";
import type { Resume, ResumeContent } from "@/lib/types";
import { ResumeDocument, useFitOnePage, withDefaults } from "@/components/resume/ResumePreview";
import { Button } from "@/components/ui/Button";
import { ErrorState, FullPageLoader } from "@/components/ui/Feedback";

const EMPTY = {} as ResumeContent; // stable placeholder while the resume loads
const MARGINS = { compact: 14, comfortable: 17, spacious: 19 } as const;

/** Print-only view: the resume at true size with matching @page size and margins. */
export default function PrintResume() {
  const { id } = useParams();
  const q = useQuery({ queryKey: ["resume", Number(id)], queryFn: () => api.get<Resume>(`/resumes/${id}/`) });
  const [printed, setPrinted] = useState(false);
  const style = withDefaults(q.data?.style);
  const margin = MARGINS[style.density] ?? 17;
  const size = style.page_size === "letter" ? "letter" : "A4";
  // One page: shrink the text until it fits inside the page margins.
  const pageH = (size === "A4" ? 297 : 279.4) - margin * 2;
  const fit = useFitOnePage(q.data?.content ?? EMPTY, style, pageH * (96 / 25.4));

  useEffect(() => {
    if (!q.data || printed) return;
    document.title = `${q.data.content.personal.full_name || q.data.title} — Resume`;
    // Give web fonts a moment so the print layout matches the preview.
    const t = window.setTimeout(() => {
      setPrinted(true);
      window.print();
    }, 450);
    return () => window.clearTimeout(t);
  }, [q.data, printed]);

  if (q.isLoading) return <FullPageLoader />;
  if (q.error) return <div className="p-6"><ErrorState error={q.error} onRetry={() => q.refetch()} /></div>;
  const r = q.data!;

  return (
    <div className="min-h-dvh bg-bg-subtle print:bg-white">
      <style>{`
        @page { size: ${size}; margin: ${margin}mm; }
        @media print { html, body { background: #fff !important; } .print-sheet { padding: 0 !important; margin: 0 !important; } .resume-doc { -webkit-print-color-adjust: exact; print-color-adjust: exact; } }
      `}</style>
      <div className="no-print sticky top-0 z-10 flex items-center gap-3 border-b border-line bg-bg/90 px-4 py-3 backdrop-blur">
        <Link to={`/app/resumes/${r.id}`} className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-fg">
          <ArrowLeft className="size-4" /> Back to editor
        </Link>
        <p className="ml-2 hidden text-sm text-muted sm:block">
          Tip: choose “Save as PDF” as the destination, and turn on “Background graphics” for coloured headers.
        </p>
        <Button size="sm" className="ml-auto" icon={<Printer />} onClick={() => window.print()}>Print</Button>
      </div>
      <div className="print-sheet mx-auto my-8 w-fit bg-white shadow-[var(--shadow-paper)] print:shadow-none" style={{ padding: `${margin}mm` }}>
        <div ref={fit.ref} style={{ width: `calc(${size === "A4" ? "210mm" : "8.5in"} - ${margin * 2}mm)` }} className="print:w-auto">
          <ResumeDocument content={r.content} style={fit.style} print />
        </div>
      </div>
    </div>
  );
}
