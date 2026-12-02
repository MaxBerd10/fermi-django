import type { NewsArticle } from "@/types/content";
import i18n from "@/i18n";
import { normalizeUzbekApostrophes } from "@/lib/normalizeCmsText";

const API_ORIGIN = (
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/v1\/?$/, "") ||
  "https://api.fermi.uz"
).replace(/\/$/, "");

const DOCUMENT_PLACEHOLDER_IMAGE = "/images/logo.png?v=2";

/** True for the institute seal used as the picture of a post that has no photo of its own. */
export function isPlaceholderLogo(src?: string | null): boolean {
  return !!src && src.startsWith("/images/logo");
}

/**
 * Categories whose cover is one whole picture to be read (a contest poster, an infographic, a photo of a
 * flyer posted as it was taken): every part of it is content, so it is shown whole -- on the article and on its
 * card in a list alike -- instead of being cropped to fit.
 */
const WHOLE_COVER_CATEGORIES = new Set(["telegram", "tanlovlar", "tanlovlar-arxivi"]);

export function showsWholeCover(category?: { slug?: string | null } | null): boolean {
  return !!category?.slug && WHOLE_COVER_CATEGORIES.has(category.slug);
}

/** CMS menyu slug → API dagi haqiqiy kategoriya slug */
const NEWS_CATEGORY_SLUG_ALIASES: Record<string, string> = {
  "yoshlar-ittifoqi-tomonidan-otkazilgan-tadbirlar": "yoshlar-ittifoqi-tadbirlari",
};

export function normalizeNewsCategorySlug(slug: string): string {
  if (!slug) return slug;
  return NEWS_CATEGORY_SLUG_ALIASES[slug] ?? slug;
}

export function resolveNewsImageUrl(src: string): string {
  if (!src) return "";
  // Unlike real uploaded content (which lives on the API/CMS server, hence the
  // API_ORIGIN prefixing below), the document placeholder is this frontend's own
  // static asset — same file the navbar/footer already use. Leave it relative so
  // it resolves against fermi.uz itself, not the API's separate domain, whether
  // this function sees it directly or via a second getNewsArticleImage() pass
  // over an already-enriched article (enrichNewsArticle prefills img with this
  // exact path when a post has no cover — NewsCard's own useMemo then re-runs
  // getNewsArticleImage on that already-filled article, landing right back here).
  const trimmed = src.trim();
  if (trimmed === DOCUMENT_PLACEHOLDER_IMAGE) return trimmed;
  // Cached high-res Telegram media (server/telegram-media-cache.mjs) is served by this
  // frontend's own Node process, not the API/CMS server — leave it relative to fermi.uz
  // itself instead of prefixing API_ORIGIN below (which would point at api.fermi.uz,
  // where this route doesn't exist).
  if (src.trim().startsWith("/telegram-media/")) return src.trim();
  let url = src.trim().replace(/&amp;/g, "&");

  if (url.startsWith("//")) url = `https:${url}`;
  if (url.startsWith("/media/")) return url;
  if (url.startsWith("/")) url = `${API_ORIGIN}${url}`;

  url = url.replace(/^https?:\/\/(?:www\.)?fjsti\.uz/i, API_ORIGIN);
  // NOT a fermi.uz rewrite too: Django now serves /media/ same-origin under
  // fermi.uz itself (see imageProxy.ts's own ALLOWED_ORIGINS comment) -- a
  // real cover/content image URL already looks like
  // "https://fermi.uz/media/uploads/..." and is already correct as-is.
  // Rewriting it to API_ORIGIN ("/api") produced "/api/media/..." (wrong --
  // nothing is actually served there, a real 404) and, worse, wasn't
  // idempotent: enrichNewsArticle can run this function a second time over
  // an already-resolved article (see this function's own comment above on
  // NewsCard's useMemo re-running getNewsArticleImage), and re-applying the
  // "starts with /" branch above to that already-rewritten "/api/media/..."
  // value prepended API_ORIGIN again into "/api/api/media/..." -- the
  // doubled prefix actually observed breaking real news-card thumbnails.

  return url;
}

export function extractFirstImageFromHtml(html: string): string | null {
  if (!html?.trim()) return null;

  const matches = [...html.matchAll(/<img[^>]+src=["']([^"']+)["']/gi)];
  for (const match of matches) {
    const raw = match[1]?.trim();
    if (!raw || raw.startsWith("data:")) continue;
    if (/spacer|pixel|1x1|blank\.gif/i.test(raw)) continue;
    const resolved = resolveNewsImageUrl(raw);
    if (resolved) return resolved;
  }

  return null;
}

export function hasNewsImageInBody(article: NewsArticle, coverUrl: string): boolean {
  function imageKey(src: string): string {
    const resolved = resolveNewsImageUrl(src);
    try {
      const url = new URL(resolved, window.location.origin);
      return url.pathname.startsWith("/media/") ? url.pathname : url.origin + url.pathname;
    } catch {
      return resolved;
    }
  }

  const cover = imageKey(coverUrl);
  const matches = (src?: string) => Boolean(src && imageKey(src) === cover);
  const htmlMatches = (html: string) =>
    Array.from(html.matchAll(/<img\b[^>]*\ssrc\s*=\s*["']([^"']+)["']/gi)).some((match) => matches(match[1]));

  if (!article.blocks?.length) return htmlMatches(article.content);
  return article.blocks.some((block) => {
    if (block.block_type === "image") return matches(block.data.image?.file);
    if (block.block_type === "video") return matches(block.data.video?.poster?.file);
    if (block.block_type === "gallery") return block.data.items.some((item) => matches(item.image?.file));
    if (block.block_type === "raw_html") return htmlMatches(block.data.html);
    return false;
  });
}

export function getNewsArticleImage(
  article: Pick<NewsArticle, "img" | "content" | "hasDocument" | "category" | "isVideo">,
  fallbackIndex = 0,
): string {
  // Telegram never generates a video message's own preview thumbnail above ~180x320,
  // regardless of the video's actual resolution or how it's fetched (the public t.me/s/
  // page and the Bot API both cap out there — verified directly, not assumed). Stretched
  // into a news card/hero image, that reads as broken/blurry rather than "just small", so
  // video posts skip straight to the clean institute-logo placeholder instead of ever
  // showing that tiny frame. (Downloading the full video to extract a real frame isn't an
  // option either — these run 50-60MB, well past the Bot API's 20MB download cap.)
  if (article.isVideo) return DOCUMENT_PLACEHOLDER_IMAGE;

  const fromField = article.img?.trim();
  if (fromField) {
    const resolved = resolveNewsImageUrl(fromField);
    if (resolved) return resolved;
  }

  const fromContent = extractFirstImageFromHtml(article.content);
  if (fromContent) return fromContent;

  // Telegram posts with no real photo at all (document-only, or plain text), and
  // any other cover-less CMS post, fall back to the institute logo. This used to
  // be a per-index rotation through three "news-fallback-N.png" files instead --
  // but those were never actually added under public/images/ (referenced by this
  // exact filename since the fjstiWeb-main import, and no commit ever added them).
  // Every cover-less post silently rendered a blank tile: the <img> "loaded" a 200
  // (Vite's dev server SPA-falls-back to index.html for any unknown static path)
  // that obviously isn't image data, so naturalWidth stayed 0 forever. The logo
  // actually exists and renders something, instead of three assets that don't.
  void fallbackIndex;
  return DOCUMENT_PLACEHOLDER_IMAGE;
}

const isUzbekUi = () => (i18n.resolvedLanguage || i18n.language || "uz").slice(0, 2) === "uz";

export function enrichNewsArticle(article: NewsArticle, index = 0): NewsArticle {
  return {
    ...article,
    // Django-sourced title/content already passed through api/client.ts's
    // resolveLocale (a no-op re-running it here), but Telegram-sourced
    // articles are fetched straight from the Node feed and never touch that
    // chokepoint at all -- this is the one function both sources share, so
    // it's the right place to catch the same wrong-apostrophe-character
    // class of bug for Telegram content too. Safe to run over content's real
    // HTML tags (<b>, <br/>, ...): only replaces apostrophe-shaped
    // characters, never touches tag syntax or attribute quoting.
    // only for Uzbek: this also runs over a Telegram post that arrives already translated, and there the same
    // tidying turned the English apostrophe of "institute's" into the Uzbek mark ("instituteʻs")
    title: isUzbekUi() ? normalizeUzbekApostrophes(article.title) : article.title,
    content: isUzbekUi() ? normalizeUzbekApostrophes(article.content) : article.content,
    img: getNewsArticleImage(article, index),
  };
}

export function enrichNewsArticles(articles: NewsArticle[]): NewsArticle[] {
  return articles.map((article, index) => enrichNewsArticle(article, index));
}
