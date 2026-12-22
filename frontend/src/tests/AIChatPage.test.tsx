import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { AIChatPage } from "../features/ai-chat/AIChatPage";
import { api } from "../api/client";

describe("AIChatPage", () => {
  it("renders AI chat workspace and source reference panel", async () => {
    vi.spyOn(api, "get").mockResolvedValue({ data: { results: [] } });
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <AIChatPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByText("Source References")).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Ask a natural-language question/i)).toBeInTheDocument();
  });
});
