import { expect, test } from "@playwright/test";
import { fakeMicrophone, finishedInterview, isSound, person, says, talk } from "./helpers";

test("practising a weak answer out loud", async ({ page }) => {
  await person(page);
  await finishedInterview(page);
  await page.getByRole("link", { name: "Practise the weak ones" }).click();
  await page.getByRole("link", { name: /How did you check that it worked/ }).click();
  await expect(page.getByText("Say how you measured it.")).toBeVisible();
  await page.getByRole("button", { name: "Answer out loud" }).click();
  await page.getByRole("button", { name: "I'm done" }).waitFor();
  await talk(page, 1);
  await page.getByRole("button", { name: "I'm done" }).click();
  await expect(page.getByLabel("Your answer")).toHaveValue(/predicts which customers/);
  await page.getByRole("button", { name: "Get feedback" }).click();
  await expect(page.getByRole("heading", { name: "Up from 52" })).toBeVisible();
  await expect(page.getByRole("button", { name: /Done 1/ })).toBeVisible();
});

test("a report can be bookmarked from, printed and deleted", async ({ page }) => {
  await person(page);
  await finishedInterview(page);
  const id = page.url().split("/").pop();
  await page.goto(`/interviews/${id}/report`);
  await page.getByRole("button", { name: "Bookmark: What are you working on at the moment?" }).click();
  await expect(page.getByRole("button", { name: "Bookmark: What are you working on at the moment?" })).toHaveAttribute("aria-pressed", "true");
  const pdf = await page.pdf({ format: "A4" });
  expect(pdf.length).toBeGreaterThan(10_000);
  await page.getByRole("button", { name: "Delete" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Delete" }).click();
  await expect(page).toHaveURL(/dashboard/);
  expect((await page.request.get(`/api/v1/interviews/${id}`)).status()).toBe(404);
});

test("pages that need a login remember where you were going", async ({ page }) => {
  const email = await person(page, "Kim");
  await page.request.post("/api/v1/auth/logout");
  await page.goto("/setup?role=RAG%20Engineer");
  await expect(page.getByRole("heading", { name: "Log in" })).toBeVisible();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password").fill("wrong password");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("alert")).toContainText("don't match");
  await page.getByLabel("Password").fill("long enough");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.getByRole("button", { name: "RAG Engineer" })).toHaveAttribute("aria-pressed", "true");
});

test("anyone can prepare, and the ticks are kept", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: /^RAG Engineer/ }).click();
  await expect(page.getByRole("heading", { name: "RAG Engineer" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "How do you choose the right chunk size?" })).toBeVisible();
  await expect(page.getByRole("link", { name: "InterviewBit, RAG interviews" }).first()).toHaveAttribute("href", /interviewbit/);
  await page.getByRole("button", { name: "Think of your answer, then look" }).click();
  await expect(page.getByRole("region", { name: "Question" }).getByText("Test with real questions")).toBeVisible();
  await page.getByRole("button", { name: "I'm ready for this" }).click();
  await expect(page.getByText("1 of 8 ready")).toBeVisible();
  await page.reload();
  await expect(page.getByText("1 of 8 ready")).toBeVisible();
  await page.getByRole("button", { name: "Next question" }).click();
  await expect(page.getByRole("heading", { name: "How do you choose an embedding model?" })).toBeVisible();
  await page.getByRole("button", { name: "Your stories" }).click();
  await expect(page.getByRole("heading", { name: /conflict and how you resolved it/ })).toBeVisible();
});

test("a question can be taken from preparing to practising", async ({ page }) => {
  await person(page);
  await page.goto("/prepare/data-scientist");
  await page.getByRole("button", { name: "Say it out loud" }).click();
  await expect(page).toHaveURL(/practice\/.+/);
  await expect(page.getByRole("heading", { name: "How do you work out how large a sample you need?" })).toBeVisible();
});

test("the menu is there on every page, also during an interview", async ({ page }) => {
  await person(page);
  await fakeMicrophone(page);
  const menu = page.getByRole("navigation", { name: "Main" });
  for (const path of ["/", "/dashboard", "/prepare"]) {
    await page.goto(path);
    await expect(menu.getByRole("link", { name: "Dashboard" }).first()).toBeVisible();
  }
  await page.goto("/setup?role=Data%20Scientist");
  await page.getByText("Custom", { exact: true }).click();
  await page.getByLabel("Minutes").fill("7");
  await page.getByRole("button", { name: /Continue/ }).click();
  await expect(page.getByText("Data Scientist, 7 minutes")).toBeVisible();
  await expect(menu.getByRole("link", { name: "Dashboard" })).toBeVisible();
  await page.getByRole("button", { name: "Begin the interview" }).click();
  await says(page, /Your turn/);
  await menu.getByRole("button", { name: "Dashboard" }).click();
  await expect(page.getByRole("heading", { name: "Leave the interview?" })).toBeVisible();
  await page.getByRole("button", { name: "Cancel" }).click();
  await says(page, /Your turn/);
  await menu.getByRole("button", { name: "Dashboard" }).click();
  await page.getByRole("button", { name: "Leave", exact: true }).click();
  await expect(page).toHaveURL(/dashboard/);
  await expect(page.getByRole("link", { name: /Continue/ }).first()).toBeVisible();
});

for (const look of [
  { name: "light, desktop", scheme: "light", size: { width: 1280, height: 800 } },
  { name: "dark, phone", scheme: "dark", size: { width: 390, height: 844 } },
] as const) {
  test(`every page is accessible and fits (${look.name})`, async ({ page }) => {
    test.setTimeout(90_000);
    await page.setViewportSize(look.size);
    await page.emulateMedia({ colorScheme: look.scheme, reducedMotion: "reduce" });
    for (const path of ["/", "/login", "/signup", "/nowhere", "/prepare", "/prepare/data-scientist"]) {
      await page.goto(path);
      await isSound(page);
    }
    await person(page);
    await page.goto("/dashboard");
    await isSound(page); // nothing in it yet
    await finishedInterview(page);
    const id = page.url().split("/").pop();
    for (const path of ["/dashboard", "/setup", "/practice", "/", "/prepare", "/prepare/data-scientist", `/interviews/${id}/report`]) {
      await page.goto(path);
      await isSound(page);
    }
    await page.goto("/setup?role=Data%20Scientist");
    await page.getByRole("button", { name: /Continue/ }).click();
    await expect(page.getByRole("button", { name: "Begin the interview" })).toBeEnabled();
    await isSound(page);
    await page.getByRole("button", { name: "Begin the interview" }).click();
    await expect(page.getByText("Your turn, just talk")).toBeVisible({ timeout: 15_000 });
    await isSound(page);
  });
}
