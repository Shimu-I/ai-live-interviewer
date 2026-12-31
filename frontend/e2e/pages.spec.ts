import { expect, test } from "@playwright/test";
import { finishedInterview, isSound, person, talk } from "./helpers";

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

for (const look of [
  { name: "light, desktop", scheme: "light", size: { width: 1280, height: 800 } },
  { name: "dark, phone", scheme: "dark", size: { width: 390, height: 844 } },
] as const) {
  test(`every page is accessible and fits (${look.name})`, async ({ page }) => {
    test.setTimeout(90_000);
    await page.setViewportSize(look.size);
    await page.emulateMedia({ colorScheme: look.scheme, reducedMotion: "reduce" });
    for (const path of ["/", "/login", "/signup", "/nowhere"]) {
      await page.goto(path);
      await isSound(page);
    }
    await person(page);
    await page.goto("/dashboard");
    await isSound(page); // nothing in it yet
    await finishedInterview(page);
    const id = page.url().split("/").pop();
    for (const path of ["/dashboard", "/setup", "/practice", `/interviews/${id}/report`]) {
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
