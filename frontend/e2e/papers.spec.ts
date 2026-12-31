import { expect, test } from "@playwright/test";
import { finishedInterview, person } from "./helpers";

const RESUME = "Nadia Rahman\nBuilt a churn model with gradient boosting\nMade a weekly sales dashboard for managers\nThesis about forecasting electricity demand";
const JOB = "Forecast electricity demand for many households\nDesign and read experiments with the product team";

test("a resume and a job ad become topics of the interview", async ({ page }) => {
  await person(page);
  await page.goto("/setup?role=Data%20Scientist");
  await page.getByLabel("File with your resume").setInputFiles({ name: "resume.txt", mimeType: "text/plain", buffer: Buffer.from(RESUME) });
  await expect(page.getByLabel("Your resume", { exact: true })).toHaveValue(/churn model/);
  await page.getByLabel("Job description", { exact: true }).fill(JOB);
  await expect(page.getByRole("list", { name: "From your resume" }).getByRole("listitem")).toHaveCount(3);
  await expect(page.getByRole("list", { name: "From the job description" }).getByRole("listitem")).toHaveCount(2);

  await page.getByRole("button", { name: "Leave out made a weekly sales" }).click();
  await expect(page.getByText("4 topics of your own")).toBeVisible();
  const made = page.waitForResponse((r) => r.url().endsWith("/api/v1/interviews") && r.request().method() === "POST");
  await page.getByRole("button", { name: /Continue/ }).click();
  const { topics } = await (await made).json();
  expect(topics.slice(1, 3)).toEqual(["forecast electricity demand for", "built a churn model"]);
  expect(topics).not.toContain("made a weekly sales");
});

test("a file that can't be read is explained", async ({ page }) => {
  await person(page);
  await page.goto("/setup");
  await page.getByLabel("File with job description").setInputFiles({ name: "photo.png", mimeType: "image/png", buffer: Buffer.from([0x89, 0x50, 0, 0, 0]) });
  await expect(page.getByRole("alert")).toContainText("Only PDF, Word (.docx) and text files");
});

test("the report shows how to approach each question, and so does practice", async ({ page }) => {
  await person(page);
  await finishedInterview(page);
  const plan = page.getByRole("region", { name: "How to approach it" }).first();
  await expect(plan.getByText("Tell it as a short story")).toBeVisible();
  await expect(plan.getByRole("heading", { level: 5 })).toHaveCount(4);
  await expect(plan.getByText("gradient boosting")).toBeVisible({ timeout: 15_000 });
  await page.getByRole("link", { name: "Practise the weak ones" }).click();
  await page.getByRole("link", { name: /How did you check that it worked/ }).click();
  await expect(page.getByRole("region", { name: "How to approach it" }).getByText("gradient boosting")).toBeVisible();
});
