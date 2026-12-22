import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Send, Plus, Trash2, Download, RefreshCw, Copy } from "lucide-react";
import { api } from "../../api/client";
import { Citation, Conversation, DocumentItem } from "../../types";
import { LoadingSpinner } from "../../components/UI";
import { useAuthStore } from "../../store/authStore";

export function AIChatPage() {
  const queryClient = useQueryClient();
  const { addToast } = useAuthStore();
  const [selectedConvId, setSelectedConvId] = useState<string | null>(null);
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);
  const [question, setQuestion] = useState("");
  const [activeCitations, setActiveCitations] = useState<Citation[]>([]);

  const { data: conversations, isLoading } = useQuery({
    queryKey: ["conversations"],
    queryFn: async () => (await api.get("/conversations/")).data.results as Conversation[],
  });

  const { data: documents } = useQuery({
    queryKey: ["documents-completed"],
    queryFn: async () => (await api.get("/documents/", { params: { status: "completed" } })).data.results as DocumentItem[],
  });

  const activeConv = conversations?.find((c) => c.id === selectedConvId) || conversations?.[0] || null;

  const createConvMutation = useMutation({
    mutationFn: async () =>
      api.post("/conversations/", {
        title: "New Conversation",
        document_ids: selectedDocIds,
      }),
    onSuccess: (res) => {
      setSelectedConvId(res.data.id);
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
  });

  const askMutation = useMutation({
    mutationFn: async () => {
      let convId = activeConv?.id;
      if (!convId) {
        const created = await api.post("/conversations/", {
          title: question.slice(0, 60),
          document_ids: selectedDocIds,
        });
        convId = created.data.id;
        setSelectedConvId(convId!);
      }
      return api.post(`/conversations/${convId}/ask/`, {
        question,
        document_ids: selectedDocIds.length ? selectedDocIds : undefined,
      });
    },
    onSuccess: (res) => {
      setQuestion("");
      setActiveCitations(res.data.assistant_message?.citations || []);
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
    onError: (err: any) => addToast("error", err.response?.data?.detail || "AI query failed."),
  });

  const regenerateMutation = useMutation({
    mutationFn: async (convId: string) => api.post(`/conversations/${convId}/regenerate/`),
    onSuccess: () => {
      addToast("info", "Response regenerated.");
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
  });

  const deleteConvMutation = useMutation({
    mutationFn: async (convId: string) => api.delete(`/conversations/${convId}/`),
    onSuccess: () => {
      setSelectedConvId(null);
      queryClient.invalidateQueries({ queryKey: ["conversations"] });
    },
  });

  const toggleDoc = (id: string) => {
    setSelectedDocIds((prev) => (prev.includes(id) ? prev.filter((d) => d !== id) : [...prev, id]));
  };

  if (isLoading) return <LoadingSpinner label="Loading AI Chat Workspace..." />;

  return (
    <div className="grid h-[calc(100vh-8rem)] gap-4 lg:grid-cols-12">
      {/* Left: Conversations & Document Context */}
      <div className="flex flex-col gap-4 overflow-y-auto rounded-lg border border-slate-200 bg-white p-4 lg:col-span-3">
        <button
          type="button"
          onClick={() => createConvMutation.mutate()}
          className="flex items-center justify-center gap-2 rounded-md bg-brand-600 px-3 py-2 text-sm font-medium text-white hover:bg-brand-700"
        >
          <Plus className="h-4 w-4" />
          New Conversation
        </button>

        <div className="space-y-1">
          <p className="text-xs font-semibold uppercase text-slate-500">Conversations</p>
          {conversations?.map((c) => (
            <div
              key={c.id}
              className={`flex items-center justify-between rounded-md px-2.5 py-2 text-sm ${
                activeConv?.id === c.id ? "bg-brand-50 text-brand-700" : "hover:bg-slate-50"
              }`}
            >
              <button
                type="button"
                onClick={() => setSelectedConvId(c.id)}
                className="flex-1 truncate text-left font-medium"
              >
                {c.title}
              </button>
              <button
                type="button"
                onClick={() => deleteConvMutation.mutate(c.id)}
                className="ml-1 text-slate-400 hover:text-red-600"
                title="Delete conversation"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>

        <div className="border-t border-slate-200 pt-3">
          <p className="mb-2 text-xs font-semibold uppercase text-slate-500">Attach Documents</p>
          <div className="max-h-48 space-y-1 overflow-y-auto">
            {documents?.map((d) => (
              <label key={d.id} className="flex items-center gap-2 text-xs text-slate-700">
                <input
                  type="checkbox"
                  checked={selectedDocIds.includes(d.id)}
                  onChange={() => toggleDoc(d.id)}
                />
                <span className="truncate">{d.title}</span>
              </label>
            ))}
          </div>
        </div>
      </div>

      {/* Center: Chat Stream */}
      <div className="flex flex-col rounded-lg border border-slate-200 bg-white lg:col-span-6">
        <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
          <h1 className="truncate text-base font-semibold text-slate-900">
            {activeConv?.title || "AI Document Q&A"}
          </h1>
          {activeConv && (
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => regenerateMutation.mutate(activeConv.id)}
                className="rounded p-1.5 text-slate-500 hover:bg-slate-100"
                title="Regenerate last response"
              >
                <RefreshCw className="h-4 w-4" />
              </button>
              <a
                href={`/api/v1/conversations/${activeConv.id}/export/`}
                className="rounded p-1.5 text-slate-500 hover:bg-slate-100"
                title="Export Markdown"
              >
                <Download className="h-4 w-4" />
              </a>
            </div>
          )}
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-4">
          {!activeConv?.messages?.length ? (
            <p className="text-center text-sm text-slate-500">
              Select documents or ask a question across your authorized workspaces.
            </p>
          ) : (
            activeConv.messages.map((m) => (
              <div
                key={m.id}
                className={`rounded-lg p-3.5 text-sm ${
                  m.role === "user"
                    ? "ml-8 bg-brand-600 text-white"
                    : "mr-8 border border-slate-200 bg-slate-50 text-slate-800"
                }`}
              >
                <div className="mb-1 flex items-center justify-between text-xs opacity-75">
                  <span className="font-semibold uppercase">{m.role}</span>
                  {m.role === "assistant" && (
                    <button
                      type="button"
                      onClick={() => {
                        navigator.clipboard?.writeText(m.content);
                        addToast("info", "Copied response.");
                      }}
                      className="inline-flex items-center gap-1 hover:underline"
                    >
                      <Copy className="h-3 w-3" /> Copy
                    </button>
                  )}
                </div>
                <div className="whitespace-pre-wrap">{m.content}</div>
                {m.citations?.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {m.citations.map((cit, i) => (
                      <button
                        key={i}
                        type="button"
                        onClick={() => setActiveCitations(m.citations)}
                        className="rounded bg-white px-2 py-0.5 text-xs font-medium text-brand-700 shadow-sm hover:bg-brand-50"
                      >
                        {cit.source_ref}: {cit.document_title} (p.{cit.page_number})
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (question.trim()) askMutation.mutate();
          }}
          className="flex gap-2 border-t border-slate-200 p-3"
        >
          <input
            type="text"
            placeholder="Ask a natural-language question about your documents..."
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none"
          />
          <button
            type="submit"
            disabled={!question.trim() || askMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            {askMutation.isPending ? "Thinking..." : "Ask"}
          </button>
        </form>
      </div>

      {/* Right: Source Reference Panel */}
      <div className="overflow-y-auto rounded-lg border border-slate-200 bg-white p-4 lg:col-span-3">
        <h2 className="text-sm font-semibold text-slate-900">Source References</h2>
        <p className="mt-0.5 text-xs text-slate-500">Click any citation to open its document page</p>
        <div className="mt-3 space-y-3">
          {!activeCitations.length ? (
            <p className="text-xs text-slate-500">Citations from AI responses will appear here.</p>
          ) : (
            activeCitations.map((c, idx) => (
              <Link
                key={idx}
                to={`/documents/${c.document || c.document_id}?page=${c.page_number}`}
                className="block rounded-md border border-slate-200 p-3 hover:border-brand-500 hover:bg-brand-50/30"
              >
                <div className="flex items-center justify-between text-xs font-semibold text-brand-700">
                  <span>{c.source_ref}</span>
                  <span>Page {c.page_number}</span>
                </div>
                <p className="mt-1 text-xs font-medium text-slate-900">{c.document_title}</p>
                <p className="mt-1 line-clamp-3 text-xs text-slate-600">{c.excerpt}</p>
              </Link>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
