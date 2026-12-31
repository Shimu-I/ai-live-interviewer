import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router";
import { afterEach, expect, it, vi } from "vitest";
import Setup from "./Setup";

const OPTIONS = {
  roles: [{ title: "Data Scientist", group: "AI", blurb: "Turn data into decisions" }, { title: "Product Manager", group: "Business", blurb: "Decide what to build" }],
  levels: ["Junior", "Senior"], durations: [5, 10], max_minutes: 60, interviewers: [{ id: "maya", name: "Maya", style: "Warm" }, { id: "george", name: "George", style: "Measured" }],
};

afterEach(() => vi.unstubAllGlobals());

function open(health = { ready: true }) {
  const sent: unknown[] = [];
  vi.stubGlobal("fetch", async (url: string, init: RequestInit) => {
    if (init.method === "POST") sent.push(JSON.parse(String(init.body)));
    const body = url.endsWith("/options") ? OPTIONS : url.endsWith("/health") ? health : { id: "new1" };
    return new Response(JSON.stringify(body), { status: 200 });
  });
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={["/setup"]}>
        <Routes><Route path="/setup" element={<Setup />} /><Route path="/interviews/new1" element={<p>the room</p>} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return sent;
}

it("finds a role, takes the choices and opens the interview", async () => {
  const user = userEvent.setup();
  const sent = open();
  const search = await screen.findByLabelText("Role");
  expect(screen.getByRole("button", { name: /Continue/ })).toHaveProperty("disabled", true);
  await user.type(search, "data");
  expect(screen.queryByRole("button", { name: "Product Manager" })).toBeNull();
  await user.click(screen.getByRole("button", { name: "Data Scientist" }));
  await user.click(screen.getByRole("radio", { name: "Hard" }));
  await user.click(screen.getByRole("radio", { name: /George/ }));
  await user.click(screen.getByRole("button", { name: /Continue/ }));
  await screen.findByText("the room");
  expect(sent[0]).toMatchObject({ job_role: "Data Scientist", difficulty: "HARD", interviewer: "george", minutes: 10 });
});

it("takes a length of your own, within limits", async () => {
  const user = userEvent.setup();
  const sent = open();
  await user.type(await screen.findByLabelText("Role"), "Data Scientist");
  await user.click(screen.getByRole("radio", { name: "Custom" }));
  const minutes = screen.getByLabelText("Minutes");
  await user.clear(minutes);
  await user.type(minutes, "61");
  expect(screen.getByText("Choose a whole number from 2 to 60.")).toBeTruthy();
  expect(screen.getByRole("button", { name: /Continue/ })).toHaveProperty("disabled", true);
  await user.clear(minutes);
  await user.type(minutes, "23");
  await user.click(screen.getByRole("button", { name: /Continue/ }));
  await screen.findByText("the room");
  expect(sent[0]).toMatchObject({ minutes: 23 });
});

it("says so when the AI isn't running, before anyone sets anything up", async () => {
  open({ ready: false, model: { ok: false, detail: "Ollama isn't running." }, hearing: { ok: true, detail: "" } } as never);
  await waitFor(() => expect(screen.getByText(/Ollama isn't running/)).toBeTruthy());
});
