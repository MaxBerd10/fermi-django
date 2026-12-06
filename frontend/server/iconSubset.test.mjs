import { readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { describe, expect, it } from "vitest";

// The site loads a SUBSET of the Remix Icon font (only the icons it uses). An icon class that is used in the code but missing from the
// subset draws NOTHING: a button that looks empty (the editor's Jadval / Video buttons were like that). Adding an icon means rebuilding
// public/vendor/remixicon/remixicon-used.{css,ttf} from the full font (remixicon.woff2 / remixicon.min.css in the same folder).
const root = resolve(import.meta.dirname, "..");
const css = readFileSync(join(root, "public/vendor/remixicon/remixicon-used.css"), "utf8");
const have = new Set([...css.matchAll(/\.(ri-[a-z0-9-]+):before/g)].map((match) => match[1]));

function sourceFiles(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) return sourceFiles(path);
    return /\.(ts|tsx)$/.test(entry.name) && !/\.test\./.test(entry.name) ? [path] : [];
  });
}

describe("icon subset", () => {
  it("has icons at all", () => {
    expect(have.size).toBeGreaterThan(100);
  });

  it("contains every icon class the code uses", () => {
    const used = new Map();
    for (const file of sourceFiles(join(root, "src"))) {
      for (const match of readFileSync(file, "utf8").matchAll(/\bri-[a-z0-9]+(?:-[a-z0-9]+)*/g)) {
        if (!used.has(match[0])) used.set(match[0], file.replace(root + "/", ""));
      }
    }
    // ri-loader-4-line is a CSS-only spinner class that the code builds with a trailing word (ri-loader-4-line animate-spin)
    const missing = [...used].filter(([name]) => !have.has(name) && name !== "ri-loader-4-line").map(([name, file]) => `${name} (${file})`);
    expect(missing).toEqual([]);
  });
});
