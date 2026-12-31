import { useQueryClient } from "@tanstack/react-query";
import { BookOpen, Dumbbell, LayoutDashboard, LogOut, Mic, Moon, Sun } from "lucide-react";
import type { ReactNode } from "react";
import { Link, Navigate, NavLink, Outlet, useLocation, useNavigate } from "react-router";
import { api } from "../api/client";
import { useMe } from "../lib/hooks";
import { toggleTheme, useTheme } from "../lib/theme";
import { Robot } from "./Robot";
import { ButtonLink, Loading, Notice } from "./ui";

export function Logo({ small }: { small?: boolean }) {
  return (
    <Link to="/" aria-label="AI Live Interviewer" className="flex shrink-0 items-center gap-2.5 font-extrabold tracking-tight">
      <svg viewBox="0 0 32 32" className="size-8" aria-hidden="true">
        <rect width="32" height="32" rx="9" className="fill-brand" />
        <path d="M8 14v4M12 10v12M16 6.5v19M20 10v12M24 14v4" className="stroke-on-brand" strokeWidth="2.6" strokeLinecap="round" />
      </svg>
      <span className={small ? "max-xl:hidden" : ""}>AI Live Interviewer</span>
    </Link>
  );
}

export function ThemeButton() {
  const theme = useTheme();
  return (
    <button type="button" onClick={toggleTheme} aria-label={theme === "dark" ? "Use light colours" : "Use dark colours"} className="grid size-10 place-items-center rounded-full border border-line bg-surface text-muted transition hover:text-ink">
      {theme === "dark" ? <Sun className="size-4.5" /> : <Moon className="size-4.5" />}
    </button>
  );
}

export function RequireLogin() {
  const me = useMe();
  const { pathname, search } = useLocation();
  if (me.isPending) return <Loading />;
  if (me.isError) return <div className="mx-auto max-w-md p-8"><Notice>{me.error.message}</Notice></div>;
  return me.data ? <Outlet /> : <Navigate to="/login" replace state={{ from: pathname + search }} />;
}

export const NAV: { to: string; label: string; icon: ReactNode }[] = [
  { to: "/dashboard", label: "Dashboard", icon: <LayoutDashboard /> },
  { to: "/setup", label: "New interview", icon: <Mic /> },
  { to: "/practice", label: "Practice", icon: <Dumbbell /> },
  { to: "/prepare", label: "Prepare", icon: <BookOpen /> },
];

const navClass = ({ isActive }: { isActive: boolean }) =>
  `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-semibold transition [&_svg]:size-4.5 max-lg:flex-1 max-lg:flex-col max-lg:gap-1 max-lg:px-1 max-lg:py-2 max-lg:whitespace-nowrap max-lg:text-xs ${isActive ? "bg-brand text-on-brand" : "text-muted hover:bg-tint hover:text-ink"}`;

function useLogOut() {
  const client = useQueryClient();
  const go = useNavigate();
  return async () => {
    await api.logout();
    client.clear();
    void go("/");
  };
}

const LogOutButton = () => {
  const logOut = useLogOut();
  return <button type="button" onClick={logOut} aria-label="Log out" title="Log out" className="grid size-10 shrink-0 place-items-center rounded-full border border-line bg-surface text-muted transition hover:text-ink"><LogOut className="size-4.5" /></button>;
};

/** The menu along the top, for pages without the one at the side. */
export function SiteHeader({ className = "" }: { className?: string }) {
  const me = useMe().data;
  return (
    <header className={`no-print mx-auto flex max-w-6xl items-center gap-2 px-4 py-4 sm:gap-3 ${className}`}>
      <Logo small={Boolean(me)} />
      <nav aria-label="Main" className="ml-auto flex items-center gap-0.5 sm:gap-1">
        {(me ? NAV : NAV.filter((n) => n.to === "/prepare")).map((n) => (
          <NavLink key={n.to} to={n.to} title={n.label} className={({ isActive }) => `flex h-10 items-center gap-2 rounded-full px-2.5 text-sm font-semibold transition md:px-3.5 [&_svg]:size-4.5 ${isActive ? "bg-tint text-brand-strong" : "text-muted hover:bg-tint hover:text-ink"}`}>
            {n.icon}<span className={me ? "max-md:sr-only" : "max-sm:sr-only"}>{n.label}</span>
          </NavLink>
        ))}
      </nav>
      <ThemeButton />
      {me ? <LogOutButton /> : <ButtonLink to="/login" look="quiet" size="sm">Log in</ButtonLink>}
    </header>
  );
}

/** For pages anyone may read: inside the app for those who are logged in, on its own otherwise. */
export function OpenShell() {
  const me = useMe();
  if (me.isPending) return <Loading />;
  if (me.data) return <AppShell />;
  return (
    <>
      <SiteHeader />
      <main id="main" className="px-4 pt-4 pb-20"><Outlet /></main>
    </>
  );
}

export function AppShell() {
  const me = useMe().data;
  const { pathname } = useLocation();
  return (
    <div className="mx-auto flex max-w-[90rem] lg:gap-8 lg:px-6">
      <a href="#main" className="sr-only z-50 rounded-full bg-brand px-4 py-2 text-on-brand focus:not-sr-only focus:fixed focus:top-3 focus:left-3">Skip to content</a>
      <aside className="no-print sticky top-0 hidden h-dvh w-56 shrink-0 flex-col py-6 lg:flex">
        <Logo />
        <nav aria-label="Main" className="mt-8 grid gap-1.5">
          {NAV.map((n) => <NavLink key={n.to} to={n.to} className={navClass}>{n.icon}{n.label}</NavLink>)}
        </nav>
        <div className="mt-auto">
          <Robot mood="happy" className="mx-auto w-32" />
          <div className="mt-3 flex items-center gap-2 border-t border-line pt-4">
            <div className="min-w-0 flex-1">
              <div className="truncate text-sm font-semibold">{me?.full_name || "Your account"}</div>
              <div className="truncate text-xs text-muted">{me?.email}</div>
            </div>
            <ThemeButton />
            <LogOutButton />
          </div>
        </div>
      </aside>
      <div className="min-w-0 flex-1 pb-28 lg:pb-10">
        <header className="no-print flex items-center justify-between px-4 py-4 lg:hidden">
          <Logo />
          <div className="flex gap-2">
            <ThemeButton />
            <LogOutButton />
          </div>
        </header>
        <main id="main" key={pathname.startsWith("/practice") ? "practice" : pathname} className="px-4 lg:px-0 lg:pt-8"><Outlet /></main>
      </div>
      <nav aria-label="Main" className="no-print fixed inset-x-3 bottom-3 z-30 flex gap-1 rounded-2xl border border-line bg-surface/95 p-1.5 shadow-card backdrop-blur lg:hidden">
        {NAV.map((n) => <NavLink key={n.to} to={n.to} className={navClass}>{n.icon}{n.label}</NavLink>)}
      </nav>
    </div>
  );
}

export function NotFound() {
  return (
    <main className="mx-auto grid min-h-dvh max-w-md place-content-center justify-items-center p-6 text-center">
      <Robot mood="thinking" className="w-52" />
      <h1 className="mt-6 text-3xl font-extrabold">There's nothing here</h1>
      <p className="mt-2 text-muted">The page may have moved, or the address has a typo.</p>
      <ButtonLink to="/" className="mt-6">Go to the start</ButtonLink>
    </main>
  );
}
