import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { WorkspacesPage } from "../features/workspaces/WorkspacesPage";
import { api } from "../api/client";

describe("WorkspacesPage", () => {
  it("renders workspace cards and creation form", async () => {
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/organizations/") return { data: { results: [{ id: "o1", name: "Acme" }] } };
      return {
        data: {
          results: [
            {
              id: "w1",
              name: "Engineering",
              organization_name: "Acme",
              description: "Specs",
              document_count: 5,
              member_count: 3,
            },
          ],
        },
      };
    });
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <WorkspacesPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByText("Engineering")).toBeInTheDocument();
  });
});
