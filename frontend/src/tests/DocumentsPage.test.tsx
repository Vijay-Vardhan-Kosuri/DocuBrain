import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { DocumentsPage } from "../features/documents/DocumentsPage";
import { api } from "../api/client";

describe("DocumentsPage", () => {
  it("renders document list from API", async () => {
    vi.spyOn(api, "get").mockImplementation(async (url: string) => {
      if (url === "/workspaces/") return { data: { results: [{ id: "w1", name: "Legal" }] } };
      return {
        data: {
          results: [
            {
              id: "d1",
              title: "NDA Agreement",
              original_filename: "nda.pdf",
              file_type: "pdf",
              page_count: 4,
              status: "completed",
              current_version: 1,
              workspace_name: "Legal",
              tags: [],
            },
          ],
        },
      };
    });
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <DocumentsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(await screen.findByText("NDA Agreement")).toBeInTheDocument();
  });
});
