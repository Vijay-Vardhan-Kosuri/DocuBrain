import { create } from "zustand";
import { User } from "../types";
import { api } from "../api/client";

interface ToastItem {
  id: string;
  type: "success" | "error" | "info";
  message: string;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  toasts: ToastItem[];
  setAuth: (user: User, access: string, refresh: string) => void;
  setUser: (user: User | null) => void;
  fetchMe: () => Promise<void>;
  logout: () => Promise<void>;
  addToast: (type: ToastItem["type"], message: string) => void;
  removeToast: (id: string) => void;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  isAuthenticated: Boolean(localStorage.getItem("docubrain_access_token")),
  isLoading: false,
  toasts: [],

  setAuth: (user, access, refresh) => {
    localStorage.setItem("docubrain_access_token", access);
    localStorage.setItem("docubrain_refresh_token", refresh);
    set({ user, isAuthenticated: true });
  },

  setUser: (user) => set({ user, isAuthenticated: Boolean(user) }),

  fetchMe: async () => {
    const token = localStorage.getItem("docubrain_access_token");
    if (!token) {
      set({ user: null, isAuthenticated: false, isLoading: false });
      return;
    }
    set({ isLoading: true });
    try {
      const res = await api.get<User>("/accounts/me/");
      set({ user: res.data, isAuthenticated: true, isLoading: false });
    } catch {
      localStorage.removeItem("docubrain_access_token");
      localStorage.removeItem("docubrain_refresh_token");
      set({ user: null, isAuthenticated: false, isLoading: false });
    }
  },

  logout: async () => {
    const refresh = localStorage.getItem("docubrain_refresh_token");
    try {
      if (refresh) {
        await api.post("/auth/logout/", { refresh });
      }
    } catch {
      // ignore logout network errors
    } finally {
      localStorage.removeItem("docubrain_access_token");
      localStorage.removeItem("docubrain_refresh_token");
      set({ user: null, isAuthenticated: false });
    }
  },

  addToast: (type, message) => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    set({ toasts: [...get().toasts, { id, type, message }] });
    setTimeout(() => {
      get().removeToast(id);
    }, 4500);
  },

  removeToast: (id) => {
    set({ toasts: get().toasts.filter((t) => t.id !== id) });
  },
}));
