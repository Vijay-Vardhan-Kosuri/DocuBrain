import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useParams, useSearchParams } from "react-router-dom";
import { api } from "../../api/client";
import { DocumentItem } from "../../types";
import { LoadingSpinner, StatusBadge } from "../../components/UI";
import { useAuthStore } from "../../store/authStore";

export function DocumentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [searchParams] = useSearchParams();
  const initialPage = Number(searchParams.get("page") || "1");
  const queryClient = useQueryClient();
  const { addToast } = useAuthStore();

  const [activePage, setActivePage] = useState(initialPage);
  const [commentText, setCommentText] = useState("");
  const [shareEmail, setShareEmail] = useState("");
  const [sharePerm, setSharePerm] = useState<"view" | "edit">("view");
  const [tagName, setTagName] = useState("");
  const [renameTitle, setRenameTitle] = useState("");

  const { data: doc, isLoading } = useQuery({
    queryKey: ["document", id],
    queryFn: async () => (await api.get(`/documents/${id}/`)).data as DocumentItem,
    enabled: Boolean(id),
  });

  const { data: pages } = useQuery({
    queryKey: ["document-pages", id],
    queryFn: async () => (await api.get(`/documents/${id}/pages/`)).data,
    enabled: Boolean(id),
  });

  const { data: versions } = useQuery({
    queryKey: ["document-versions", id],
    queryFn: async () => (await api.get(`/documents/${id}/versions/`)).data,
    enabled: Boolean(id),
  });

  const { data: comments } = useQuery({
    queryKey: ["document-comments", id],
    queryFn: async () => (await api.get("/collaboration/comments/", { params: { document: id } })).data.results,
    enabled: Boolean(id),
  });

  const renameMutation = useMutation({
    mutationFn: async () => api.patch(`/documents/${id}/`, { title: renameTitle }),
    onSuccess: () => {
      addToast("success", "Document renamed.");
      setRenameTitle("");
      queryClient.invalidateQueries({ queryKey: ["document", id] });
    },
  });

  const addTagMutation = useMutation({
    mutationFn: async () => api.post(`/documents/${id}/add_tag/`, { name: tagName }),
    onSuccess: () => {
      addToast("success", "Tag added.");
      setTagName("");
      queryClient.invalidateQueries({ queryKey: ["document", id] });
    },
  });

  const commentMutation = useMutation({
    mutationFn: async () =>
      api.post("/collaboration/comments/", { document: id, content: commentText, page_number: activePage }),
    onSuccess: () => {
      setCommentText("");
      queryClient.invalidateQueries({ queryKey: ["document-comments", id] });
    },
  });

  const shareMutation = useMutation({
    mutationFn: async () =>
      api.post("/collaboration/shares/", { document: id, email: shareEmail, permission: sharePerm }),
    onSuccess: () => {
      addToast("success", `Shared with ${shareEmail}.`);
      setShareEmail("");
    },
    onError: (err: any) => addToast("error", err.response?.data?.detail || "Sharing failed."),
  });

  if (isLoading || !doc) return <LoadingSpinner label="Loading document details..." />;

  const currentPageObj = pages?.find((p: any) => p.page_number === activePage) || pages?.[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-slate-900">{doc.title}</h1>
            <StatusBadge status={doc.status} />
          </div>
          <p className="mt-1 text-sm text-slate-500">
            {doc.original_filename} · {doc.page_count} pages · {doc.word_count} words · Version {doc.current_version}
          </p>
        </div>
        <div className="flex gap-2">
          <input
            type="text"
            placeholder="Rename title..."
            value={renameTitle}
            onChange={(e) => setRenameTitle(e.target.value)}
            className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
          />
          <button
            type="button"
            disabled={!renameTitle.trim()}
            onClick={() => renameMutation.mutate()}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium hover:bg-slate-50 disabled:opacity-50"
          >
            Rename
          </button>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Extracted Page Preview */}
        <div className="space-y-4 lg:col-span-2">
          <div className="rounded-lg border border-slate-200 bg-white p-5">
            <div className="mb-4 flex items-center justify-between border-b border-slate-100 pb-3">
              <h2 className="text-base font-semibold text-slate-900">
                Document Content Preview {currentPageObj ? `(Page ${currentPageObj.page_number})` : ""}
              </h2>
              {pages?.length > 1 && (
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={activePage <= 1}
                    onClick={() => setActivePage((p) => Math.max(1, p - 1))}
                    className="rounded border border-slate-300 px-2 py-1 text-xs disabled:opacity-40"
                  >
                    Prev
                  </button>
                  <span className="text-xs text-slate-600">
                    {activePage} / {pages.length}
                  </span>
                  <button
                    type="button"
                    disabled={activePage >= pages.length}
                    onClick={() => setActivePage((p) => Math.min(pages.length, p + 1))}
                    className="rounded border border-slate-300 px-2 py-1 text-xs disabled:opacity-40"
                  >
                    Next
                  </button>
                </div>
              )}
            </div>
            <pre className="max-h-[480px] overflow-y-auto whitespace-pre-wrap font-sans text-sm leading-relaxed text-slate-700">
              {currentPageObj?.text_content || "No extracted text available for this document yet."}
            </pre>
          </div>

          {/* Comments */}
          <div className="rounded-lg border border-slate-200 bg-white p-5">
            <h2 className="text-base font-semibold text-slate-900">Comments & Notes</h2>
            <div className="mt-3 flex gap-2">
              <input
                type="text"
                placeholder="Add a comment on this page..."
                value={commentText}
                onChange={(e) => setCommentText(e.target.value)}
                className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm"
              />
              <button
                type="button"
                disabled={!commentText.trim()}
                onClick={() => commentMutation.mutate()}
                className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
              >
                Post
              </button>
            </div>
            <div className="mt-4 space-y-3">
              {comments?.map((c: any) => (
                <div key={c.id} className="rounded-md bg-slate-50 p-3 text-sm">
                  <div className="flex justify-between text-xs text-slate-500">
                    <span className="font-medium text-slate-700">{c.author_email}</span>
                    <span>Page {c.page_number || 1}</span>
                  </div>
                  <p className="mt-1 text-slate-800">{c.content}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Sidebar: Tags, Share, Versions */}
        <div className="space-y-4">
          <div className="rounded-lg border border-slate-200 bg-white p-5">
            <h3 className="text-sm font-semibold text-slate-900">Tags</h3>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {doc.tags.map((t) => (
                <span key={t.id} className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                  {t.name}
                </span>
              ))}
            </div>
            <div className="mt-3 flex gap-2">
              <input
                type="text"
                placeholder="New tag..."
                value={tagName}
                onChange={(e) => setTagName(e.target.value)}
                className="flex-1 rounded-md border border-slate-300 px-2.5 py-1.5 text-xs"
              />
              <button
                type="button"
                disabled={!tagName.trim()}
                onClick={() => addTagMutation.mutate()}
                className="rounded-md bg-slate-900 px-3 py-1.5 text-xs font-medium text-white disabled:opacity-50"
              >
                Add
              </button>
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-5">
            <h3 className="text-sm font-semibold text-slate-900">Share Document</h3>
            <div className="mt-3 space-y-2">
              <input
                type="email"
                placeholder="Colleague email..."
                value={shareEmail}
                onChange={(e) => setShareEmail(e.target.value)}
                className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
              />
              <select
                value={sharePerm}
                onChange={(e) => setSharePerm(e.target.value as "view" | "edit")}
                className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm"
              >
                <option value="view">View Only</option>
                <option value="edit">Can Edit</option>
              </select>
              <button
                type="button"
                disabled={!shareEmail.trim()}
                onClick={() => shareMutation.mutate()}
                className="w-full rounded-md bg-brand-600 py-1.5 text-sm font-medium text-white disabled:opacity-50"
              >
                Share Access
              </button>
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-5">
            <h3 className="text-sm font-semibold text-slate-900">Version History</h3>
            <div className="mt-2 space-y-2 text-xs">
              {versions?.map((v: any) => (
                <div key={v.id} className="flex justify-between border-b border-slate-100 pb-1.5">
                  <span className="font-medium text-slate-800">v{v.version_number}</span>
                  <span className="text-slate-500">{v.change_note || "Uploaded"}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
