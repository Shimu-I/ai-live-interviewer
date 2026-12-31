import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

/** A new person, already logged in. */
export async function person(page: Page, name = "Sam") {
  const email = `${name.toLowerCase()}-${Math.random().toString(36).slice(2)}@test.io`;
  const r = await page.request.post("/api/v1/auth/signup", { data: { email, password: "long enough", full_name: name } });
  expect(r.ok()).toBeTruthy();
  return email;
}

/** A microphone that is silent until window.talk(seconds) is called. */
export async function fakeMicrophone(page: Page) {
  await page.addInitScript(() => {
    let gain: GainNode;
    navigator.mediaDevices.getUserMedia = async () => {
      const ctx = new AudioContext();
      const out = ctx.createMediaStreamDestination();
      const tone = ctx.createOscillator();
      gain = ctx.createGain();
      gain.gain.value = 0;
      tone.connect(gain).connect(out);
      tone.start();
      return out.stream;
    };
    Object.assign(window, {
      talk: async (seconds: number) => {
        gain.gain.value = 0.4;
        await new Promise((r) => setTimeout(r, seconds * 1000));
        gain.gain.value = 0;
      },
    });
  });
}

export const talk = (page: Page, seconds = 1.5) => page.evaluate((s) => (window as unknown as { talk: (s: number) => Promise<void> }).talk(s), seconds);
export const says = (page: Page, text: RegExp) => expect(page.getByRole("region", { name: "Interviewer" }).getByRole("status").first()).toHaveText(text, { timeout: 15_000 });

export async function startInterview(page: Page) {
  await page.goto("/setup?role=Data%20Scientist");
  await page.getByRole("button", { name: /Continue/ }).click();
  await page.getByRole("button", { name: "Begin the interview" }).click();
}

/** A finished interview with a report, made without the voice. */
export async function finishedInterview(page: Page) {
  await fakeMicrophone(page);
  await startInterview(page);
  await says(page, /Your turn/);
  await talk(page);
  await says(page, /is speaking/);
  await page.getByRole("button", { name: "End", exact: true }).click();
  await page.getByRole("button", { name: "End it" }).click();
  await expect(page.getByText("You explained your project clearly")).toBeVisible({ timeout: 15_000 });
}

/** No accessibility problems, and nothing wider than the screen. */
export async function isSound(page: Page) {
  await page.waitForLoadState("networkidle");
  await page.waitForTimeout(600); // entrance animations change the contrast while they run
  const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
  const where = new URL(page.url()).pathname;
  expect.soft(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(" | ")}`), where).toEqual([]);
  expect.soft(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), where).toBeLessThanOrEqual(0);
}
