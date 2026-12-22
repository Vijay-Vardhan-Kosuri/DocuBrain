import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../../api/client";
import { LoadingSpinner } from "../../components/UI";

export function SearchPage() {
  const [query, setQuery] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [mode, setMode] = useState<"hybrid" | "semantic" | "keyword">("hybrid");

  const { data: discovery } = useQuery({
    queryKey: ["search-discovery"],
    queryFn: async () => (await api.get("/search/discovery/")).data,
  });

  const { data: searchResults, isLoading } = useQuery({
    queryKey: ["search-results", submittedQuery, mode],
    queryFn: async () =>
      (await api.get("/search/", { params: { q: submittedQuery, mode } })).data,
    enabled: Boolean(submittedQuery),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Search & Discovery</h1>
        <p className="text-sm text-slate-500">Semantic, full-text, and metadata search across authorized documents</p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          setSubmittedQuery(query.trim());
        }}
        className="flex flex-wrap gap-3 rounded-lg border border-slate-200 bg-white p-4"
      >
        <input
          type="text"
          placeholder="Search keywords or natural-language concepts..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm"
        />
        <select
          value={mode}
          onChange={(e) => setMode(e.target.value as any)}
          className="rounded-md border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="hybrid">Hybrid Search</option>
          <option value="semantic">Semantic Only</option>
          <option value="keyword">Keyword Only</option>
        </select>
        <button
          type="submit"
          className="rounded-md bg-brand-600 px-5 py-2 text-sm font-medium text-white hover:bg-brand-700"
        >
          Search
        </button>
      </form>

      {isLoading && <LoadingSpinner label="Searching documents..." />}

      {searchResults && (
        <div className="space-y-3">
          <p className="text-sm font-medium text-slate-700">
            Found {searchResults.count} matching result(s)
          </p>
          {searchResults.results.map((r: any, idx: number) => (
            <Link
              key={idx}
              to={`/documents/${r.document_id}?page=${r.page_number}`}
              className="block rounded-lg border border-slate-200 bg-white p-4 hover:border-brand-500"
            >
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-brand-700">{r.document_title}</h3>
                <span className="text-xs text-slate-500">
                  Page {r.page_number} · {r.match_type}
                </span>
              </div>
              <p
                className="mt-1 text-sm text-slate-600"
                dangerouslySetInnerHTML={{ __html: r.snippet }}
              />
            </Link>
          ))}
        </div>
      )}

      {discovery && (
        <div className="grid gap-6 md:grid-cols-2">
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <h2 className="text-sm font-semibold text-slate-900">Recent Documents</h2>
            <div className="mt-2 space-y-2">
              {discovery.recent_documents?.map((d: any) => (
                <Link key={d.id} to={`/documents/${d.id}`} className="block text-sm text-brand-600 hover:underline">
                  {d.title}
                </Link>
              ))}
            </div>
          </div>
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <h2 className="text-sm font-semibold text-slate-900">Recent Searches</h2>
            <div className="mt-2 space-y-1.5 text-sm text-slate-600">
              {discovery.search_history?.map((h: any) => (
                <button
                  key={h.id}
                  type="button"
                  onClick={() => {
                    setQuery(h.query);
                    setSubmittedQuery(h.query);
                  }}
                  className="block text-left hover:text-brand-600"
                >
                  {h.query} ({h.result_count})
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
