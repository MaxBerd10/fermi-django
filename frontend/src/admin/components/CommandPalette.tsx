import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { searchAdminContent, type AdminSearchNews, type AdminSearchPage } from "@/api/admin";
import { formatDateTime } from "../format";
import { ALL_NAV_ITEMS, QUICK_ACTIONS } from "../nav";

interface Props {
  open: boolean;
  onClose: () => void;
}

interface Entry {
  key: string;
  group: "news" | "pages" | "sections";
  label: string;
  hint?: string;
  icon: string;
  to: string;
}

const GROUP_TITLES = { news: "Yangiliklar", pages: "Sahifalar", sections: "Bo'limlar" } as const;

function newsEntry(item: AdminSearchNews): Entry {
  const parts = [item.date ? formatDateTime(item.date) : "", item.category_name ?? "", item.status === 0 ? "Qoralama" : ""].filter(Boolean);
  return { key: `news-${item.id}`, group: "news", label: item.title, hint: parts.join(" · "), icon: "ri-newspaper-line", to: `/admin/news/${item.id}` };
}

function pageEntry(item: AdminSearchPage): Entry {
  return { key: `page-${item.id}`, group: "pages", label: item.title, hint: item.slug, icon: "ri-file-text-line", to: `/admin/pages/${item.id}` };
}

/**
 * The quick search: type a few letters of a news title ("innomix"), a page name or a section ("rasm", "fakultet"), press Enter.
 * It used to find only the panel's own sections, so finding one news post meant opening the list and searching a second time.
 */
export default function CommandPalette({ open, onClose }: Props) {
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const [content, setContent] = useState<{ query: string; news: AdminSearchNews[]; pages: AdminSearchPage[] }>({ query: "", news: [], pages: [] });
  const [failed, setFailed] = useState(false);
  const trimmed = query.trim();
  const searching = trimmed.length >= 2 && content.query !== trimmed && !failed;

  useEffect(() => {
    if (!open || trimmed.length < 2) return;
    let current = true;
    setFailed(false);
    const timer = window.setTimeout(() => {
      searchAdminContent(trimmed)
        .then((found) => { if (current) setContent({ query: trimmed, ...found }); })
        .catch(() => { if (current) setFailed(true); });
    }, 250);
    return () => { current = false; window.clearTimeout(timer); };
  }, [open, trimmed]);

  const entries = useMemo<Entry[]>(() => {
    const q = trimmed.toLowerCase();
    const sections: Entry[] = [...QUICK_ACTIONS, ...ALL_NAV_ITEMS]
      .filter((item) => !q || `${item.label} ${item.keywords ?? ""}`.toLowerCase().includes(q))
      .slice(0, q ? 20 : 10)
      .map((item) => ({ key: `nav-${item.to}-${item.label}`, group: "sections" as const, label: item.label, icon: item.icon, to: item.to }));
    const found = content.query === trimmed ? [...content.news.map(newsEntry), ...content.pages.map(pageEntry)] : [];
    return [...found, ...sections];
  }, [trimmed, content]);

  useEffect(() => {
    if (!open) return;
    setQuery("");
    setActive(0);
    const t = window.setTimeout(() => inputRef.current?.focus(), 20);
    return () => window.clearTimeout(t);
  }, [open]);

  useEffect(() => setActive(0), [query]);

  if (!open) return null;

  function go(entry: Entry | undefined) {
    if (!entry) return;
    onClose();
    navigate(entry.to);
  }

  function onKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Escape") {
      e.preventDefault();
      onClose();
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      setActive((i) => Math.min(i + 1, entries.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((i) => Math.max(i - 1, 0));
    } else if (e.key === "Enter") {
      e.preventDefault();
      go(entries[active]);
    }
  }

  return (
    <div className="fixed inset-0 z-[60] flex items-start justify-center bg-primary-950/50 px-4 pt-[12vh]" onMouseDown={onClose}>
      <div
        role="dialog"
        aria-label="Qidirish"
        className="w-full max-w-xl overflow-hidden rounded-xl border border-background-200 bg-background-50 shadow-2xl"
        onMouseDown={(e) => e.stopPropagation()}
        onKeyDown={onKeyDown}
      >
        <div className="flex items-center gap-3 border-b border-background-200 px-4">
          <i className="ri-search-line text-lg text-foreground-400" aria-hidden="true" />
          <input
            ref={inputRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Yangilik, sahifa yoki bo'lim nomini yozing (masalan: innomix)"
            className="h-14 flex-1 bg-transparent text-sm text-foreground-900 focus:outline-none placeholder:text-foreground-400"
          />
          {searching && <i className="ri-loader-4-line animate-spin text-foreground-400" aria-label="Qidirilmoqda" />}
          <kbd className="hidden rounded border border-background-300 px-1.5 py-0.5 text-[11px] text-foreground-500 sm:block">Esc</kbd>
        </div>
        <ul className="max-h-[55vh] overflow-y-auto p-2">
          {entries.length === 0 && <li className="px-3 py-6 text-center text-sm text-foreground-500">{searching ? "Qidirilmoqda..." : "Hech narsa topilmadi."}</li>}
          {entries.map((entry, i) => (
            <li key={entry.key}>
              {(i === 0 || entries[i - 1].group !== entry.group) && (
                <div className="px-3 pb-1 pt-3 text-[11px] font-semibold uppercase tracking-wide text-foreground-400 first:pt-1">{GROUP_TITLES[entry.group]}</div>
              )}
              <button
                type="button"
                onMouseEnter={() => setActive(i)}
                onClick={() => go(entry)}
                className={`flex w-full cursor-pointer items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm ${
                  i === active ? "bg-primary-50 text-primary-800" : "text-foreground-700"
                }`}
              >
                <i className={`${entry.icon} flex h-5 w-5 shrink-0 items-center justify-center text-base`} aria-hidden="true" />
                <span className="min-w-0 flex-1">
                  <span className="block truncate">{entry.label}</span>
                  {entry.hint && <span className="block truncate text-xs text-foreground-500">{entry.hint}</span>}
                </span>
                {i === active && <i className="ri-corner-down-left-line text-foreground-400" aria-hidden="true" />}
              </button>
            </li>
          ))}
          {failed && <li className="px-3 py-2 text-center text-xs text-red-700">Yangilik va sahifalarni qidirib bo'lmadi, faqat bo'limlar ko'rsatilmoqda.</li>}
        </ul>
      </div>
    </div>
  );
}
