import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, listCollections, uploadDocument } from "./api";
import { errorMessage, failureMessage } from "./messages";

afterEach(() => vi.unstubAllGlobals());

describe("messages", () => {
  it("explains an expired token in plain language", () => {
    expect(errorMessage(new ApiError("Invalid bearer token.", 401))).toContain(
      "Sign in again",
    );
  });

  it("explains an unreachable server", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));
    const error = await listCollections("t").catch((caught: unknown) => caught);
    expect(errorMessage(error)).toContain("can't reach the server");
  });

  it("has a fallback for unknown failure codes", () => {
    expect(failureMessage("brand_new_code")).toContain("couldn't be processed");
  });
});

describe("uploadDocument", () => {
  it("fills in the file type when the system reports none", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response("{}"));
    vi.stubGlobal("fetch", fetchMock);

    await uploadDocument("t", "c", new File(["%PDF-"], "Notes.PDF"));

    const sent = fetchMock.mock.calls[0][1].body.get("file") as File;
    expect(sent.type).toBe("application/pdf");
    expect(sent.name).toBe("Notes.PDF");
  });
});
