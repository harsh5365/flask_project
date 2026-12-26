"use client";

import { Moon, Sun } from "lucide-react";
import { useEffect } from "react";

function syncLoginTheme() {
  const theme = document.documentElement.dataset.theme;
  const secure = location.protocol === "https:" ? "; Secure" : "";
  try {
    document.cookie = `prompthive-theme=${theme ?? ""}; Path=/realms/prompt-manager/; Max-Age=${theme ? 31536000 : 0}; SameSite=Lax${secure}`;
  } catch {
    // Keycloak falls back to system appearance if cookies are blocked.
  }
}

function applyTheme(theme: string | null) {
  const root = document.documentElement;
  if (theme === "light" || theme === "dark") root.dataset.theme = theme;
  else delete root.dataset.theme;
  syncLoginTheme();
}

function toggleTheme() {
  const system = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  const current = document.documentElement.dataset.theme ?? system;
  const next = current === "dark" ? "light" : "dark";
  const override = next === system ? null : next;
  applyTheme(override);
  try {
    if (override) localStorage.setItem("theme", override);
    else localStorage.removeItem("theme");
  } catch {
    // Keep the current page usable when browser storage is blocked.
  }
}

export function ThemeToggle() {
  useEffect(() => {
    syncLoginTheme();
    function sync(event: StorageEvent) {
      if (event.key === "theme" || event.key === null) applyTheme(event.newValue);
    }
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);

  return (
    <button type="button" className="quiet theme-toggle" onClick={toggleTheme}>
      <Moon aria-hidden="false" aria-label="Switch to dark mode" role="img" />
      <Sun aria-hidden="false" aria-label="Switch to light mode" role="img" />
    </button>
  );
}
