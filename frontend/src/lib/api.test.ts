import { afterEach, describe, expect, it, vi } from "vitest";

import { getApiBaseUrl, queryDocuments } from "./api";

afterEach(() => vi.unstubAllGlobals());

describe("getApiBaseUrl", () => {
  it("uses the local API default when no URL is configured", () => {
    expect(getApiBaseUrl("")).toBe("http://localhost:8000");
  });

  it("removes trailing slashes from the configured URL", () => {
    expect(getApiBaseUrl("https://api.example.test///")).toBe(
      "https://api.example.test",
    );
  });

  it("adds HTTPS to Render's hostname-only service reference", () => {
    expect(getApiBaseUrl("ragbridge-api.onrender.com")).toBe(
      "https://ragbridge-api.onrender.com",
    );
  });
});

describe("queryDocuments", () => {
  it("sends the host token and only the requested scoped query", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          answer: "A grounded answer.",
          status: "answered",
          citations: [],
          request_id: "request-1",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    await queryDocuments("host-token", "What is the topic?", ["collection-1"]);

    expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/api/v1/query",
      expect.objectContaining({
        method: "POST",
        headers: {
          Authorization: "Bearer host-token",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: "What is the topic?",
          collection_ids: ["collection-1"],
        }),
      }),
    );
  });
});
