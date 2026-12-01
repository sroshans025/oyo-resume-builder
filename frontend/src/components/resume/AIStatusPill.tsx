import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Cpu, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import type { AIStatus } from "@/lib/types";
import { Tooltip } from "@/components/ui/Overlay";
import { cn } from "@/lib/utils";

export function useAIStatus() {
  return useQuery({ queryKey: ["ai-status"], queryFn: () => api.get<AIStatus>("/ai/status/"), staleTime: 60_000 });
}

export function AIStatusPill() {
  const { data } = useAIStatus();
  if (!data) return null;
  const live = data.mode === "ai" && data.consent;
  const text = data.mode === "offline" ? "Offline assistant" : data.consent ? "Extra assistant on" : "Extra assistant · consent off";
  const tip =
    data.mode === "offline"
      ? "Writing help comes from the built-in offline assistant: transparent suggestions built only from your input. Nothing is sent to an external AI service."
      : data.consent
        ? `An additional writing assistant is on (${data.label}). ${data.usage.used}/${data.usage.limit} requests today.`
        : "An additional writing assistant is available, but you haven't consented to it. You'll get offline suggestions until you enable it in Settings.";
  return (
    <Tooltip content={tip} side="bottom">
      <Link
        to="/app/settings?tab=privacy"
        className={cn(
          "hidden h-7 items-center gap-1.5 rounded-md border px-2 text-xs font-medium transition sm:inline-flex",
          live ? "border-brand-500/25 bg-brand-soft text-brand-fg" : "border-line bg-surface text-muted hover:border-line-strong hover:text-fg",
        )}
      >
        <span className={cn("size-1.5 rounded-full", live ? "bg-brand-500" : "bg-faint")} aria-hidden />
        {live ? <Sparkles className="size-3.5" /> : <Cpu className="size-3.5" />}
        {text}
      </Link>
    </Tooltip>
  );
}
