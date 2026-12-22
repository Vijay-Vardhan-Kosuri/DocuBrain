import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { DashboardPage } from "../features/dashboard/DashboardPage";
import { api } from "../api/client";

describe("DashboardPage", () => {
  it("renders real analytics metrics from API", async () => {
    vi.spyOn(api, "get").mockResolvedValueOnce({
      data: {
        total_documents: 12,
        processed_documents: 10,
        pending_documents: 2,
        failed_documents: 0,
        storage_bytes: 2048,
        questions_asked: 5,
        summaries_generated: 3,
        processing_success_rate: 83.3,
        recent_uploads: [],
        recent_conversations: [],
      },
    });
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <DashboardPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByText("12")).toBeInTheDocument();
    expect(screen.getByText("83.3%")).toBeInTheDocument();
  });
});
