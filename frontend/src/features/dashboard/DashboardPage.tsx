import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { LoadingSpinner, StatusBadge } from "../../components/UI";

export function DashboardPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard-analytics"],
    queryFn: async () => (await api.get("/analytics/dashboard/")).data,
  });

  if (isLoading) return <LoadingSpinner label="Loading dashboard metrics..." />;
  if (error) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
        Unable to load dashboard analytics.
      </div>
    );
  }

  const formatBytes = (bytes: number) => {
    if (!bytes) return "0 B";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const stats = [
    { label: "Total Documents", value: data.total_documents },
    { label: "Processed", value: data.processed_documents },
    { label: "Pending", value: data.pending_documents },
    { label: "Failed", value: data.failed_documents },
    { label: "Storage Used", value: formatBytes(data.storage_bytes) },
    { label: "Questions Asked", value: data.questions_asked },
    { label: "Summaries Generated", value: data.summaries_generated },
    { label: "Success Rate", value: `${data.processing_success_rate}%` },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Dashboard</h1>
          <p className="text-sm text-slate-500">Live document intelligence overview</p>
        </div>
        <div className="flex gap-2">
          <Link
            to="/documents"
            className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
          >
            Upload Documents
          </Link>
          <Link
            to="/chat"
            className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Ask AI
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {stats.map((s) => (
          <div key={s.label} className="rounded-lg border border-slate-200 bg-white p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{s.label}</p>
            <p className="mt-2 text-2xl font-bold text-slate-900">{s.value}</p>
          </div>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">Recent Uploads</h2>
            <Link to="/documents" className="text-xs font-medium text-brand-600 hover:underline">
              View all
            </Link>
          </div>
          {data.recent_uploads?.length ? (
            <div className="divide-y divide-slate-100">
              {data.recent_uploads.map((doc: any) => (
                <Link
                  key={doc.id}
                  to={`/documents/${doc.id}`}
                  className="flex items-center justify-between py-2.5 hover:bg-slate-50"
                >
                  <div>
                    <p className="text-sm font-medium text-slate-900">{doc.title}</p>
                    <p className="text-xs text-slate-500">
                      {doc.file_type.toUpperCase()} · {doc.workspace_name}
                    </p>
                  </div>
                  <StatusBadge status={doc.status} />
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">No documents uploaded yet.</p>
          )}
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">Recent AI Conversations</h2>
            <Link to="/chat" className="text-xs font-medium text-brand-600 hover:underline">
              Open AI Chat
            </Link>
          </div>
          {data.recent_conversations?.length ? (
            <div className="divide-y divide-slate-100">
              {data.recent_conversations.map((c: any) => (
                <Link
                  key={c.id}
                  to={`/chat?conversation=${c.id}`}
                  className="block py-2.5 text-sm font-medium text-slate-800 hover:text-brand-600"
                >
                  {c.title}
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">No AI conversations yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
