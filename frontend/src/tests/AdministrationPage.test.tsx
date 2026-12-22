import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { AdministrationPage } from "../features/administration/AdministrationPage";
import { api } from "../api/client";

describe("AdministrationPage", () => {
  it("renders RBAC roles and system health panels", async () => {
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/rbac/roles/") return { data: { results: [{ id: "r1", name: "Viewer", is_system: true, permissions: [] }] } };
      if (url === "/health/") return { data: { status: "healthy", services: { database: "up", storage: "up" } } };
      if (url === "/ai/status/") return { data: { provider: "openai", model_name: "gpt-4o-mini", mode: "grounded_extractive_local", total_tokens_used: 0 } };
      return { data: { results: [] } };
    });
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <AdministrationPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByText(/RBAC Roles/i)).toBeInTheDocument();
    expect((await screen.findAllByText("Viewer")).length).toBeGreaterThanOrEqual(1);
  });
});
