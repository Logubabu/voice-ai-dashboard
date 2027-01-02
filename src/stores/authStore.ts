import { create } from "zustand";
import { authApi, getInMemoryAccessToken, publicApi, setInMemoryAccessToken } from "@/services/api";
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
  accessToken: getInMemoryAccessToken(),
  publicConfig: null,
  initialized: false,

  setSession: ({ access_token, user, organization, role }) => {
    setInMemoryAccessToken(access_token);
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
        accessToken: getInMemoryAccessToken(),
        initialized: true,
      });
    } catch {
      setInMemoryAccessToken(null);
      set({ user: null, organization: null, accessToken: null, initialized: true });
    }
  },

  logout: async () => {
    try {
      await authApi.logout();
    } catch {
      // ignore network failure on logout
    }
    setInMemoryAccessToken(null);
    set({ user: null, organization: null, accessToken: null });
  },
}));
