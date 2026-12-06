import i18n from "../i18n";
import type { ApiMeta } from "../types/api";
import { ApiError } from "../types/api";
import { normalizeUzbekApostrophes } from "../lib/normalizeCmsText";
import { isDatedList } from "../lib/layoutBlocks";

const BASE_URL = import.meta.env.VITE_API_BASE_URL as string;

const ACCESS_TOKEN_KEY = "fjsti_access_token";
const REFRESH_TOKEN_KEY = "fjsti_refresh_token";

// Tokens live in localStorage so a session survives a reload, but some browsers (iPhone Safari in
// Private mode, "block all cookies/site data") throw or silently drop writes. A copy kept in memory
// means sign-in still works for the open tab instead of the panel bouncing back to the login page.
const memoryTokens: Record<string, string | null> = {};

function readToken(key: string): string | null {
  try {
    return localStorage.getItem(key) ?? memoryTokens[key] ?? null;
  } catch {
    return memoryTokens[key] ?? null;
  }
}

function writeToken(key: string, value: string | null) {
  memoryTokens[key] = value;
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    /* storage unavailable -- the in-memory copy above is what keeps the session alive */
  }
}

export function getAccessToken() {
  return readToken(ACCESS_TOKEN_KEY);
}

export function getRefreshToken() {
  return readToken(REFRESH_TOKEN_KEY);
}

export function setTokens(accessToken: string, refreshToken: string) {
  writeToken(ACCESS_TOKEN_KEY, accessToken);
  writeToken(REFRESH_TOKEN_KEY, refreshToken);
}

export function clearTokens() {
  writeToken(ACCESS_TOKEN_KEY, null);
  writeToken(REFRESH_TOKEN_KEY, null);
}

export interface ApiResult<T> {
  data: T;
  meta?: ApiMeta;
}

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "DELETE";
  params?: Record<string, string | number | undefined | null>;
  body?: unknown;
  formData?: FormData;
  auth?: boolean;
  /** Skip resolveLocale. Defaults to true for every admin/* endpoint (see request()). */
  raw?: boolean;
  /** internal: prevents infinite refresh-retry loops */
  _isRetry?: boolean;
}

function activeLang(): "uz" | "ru" | "en" {
  const lang = (i18n.resolvedLanguage || i18n.language || "uz").slice(0, 2);
  return lang === "ru" || lang === "en" ? lang : "uz";
}

function buildUrl(path: string, params?: RequestOptions["params"]) {
  const url = new URL(BASE_URL.replace(/\/$/, "") + "/" + path.replace(/^\//, ""), window.location.origin);
  // Django ignores this (locale is resolved client-side, see resolveLocale
  // below), but harmless to keep sending — avoids touching every call site
  // that doesn't otherwise pass a `lang` param, and costs nothing server-side.
  url.searchParams.set("lang", activeLang());
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null) {
        url.searchParams.set(key, String(value));
      }
    }
  }
  return url.toString();
}

/**
 * Our Django API returns every translated field as {uz, ru, en} rather than
 * resolving a locale server-side (the old Yii2 backend this client was built
 * against did the resolution itself, keyed off the `?lang=` param). This walks
 * a parsed response body and collapses any object whose keys are *exactly*
 * {uz, ru, en} down to the active language's value (falling back to uz if
 * that particular field is still missing a translation), recursing through
 * arrays and nested objects along the way. Applied once here, so every page
 * component downstream still just sees a plain string/array/whatever it
 * always expected — no `field[lang]` indexing scattered across ~40 call sites.
 *
 * This also flattens ContentBlock.data (itself {uz:{...}, ru:{...}, en:{...}})
 * in the same pass, so BlockRenderer can read block.data.text directly.
 */
const LOCALE_KEYS = ["uz", "ru", "en"] as const;

// Uzbek Latin's oʻ/gʻ digraphs need exactly one apostrophe-shaped character
// (U+02BB, the modifier letter turned comma) -- but content arrives typed by
// many different hands and tools (legacy import, admin panel, one-off
// scripts) each reaching for whatever their keyboard/editor auto-corrected a
// straight `'` into instead: a curly opening quote (looks visibly
// "backwards"), a curly closing quote, a stray backtick, .... Fixing each
// occurrence as it's found is exactly the whack-a-mole this was -- the only
// fix that actually closes it off is normalizing every uz string through this
// one chokepoint every piece of text on the site already passes through, so
// it can't matter which character any future source happens to type. Scoped
// to lang === "uz" only: unlike Uzbek, English/Russian genuinely use '/’ for
// real apostrophes and contractions ("institute's"), which this must not touch.
// Deliberately excludes the plain straight apostrophe (U+0027): this walks
// every string in a uz-resolved response, including non-prose ones (a
// raw_html block's own markup can legitimately use it as an HTML attribute
// quote character) -- only the unambiguous "smart quote" variants are
// included, which a real attribute/URL/slug would never contain and only
// ever reach here via some editor's autocorrect mangling an intended ʻ.
// normalizeUzbekApostrophes itself lives in lib/normalizeCmsText.ts, shared
// with enrichNewsArticle (newsImages.ts) -- Telegram-sourced news content
// bypasses this resolveLocale chokepoint entirely (it's fetched straight
// from the Node feed, never through Django's API), so it needs this same
// fix applied at that separate, later chokepoint instead.

// Legacy report quotes have an attribution after a closing quotation mark.
const attributedQuote = /(?:«[^»]+»|“[^”]+”|"[^"]+")[.!?]?\s+[—–]\s+\S/u;

export function resolveLocale<T>(value: unknown, lang: "uz" | "ru" | "en"): T {
  if (Array.isArray(value)) {
    return value.map((item) => resolveLocale(item, lang)) as T;
  }
  if (value && typeof value === "object") {
    const obj = value as Record<string, unknown>;
    const keys = Object.keys(obj);
    if (keys.length > 0 && keys.every((k) => (LOCALE_KEYS as readonly string[]).includes(k))) {
      return resolveLocale(obj[lang] ?? obj.uz, lang) as T;
    }
    const out: Record<string, unknown> = {};
    for (const key of keys) out[key] = resolveLocale(obj[key], lang);
    if (obj.block_type === "paragraph") {
      const translations = obj.data as { uz?: { text?: string; quote?: boolean } } | undefined;
      const source = translations?.uz;
      if (typeof source?.text === "string" && out.data && typeof out.data === "object") {
        out.data = { ...out.data, quote: source.quote ?? attributedQuote.test(source.text) };
      }
    }
    if (obj.block_type === "heading") {
      const source = (obj.data as { uz?: { panel?: boolean } } | undefined)?.uz;
      if (out.data && typeof out.data === "object") out.data = { ...out.data, panel: source?.panel === true };
    }
    if (obj.block_type === "list") {
      const source = (obj.data as { uz?: { items?: unknown } } | undefined)?.uz;
      if (Array.isArray(source?.items) && source.items.every((item) => typeof item === "string") && out.data && typeof out.data === "object") {
        out.data = { ...out.data, dated: isDatedList(source.items as string[]) };
      }
    }
    return out as T;
  }
  if (typeof value === "string" && lang === "uz") {
    return normalizeUzbekApostrophes(value) as T;
  }
  return value as T;
}

// Several homepage sections (Hero, Faculties, FacultiesNews, ContactMap...) each
// call getSettings()/listFaculty()/listDepartments() independently on mount —
// with no shared cache, that's several identical GET requests fired at the same
// instant, all competing for the same slow backend connection. This collapses
// concurrent identical GETs into one shared in-flight request (mirrors the same
// fix already applied server-side for iMentor in production-server.mjs).
// Deliberately no TTL/staleness cache beyond that — once a request settles, the
// next call always fetches fresh.
const inFlightGets = new Map<string, Promise<unknown>>();

/**
 * Reads a fetch Response shaped like Django REST Framework's actual output —
 * a plain JSON object for detail endpoints, or {count, next, previous, results}
 * for list endpoints (DRF's PageNumberPagination) — rather than the old Yii2
 * backend's {success, data, meta} / {success:false, error:{code,message}}
 * envelope. Errors come back as DRF's defaults too: {"detail": "..."} for
 * 401/403/404, or a {field: ["msg", ...]} dict for 400 validation errors.
 */
async function readDrfResponse<T>(
  response: Response, path: string, raw: boolean, lang: "uz" | "ru" | "en",
): Promise<ApiResult<T>> {
  let body: unknown = null;
  try {
    body = await response.json();
  } catch {
    // No JSON body (e.g. a 204, or a proxy/network failure that isn't DRF at all)
  }

  if (!response.ok) {
    const errorBody = (body ?? {}) as Record<string, unknown>;
    const detail = errorBody.detail;
    const firstFieldMessage = Object.values(errorBody)
      .flat()
      .find((v): v is string => typeof v === "string");
    // The reverse proxy answers 413 with an HTML page, never JSON, so there is no message to show.
    const message =
      response.status === 413
        ? i18n.t("common.requestTooLarge")
        : typeof detail === "string"
          ? detail
          : firstFieldMessage ?? `Request to ${path} failed (${response.status})`;
    const fields = typeof detail === "string" ? undefined : (errorBody as Record<string, string[]>);
    throw new ApiError(message, String(response.status), response.status, fields);
  }

  const resolved = raw ? body : resolveLocale<unknown>(body, lang);

  if (
    resolved &&
    typeof resolved === "object" &&
    "results" in (resolved as Record<string, unknown>) &&
    "count" in (resolved as Record<string, unknown>)
  ) {
    const page = resolved as { results: T; count: number; next: string | null; previous: string | null };
    return { data: page.results, meta: { total: page.count, next: page.next, previous: page.previous } };
  }

  return { data: resolved as T };
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<ApiResult<T>> {
  const url = buildUrl(path, options.params);
  const requestedLang = options.params?.lang;
  const lang = requestedLang === "uz" || requestedLang === "ru" || requestedLang === "en" ? requestedLang : activeLang();
  const method = options.method || "GET";
  const dedupeKey = method === "GET" ? JSON.stringify([url, options.auth, options.raw]) : null;

  if (dedupeKey) {
    const pending = inFlightGets.get(dedupeKey);
    if (pending) return pending as Promise<ApiResult<T>>;
  }

  const doRequest = async (): Promise<ApiResult<T>> => {
    const headers: Record<string, string> = {};
    let body: BodyInit | undefined;

    if (options.formData) {
      body = options.formData;
    } else if (options.body !== undefined) {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(options.body);
    }

    // Only requests that explicitly opt in (admin.ts, auth/me, auth/logout, ...) send
    // the stored token -- attaching it unconditionally to every request, including
    // public ones nothing here needs auth for, meant a stale/expired admin-session
    // token in localStorage broke every public page for that browser: Django's JWT
    // authentication rejects a bad token with 401 before permission_classes (even
    // AllowAny) ever runs, so "Given token not valid for any token type" started
    // showing up site-wide instead of just failing the one admin call that needed it.
    if (options.auth) {
      const token = getAccessToken();
      if (token) {
        headers["Authorization"] = `Bearer ${token}`;
      }
    }

    const response = await fetch(url, { method, headers, body });

    try {
      // Admin endpoints return raw per-language columns (title_uz/title_ru/
      // title_en, ...) that an edit form writes straight back. resolveLocale's
      // Uzbek apostrophe normalization would otherwise rewrite the Russian and
      // English text too ("Let's" -> "Letʻs") and save that on the next submit.
      const raw = options.raw ?? path.startsWith("admin/");
      return await readDrfResponse<T>(response, path, raw, lang);
    } catch (err) {
      if (
        err instanceof ApiError &&
        err.status === 401 &&
        options.auth &&
        !options._isRetry
      ) {
        const refreshed = await tryRefresh();
        if (refreshed) {
          return request<T>(path, { ...options, _isRetry: true });
        }
        clearTokens();
        // The session is really gone: tell the admin shell so it can send the editor to the
        // login page instead of leaving them on a form whose every save now fails.
        window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT));
      }
      throw err;
    }
  };

  const resultPromise = doRequest();
  if (dedupeKey) {
    inFlightGets.set(dedupeKey, resultPromise);
    // `.finally()` returns its OWN derived promise, which nothing here awaits
    // or attaches a `.catch()` to — when `resultPromise` rejects (any failed
    // GET, e.g. a 404), that derived promise becomes a second, completely
    // unhandled rejection, regardless of whether the real caller (below)
    // properly catches `resultPromise` itself. The `.catch(() => {})` only
    // silences that internal bookkeeping chain; the actual `resultPromise`
    // returned to callers is untouched and still rejects normally for them.
    resultPromise
      .finally(() => {
        if (inFlightGets.get(dedupeKey) === resultPromise) inFlightGets.delete(dedupeKey);
      })
      .catch(() => {});
  }
  return resultPromise;
}

// One refresh at a time. The admin pages fire several authenticated requests at once
// (list + categories + media ...), so when the 15-minute access token lapses they all
// get a 401 together and each used to start its own refresh with the same refresh
// token. The server rotates and blacklists a refresh token the moment it is used, so
// the losers of that race were rejected and then ran clearTokens() -- wiping the fresh
// tokens the winner had just stored and logging the editor out mid-form.
let refreshInFlight: Promise<boolean> | null = null;

export const AUTH_EXPIRED_EVENT = "auth:expired";

function tryRefresh(): Promise<boolean> {
  if (!refreshInFlight) {
    const refreshToken = getRefreshToken();
    refreshInFlight = (async () => {
      if (!refreshToken) return false;
      try {
        const res = await request<{ accessToken: string; refreshToken: string }>("auth/refresh", {
          method: "POST",
          body: { refreshToken },
        });
        setTokens(res.data.accessToken, res.data.refreshToken);
        return true;
      } catch {
        // Another tab (or an earlier call) may already have rotated the token: if the stored
        // refresh token changed while this attempt was in flight, the session is still good.
        return getRefreshToken() !== refreshToken && Boolean(getRefreshToken());
      }
    })().finally(() => {
      refreshInFlight = null;
    });
  }
  return refreshInFlight;
}

export const apiClient = {
  get: <T>(path: string, params?: RequestOptions["params"], auth = false, raw?: boolean) =>
    request<T>(path, { method: "GET", params, auth, raw }),
  post: <T>(path: string, body?: unknown, auth = false) =>
    request<T>(path, { method: "POST", body, auth }),
  put: <T>(path: string, body?: unknown, auth = false) =>
    request<T>(path, { method: "PUT", body, auth }),
  del: <T>(path: string, auth = false) =>
    request<T>(path, { method: "DELETE", auth }),
  postForm: <T>(path: string, formData: FormData, auth = false) =>
    request<T>(path, { method: "POST", formData, auth }),
};
