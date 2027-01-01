import { create } from "zustand";
import { authApi, publicApi } from "@/services/api";
import type { Organization, PublicConfig, User } from "@/types";

interface AuthState {
  user: User | null;
  organization: Organization | null;
  role: string;
  accessToken: string | null;
  publicConfig: PublicConfig | null;
  initialized: boolean;
  setSession: (data: {
    access_token: string;
    user: User;
    organization: Organization;
    role?: string;
  }) => void;
  bootstrap: () => Promise<void>;
  logout: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  organization: null,
  role: "user",
  accessToken: sessionStorage.getItem("mithra_access_token"),
  publicConfig: null,
  initialized: false,

  setSession: ({ access_token, user, organization, role }) => {
    sessionStorage.setItem("mithra_access_token", access_token);
    set({
      accessToken: access_token,
      user,
      organization,
      role: role || user.role,
      initialized: true,
    });
  },

  bootstrap: async () => {
    try {
      const cfg = await publicApi.getConfig();
      set({ publicConfig: cfg });
    } catch {
      // Backend might be offline during initial load
    }
    try {
      const me = await authApi.me();
      set({
        user: me.user,
        organization: me.organization,
        role: me.role,
        initialized: true,
      });
    } catch {
      sessionStorage.removeItem("mithra_access_token");
      set({ user: null, organization: null, accessToken: null, initialized: true });
    }
  },

  logout: async () => {
    try {
      await authApi.logout();
    } catch {
      // ignore network failure on logout
    }
    sessionStorage.removeItem("mithra_access_token");
    set({ user: null, organization: null, accessToken: null });
  },
}));
