import { describe, expect, it, vi } from "vitest";
import { mediaUrl } from "./admin";

// admin.ts pulls in the API client, which pulls in i18n, which touches `document` (this suite runs in plain node): mediaUrl needs neither.
vi.mock("./client", () => ({ apiClient: {} }));

describe("mediaUrl", () => {
  it("serves an uploaded file from /media/", () => {
    expect(mediaUrl("uploads/2026/12/a.jpg")).toBe("/media/uploads/2026/12/a.jpg");
    expect(mediaUrl("/media/uploads/a.jpg")).toBe("/media/uploads/a.jpg");
  });
  it("leaves a picture that ships with the site alone (home projects, partners: /images/...)", () => {
    expect(mediaUrl("/images/projects/imentor.jpg")).toBe("/images/projects/imentor.jpg");
  });
  it("leaves full addresses alone and gives null for nothing", () => {
    expect(mediaUrl("https://fermi.uz/a.jpg")).toBe("https://fermi.uz/a.jpg");
    expect(mediaUrl("")).toBeNull();
  });
});
