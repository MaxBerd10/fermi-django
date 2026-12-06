import { describe, expect, it } from "vitest";
import { isBlankHtml, withoutChips } from "./translateHtml";

describe("withoutChips", () => {
  it("drops the grey 'not editable' chips (saved block, new file, new table) and keeps the text around them", () => {
    const html =
      '<p>Birinchi</p><div data-preserved-block="12" data-block-type="table" class="preserved-block">Jadval</div>' +
      '<div data-new-document="uploads/a.pdf" data-title="Nizom" class="preserved-block">Nizom</div>' +
      '<div data-new-block="eyJhIjoxfQ==" data-block-type="table" class="preserved-block">Jadval</div><p>Ikkinchi</p>';
    expect(withoutChips(html)).toBe("<p>Birinchi</p><p>Ikkinchi</p>");
  });
  it("leaves ordinary text, links and images alone", () => {
    const html = '<h2>Sarlavha</h2><p>Matn <a href="https://fermi.uz">havola</a></p><p><img src="/media/a.jpg" alt="rasm" /></p>';
    expect(withoutChips(html)).toBe(html);
  });
  it("does not care about attribute order or quote style", () => {
    expect(withoutChips("<div class='preserved-block' data-block-type='document' data-preserved-block='3'>PDF</div><p>x</p>")).toBe("<p>x</p>");
  });
});

describe("isBlankHtml", () => {
  it.each([["", true], [null, true], [undefined, true], ["<p></p>", true], ["<p>&nbsp;</p>", true], ["<p>Matn</p>", false]])(
    "%j -> %s",
    (value, expected) => expect(isBlankHtml(value as string | null | undefined)).toBe(expected),
  );
});
