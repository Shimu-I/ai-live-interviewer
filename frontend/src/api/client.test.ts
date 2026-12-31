import { afterEach, expect, it, vi } from "vitest";
import { api, readable } from "./client";

afterEach(() => vi.unstubAllGlobals());

it("turns the server's errors into sentences", () => {
  expect(readable("That email is taken.", 409)).toBe("That email is taken.");
  expect(readable([{ loc: ["body", "job_role"], msg: "too short" }], 422)).toBe("Job role: too short");
  expect(readable(undefined, 500)).toContain("went wrong");
});

it("explains when the server can't be reached", async () => {
  vi.stubGlobal("fetch", () => Promise.reject(new TypeError("failed")));
  await expect(api.me()).rejects.toThrow("Is it running?");
});
