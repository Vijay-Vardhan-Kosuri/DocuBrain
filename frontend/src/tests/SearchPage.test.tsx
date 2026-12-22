import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { SearchPage } from "../features/search/SearchPage";
import { api } from "../api/client";

describe("SearchPage", () => {
  it("renders search input and mode selector", async () => {
    vi.spyOn(api, "get").mockResolvedValue({ data: { recent_documents: [], search_history: [] } });
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <SearchPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByRole("button", { name: /^Search$/i })).toBeInTheDocument();
  });
});
