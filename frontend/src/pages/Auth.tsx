import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Link, Navigate, useLocation, useNavigate } from "react-router";
import { api } from "../api/client";
import { Robot } from "../components/Robot";
import { Logo, ThemeButton } from "../components/Shell";
import { Button, Field, Notice } from "../components/ui";
import { useMe, useTitle } from "../lib/hooks";

export default function Auth({ mode }: { mode: "login" | "signup" }) {
  const signup = mode === "signup";
  useTitle(signup ? "Create your account" : "Log in");
  const client = useQueryClient();
  const go = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from ?? (signup ? "/setup" : "/dashboard");
  const me = useMe();
  const submit = useMutation({
    mutationFn: (f: FormData) => {
      const email = String(f.get("email"));
      const password = String(f.get("password"));
      return signup ? api.signup({ email, password, full_name: String(f.get("name")) }) : api.login({ email, password });
    },
    onSuccess: (user) => {
      client.setQueryData(["me"], user);
      void go(from, { replace: true });
    },
  });
  if (me.data && !submit.isPending) return <Navigate to={from} replace />;
  return (
    <div className="mx-auto flex min-h-dvh max-w-6xl flex-col px-4">
      <header className="flex items-center justify-between py-5"><Logo /><ThemeButton /></header>
      <main className="grid flex-1 items-center gap-10 pb-16 lg:grid-cols-2">
        <div className="hidden justify-items-center lg:grid">
          <Robot mood="happy" className="w-80" />
          <p className="mt-6 max-w-xs text-center text-lg text-muted">{signup ? "Your first interview is about two minutes away." : "Good to see you again."}</p>
        </div>
        <form
          className="mx-auto w-full max-w-md rounded-card border border-line bg-surface p-6 shadow-card sm:p-8"
          onSubmit={(e) => {
            e.preventDefault();
            submit.mutate(new FormData(e.currentTarget));
          }}
        >
          <h1 className="text-2xl font-extrabold">{signup ? "Create your account" : "Log in"}</h1>
          <div className="mt-6 grid gap-4">
            {signup && <Field label="What should we call you?" name="name" autoComplete="given-name" maxLength={80} />}
            <Field label="Email" name="email" type="email" autoComplete="email" required />
            <Field label="Password" name="password" type="password" required minLength={signup ? 8 : undefined} autoComplete={signup ? "new-password" : "current-password"} hint={signup ? "At least 8 characters." : undefined} />
            {submit.isError && <Notice>{submit.error.message}</Notice>}
            <Button type="submit" size="lg" busy={submit.isPending}>{signup ? "Create account" : "Log in"}</Button>
          </div>
          <p className="mt-6 text-center text-sm text-muted">
            {signup ? "Already have an account? " : "New here? "}
            <Link to={signup ? "/login" : "/signup"} state={{ from }} className="font-semibold text-brand-strong underline underline-offset-4">{signup ? "Log in" : "Create an account"}</Link>
          </p>
        </form>
      </main>
    </div>
  );
}
