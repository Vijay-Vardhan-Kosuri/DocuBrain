import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../../api/client";
import { LoadingSpinner } from "../../components/UI";
import { useAuthStore } from "../../store/authStore";
import { hasPermission } from "../../permissions/rbac";

export function AnalyticsPage() {
  const { user } = useAuthStore();

  const { data: dash, isLoading } = useQuery({
    queryKey: ["dashboard-analytics"],
    queryFn: async () => (await api.get("/analytics/dashboard/")).data,
  });

  const { data: adminStats } = useQuery({
    queryKey: ["admin-analytics"],
    queryFn: async () => (await api.get("/analytics/admin/")).data,
    enabled: hasPermission(user, "analytics.org"),
  });

  if (isLoading) return <LoadingSpinner label="Loading analytics..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Analytics</h1>
        <p className="text-sm text-slate-500">Document processing, storage, and AI usage metrics</p>
      </div>

      {adminStats && (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3 lg:grid-cols-6">
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <p className="text-xs text-slate-500">Organizations</p>
            <p className="mt-1 text-xl font-bold">{adminStats.organization_count}</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <p className="text-xs text-slate-500">Active Users</p>
            <p className="mt-1 text-xl font-bold">{adminStats.active_users}</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <p className="text-xs text-slate-500">Processing Jobs</p>
            <p className="mt-1 text-xl font-bold">{adminStats.total_processing_jobs}</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <p className="text-xs text-slate-500">Failed Jobs</p>
            <p className="mt-1 text-xl font-bold text-red-600">{adminStats.failed_processing_jobs}</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <p className="text-xs text-slate-500">AI Tokens</p>
            <p className="mt-1 text-xl font-bold">{adminStats.total_ai_tokens}</p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <p className="text-xs text-slate-500">Avg AI Latency</p>
            <p className="mt-1 text-xl font-bold">{adminStats.avg_ai_latency_ms} ms</p>
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-5">
          <h2 className="mb-4 text-base font-semibold text-slate-900">Documents by Format</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dash?.documents_by_type || []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="file_type" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#2563eb" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-5">
          <h2 className="mb-4 text-base font-semibold text-slate-900">Documents by Status</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dash?.documents_by_status || []}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="status" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#0f766e" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
