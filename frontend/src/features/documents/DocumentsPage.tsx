import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Upload, Download, Trash2, RefreshCw, Eye } from "lucide-react";
import { api } from "../../api/client";
import { DocumentItem, Workspace } from "../../types";
import { ConfirmDialog, EmptyState, LoadingSpinner, StatusBadge } from "../../components/UI";
import { useAuthStore } from "../../store/authStore";
import { hasPermission } from "../../permissions/rbac";

export function DocumentsPage() {
  const queryClient = useQueryClient();
  const { user, addToast } = useAuthStore();
  const [search, setSearch] = useState("");
  const [selectedWorkspace, setSelectedWorkspace] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [deleteTarget, setDeleteTarget] = useState<DocumentItem | null>(null);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);

  const { data: workspacesData } = useQuery({
    queryKey: ["workspaces"],
    queryFn: async () => (await api.get("/workspaces/")).data.results as Workspace[],
  });

  const { data: docsData, isLoading } = useQuery({
    queryKey: ["documents", search, selectedWorkspace, statusFilter],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (search) params.search = search;
      if (selectedWorkspace) params.workspace = selectedWorkspace;
      if (statusFilter) params.status = statusFilter;
      return (await api.get("/documents/", { params })).data.results as DocumentItem[];
    },
  });

  const uploadMutation = useMutation({
    mutationFn: async (files: FileList) => {
      const wsId = selectedWorkspace || workspacesData?.[0]?.id;
      if (!wsId) throw new Error("Create or select a workspace before uploading.");
      const formData = new FormData();
      formData.append("workspace", wsId);
      if (files.length === 1) {
        formData.append("file", files[0]);
        return api.post("/documents/", formData, {
          headers: { "Content-Type": "multipart/form-data" },
          onUploadProgress: (evt) => {
            if (evt.total) setUploadProgress(Math.round((evt.loaded * 100) / evt.total));
          },
        });
      }
      Array.from(files).forEach((f) => formData.append("files", f));
      return api.post("/documents/batch_upload/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (evt.total) setUploadProgress(Math.round((evt.loaded * 100) / evt.total));
        },
      });
    },
    onSuccess: () => {
      setUploadProgress(null);
      addToast("success", "Document(s) uploaded and queued for processing.");
      queryClient.invalidateQueries({ queryKey: ["documents"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-analytics"] });
    },
    onError: (err: any) => {
      setUploadProgress(null);
      addToast("error", err.response?.data?.detail || err.message || "Upload failed.");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: string) => api.delete(`/documents/${id}/`),
    onSuccess: () => {
      setDeleteTarget(null);
      addToast("success", "Document deleted.");
      queryClient.invalidateQueries({ queryKey: ["documents"] });
    },
  });

  const reprocessMutation = useMutation({
    mutationFn: async (id: string) => api.post(`/documents/${id}/reprocess/`),
    onSuccess: () => {
      addToast("info", "Reprocessing started.");
      queryClient.invalidateQueries({ queryKey: ["documents"] });
    },
  });

  const handleDownload = async (doc: DocumentItem) => {
    const res = await api.get(`/documents/${doc.id}/download/`, { responseType: "blob" });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    a.href = url;
    a.download = doc.original_filename;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Document Library</h1>
          <p className="text-sm text-slate-500">
            Upload, preview, version, and manage workspace documents
          </p>
        </div>

        {hasPermission(user, "documents.upload") && (
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700">
            <Upload className="h-4 w-4" />
            <span>Upload Files</span>
            <input
              type="file"
              multiple
              accept=".pdf,.docx,.doc,.txt,.csv,.xlsx,.xls,.pptx"
              className="hidden"
              onChange={(e) => {
                if (e.target.files?.length) uploadMutation.mutate(e.target.files);
              }}
            />
          </label>
        )}
      </div>

      {uploadProgress !== null && (
        <div className="rounded-lg border border-brand-200 bg-brand-50 p-3 text-sm text-brand-800">
          Uploading... {uploadProgress}%
        </div>
      )}

      {/* Filters */}
      <div className="grid gap-3 rounded-lg border border-slate-200 bg-white p-4 md:grid-cols-3">
        <input
          type="text"
          placeholder="Search by title or filename..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        />
        <select
          value={selectedWorkspace}
          onChange={(e) => setSelectedWorkspace(e.target.value)}
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Workspaces</option>
          {workspacesData?.map((ws) => (
            <option key={ws.id} value={ws.id}>
              {ws.name}
            </option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="completed">Completed</option>
          <option value="processing">Processing</option>
          <option value="queued">Queued</option>
          <option value="failed">Failed</option>
        </select>
      </div>

      {isLoading ? (
        <LoadingSpinner label="Loading documents..." />
      ) : !docsData?.length ? (
        <EmptyState
          title="No documents found"
          description="Upload PDF, DOCX, TXT, CSV, XLSX, or PPTX files to get started."
        />
      ) : (
        <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-600">
              <tr>
                <th className="px-4 py-3">Document</th>
                <th className="px-4 py-3">Workspace</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Pages</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {docsData.map((doc) => (
                <tr key={doc.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3">
                    <Link
                      to={`/documents/${doc.id}`}
                      className="font-medium text-slate-900 hover:text-brand-600"
                    >
                      {doc.title}
                    </Link>
                    <p className="text-xs text-slate-500">v{doc.current_version}</p>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{doc.workspace_name}</td>
                  <td className="px-4 py-3 uppercase text-slate-600">{doc.file_type}</td>
                  <td className="px-4 py-3 text-slate-600">{doc.page_count}</td>
                  <td className="px-4 py-3">
                    <StatusBadge status={doc.status} />
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-2">
                      <Link
                        to={`/documents/${doc.id}`}
                        className="rounded p-1.5 text-slate-600 hover:bg-slate-100"
                        title="Preview & Details"
                      >
                        <Eye className="h-4 w-4" />
                      </Link>
                      <button
                        type="button"
                        onClick={() => handleDownload(doc)}
                        className="rounded p-1.5 text-slate-600 hover:bg-slate-100"
                        title="Download"
                      >
                        <Download className="h-4 w-4" />
                      </button>
                      {hasPermission(user, "documents.reprocess") && (
                        <button
                          type="button"
                          onClick={() => reprocessMutation.mutate(doc.id)}
                          className="rounded p-1.5 text-slate-600 hover:bg-slate-100"
                          title="Reprocess"
                        >
                          <RefreshCw className="h-4 w-4" />
                        </button>
                      )}
                      {hasPermission(user, "documents.delete") && (
                        <button
                          type="button"
                          onClick={() => setDeleteTarget(doc)}
                          className="rounded p-1.5 text-red-600 hover:bg-red-50"
                          title="Delete"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Document"
        message={`Move "${deleteTarget?.title}" to trash?`}
        confirmLabel="Delete"
        onConfirm={() => deleteTarget && deleteMutation.mutate(deleteTarget.id)}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
