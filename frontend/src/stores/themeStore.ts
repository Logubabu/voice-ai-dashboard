import { create } from "zustand";
import { applyThemeTokens } from "@/config/theme.config";

type ThemeMode = "light" | "dark";

interface ThemeState {
  mode: ThemeMode;
  toggle: () => void;
  setMode: (mode: ThemeMode) => void;
}

const initialMode = ((): ThemeMode => {
  const saved = localStorage.getItem("mithra_theme");
  return saved === "light" || saved === "dark" ? saved : "dark";
})();

export const useThemeStore = create<ThemeState>((set) => ({
  mode: initialMode,
  toggle: () =>
    set((state) => {
      const next: ThemeMode = state.mode === "dark" ? "light" : "dark";
      localStorage.setItem("mithra_theme", next);
      applyThemeTokens(next);
      return { mode: next };
    }),
  setMode: (mode) => {
    localStorage.setItem("mithra_theme", mode);
    applyThemeTokens(mode);
    set({ mode });
  },
}));
