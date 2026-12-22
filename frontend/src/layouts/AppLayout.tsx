import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  LayoutDashboard,
  FileText,
  FolderKanban,
  MessageSquare,
  FileSpreadsheet,
  Table2,
  Search,
  Share2,
  Bell,
  BarChart3,
  ShieldCheck,
  Settings,
  UserCircle,
  Sliders,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import { useAuthStore } from "../store/authStore";
import { hasPermission } from "../permissions/rbac";
import { api } from "../api/client";
import { ToastContainer } from "../components/ToastContainer";

interface NavItem {
  label: string;
  to: string;
  icon: React.ComponentType<{ className?: string }>;
  permission?: string;
}

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", to: "/dashboard", icon: LayoutDashboard, permission: "analytics.view" },
  { label: "My Documents", to: "/documents", icon: FileText, permission: "documents.view" },
  { label: "Workspaces", to: "/workspaces", icon: FolderKanban, permission: "workspaces.view" },
  { label: "AI Chat", to: "/chat", icon: MessageSquare, permission: "ai.qa" },
  { label: "Summaries", to: "/summaries", icon: FileSpreadsheet, permission: "ai.summarize" },
  { label: "Data Extraction", to: "/extraction", icon: Table2, permission: "ai.extract" },
  { label: "Search", to: "/search", icon: Search, permission: "search.query" },
  { label: "Shared Documents", to: "/shared", icon: Share2, permission: "documents.view" },
  { label: "Notifications", to: "/notifications", icon: Bell },
  { label: "Analytics", to: "/analytics", icon: BarChart3, permission: "analytics.view" },
  { label: "Audit Logs", to: "/audit", icon: ShieldCheck, permission: "audit.view" },
  { label: "Administration", to: "/admin", icon: Sliders, permission: "rbac.view" },
  { label: "Settings", to: "/settings", icon: Settings },
  { label: "Profile", to: "/profile", icon: UserCircle },
];

export function AppLayout() {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const { data: unreadData } = useQuery({
    queryKey: ["unread-notifications"],
    queryFn: async () => (await api.get<{ unread_count: number }>("/notifications/unread_count/")).data,
    refetchInterval: 30000,
    enabled: Boolean(user),
  });

  const visibleNav = NAV_ITEMS.filter((item) => hasPermission(user, item.permission));

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-white transition-transform lg:static lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-14 items-center justify-between border-b border-slate-200 px-5">
          <span className="text-lg font-bold tracking-tight text-slate-900">DocuBrain</span>
          <button
            type="button"
            className="lg:hidden"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation"
          >
            <X className="h-5 w-5 text-slate-600" />
          </button>
        </div>

        <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-3" aria-label="Main Navigation">
          {visibleNav.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center justify-between rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-brand-50 text-brand-700"
                      : "text-slate-700 hover:bg-slate-100 hover:text-slate-900"
                  }`
                }
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="h-4 w-4" />
                  {item.label}
                </span>
                {item.to === "/notifications" && (unreadData?.unread_count ?? 0) > 0 && (
                  <span className="rounded-full bg-brand-600 px-2 py-0.5 text-xs text-white">
                    {unreadData?.unread_count}
                  </span>
                )}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-slate-200 p-3">
          <div className="mb-2 px-2">
            <p className="truncate text-sm font-medium text-slate-900">{user?.full_name}</p>
            <p className="truncate text-xs text-slate-500">{user?.email}</p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-2 rounded-md px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
          >
            <LogOut className="h-4 w-4" />
            Sign out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex flex-1 flex-col overflow-hidden">
        <header className="flex h-14 items-center justify-between border-b border-slate-200 bg-white px-4 lg:px-6">
          <button
            type="button"
            className="rounded-md p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div className="flex items-center gap-3 text-xs text-slate-500">
            <span className="rounded bg-slate-100 px-2 py-1 font-medium text-slate-700">
              {user?.is_super_admin ? "Super Admin" : user?.roles?.[0]?.name || "Standard User"}
            </span>
          </div>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => navigate("/search")}
              className="rounded-md border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
            >
              Quick Search
            </button>
            <button
              type="button"
              onClick={() => navigate("/notifications")}
              className="relative rounded-md p-1.5 text-slate-600 hover:bg-slate-100"
              aria-label="Notifications"
            >
              <Bell className="h-5 w-5" />
              {(unreadData?.unread_count ?? 0) > 0 && (
                <span className="absolute right-1 top-1 h-2 w-2 rounded-full bg-red-600" />
              )}
            </button>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-4 lg:p-6">
          <Outlet />
        </main>
      </div>
      <ToastContainer />
    </div>
  );
}
