import { create } from "zustand";

import { api } from "@/lib/api";
import { clearToken, getToken, setToken } from "@/lib/auth-token";
import type { User } from "@/lib/types";

interface AuthState {
  user: User | null;
  isLoading: boolean;
  isHydrated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: {
    email: string;
    password: string;
    name: string;
    phone?: string;
  }) => Promise<void>;
  logout: () => void;
  loadUser: () => Promise<void>;
}

export const useAuth = create<AuthState>((set) => ({
  user: null,
  isLoading: false,
  isHydrated: false,

  login: async (email, password) => {
    const { access_token } = await api.login({ email, password });
    setToken(access_token);
    const user = await api.me();
    set({ user });
  },

  register: async (data) => {
    await api.register(data);
    const { access_token } = await api.login({
      email: data.email,
      password: data.password,
    });
    setToken(access_token);
    const user = await api.me();
    set({ user });
  },

  logout: () => {
    clearToken();
    set({ user: null });
  },

  // Called once on app mount to restore session from a stored token.
  loadUser: async () => {
    if (!getToken()) {
      set({ isHydrated: true });
      return;
    }
    set({ isLoading: true });
    try {
      const user = await api.me();
      set({ user });
    } catch {
      clearToken();
    } finally {
      set({ isLoading: false, isHydrated: true });
    }
  },
}));
