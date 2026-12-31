import { useQueryClient } from "@tanstack/react-query";
import { BookOpen, Dumbbell, LayoutDashboard, LogOut, Mic, Moon, Sun } from "lucide-react";
import { Suspense, useEffect, type MouseEvent, type ReactNode } from "react";
import { Link, Navigate, NavLink, Outlet, useLocation, useNavigate, useNavigationType } from "react-router";
import { api } from "../api/client";
import { useMe } from "../lib/hooks";
import { toggleTheme, useTheme } from "../lib/theme";
import { EmptyStage } from "./Stage";
import { ButtonLink, Loading, Notice } from "./ui";

function Logo() {
  return (
    <Link to="/" onClick={guard("/")} aria-label="AI Live Interviewer" className="flex shrink-0 items-center gap-2.5 font-extrabold tracking-tight">
      <svg viewBox="0 0 32 32" className="size-8" aria-hidden="true">
        <rect width="32" height="32" rx="9" className="fill-brand" />
        <path d="M8 14v4M12 10v12M16 6.5v19M20 10v12M24 14v4" className="stroke-on-brand" strokeWidth="2.6" strokeLinecap="round" />
      </svg>
      <span>AI Live Interviewer</span>
    </Link>
  );
}

function ThemeButton() {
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

const NAV: { to: string; label: string; icon: ReactNode }[] = [
  { to: "/dashboard", label: "Dashboard", icon: <LayoutDashboard /> },
  { to: "/setup", label: "New interview", icon: <Mic /> },
  { to: "/practice", label: "Practice", icon: <Dumbbell /> },
  { to: "/prepare", label: "Prepare", icon: <BookOpen /> },
];

/** During an interview the menu asks before it leaves. The interview page says how. */
let askFirst: ((to: string) => void) | null = null;
export const setAskFirst = (ask: typeof askFirst) => { askFirst = ask; };
const guard = (to: string) => (e: MouseEvent) => {
  if (!askFirst) return;
  e.preventDefault();
  askFirst(to);
};

export const LOG_OUT = "log out";
export function useLogOut() {
  const client = useQueryClient();
  const go = useNavigate();
  return async () => {
    await api.logout();
    client.clear();
    void go("/");
  };
}

function LogOutButton({ email }: { email: string }) {
  const logOut = useLogOut();
  return <button type="button" onClick={() => (askFirst ? askFirst(LOG_OUT) : void logOut())} aria-label="Log out" title={`Log out ${email}`} className="grid size-10 shrink-0 place-items-center rounded-full border border-line bg-surface text-muted transition hover:text-ink"><LogOut className="size-4.5" /></button>;
}

/** The one frame around every page. The menu stays where it is: along the top, and on a phone
 * along the bottom, within reach of a thumb. */
export function Shell() {
  const me = useMe();
  const { pathname, hash } = useLocation();
  const how = useNavigationType();
  useEffect(() => {
    if (how !== "POP" && !hash) window.scrollTo({ top: 0, behavior: "instant" });
  }, [pathname, hash, how]);
  const user = me.data;
  const links = user ? NAV : NAV.filter((n) => n.to === "/prepare");
  return (
    <>
      <a href="#main" className="sr-only z-50 rounded-full bg-brand px-4 py-2 text-on-brand focus:not-sr-only focus:fixed focus:top-3 focus:left-3">Skip to content</a>
      <header className="no-print sticky top-0 z-30 border-b border-line bg-page/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center gap-2 px-4 sm:gap-3 lg:px-6">
          <Logo />
          <nav aria-label="Main" className={`ml-auto flex items-center gap-1 ${user ? "max-lg:hidden" : ""}`}>
            {!me.isPending && links.map((n) => (
              <NavLink key={n.to} to={n.to} onClick={guard(n.to)} className={({ isActive }) => `flex h-10 items-center gap-2 rounded-full px-2 text-sm font-semibold transition sm:px-4 [&_svg]:size-4.5 ${isActive ? "bg-brand text-on-brand" : "text-muted hover:bg-tint hover:text-ink"}`}>
                {n.icon}<span className={user ? "" : "max-sm:sr-only"}>{n.label}</span>
              </NavLink>
            ))}
          </nav>
          <div className={`flex items-center gap-2 ${user ? "max-lg:ml-auto" : ""}`}>
            <ThemeButton />
            {user ? <LogOutButton email={user.email} /> : !me.isPending && pathname !== "/login" && <ButtonLink to="/login" look="quiet" size="sm">Log in</ButtonLink>}
          </div>
        </div>
      </header>
      <main id="main" className={user ? "max-lg:pb-24" : ""}>
        <Suspense fallback={<Loading />}><Outlet /></Suspense>
      </main>
      {user && (
        <nav aria-label="Main" className="no-print fixed inset-x-3 bottom-3 z-30 flex gap-1 rounded-2xl border border-line bg-surface/95 p-1.5 shadow-card backdrop-blur lg:hidden">
          {NAV.map((n) => (
            <NavLink key={n.to} to={n.to} onClick={guard(n.to)} className={({ isActive }) => `flex flex-1 flex-col items-center gap-1 rounded-xl px-1 py-2 text-xs font-semibold whitespace-nowrap transition [&_svg]:size-4.5 ${isActive ? "bg-brand text-on-brand" : "text-muted hover:bg-tint hover:text-ink"}`}>{n.icon}{n.label}</NavLink>
          ))}
        </nav>
      )}
    </>
  );
}

/** The width and spacing most pages share. */
export const Page = () => <div className="mx-auto max-w-7xl px-4 pt-6 pb-12 lg:px-6 lg:pt-8"><Outlet /></div>;

export const NotFound = () => (
  <div className="mx-auto max-w-7xl px-4 py-8 lg:px-6">
    <EmptyStage mood="thinking" title="There's nothing here" text="The page may have moved, or the address has a typo."><ButtonLink to="/" size="lg">Go to the start</ButtonLink></EmptyStage>
  </div>
);
