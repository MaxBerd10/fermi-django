// The production server proxies this route and keeps the iMentor credential private.
// Keeping the path relative also works behind a reverse proxy and on any domain.
import { FEATURES } from "@/lib/featureFlags";
import { normalizeUzbekText } from "@/lib/uzbekApostrophes";

const BASE_URL = "/imentor-api";

// iMentor answers 503 with a "paused for the holidays" page while the platform is switched off (e.g. the winter
// break). That is not a fault of this site, so the pages say so instead of a generic loading error.
export class ImentorPausedError extends Error {
  constructor() {
    super("iMentor is paused (503)");
    this.name = "ImentorPausedError";
  }
}

/** i18n key of the message a failed iMentor call should show. */
export function imentorErrorKey(error: unknown): "test.imentorPaused" | "test.loadError" {
  return error instanceof ImentorPausedError ? "test.imentorPaused" : "test.loadError";
}

export async function imentorGet<T>(path: string, params?: Record<string, string | number | boolean | undefined>): Promise<T> {
  if (!FEATURES.imentor) {
    // No iMentor API key configured for this deployment — fail immediately
    // rather than fetching a proxy route that isn't wired up. The pages that
    // call this (/test, /keyslar) already render their existing error state
    // gracefully, and Navbar.tsx only links to them once this same flag is on,
    // so this only matters for a visitor landing on the URL directly.
    throw new Error("iMentor is not available in this deployment");
  }
  const url = new URL(BASE_URL.replace(/\/$/, "") + "/" + path.replace(/^\//, ""), window.location.origin);
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined) url.searchParams.set(key, String(value));
    }
  }

  const response = await fetch(url.toString());

  if (response.status === 503) throw new ImentorPausedError();
  if (!response.ok) {
    throw new Error(`iMentor API xatosi: ${response.status}`);
  }

  // the question bank spells oʻ gʻ in several ways; show them all the same (see lib/uzbekApostrophes.ts)
  return normalizeUzbekText((await response.json()) as T);
}
