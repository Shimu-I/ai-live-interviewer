import { expect, test } from "@playwright/test";
import { fakeMicrophone, person, says, startInterview, talk } from "./helpers";

test("from signing up to a report, by voice", async ({ page }) => {
  const problems: string[] = [];
  page.on("pageerror", (e) => problems.push(String(e)));
  page.on("console", (m) => m.type() === "error" && problems.push(m.text()));
  await fakeMicrophone(page);

  await page.goto("/");
  await page.getByRole("link", { name: /Start an interview/ }).first().click();
  await page.getByLabel("What should we call you?").fill("Sam");
  await page.getByLabel("Email").fill(`sam-${Date.now()}@test.io`);
  await page.getByLabel("Password").fill("long enough");
  await page.getByRole("button", { name: "Create account" }).click();

  await expect(page.getByRole("button", { name: "Data Scientist" })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: /Continue/ }).click();
  await page.getByRole("button", { name: "Test my microphone" }).click();
  await expect(page.getByText("The bars should move")).toBeVisible();
  await page.getByRole("button", { name: "Begin the interview" }).click();

  const transcript = page.getByRole("region", { name: "Transcript" });
  await says(page, /Maya is speaking/);
  await says(page, /Your turn/);
  await expect(transcript).toContainText("What are you working on at the moment?");
  await talk(page);
  await expect(transcript).toContainText("predicts which customers are about to leave");
  await expect(transcript).toContainText("How did you check that it worked?", { timeout: 15_000 });
  await says(page, /Your turn/);

  await page.getByRole("button", { name: "End", exact: true }).click();
  await page.getByRole("button", { name: "End it" }).click();
  await expect(page.getByText("You explained your project clearly")).toBeVisible({ timeout: 15_000 });
  await expect(page.getByRole("heading", { name: "Acceptable" })).toBeVisible();

  await page.getByRole("link", { name: "Dashboard" }).first().click();
  await expect(page.getByRole("heading", { name: "Welcome back, Sam" })).toBeVisible();
  await expect(page.getByRole("link", { name: /68 Data Scientist/ })).toBeVisible();
  expect(problems).toEqual([]);
});

test("pausing, typing and coming back after a reload", async ({ page }) => {
  await person(page);
  await fakeMicrophone(page);
  await startInterview(page);
  await says(page, /Your turn/);

  await page.getByRole("button", { name: "Pause" }).click();
  await says(page, /Paused/);
  const clock = page.getByRole("timer");
  await page.waitForTimeout(400);
  const stopped = await clock.textContent();
  await page.waitForTimeout(1500);
  expect(await clock.textContent()).toBe(stopped);
  await page.getByRole("button", { name: "Resume" }).click();
  await says(page, /Your turn/);

  await page.keyboard.press("p");
  await says(page, /Paused/);
  await page.keyboard.press("p");
  await says(page, /Your turn/);
  await page.getByRole("button", { name: "Say again" }).click();
  await expect(page.getByRole("region", { name: "Transcript" }).getByText(/What are you working on at the moment/)).toHaveCount(2, { timeout: 15_000 });
  await says(page, /Your turn/);

  await page.getByRole("button", { name: "Type" }).click();
  await page.getByLabel("Your answer").fill("We checked it every week with the support team.");
  await page.keyboard.press("Enter");
  const transcript = page.getByRole("region", { name: "Transcript" });
  await expect(transcript).toContainText("What would you change next time?", { timeout: 15_000 });
  await says(page, /Your turn/);

  page.on("dialog", (d) => d.accept());
  await page.reload();
  await expect(page.getByRole("heading", { name: "Maya is waiting for you" })).toBeVisible();
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(transcript).toContainText("We checked it every week with the support team.");
  await says(page, /Your turn|speaking/);
});

test("a dropped connection comes back by itself", async ({ page }) => {
  await person(page);
  await fakeMicrophone(page);
  let drop = () => {};
  await page.routeWebSocket(/\/ws\/interviews/, (ws) => {
    ws.connectToServer();
    drop = () => void ws.close({ code: 1011 });
  });
  await startInterview(page);
  await says(page, /Your turn/);
  drop();
  await says(page, /Reconnecting/);
  await says(page, /Your turn|speaking/);
  await talk(page);
  await expect(page.getByRole("region", { name: "Transcript" })).toContainText("predicts which customers", { timeout: 15_000 });
});

test("a blocked microphone is explained, and typing still works", async ({ page }) => {
  await person(page);
  await page.addInitScript(() => {
    navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException("denied", "NotAllowedError"));
  });
  await startInterview(page);
  await expect(page.getByRole("alert")).toContainText("blocking your microphone");
  await page.getByRole("button", { name: /let me type/ }).click();
  await says(page, /Your turn/);
  await expect(page.getByLabel("Your answer")).toBeVisible();
});
