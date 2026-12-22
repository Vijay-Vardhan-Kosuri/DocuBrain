import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../../api/client";
import { DocumentItem, ExtractionJob } from "../../types";
import { EmptyState, LoadingSpinner } from "../../components/UI";
import { useAuthStore } from "../../store/authStore";

export function ExtractionPage() {
  const queryClient = useQueryClient();
  const { addToast } = useAuthStore();
  const [docId, setDocId] = useState("");
  const [customFields, setCustomFields] = useState("");

  const { data: docs } = useQuery({
    queryKey: ["documents-completed"],
    queryFn: async () => (await api.get("/documents/", { params: { status: "completed" } })).data.results as DocumentItem[],
  });

  const { data: jobs, isLoading } = useQuery({
    queryKey: ["extraction-jobs"],
    queryFn: async () => (await api.get("/extraction/")).data.results as ExtractionJob[],
  });

  const runMutation = useMutation({
    mutationFn: async () =>
      api.post("/extraction/", {
        document: docId || docs?.[0]?.id,
        custom_fields: customFields
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      }),
    onSuccess: () => {
      addToast("success", "Extraction completed.");
      queryClient.invalidateQueries({ queryKey: ["extraction-jobs"] });
    },
    onError: (err: any) => addToast("error", err.response?.data?.detail || "Extraction failed."),
  });

  if (isLoading) return <LoadingSpinner label="Loading extractions..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Table & Data Extraction</h1>
        <p className="text-sm text-slate-500">Extract tables, dates, amounts, contacts, clauses, and custom fields</p>
      </div>

      <div className="grid gap-3 rounded-lg border border-slate-200 bg-white p-5 md:grid-cols-3">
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
        <input
          type="text"
          placeholder="Custom fields (comma-separated, e.g. Invoice Number)"
          value={customFields}
          onChange={(e) => setCustomFields(e.target.value)}
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        />
        <button
          type="button"
          disabled={(!docId && !docs?.length) || runMutation.isPending}
          onClick={() => runMutation.mutate()}
          className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
        >
          {runMutation.isPending ? "Extracting..." : "Run Extraction"}
        </button>
      </div>

      {!jobs?.length ? (
        <EmptyState title="No extraction jobs" description="Select a document above to extract structured data." />
      ) : (
        <div className="space-y-6">
          {jobs.map((job) => (
            <div key={job.id} className="rounded-lg border border-slate-200 bg-white p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">{job.document_title}</h3>
                  <p className="text-xs text-slate-500">
                    {job.table_count} table(s) · {job.field_count} extracted field(s)
                  </p>
                </div>
                <div className="flex gap-2">
                  {(["csv", "xlsx", "json"] as const).map((fmt) => (
                    <a
                      key={fmt}
                      href={`/api/v1/extraction/${job.id}/export/?export_format=${fmt}`}
                      className="rounded border border-slate-300 px-2.5 py-1 text-xs font-medium uppercase hover:bg-slate-50"
                    >
                      {fmt}
                    </a>
                  ))}
                </div>
              </div>

              {job.tables?.map((tbl) => (
                <div key={tbl.id} className="mt-4 overflow-x-auto">
                  <p className="mb-1 text-xs font-semibold text-slate-600">Table (Page {tbl.page_number})</p>
                  <table className="min-w-full border border-slate-200 text-xs">
                    <thead className="bg-slate-50">
                      <tr>
                        {tbl.headers.map((h, i) => (
                          <th key={i} className="border border-slate-200 px-2 py-1 text-left font-semibold">
                            {h}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {tbl.rows.map((row, ri) => (
                        <tr key={ri}>
                          {row.map((cell, ci) => (
                            <td key={ci} className="border border-slate-200 px-2 py-1">
                              {cell}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ))}

              {job.fields?.length > 0 && (
                <div className="mt-4 grid gap-2 md:grid-cols-2">
                  {job.fields.slice(0, 12).map((f) => (
                    <div key={f.id} className="rounded border border-slate-100 bg-slate-50 p-2.5 text-xs">
                      <div className="flex justify-between text-slate-500">
                        <span className="font-semibold text-slate-700">{f.field_name}</span>
                        <span>Page {f.page_number}</span>
                      </div>
                      <p className="mt-1 font-medium text-slate-900">{f.value}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
