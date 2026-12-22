import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../../api/client";
import { Organization, Workspace } from "../../types";
import { EmptyState, LoadingSpinner } from "../../components/UI";
import { useAuthStore } from "../../store/authStore";

export function WorkspacesPage() {
  const queryClient = useQueryClient();
  const { addToast } = useAuthStore();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [orgId, setOrgId] = useState("");
  const [memberEmail, setMemberEmail] = useState("");
  const [activeWsId, setActiveWsId] = useState<string | null>(null);

  const { data: orgs } = useQuery({
    queryKey: ["organizations"],
    queryFn: async () => (await api.get("/organizations/")).data.results as Organization[],
  });

  const { data: workspaces, isLoading } = useQuery({
    queryKey: ["workspaces"],
    queryFn: async () => (await api.get("/workspaces/")).data.results as Workspace[],
  });

  const createMutation = useMutation({
    mutationFn: async () =>
      api.post("/workspaces/", {
        name,
        description,
        organization: orgId || orgs?.[0]?.id,
      }),
    onSuccess: () => {
      setName("");
      setDescription("");
      addToast("success", "Workspace created.");
      queryClient.invalidateQueries({ queryKey: ["workspaces"] });
    },
    onError: (err: any) => addToast("error", err.response?.data?.detail || "Could not create workspace."),
  });

  const addMemberMutation = useMutation({
    mutationFn: async (wsId: string) =>
      api.post(`/workspaces/${wsId}/add_member/`, { email: memberEmail, role_label: "member" }),
    onSuccess: () => {
      setMemberEmail("");
      setActiveWsId(null);
      addToast("success", "Member added to workspace.");
      queryClient.invalidateQueries({ queryKey: ["workspaces"] });
    },
    onError: (err: any) => addToast("error", err.response?.data?.detail || "Failed to add member."),
  });

  if (isLoading) return <LoadingSpinner label="Loading workspaces..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Workspaces</h1>
        <p className="text-sm text-slate-500">Organize documents and teams by workspace</p>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900">Create Workspace</h2>
        <div className="mt-3 grid gap-3 md:grid-cols-4">
          <select
            value={orgId || orgs?.[0]?.id || ""}
            onChange={(e) => setOrgId(e.target.value)}
            className="rounded-md border border-slate-300 px-3 py-2 text-sm"
          >
            {orgs?.map((o) => (
              <option key={o.id} value={o.id}>
                {o.name}
              </option>
            ))}
          </select>
          <input
            type="text"
            placeholder="Workspace name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="text"
            placeholder="Description"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="button"
            disabled={!name.trim() || (!orgId && !orgs?.length)}
            onClick={() => createMutation.mutate()}
            className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
          >
            Create Workspace
          </button>
        </div>
      </div>

      {!workspaces?.length ? (
        <EmptyState title="No workspaces" description="Create your first workspace above." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {workspaces.map((ws) => (
            <div key={ws.id} className="rounded-lg border border-slate-200 bg-white p-5">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="text-base font-semibold text-slate-900">{ws.name}</h3>
                  <p className="text-xs text-slate-500">{ws.organization_name}</p>
                </div>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-700">
                  {ws.document_count} docs
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-600">{ws.description || "No description"}</p>
              <div className="mt-4 flex items-center justify-between text-xs text-slate-500">
                <span>{ws.member_count} members</span>
                <button
                  type="button"
                  onClick={() => setActiveWsId(activeWsId === ws.id ? null : ws.id)}
                  className="font-medium text-brand-600 hover:underline"
                >
                  Add Member
                </button>
              </div>
              {activeWsId === ws.id && (
                <div className="mt-3 flex gap-2 border-t border-slate-100 pt-3">
                  <input
                    type="email"
                    placeholder="user@company.com"
                    value={memberEmail}
                    onChange={(e) => setMemberEmail(e.target.value)}
                    className="flex-1 rounded border border-slate-300 px-2.5 py-1 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => addMemberMutation.mutate(ws.id)}
                    className="rounded bg-brand-600 px-3 py-1 text-xs font-medium text-white"
                  >
                    Add
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
