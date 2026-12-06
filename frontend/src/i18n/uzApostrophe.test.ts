import { describe, expect, it } from "vitest";
import source from "./local/uz/common.ts?raw";

// Uzbek text uses ONE apostrophe, U+02BB (oʻ, gʻ, taʻlim). Curly quotes (U+2018 / U+2019), the modifier letter apostrophe
// (U+02BC), a backtick or an acute accent look nearly the same but are different characters: search, copy and the
// translation tools treat them as different letters. The interface strings are not run through the CMS normaliser.
const WRONG_APOSTROPHE = /[‘’ʼ`´]/u;

describe("Uzbek interface texts", () => {
  it("use the single apostrophe U+02BB everywhere", () => {
    const wrong = source
      .split("\n")
      .map((text: string, index: number) => ({ line: index + 1, text }))
      .filter(({ text }: { text: string }) => WRONG_APOSTROPHE.test(text))
      .map(({ line, text }: { line: number; text: string }) => `${line}: ${text.trim().slice(0, 90)}`);
    expect(wrong).toEqual([]);
  });
});
