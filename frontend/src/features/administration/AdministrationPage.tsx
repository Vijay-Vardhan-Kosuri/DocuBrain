import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../../api/client";
import { LoadingSpinner } from "../../components/UI";
import { useAuthStore } from "../../store/authStore";

export function AdministrationPage() {
  const queryClient = useQueryClient();
  const { addToast } = useAuthStore();
  const [roleName, setRoleName] = useState("");
  const [roleSlug, setRoleSlug] = useState("");
  const [assignUserId, setAssignUserId] = useState("");
  const [assignRoleId, setAssignRoleId] = useState("");
  const [aiProvider, setAiProvider] = useState("openai");
  const [aiModel, setAiModel] = useState("gpt-4o-mini");

  const { data: roles, isLoading } = useQuery({
    queryKey: ["rbac-roles"],
    queryFn: async () => (await api.get("/rbac/roles/")).data.results,
  });

  const { data: users } = useQuery({
    queryKey: ["admin-users"],
    queryFn: async () => (await api.get("/accounts/users/")).data.results,
  });

  const { data: health } = useQuery({
    queryKey: ["system-health"],
    queryFn: async () => (await api.get("/health/")).data,
  });

  const { data: aiStatus } = useQuery({
    queryKey: ["ai-status"],
    queryFn: async () => (await api.get("/ai/status/")).data,
  });

  const createRoleMutation = useMutation({
    mutationFn: async () => api.post("/rbac/roles/", { name: roleName, slug: roleSlug }),
    onSuccess: () => {
      setRoleName("");
      setRoleSlug("");
      addToast("success", "Custom role created.");
      queryClient.invalidateQueries({ queryKey: ["rbac-roles"] });
    },
    onError: (err: any) => addToast("error", err.response?.data?.detail || "Failed to create role."),
  });

  const assignRoleMutation = useMutation({
    mutationFn: async () => api.post("/rbac/assignments/", { user: assignUserId, role: assignRoleId }),
    onSuccess: () => {
      addToast("success", "Role assigned.");
    },
    onError: (err: any) => addToast("error", err.response?.data?.detail || "Failed to assign role."),
  });

  const saveAIMutation = useMutation({
    mutationFn: async () =>
      api.post("/ai/providers/", {
        name: `${aiProvider}-${aiModel}`,
        provider: aiProvider,
        model_name: aiModel,
        is_active: true,
      }),
    onSuccess: () => {
      addToast("success", "AI provider configuration saved.");
      queryClient.invalidateQueries({ queryKey: ["ai-status"] });
    },
    onError: (err: any) => addToast("error", err.response?.data?.detail || "Only Super Admin can configure AI."),
  });

  if (isLoading) return <LoadingSpinner label="Loading administration panel..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">System Administration & RBAC</h1>
        <p className="text-sm text-slate-500">Manage roles, users, AI providers, and platform health</p>
      </div>

      {/* System Health & AI Status */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">System Health</h2>
          <div className="mt-3 space-y-1 text-sm text-slate-700">
            <p>Overall: <strong className="uppercase">{health?.status || "unknown"}</strong></p>
            <p>Database: {health?.services?.database}</p>
            <p>Storage: {health?.services?.storage}</p>
          </div>
        </div>
        <div className="rounded-lg border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900">AI Engine Configuration</h2>
          <div className="mt-2 space-y-1 text-sm text-slate-700">
            <p>Active Provider: {aiStatus?.provider} ({aiStatus?.model_name})</p>
            <p>Mode: {aiStatus?.mode}</p>
            <p>Total Tokens Used: {aiStatus?.total_tokens_used}</p>
          </div>
          <div className="mt-3 flex gap-2">
            <select
              value={aiProvider}
              onChange={(e) => setAiProvider(e.target.value)}
              className="rounded border border-slate-300 px-2 py-1 text-xs"
            >
              <option value="openai">OpenAI</option>
              <option value="anthropic">Anthropic</option>
              <option value="gemini">Gemini</option>
              <option value="ollama">Ollama</option>
            </select>
            <input
              type="text"
              value={aiModel}
              onChange={(e) => setAiModel(e.target.value)}
              className="flex-1 rounded border border-slate-300 px-2 py-1 text-xs"
            />
            <button
              type="button"
              onClick={() => saveAIMutation.mutate()}
              className="rounded bg-brand-600 px-3 py-1 text-xs font-medium text-white"
            >
              Save
            </button>
          </div>
        </div>
      </div>

      {/* Role Assignment */}
      <div className="rounded-lg border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900">Assign Role to User</h2>
        <div className="mt-3 grid gap-3 md:grid-cols-3">
          <select
            value={assignUserId}
            onChange={(e) => setAssignUserId(e.target.value)}
            className="rounded-md border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select User</option>
            {users?.map((u: any) => (
              <option key={u.id} value={u.id}>
                {u.email}
              </option>
            ))}
          </select>
          <select
            value={assignRoleId}
            onChange={(e) => setAssignRoleId(e.target.value)}
            className="rounded-md border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">Select Role</option>
            {roles?.map((r: any) => (
              <option key={r.id} value={r.id}>
                {r.name}
              </option>
            ))}
          </select>
          <button
            type="button"
            disabled={!assignUserId || !assignRoleId}
            onClick={() => assignRoleMutation.mutate()}
            className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            Assign Role
          </button>
        </div>
      </div>

      {/* Roles List + Create Custom Role */}
      <div className="rounded-lg border border-slate-200 bg-white p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-slate-900">RBAC Roles ({roles?.length || 0})</h2>
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Role name"
              value={roleName}
              onChange={(e) => setRoleName(e.target.value)}
              className="rounded border border-slate-300 px-2.5 py-1 text-xs"
            />
            <input
              type="text"
              placeholder="role_slug"
              value={roleSlug}
              onChange={(e) => setRoleSlug(e.target.value)}
              className="rounded border border-slate-300 px-2.5 py-1 text-xs"
            />
            <button
              type="button"
              disabled={!roleName || !roleSlug}
              onClick={() => createRoleMutation.mutate()}
              className="rounded bg-slate-900 px-3 py-1 text-xs font-medium text-white disabled:opacity-50"
            >
              Create Role
            </button>
          </div>
        </div>
        <div className="grid gap-3 md:grid-cols-2">
          {roles?.map((r: any) => (
            <div key={r.id} className="rounded border border-slate-200 p-3">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-slate-900">{r.name}</span>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-600">
                  {r.is_system ? "System" : "Custom"}
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-500">{r.description}</p>
              <p className="mt-2 text-xs text-slate-600">{r.permissions?.length || 0} permissions</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
