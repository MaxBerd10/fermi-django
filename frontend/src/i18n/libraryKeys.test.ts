import { describe, expect, it } from "vitest";
import page from "../pages/virtual-library/page.tsx?raw";
import uz from "./local/uz/common.ts?raw";
import ru from "./local/ru/common.ts?raw";
import en from "./local/en/common.ts?raw";

// Every text of the virtual library page has to exist in all three languages: a key that is missing in Russian or English
// would show the reader the key itself, and a text written straight into the page shows everybody the Uzbek.
const keysUsed = [...new Set([...page.matchAll(/(?:\bt\(|labelKey: )"(library\.[A-Za-z0-9_.]+)"/g)].map((match) => match[1]))];
const has = (source: string, key: string) => source.includes(`"${key}":`);

describe("virtual library texts", () => {
  it("the page uses translation keys for its texts", () => {
    expect(keysUsed.length).toBeGreaterThan(25);
  });

  it.each([
    ["uz", uz],
    ["ru", ru],
    ["en", en],
  ])("every key the page uses exists in %s", (_language, source) => {
    expect(keysUsed.filter((key) => !has(source, key))).toEqual([]);
  });

  it("no Uzbek text is left written straight into the production part of the page", () => {
    // the DEV-only demo catalogue (demoBooks, sampleBooks) and its note are not shown on the site
    const code = page.split("const filterFields")[1].replace(/\{demo && <p className="vl-note">[^<]*<\/p>\}/, "");
    const uzbekLooking = code.match(/>\s*[A-ZŌ][a-zʻ‘’ʼ' ]{4,}[a-zʻ‘’ʼ']\s*</g) ?? [];
    const uzbekAttributes = code.match(/(?:aria-label|placeholder)="[^"{]*[ʻ‘’ʼ' a-z]{6,}[^"]*"/g) ?? [];
    expect([...uzbekLooking, ...uzbekAttributes]).toEqual([]);
  });
});
