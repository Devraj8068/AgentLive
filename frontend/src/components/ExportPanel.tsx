/* ============================================================
   ExportPanel — Floating panel for exporting reports
   ============================================================ */

"use client";

import { useState } from "react";
import { useAgentStore } from "@/store/agentStore";
import { frontendConfig } from "@/lib/config";
import { Download, FileText, FileType2 } from "lucide-react";
import clsx from "clsx";

export default function ExportPanel() {
  const messages = useAgentStore((s) => s.messages);
  const status = useAgentStore((s) => s.status);
  const [exporting, setExporting] = useState<string | null>(null);

  // Get the last assistant message as the report
  const lastReport = [...messages]
    .reverse()
    .find((m) => m.role === "assistant");

  const canExport = lastReport && status !== "researching";

  const exportReport = async (format: "pdf" | "md") => {
    if (!lastReport) return;
    setExporting(format);

    try {
      const res = await fetch(`${frontendConfig.apiBaseUrl}/api/export/${format}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          content: lastReport.content,
          title: "AI Agent Research",
        }),
      });

      if (!res.ok) throw new Error("Export failed");

      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `research_report.${format}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Export error:", err);
    } finally {
      setExporting(null);
    }
  };

  return (
    <div className="flex items-center gap-1.5">
      <button
        onClick={() => exportReport("pdf")}
        disabled={!canExport || exporting === "pdf"}
        className={clsx(
          "flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[11px] font-medium transition-all",
          canExport
            ? "bg-rose-500/10 text-rose-300 hover:bg-rose-500/20 border border-rose-500/20"
            : "bg-slate-800/30 text-slate-600 border border-white/5 cursor-not-allowed"
        )}
        title="Export as PDF"
      >
        <FileType2 className="w-3 h-3" />
        {exporting === "pdf" ? "..." : "PDF"}
      </button>
      <button
        onClick={() => exportReport("md")}
        disabled={!canExport || exporting === "md"}
        className={clsx(
          "flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[11px] font-medium transition-all",
          canExport
            ? "bg-indigo-500/10 text-indigo-300 hover:bg-indigo-500/20 border border-indigo-500/20"
            : "bg-slate-800/30 text-slate-600 border border-white/5 cursor-not-allowed"
        )}
        title="Export as Markdown"
      >
        <FileText className="w-3 h-3" />
        {exporting === "md" ? "..." : "MD"}
      </button>
    </div>
  );
}
