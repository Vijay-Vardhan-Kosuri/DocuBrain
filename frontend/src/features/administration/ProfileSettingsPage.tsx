import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api } from "../../api/client";
import { useAuthStore } from "../../store/authStore";

export function ProfileSettingsPage() {
  const { user, fetchMe, addToast } = useAuthStore();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [jobTitle, setJobTitle] = useState(user?.profile?.job_title || "");
  const [department, setDepartment] = useState(user?.profile?.department || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [mfaSecret, setMfaSecret] = useState("");
  const [mfaCode, setMfaCode] = useState("");

  const { data: sessions, refetch: refetchSessions } = useQuery({
    queryKey: ["active-sessions"],
    queryFn: async () => (await api.get("/accounts/sessions/")).data.results,
  });

  const updateProfileMutation = useMutation({
    mutationFn: async () =>
      api.patch("/accounts/me/", { full_name: fullName, job_title: jobTitle, department }),
    onSuccess: async () => {
      await fetchMe();
      addToast("success", "Profile updated.");
    },
  });

  const uploadAvatarMutation = useMutation({
    mutationFn: async (file: File) => {
      const fd = new FormData();
      fd.append("avatar", file);
      return api.post("/accounts/me/avatar/", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
    },
    onSuccess: async () => {
      await fetchMe();
      addToast("success", "Profile image updated.");
    },
  });

  const changePasswordMutation = useMutation({
    mutationFn: async () =>
      api.post("/auth/change-password/", {
        current_password: currentPassword,
        new_password: newPassword,
      }),
    onSuccess: () => {
      setCurrentPassword("");
      setNewPassword("");
      addToast("success", "Password changed.");
    },
    onError: (err: any) => addToast("error", err.response?.data?.detail || "Password change failed."),
  });

  const setupMfaMutation = useMutation({
    mutationFn: async () => api.post("/auth/mfa/setup/"),
    onSuccess: (res) => setMfaSecret(res.data.secret),
  });

  const enableMfaMutation = useMutation({
    mutationFn: async () => api.post("/auth/mfa/enable/", { code: mfaCode }),
    onSuccess: async () => {
      setMfaSecret("");
      setMfaCode("");
      await fetchMe();
      addToast("success", "MFA enabled.");
    },
    onError: () => addToast("error", "Invalid MFA code."),
  });

  const revokeSessionMutation = useMutation({
    mutationFn: async (id: string) => api.post(`/accounts/sessions/${id}/revoke/`),
    onSuccess: () => {
      addToast("info", "Session revoked.");
      refetchSessions();
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Profile & Security Settings</h1>
        <p className="text-sm text-slate-500">Manage your account details, password, MFA, and active sessions</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-5 space-y-4">
          <h2 className="text-base font-semibold text-slate-900">Profile Information</h2>
          <div>
            <label className="block text-xs font-medium text-slate-600">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600">Job Title</label>
            <input
              type="text"
              value={jobTitle}
              onChange={(e) => setJobTitle(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600">Department</label>
            <input
              type="text"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex items-center justify-between">
            <label className="cursor-pointer text-xs font-medium text-brand-600 hover:underline">
              Upload Profile Image
              <input
                type="file"
                accept="image/png,image/jpeg,image/webp"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) uploadAvatarMutation.mutate(file);
                }}
              />
            </label>
            <button
              type="button"
              onClick={() => updateProfileMutation.mutate()}
              className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white"
            >
              Save Profile
            </button>
          </div>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-5 space-y-4">
          <h2 className="text-base font-semibold text-slate-900">Change Password & MFA</h2>
          <input
            type="password"
            placeholder="Current password"
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="password"
            placeholder="New password (min 8 chars)"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="button"
            disabled={!currentPassword || !newPassword}
            onClick={() => changePasswordMutation.mutate()}
            className="rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            Update Password
          </button>

          <div className="border-t border-slate-100 pt-4">
            <p className="text-sm font-medium text-slate-800">
              Two-Factor Authentication: {user?.mfa_enabled ? "Enabled" : "Disabled"}
            </p>
            {!user?.mfa_enabled && !mfaSecret && (
              <button
                type="button"
                onClick={() => setupMfaMutation.mutate()}
                className="mt-2 rounded border border-slate-300 px-3 py-1.5 text-xs font-medium hover:bg-slate-50"
              >
                Enable MFA (TOTP)
              </button>
            )}
            {mfaSecret && (
              <div className="mt-2 space-y-2 text-xs">
                <p>Secret: <code className="rounded bg-slate-100 px-1.5 py-0.5">{mfaSecret}</code></p>
                <div className="flex gap-2">
                  <input
                    type="text"
                    placeholder="Enter 6-digit code"
                    value={mfaCode}
                    onChange={(e) => setMfaCode(e.target.value)}
                    className="rounded border border-slate-300 px-2 py-1"
                  />
                  <button
                    type="button"
                    onClick={() => enableMfaMutation.mutate()}
                    className="rounded bg-emerald-600 px-3 py-1 font-medium text-white"
                  >
                    Verify & Enable
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white p-5">
        <h2 className="mb-3 text-base font-semibold text-slate-900">Active Sessions</h2>
        <div className="divide-y divide-slate-100 text-sm">
          {sessions?.map((s: any) => (
            <div key={s.id} className="flex items-center justify-between py-2">
              <div>
                <p className="font-medium text-slate-900">{s.device_label}</p>
                <p className="text-xs text-slate-500">IP: {s.ip_address || "unknown"}</p>
              </div>
              <button
                type="button"
                onClick={() => revokeSessionMutation.mutate(s.id)}
                className="rounded border border-red-200 px-3 py-1 text-xs font-medium text-red-600 hover:bg-red-50"
              >
                Revoke
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
