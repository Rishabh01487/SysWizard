"use client";

import { Gamepad2, Home, Menu, Wand2 } from "lucide-react";

interface MobileTopBarProps {
  activeView: "home" | "game" | "design";
  onSelectView: (view: "home" | "game" | "design") => void;
  onOpenNav: () => void;
}

/** Slim top bar shown only on mobile — opens the slide-in sidebar. */
export function MobileTopBar({ activeView, onSelectView, onOpenNav }: MobileTopBarProps) {
  return (
    <header className="sticky top-0 z-40 flex items-center gap-2 border-b border-sidebar-border bg-sidebar/95 px-3 py-2.5 backdrop-blur supports-[backdrop-filter]:bg-sidebar/80 lg:hidden">
      <button
        onClick={onOpenNav}
        className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-sidebar-foreground transition-colors hover:bg-sidebar-accent"
        aria-label="Open navigation menu"
      >
        <Menu className="h-5 w-5" />
      </button>

      <button
        onClick={() => onSelectView("home")}
        className="flex min-w-0 flex-1 items-center gap-2 text-left"
        aria-label="Go to home"
      >
        <span className="text-xl" aria-hidden>
          🧙‍♂️
        </span>
        <span className="truncate text-base font-black leading-none">
          Sys<span className="sw-gradient-text">Wizard</span>
        </span>
      </button>

      <nav className="flex shrink-0 items-center gap-1" aria-label="Quick views">
        {(
          [
            { id: "home", icon: Home, label: "Topics" },
            { id: "design", icon: Wand2, label: "Design" },
            { id: "game", icon: Gamepad2, label: "Arena" },
          ] as const
        ).map(({ id, icon: Icon, label }) => (
          <button
            key={id}
            onClick={() => onSelectView(id)}
            className={`flex h-9 w-9 items-center justify-center rounded-lg transition-colors ${
              activeView === id
                ? "bg-primary/15 text-primary"
                : "text-muted-foreground hover:bg-sidebar-accent hover:text-sidebar-foreground"
            }`}
            aria-label={label}
            title={label}
          >
            <Icon className="h-4.5 w-4.5" />
          </button>
        ))}
      </nav>
    </header>
  );
}
