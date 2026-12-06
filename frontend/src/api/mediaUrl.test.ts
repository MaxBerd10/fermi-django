import { describe, expect, it } from "vitest";
import { mediaUrl } from "./admin";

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
