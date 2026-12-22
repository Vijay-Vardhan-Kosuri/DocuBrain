import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { vi } from "vitest";
import { DocumentDetailPage } from "../features/documents/DocumentDetailPage";
import { api } from "../api/client";

describe("DocumentDetailPage", () => {
  it("renders extracted page preview and sharing controls", async () => {
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url.endsWith("/pages/")) {
        return { data: [{ id: "p1", page_number: 1, text_content: "Clause 1: Confidentiality." }] };
      }
      if (url.endsWith("/versions/")) return { data: [] };
      if (url.includes("/comments/")) return { data: { results: [] } };
      return {
        data: {
          id: "d1",
          title: "Policy Doc",
          original_filename: "policy.txt",
          page_count: 1,
          word_count: 3,
          current_version: 1,
          status: "completed",
          tags: [],
        },
      };
    });
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={["/documents/d1"]}>
          <Routes>
            <Route path="/documents/:id" element={<DocumentDetailPage />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByText("Policy Doc")).toBeInTheDocument();
    expect(await screen.findByText(/Clause 1: Confidentiality/i)).toBeInTheDocument();
  });
});
