import { describe, it, expect, vi, afterEach } from "vitest";
import { cn } from "../lib/utils";

vi.mock("../lib/firebase", () => ({
  auth: { currentUser: null },
}));

describe("DocuForageAI frontend utilities", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("cn merges and deduplicates Tailwind classes", () => {
    expect(cn("px-2 py-1", "px-4")).toBe("py-1 px-4");
    expect(cn("text-sm", false && "hidden", "font-medium")).toBe("text-sm font-medium");
  });

  it("getApiBaseUrl strips trailing slash from VITE_API_BASE_URL", async () => {
    vi.stubEnv("VITE_API_BASE_URL", "https://api.example.com/");
    const { getApiBaseUrl } = await import("../lib/api");
    expect(getApiBaseUrl()).toBe("https://api.example.com");
  });

  it("getApiBaseUrl falls back to http://localhost:8000 on Vite dev port", async () => {
    vi.stubEnv("VITE_API_BASE_URL", "");
    const { getApiBaseUrl } = await import("../lib/api");
    expect(getApiBaseUrl()).toBe("http://localhost:8000");
  });
});
