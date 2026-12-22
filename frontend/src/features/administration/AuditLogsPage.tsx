import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import { AuditLogItem } from "../../types";
import { LoadingSpinner } from "../../components/UI";

export function AuditLogsPage() {
  const [search, setSearch] = useState("");

  const { data: logs, isLoading } = useQuery({
    queryKey: ["audit-logs", search],
    queryFn: async () =>
      (await api.get("/audit/", { params: search ? { search } : {} })).data.results as AuditLogItem[],
  });

  if (isLoading) return <LoadingSpinner label="Loading audit trail..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Audit Logs</h1>
          <p className="text-sm text-slate-500">Immutable record of security, RBAC, document, and AI actions</p>
        </div>
        <input
          type="text"
          placeholder="Filter by actor or action..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm"
        />
      </div>

      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-600">
            <tr>
              <th className="px-4 py-3">Timestamp</th>
              <th className="px-4 py-3">Actor</th>
              <th className="px-4 py-3">Action</th>
              <th className="px-4 py-3">Resource</th>
              <th className="px-4 py-3">IP Address</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {logs?.map((log) => (
              <tr key={log.id}>
                <td className="px-4 py-2.5 text-xs text-slate-500">
                  {new Date(log.created_at).toLocaleString()}
                </td>
                <td className="px-4 py-2.5 font-medium text-slate-900">{log.actor_email}</td>
                <td className="px-4 py-2.5 font-mono text-xs text-brand-700">{log.action}</td>
                <td className="px-4 py-2.5 text-slate-600">
                  {log.resource_type} {log.resource_id ? `(${log.resource_id.slice(0, 8)})` : ""}
                </td>
                <td className="px-4 py-2.5 text-xs text-slate-500">{log.ip_address || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
