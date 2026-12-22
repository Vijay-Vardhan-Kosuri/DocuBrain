import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { AppLayout } from "../layouts/AppLayout";
import { useAuthStore } from "../store/authStore";
import { api } from "../api/client";

describe("RBACNavigation", () => {
  it("hides Audit Logs and Administration for Viewer role", async () => {
    vi.spyOn(api, "get").mockResolvedValue({ data: { unread_count: 0 } });
    useAuthStore.setState({
      user: {
        id: "u1",
        email: "viewer@test.com",
        full_name: "Viewer User",
        is_active: true,
        is_super_admin: false,
        is_email_verified: true,
        mfa_enabled: false,
        created_at: "",
        profile: null,
        roles: [{ id: "r1", name: "Viewer", slug: "viewer", organization_id: null, workspace_id: null }],
        permissions: ["documents.view", "analytics.view", "search.query"],
      },
      isAuthenticated: true,
    });
    const qc = new QueryClient();
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <AppLayout />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(screen.getByText("My Documents")).toBeInTheDocument();
    expect(screen.queryByText("Audit Logs")).not.toBeInTheDocument();
    expect(screen.queryByText("Administration")).not.toBeInTheDocument();
  });
});
