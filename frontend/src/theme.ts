import { create } from "zustand";

type Theme = "light" | "dark";

// Only the colour choice is kept in the browser, never patient data.
function saved(): Theme {
  try {
    return localStorage.getItem("theme") === "dark" ? "dark" : "light";
  } catch {
    return "light";
  }
}

export const useTheme = create<{ theme: Theme; toggle: () => void }>((set) => ({
  theme: saved(),
  toggle: () =>
    set(({ theme }) => {
      const next = theme === "light" ? "dark" : "light";
      try {
        localStorage.setItem("theme", next);
      } catch {
        // Storage may be blocked; the theme still changes for this visit.
      }
      return { theme: next };
    }),
}));
