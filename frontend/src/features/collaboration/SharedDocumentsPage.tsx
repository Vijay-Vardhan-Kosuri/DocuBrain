import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { EmptyState, LoadingSpinner } from "../../components/UI";
import { useAuthStore } from "../../store/authStore";

export function SharedDocumentsPage() {
  const queryClient = useQueryClient();
  const { addToast } = useAuthStore();

  const { data: sharedWithMe, isLoading } = useQuery({
    queryKey: ["shared-with-me"],
    queryFn: async () => (await api.get("/collaboration/shares/shared_with_me/")).data,
  });

  const { data: myShares } = useQuery({
    queryKey: ["my-shares"],
    queryFn: async () => (await api.get("/collaboration/shares/")).data.results,
  });

  const revokeMutation = useMutation({
    mutationFn: async (id: string) => api.post(`/collaboration/shares/${id}/revoke/`),
    onSuccess: () => {
      addToast("info", "Share access revoked.");
      queryClient.invalidateQueries({ queryKey: ["my-shares"] });
    },
  });

  if (isLoading) return <LoadingSpinner label="Loading shared documents..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Shared Documents</h1>
        <p className="text-sm text-slate-500">Documents shared with you and permissions you granted</p>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white p-5">
        <h2 className="mb-3 text-base font-semibold text-slate-900">Shared With Me</h2>
        {!sharedWithMe?.length ? (
          <EmptyState title="No shared documents" description="Documents shared with you will appear here." />
        ) : (
          <div className="divide-y divide-slate-100">
            {sharedWithMe.map((s: any) => (
              <div key={s.id} className="flex items-center justify-between py-2.5 text-sm">
                <div>
                  <Link to={`/documents/${s.document}`} className="font-medium text-brand-600 hover:underline">
                    {s.document_title}
                  </Link>
                  <p className="text-xs text-slate-500">Shared by {s.shared_by_email}</p>
                </div>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-xs uppercase text-slate-700">
                  {s.permission}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="rounded-lg border border-slate-200 bg-white p-5">
        <h2 className="mb-3 text-base font-semibold text-slate-900">Managed Shares</h2>
        <div className="divide-y divide-slate-100">
          {myShares?.map((s: any) => (
            <div key={s.id} className="flex items-center justify-between py-2.5 text-sm">
              <div>
                <p className="font-medium text-slate-900">{s.document_title}</p>
                <p className="text-xs text-slate-500">
                  Shared with {s.shared_with_email} ({s.permission})
                </p>
              </div>
              {!s.is_revoked ? (
                <button
                  type="button"
                  onClick={() => revokeMutation.mutate(s.id)}
                  className="rounded border border-red-200 px-3 py-1 text-xs font-medium text-red-600 hover:bg-red-50"
                >
                  Revoke
                </button>
              ) : (
                <span className="text-xs text-slate-400">Revoked</span>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
