import { afterEach, expect, it, vi } from "vitest";

vi.mock("@/lib/featureFlags", () => ({ FEATURES: { ai: false, telegram: false, imentor: true } }));

import { ImentorPausedError, imentorErrorKey, imentorGet } from "./imentorClient";

afterEach(() => vi.unstubAllGlobals());

function stubFetch(status: number) {
  vi.stubGlobal("window", { location: { origin: "https://fermi.uz" } });
  vi.stubGlobal("fetch", vi.fn(async () => new Response("{}", { status })));
}

it("says the platform is paused when iMentor answers 503 (winter break page)", async () => {
  stubFetch(503);
  const error = await imentorGet("/v1/external/tests/stats/").catch((e) => e);
  expect(error).toBeInstanceOf(ImentorPausedError);
  expect(imentorErrorKey(error)).toBe("test.imentorPaused");
});

it("keeps the plain load error for any other failure", async () => {
  stubFetch(500);
  const error = await imentorGet("/v1/external/tests/stats/").catch((e) => e);
  expect(error).not.toBeInstanceOf(ImentorPausedError);
  expect(imentorErrorKey(error)).toBe("test.loadError");
  expect(imentorErrorKey(new TypeError("Failed to fetch"))).toBe("test.loadError");
});
