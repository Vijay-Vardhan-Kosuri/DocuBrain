import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { SummariesPage } from "../features/summarization/SummariesPage";
import { api } from "../api/client";

describe("SummariesPage", () => {
  it("renders summarization mode selector and button", async () => {
    vi.spyOn(api, "get").mockResolvedValue({ data: { results: [] } });
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <SummariesPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByRole("button", { name: /Generate Summary/i })).toBeInTheDocument();
  });
});
