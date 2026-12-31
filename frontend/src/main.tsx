import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "motion/react";
import { lazy, StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes, useParams } from "react-router";
import { ApiError } from "./api/client";
import { AppShell, NotFound, OpenShell, RequireLogin } from "./components/Shell";
import { Loading } from "./components/ui";
import "./index.css";
import { Landing } from "./pages/Landing";

const Auth = lazy(() => import("./pages/Auth"));
const Dashboard = lazy(() => import("./pages/Dashboard"));
const Setup = lazy(() => import("./pages/Setup"));
const Interview = lazy(() => import("./pages/Interview"));
const Practice = lazy(() => import("./pages/Practice"));
const PrepareList = lazy(() => import("./pages/Prepare").then((m) => ({ default: m.PrepareList })));
const PrepareRole = lazy(() => import("./pages/Prepare").then((m) => ({ default: m.PrepareRole })));
const ReportPage = lazy(() => import("./pages/Report"));

const queries = new QueryClient({
  defaultOptions: { queries: { staleTime: 20_000, refetchOnWindowFocus: false, retry: (n, e) => n < 2 && !(e instanceof ApiError && e.status >= 400 && e.status < 500) } },
});

/** Addresses from the earlier version keep working. */
function ToInterview() {
  return <Navigate to={`/interviews/${useParams().id}`} replace />;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queries}>
      <MotionConfig reducedMotion="user">
        <BrowserRouter>
          <Suspense fallback={<Loading />}>
            <Routes>
              <Route path="/" element={<Landing />} />
              <Route path="/login" element={<Auth key="login" mode="login" />} />
              <Route path="/signup" element={<Auth key="signup" mode="signup" />} />
              <Route element={<OpenShell />}>
                <Route path="/prepare" element={<PrepareList />} />
                <Route path="/prepare/:id" element={<PrepareRole />} />
              </Route>
              <Route element={<RequireLogin />}>
                <Route element={<AppShell />}>
                  <Route path="/dashboard" element={<Dashboard />} />
                  <Route path="/setup" element={<Setup />} />
                  <Route path="/practice" element={<Practice />} />
                  <Route path="/practice/:id" element={<Practice />} />
                  <Route path="/interviews/:id/report" element={<ReportPage />} />
                </Route>
                <Route path="/interviews/:id" element={<Interview />} />
                <Route path="/interviews/:id/ready" element={<ToInterview />} />
                <Route path="/interviews/:id/live" element={<ToInterview />} />
              </Route>
              <Route path="*" element={<NotFound />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </MotionConfig>
    </QueryClientProvider>
  </StrictMode>,
);
