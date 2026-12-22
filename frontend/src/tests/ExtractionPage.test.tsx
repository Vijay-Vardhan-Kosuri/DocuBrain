import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { ExtractionPage } from "../features/extraction/ExtractionPage";
import { api } from "../api/client";

describe("ExtractionPage", () => {
  it("renders extraction controls", async () => {
    vi.spyOn(api, "get").mockResolvedValue({ data: { results: [] } });
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <ExtractionPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByRole("button", { name: /Run Extraction/i })).toBeInTheDocument();
  });
});
