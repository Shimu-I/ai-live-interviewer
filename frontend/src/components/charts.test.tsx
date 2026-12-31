import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, it } from "vitest";
import { ActivityChart, ScoreChart, SkillRadar } from "./charts";

it("shows a day's details when it gets the focus", () => {
  render(<ActivityChart days={[{ label: "30", weekday: "Wed", count: 0, minutes: 0 }, { label: "31", weekday: "Thu", count: 2, minutes: 12 }] as never} />);
  fireEvent.focus(screen.getByRole("button", { name: /Thu 31/ }));
  expect(screen.getByRole("status").textContent).toContain("12 min");
});

it("draws one single score without breaking", () => {
  render(<MemoryRouter><ScoreChart points={[{ id: "a", score: 60, date: "30 Dec", role: "Data Scientist" }] as never} /></MemoryRouter>);
  expect(document.body.innerHTML).not.toContain("NaN");
  expect(screen.getByRole("link", { name: /Data Scientist: 60/ }).getAttribute("href")).toBe("/interviews/a/report");
});

it("names every skill and hides the latest shape until there is one", () => {
  const skills = ["communication", "role_knowledge", "problem_solving"].map((key, i) => ({ key, label: key, score: 50 + i, latest: null }));
  render(<SkillRadar skills={skills} />);
  expect(screen.getByRole("img").textContent).toContain("role_knowledge 51");
  expect(screen.queryByText("Latest")).toBeNull();
});
