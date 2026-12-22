import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../../api/client";
import { DocumentItem, SummaryItem } from "../../types";
import { EmptyState, LoadingSpinner } from "../../components/UI";
import { useAuthStore } from "../../store/authStore";

const SUMMARY_MODES = [
  { value: "executive", label: "Executive Summary" },
  { value: "quick", label: "Quick Summary" },
  { value: "detailed", label: "Detailed Summary" },
  { value: "section_wise", label: "Section-wise Summary" },
  { value: "page_wise", label: "Page-wise Summary" },
  { value: "chapter_wise", label: "Chapter-wise Summary" },
  { value: "key_points", label: "Key Points" },
  { value: "findings", label: "Important Findings" },
  { value: "conclusions", label: "Conclusions" },
  { value: "action_items", label: "Action Items" },
  { value: "risks", label: "Risk Identification" },
  { value: "custom_length", label: "Custom Length" },
];

export function SummariesPage() {
  const queryClient = useQueryClient();
  const { addToast } = useAuthStore();
  const [docId, setDocId] = useState("");
  const [mode, setMode] = useState("executive");
  const [wordCount, setWordCount] = useState("200");

  const { data: docs } = useQuery({
    queryKey: ["documents-completed"],
    queryFn: async () => (await api.get("/documents/", { params: { status: "completed" } })).data.results as DocumentItem[],
  });

  const { data: summaries, isLoading } = useQuery({
    queryKey: ["summaries"],
    queryFn: async () => (await api.get("/summarization/")).data.results as SummaryItem[],
  });

  const createMutation = useMutation({
    mutationFn: async () =>
      api.post("/summarization/", {
        document: docId || docs?.[0]?.id,
        mode,
        target_word_count: mode === "custom_length" ? Number(wordCount) : undefined,
      }),
    onSuccess: () => {
      addToast("success", "Summary generated.");
      queryClient.invalidateQueries({ queryKey: ["summaries"] });
    },
    onError: (err: any) => addToast("error", err.response?.data?.detail || "Summarization failed."),
  });

  const regenerateMutation = useMutation({
    mutationFn: async (id: string) => api.post(`/summarization/${id}/regenerate/`),
    onSuccess: () => {
      addToast("info", "Summary regenerated.");
      queryClient.invalidateQueries({ queryKey: ["summaries"] });
    },
  });

  if (isLoading) return <LoadingSpinner label="Loading summaries..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">AI Summarization</h1>
        <p className="text-sm text-slate-500">Generate hierarchical summaries with page traceability</p>
      </div>

      <div className="grid gap-3 rounded-lg border border-slate-200 bg-white p-5 md:grid-cols-4">
        <select
          value={docId || docs?.[0]?.id || ""}
          onChange={(e) => setDocId(e.target.value)}
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        >
          {docs?.map((d) => (
            <option key={d.id} value={d.id}>
              {d.title}
            </option>
          ))}
        </select>
        <select
          value={mode}
          onChange={(e) => setMode(e.target.value)}
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        >
          {SUMMARY_MODES.map((m) => (
            <option key={m.value} value={m.value}>
              {m.label}
            </option>
          ))}
        </select>
        {mode === "custom_length" ? (
          <input
            type="number"
            min={50}
            max={2000}
            value={wordCount}
            onChange={(e) => setWordCount(e.target.value)}
            placeholder="Target words"
            className="rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
        ) : (
          <div />
        )}
        <button
          type="button"
          disabled={(!docId && !docs?.length) || createMutation.isPending}
          onClick={() => createMutation.mutate()}
          className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
        >
          {createMutation.isPending ? "Generating..." : "Generate Summary"}
        </button>
      </div>

      {!summaries?.length ? (
        <EmptyState title="No summaries yet" description="Select a processed document and generate a summary." />
      ) : (
        <div className="space-y-4">
          {summaries.map((s) => (
            <div key={s.id} className="rounded-lg border border-slate-200 bg-white p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">{s.document_title}</h3>
                  <p className="text-xs text-slate-500">
                    Mode: {s.mode.replace("_", " ")} · Model: {s.model_name}
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => regenerateMutation.mutate(s.id)}
                    className="rounded border border-slate-300 px-3 py-1 text-xs font-medium hover:bg-slate-50"
                  >
                    Regenerate
                  </button>
                  <a
                    href={`/api/v1/summarization/${s.id}/export/`}
                    className="rounded border border-slate-300 px-3 py-1 text-xs font-medium hover:bg-slate-50"
                  >
                    Export MD
                  </a>
                </div>
              </div>
              <pre className="mt-3 whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-700">
                {s.content}
              </pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
