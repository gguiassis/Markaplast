import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

let api;

beforeEach(async () => {
  vi.useFakeTimers();
  vi.stubGlobal("window", {
    localStorage: {
      getItem: () => "",
      setItem: vi.fn(),
      removeItem: vi.fn(),
    },
    dispatchEvent: vi.fn(),
  });
  vi.stubGlobal("fetch", vi.fn());
  vi.resetModules();
  ({ api } = await import("./api.js"));
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.resetModules();
});

describe("API request timeout", () => {
  it("aborts stalled requests with a clear error", async () => {
    globalThis.fetch.mockImplementation((_url, { signal }) => new Promise((_resolve, reject) => {
      signal.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")), { once: true });
    }));

    const request = api.health();
    const assertion = expect(request).rejects.toThrow("A API demorou mais de 30 segundos");

    await vi.advanceTimersByTimeAsync(30_000);
    await assertion;
  });
});
