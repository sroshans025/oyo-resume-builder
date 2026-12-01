import { describe, expect, it } from "vitest";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ResumeDocument, itemHeading, withDefaults } from "@/components/resume/ResumePreview";
import { CommandPalette } from "@/components/layout/CommandPalette";
import { ThemeProvider } from "@/lib/auth";
import { SAMPLE_RESUME } from "@/lib/sample";
import type { ResumeContent } from "@/lib/types";

const withRefs: ResumeContent = {
  ...SAMPLE_RESUME,
  sections: [
    ...SAMPLE_RESUME.sections,
    {
      key: "refs", type: "references", title: "References", visible: true,
      data: { items: [{ id: "r1", name: "Dr. Kim Lee", title: "Head of Engineering", organization: "Acme", relationship: "Former manager", email: "kim@example.com", phone: "" }] },
    },
    { key: "hidden", type: "custom", title: "Hidden notes", visible: false, data: { text: "Should not render" } },
  ],
};

describe("resume preview", () => {
  it("fills in defaults for partial styles", () => {
    const s = withDefaults({ accent: "#123456" });
    expect(s.accent).toBe("#123456");
    expect(s.page_size).toBe("a4");
    expect(s.header).toBe("stacked");
  });

  it("renders references and skips hidden sections", () => {
    render(<ResumeDocument content={withRefs} />);
    expect(screen.getByText("Dr. Kim Lee")).toBeInTheDocument();
    expect(screen.getByText(/Head of Engineering, Acme · Former manager · kim@example.com/)).toBeInTheDocument();
    expect(screen.queryByText("Should not render")).not.toBeInTheDocument();
  });

  it("puts contact details in their own column for the split header", () => {
    const { container } = render(<ResumeDocument content={SAMPLE_RESUME} style={{ header: "split" }} />);
    const header = container.querySelector("header")!;
    expect(within(header).getByText("alex.morgan@example.com")).toBeInTheDocument();
    expect(within(header).getByText("github.com/example")).toBeInTheDocument();
  });

  it("paints the accent banner and right-aligns dates when asked", () => {
    const { container } = render(<ResumeDocument content={SAMPLE_RESUME} style={{ header: "band", accent: "#7c3a5c", date_align: "right" }} />);
    const banner = container.querySelector("header > div") as HTMLElement;
    expect(banner.style.background).toMatch(/124, 58, 92|#7c3a5c/);
    const date = screen.getByText("Mar 2024 – Present");
    expect(date.parentElement?.className).toMatch(/justify-between/);
  });

  it("formats item headings per section type", () => {
    expect(itemHeading("experience", { id: "x", role: "Dev", organization: "Co", location: "", start: "Jan 2024", end: "", current: true })).toEqual(["Dev", "Co", "Jan 2024 – Present"]);
    expect(itemHeading("languages", { id: "y", language: "French", proficiency: "Fluent" })).toEqual(["French", "Fluent", ""]);
  });
});

describe("command palette", () => {
  function setup() {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false, queryFn: async () => ({ count: 0, next: null, previous: null, results: [] }) } } });
    render(
      <QueryClientProvider client={qc}>
        <ThemeProvider>
          <MemoryRouter initialEntries={["/app"]} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
            <Routes>
              <Route path="/app" element={<CommandPalette open onOpenChange={() => {}} />} />
              <Route path="/app/templates" element={<p>Templates page</p>} />
            </Routes>
          </MemoryRouter>
        </ThemeProvider>
      </QueryClientProvider>,
    );
  }

  it("filters commands and runs the highlighted one with Enter", async () => {
    setup();
    const input = screen.getByRole("combobox", { name: /search commands/i });
    await userEvent.type(input, "templ");
    const options = screen.getAllByRole("option");
    expect(options).toHaveLength(1);
    expect(options[0]).toHaveTextContent("Templates");
    await userEvent.keyboard("{Enter}");
    expect(await screen.findByText("Templates page")).toBeInTheDocument();
  });

  it("shows an empty state for unknown queries", async () => {
    setup();
    await userEvent.type(screen.getByRole("combobox", { name: /search commands/i }), "zzzz");
    expect(screen.getByText(/No matches/)).toBeInTheDocument();
  });
});
