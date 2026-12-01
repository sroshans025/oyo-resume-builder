import { motion } from "framer-motion";
import { ArrowRight, Check } from "lucide-react";
import { LinkButton } from "@/components/ui/Button";

const GROUPS: { title: string; text: string; items: string[] }[] = [
  {
    title: "Resume builder",
    text: "Guided sections, a page-accurate live preview and autosave you never have to think about.",
    items: [
      "Personal details with per-resume privacy toggles",
      "Summary, experience, education, skills, projects, certifications",
      "Awards, volunteering, publications, languages, references and custom sections",
      "Drag-and-drop section order; hide sections without deleting them",
      "Duplicate a resume for each role; rename, archive and delete",
      "Start from blank, an example for your profession, or an import",
    ],
  },
  {
    title: "Design controls",
    text: "Eighteen single-column templates, then make any of them yours.",
    items: [
      "Modern, minimal, creative, corporate, executive and strict ATS layouts",
      "Accent colour, serif or sans typeface and three text sizes",
      "Compact, balanced or airy spacing",
      "Stacked, split or banner header; right-aligned dates",
      "A4 or US Letter page size",
      "Switch templates without losing a word",
    ],
  },
  {
    title: "Checks & scoring",
    text: "A live review panel that explains every point it takes away.",
    items: [
      "ATS compatibility checks: headings, contact details, dates, skills, layout",
      "Quality estimate across completeness, readability, clarity and consistency",
      "Prioritised suggestions that jump straight to the right section",
      "Weak-opener and long-bullet hints while you type",
      "Full health reports saved with the exact version checked",
    ],
  },
  {
    title: "Tailoring",
    text: "Paste a job description and see what your resume actually proves.",
    items: [
      "Keyword coverage: proven, listed only, related or missing",
      "Required vs. preferred — only when the posting says so",
      "Suggested edits marked “only if true”",
      "Full match reports with evidence snippets; compare two postings",
    ],
  },
  {
    title: "Writing Studio",
    text: "A built-in writing assistant that only works from your facts — no third-party AI.",
    items: [
      "Professional summaries and bullet rewrites in five tones",
      "Action-verb suggestions and project descriptions",
      "Grammar, spelling, tense and repetition review",
      "Unsupported numbers become a visible [add a real metric] placeholder",
    ],
  },
  {
    title: "Export & sharing",
    text: "Files that look like the preview and stay readable by machines.",
    items: [
      "Text-selectable PDF and editable Word (.docx) export",
      "Print view with correct page size and margins",
      "Immutable versions with diff and restore",
      "Private, expiring share links with comments and optional PDF download",
    ],
  },
  {
    title: "Import",
    text: "Bring what you already have.",
    items: ["PDF or Word upload with structure detection", "LinkedIn profile PDF (More → Save to PDF)", "Review and correct before anything is saved"],
  },
  {
    title: "The rest of the search",
    text: "Everything downstream of the resume, in the same workspace.",
    items: ["Cover letter builder", "Application tracker with reminders", "Interview practice with a STAR builder", "Skill planner and portfolio drafts"],
  },
];

export default function Features() {
  return (
    <div className="mx-auto max-w-[1200px] px-5 py-16 sm:px-8 lg:py-20">
      <div className="max-w-3xl">
        <p className="eyebrow">Features</p>
        <h1 className="display mt-3 text-[52px] leading-[1.02]">Everything between a blank page and a sent application.</h1>
        <p className="mt-5 text-[16px] leading-relaxed text-muted">Each part feeds the next: the resume you write is what gets checked, tailored, exported and tracked.</p>
      </div>
      <div className="mt-16 border-t border-line">
        {GROUPS.map((g, i) => (
          <motion.section
            key={g.title}
            initial={{ opacity: 0, y: 10 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-60px" }}
            transition={{ duration: 0.4 }}
            className="grid gap-6 border-b border-line py-10 md:grid-cols-[80px_1fr_1.3fr]"
          >
            <span className="font-mono text-xs text-muted">{String(i + 1).padStart(2, "0")}</span>
            <div>
              <h2 className="display text-[30px] leading-tight">{g.title}</h2>
              <p className="mt-2 max-w-sm text-[14.5px] leading-relaxed text-muted">{g.text}</p>
            </div>
            <ul className="grid content-start gap-2.5">
              {g.items.map((d) => (
                <li key={d} className="flex gap-2.5 text-[14.5px] text-fg-2">
                  <Check className="mt-1 size-3.5 shrink-0 text-success" aria-hidden /> {d}
                </li>
              ))}
            </ul>
          </motion.section>
        ))}
      </div>
      <div className="mt-14 flex flex-wrap gap-3">
        <LinkButton to="/register" size="lg" iconRight={<ArrowRight />}>Build my resume</LinkButton>
        <LinkButton to="/templates" size="lg" variant="secondary">See templates</LinkButton>
      </div>
    </div>
  );
}
