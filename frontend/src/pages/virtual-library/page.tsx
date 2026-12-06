import { useEffect, useState } from "react";
import { ArrowLeft, Bookmark, BookOpen, ChevronDown, Download, ExternalLink, Search, SlidersHorizontal, X } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";
import InnerPageLayout from "@/components/shared/InnerPageLayout";
import Paginator from "@/components/shared/Paginator";
import { apiClient } from "@/api/client";
import "./library.css";

type CatalogBook = {
  id: string;
  title: string;
  author: string;
  subject: string;
  type: string;
  language: string;
  year: number;
  file: string | null;
  color: string;
  cover?: string;
  description?: string;
  size?: string;
};

type LibraryRecord = {
  id: number;
  title: string;
  author: string;
  subject: string;
  publication_type: string;
  language: string;
  year: number;
  pdf: string;
  cover: string | null;
  description: string;
  size_bytes: number;
};

const baseBooks: CatalogBook[] = [
  { id: "yillik-hisobot", title: "FJSTI yillik hisoboti", subject: "Institut faoliyati", type: "Hisobot", author: "Farg‘ona jamoat salomatligi tibbiyot instituti", year: 2026, language: "O‘zbek", file: "FJSTI-Yillik-hisobot-2026.pdf", color: "blue" },
  { id: "sox-modeli", title: "So‘x modeli hisoboti", subject: "Jamoat salomatligi", type: "Hisobot", author: "Farg‘ona jamoat salomatligi tibbiyot instituti", year: 2026, language: "O‘zbek", file: "Sox-modeli-hisobot-2026.pdf", color: "green" },
  { id: "anatomiya", title: "Odam anatomiyasi", subject: "Anatomiya", type: "Darslik", author: "", year: 2024, language: "O‘zbek", file: null, color: "blue" },
  { id: "farmakologiya", title: "Klinik farmakologiya asoslari", subject: "Farmakologiya", type: "O‘quv qo‘llanma", author: "", year: 2023, language: "O‘zbek", file: null, color: "green" },
  { id: "pediatriya", title: "Основы педиатрии", subject: "Pediatriya", type: "Darslik", author: "", year: 2025, language: "Rus", file: null, color: "blue" },
  { id: "public-health", title: "Community Health Research", subject: "Jamoat salomatligi", type: "Ilmiy maqola", author: "", year: 2025, language: "Ingliz", file: null, color: "green" },
  { id: "klinika", title: "Klinik amaliyotda jamoat salomatligi", subject: "Jamoat salomatligi", type: "Monografiya", author: "", year: 2024, language: "O‘zbek", file: null, color: "blue" },
];
const publicationInfo: Record<string, { description: string; size: string }> = {
  "yillik-hisobot": { description: "Institutning 2026-yildagi faoliyati va natijalari bo‘yicha yillik hisobot.", size: "8,7 MB" },
  "sox-modeli": { description: "So‘x modeli bo‘yicha institut tayyorlagan hisobot.", size: "2,2 MB" },
};
const sampleSubjects = ["Anatomiya", "Biokimyo", "Epidemiologiya", "Farmakologiya", "Fiziologiya", "Gigiyena", "Immunologiya", "Jarrohlik", "Kardiologiya", "Mikrobiologiya", "Nevrologiya", "Pediatriya", "Radiologiya", "Stomatologiya"];
const sampleBooks: CatalogBook[] = Array.from({ length: 53 }, (_, index) => {
  const subject = sampleSubjects[index % sampleSubjects.length];
  const year = 1991 + (index % 35);
  return { id: `sample-${index + 1}`, title: `${subject} — sinov nashri ${index + 1}`, subject, type: "Darslik", author: "", year, language: "O‘zbek", file: null, color: "blue" };
});
const demoBooks = [...baseBooks, ...sampleBooks];
const PAGE_SIZE = 20;

const filterFields = [
  { labelKey: "library.filter.subject", field: "subject" },
  { labelKey: "library.filter.type", field: "type" },
  { labelKey: "library.filter.language", field: "language" },
  { labelKey: "library.filter.year", field: "year" },
] as const;

type FilterOptions = Record<(typeof filterFields)[number]["field"], (string | number)[]>;
type LibraryPage = { items: LibraryRecord[]; total: number; page: number; total_pages: number };

function catalogBook(record: LibraryRecord): CatalogBook {
  return {
    id: `library-${record.id}`, title: record.title, author: record.author,
    subject: record.subject, type: record.publication_type, language: record.language,
    year: record.year, file: record.pdf, cover: record.cover ?? undefined,
    description: record.description, color: "blue",
    size: `${new Intl.NumberFormat("uz", { maximumFractionDigits: 1 }).format(record.size_bytes / 1048576)} MB`,
  };
}

const normalize = (value: string) => value.toLocaleLowerCase().replace(/['‘’ʻʼ]/g, "").trim();
const asset = (path: string) => import.meta.env.BASE_URL + path;
const pdfUrl = (file: string | null) => file?.startsWith("/") ? file : asset(`files/${file}`);

export default function VirtualLibrary() {
  const { t } = useTranslation();
  const [params, setParams] = useSearchParams();
  const demo = import.meta.env.DEV && params.get("demo") === "1";
  const [allSubjects, setAllSubjects] = useState(false);
  const [subjectQuery, setSubjectQuery] = useState("");
  const query = params.get("q") ?? "";
  const [draft, setDraft] = useState(query);
  const [savedIds, setSavedIds] = useState<string[]>(() => {
    try {
      const saved = JSON.parse(localStorage.getItem("fermi-library-saved") ?? "[]");
      return Array.isArray(saved) ? saved.filter((id: unknown): id is string => typeof id === "string") : [];
    } catch {
      return [];
    }
  });
  const savedOnly = params.get("saved") === "1";
  const savedCount = savedIds.filter(id => demo ? demoBooks.some(book => book.id === id) : /^library-[0-9]+$/.test(id)).length;
  const toggleSaved = (id: string) => {
    const next = savedIds.includes(id) ? savedIds.filter(saved => saved !== id) : [...savedIds, id];
    setSavedIds(next);
    try {
      localStorage.setItem("fermi-library-saved", JSON.stringify(next));
    } catch {
      // The current session still works when browser storage is unavailable.
    }
  };
  const [filtersOpen, setFiltersOpen] = useState(false);
  const sort = params.get("sort") ?? "newest";
  const bookId = params.get("book") ?? params.get("read");
  const serverDetailId = bookId?.match(/^library-([0-9]+)$/)?.[1];
  const requestParams = new URLSearchParams(params);
  for (const key of ["book", "read", "demo", "saved", "saved_ids"]) requestParams.delete(key);
  if (savedOnly) {
    requestParams.set("saved_ids", savedIds.flatMap(id => id.match(/^library-([0-9]+)$/)?.[1] ?? []).join(","));
  }
  const catalogQuery = requestParams.toString();
  const [catalog, setCatalog] = useState<{ query: string; page?: LibraryPage }>();
  const [facets, setFacets] = useState<FilterOptions>();
  const [facetError, setFacetError] = useState(false);
  const [record, setRecord] = useState<{ id: string; book?: CatalogBook }>();
  useEffect(() => {
    if (demo) return;
    let active = true;
    apiClient.get<FilterOptions>("library/filters/", undefined, false, true).then(({ data }) => {
      if (active) setFacets(data);
    }).catch(() => { if (active) setFacetError(true); });
    return () => { active = false; };
  }, [demo]);
  useEffect(() => {
    if (demo || bookId) return;
    let active = true;
    apiClient.get<LibraryPage>(`library/?${catalogQuery}`, undefined, false, true).then(({ data }) => {
      if (active) setCatalog({ query: catalogQuery, page: data });
    }).catch(() => { if (active) setCatalog({ query: catalogQuery }); });
    return () => { active = false; };
  }, [demo, catalogQuery, bookId]);
  useEffect(() => {
    if (!serverDetailId) return;
    let active = true;
    apiClient.get<LibraryRecord>(`library/${serverDetailId}/`, undefined, false, true).then(({ data }) => {
      if (active) setRecord({ id: serverDetailId, book: catalogBook(data) });
    }).catch(() => { if (active) setRecord({ id: serverDetailId }); });
    return () => { active = false; };
  }, [serverDetailId]);

  const filterGroups = filterFields.map(group => ({
    ...group,
    label: t(group.labelKey),
    options: demo
      ? [...new Set(demoBooks.map(book => String(book[group.field])))].sort(
        (a, b) => group.field === "year" ? Number(b) - Number(a) : a.localeCompare(b, "uz"),
      )
      : (facets?.[group.field] ?? []).map(String),
  }));
  const activeFilters = filterFields.flatMap(({ field, labelKey }) =>
    [...new Set(params.getAll(field))].map(option => ({ field, label: t(labelKey), option })),
  );
  const currentBook = record?.id === serverDetailId ? record?.book : undefined;
  const localBooks = demo ? demoBooks : [];
  const detail = currentBook?.id === bookId ? currentBook : localBooks.find(book => book.id === bookId);
  const detailInfo = detail?.size
    ? { description: detail.description, size: detail.size }
    : detail ? publicationInfo[detail.id] : undefined;
  const demoResults = demo ? demoBooks.filter(book =>
    (!savedOnly || savedIds.includes(book.id)) &&
    normalize(`${book.title} ${book.author}`).includes(normalize(query)) &&
    filterFields.every(({ field }) => !params.has(field) || params.getAll(field).includes(String(book[field]))),
  ).sort((a, b) => sort === "title" ? a.title.localeCompare(b.title, "uz") : b.year - a.year) : [];
  const serverPage = catalog?.query === catalogQuery ? catalog.page : undefined;
  const total = demo ? demoResults.length : serverPage?.total ?? 0;
  const totalPages = demo ? Math.max(1, Math.ceil(total / PAGE_SIZE)) : serverPage?.total_pages ?? 1;
  const requestedPage = Number(params.get("page"));
  const page = demo
    ? (Number.isSafeInteger(requestedPage) ? Math.min(totalPages, Math.max(1, requestedPage)) : 1)
    : serverPage?.page ?? 1;
  const offset = (page - 1) * PAGE_SIZE;
  const pageResults = demo ? demoResults.slice(offset, offset + PAGE_SIZE) : serverPage?.items.map(catalogBook) ?? [];
  const catalogLoading = !demo && catalog?.query !== catalogQuery;
  const loadError = !demo && !catalogLoading && !serverPage;
  const detailLoading = Boolean(serverDetailId && record?.id !== serverDetailId);
  const update = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (["q", "sort", "saved"].includes(key)) next.delete("page");
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next);
  };
  const setFilter = (field: string, option: string, checked: boolean) => {
    const next = new URLSearchParams(params);
    next.delete("page");
    if (checked) next.append(field, option);
    else next.delete(field, option);
    setParams(next);
  };
  const clearFilters = () => {
    const next = new URLSearchParams(params);
    next.delete("page");
    for (const { field } of filterGroups) next.delete(field);
    setParams(next);
  };
  const clear = () => {
    setDraft("");
    const next = new URLSearchParams();
    if (savedOnly) next.set("saved", "1");
    if (demo) next.set("demo", "1");
    setParams(next);
  };

  const backToCatalog = () => {
    const next = new URLSearchParams(params);
    next.delete("book");
    next.delete("read");
    setParams(next);
  };

  return (
    <InnerPageLayout className="virtual-library" title={t("nav.virtualLibrary")} breadcrumb={t("nav.section.talabalar")}>
      {!bookId && (
      <form className="vl-search" onSubmit={event => { event.preventDefault(); update("q", draft.trim()); }}>
        <Search size={20} aria-hidden="true" />
        <input type="search" aria-label={t("library.searchPlaceholder")} placeholder={t("library.searchPlaceholder")} value={draft} onChange={event => setDraft(event.target.value)} />
        <button type="submit">{t("library.search")}</button>
      </form>
      )}
      {bookId && !detail ? (
        <div className="vl-empty" role="status">
          <p>{detailLoading ? t("library.recordLoading") : t("library.recordNotFound")}</p>
          <button className="vl-text-button" onClick={backToCatalog}>{t("library.backToCatalog")}</button>
        </div>
      ) : detail ? (
        <section className="vl-detail" aria-labelledby="vl-detail-title">
          <button className="vl-text-button" onClick={backToCatalog}><ArrowLeft size={17} /> {t("library.backToCatalog")}</button>
          <div className="vl-detail-body">
            <div className={`vl-cover vl-cover-${detail.color}`} aria-hidden="true">
              {detail.cover ? <img src={detail.cover} alt="" /> : (
                <><BookOpen size={28} strokeWidth={1.4} /><strong>{detail.title}</strong><small>FerMI · {detail.year}</small></>
              )}
            </div>
            <div className="vl-detail-intro">
              <p className="vl-detail-meta">{detail.type} · {detail.year} · {detail.language}</p>
              <h2 id="vl-detail-title">{detail.title}</h2>
              {detail.author && <p>{detail.author}</p>}
            </div>
            <div className="vl-detail-actions">
              {detail.file && (
                <>
                  <a className="vl-read" href={pdfUrl(detail.file)} target="_blank" rel="noopener noreferrer"><ExternalLink size={16} /> {t("library.readOnline")}</a>
                  <a className="vl-download" href={pdfUrl(detail.file)} download><Download size={16} /> {t("library.download")}</a>
                </>
              )}
              <button className="vl-save" type="button" aria-pressed={savedIds.includes(detail.id)} onClick={() => toggleSaved(detail.id)}>
                <Bookmark size={16} aria-hidden="true" /> {savedIds.includes(detail.id) ? t("library.saved") : t("library.save")}
              </button>
            </div>
            <div className="vl-detail-info">
              {detailInfo?.description && <p>{detailInfo.description}</p>}
              {!detail.file && <p>Namuna · fayl biriktirilmagan</p>}
              <dl>
                <div><dt>{t("library.filter.subject")}</dt><dd>{detail.subject}</dd></div>
                {detailInfo && <div><dt>{t("library.file")}</dt><dd>PDF · {detailInfo.size}</dd></div>}
              </dl>
            </div>
          </div>
        </section>
      ) : (
        <div className="vl-catalog">
          <button
            type="button"
            className="vl-filter-toggle"
            aria-expanded={filtersOpen}
            aria-controls="vl-catalog-filters"
            onClick={() => setFiltersOpen(open => !open)}
          >
            <SlidersHorizontal size={16} aria-hidden="true" />
            {activeFilters.length ? t("library.filtersCount", { count: activeFilters.length }) : t("library.filters")}
            <ChevronDown size={16} aria-hidden="true" />
          </button>
          <aside id="vl-catalog-filters" className="vl-filters" data-open={filtersOpen} aria-label={t("library.filtersLabel")}>
            <div className="vl-filter-heading"><h2>{t("library.filters")}</h2><button className="vl-text-button" onClick={clearFilters}>{t("library.clear")}</button></div>
            {filterGroups.map(({ label, field, options }) => (
              <details key={field} open>
                <summary>{label}<ChevronDown size={16} aria-hidden="true" /></summary>
                {field === "subject" && allSubjects && (
                  <input className="vl-subject-search" type="search" aria-label={t("library.subjectSearch")} placeholder={t("library.subjectSearch")} value={subjectQuery} onChange={event => setSubjectQuery(event.target.value)} />
                )}
                {(field === "subject"
                  ? allSubjects
                    ? options.filter(option => normalize(option).includes(normalize(subjectQuery)))
                    : options.slice(0, 6)
                  : options
                ).map(option => (
                  <label key={option}>
                    <input type="checkbox" checked={params.getAll(field).includes(option)} onChange={event => setFilter(field, option, event.target.checked)} /> {option}
                  </label>
                ))}
                {field === "subject" && options.length > 6 && (
                  <button className="vl-text-button" type="button" onClick={() => setAllSubjects(open => !open)}>
                    {allSubjects ? t("library.showLess") : t("library.showAll")}
                  </button>
                )}
              </details>
            ))}
          </aside>
          <section className="vl-results" aria-label={t("library.resultsLabel")}>
            <div className="vl-results-head">
              <h2>{savedOnly ? t("library.savedTitle") : t("library.catalog")} <span aria-live="polite">{t("library.count", { count: total })}</span></h2>
              <button className="vl-save" type="button" aria-pressed={savedOnly} onClick={() => update("saved", savedOnly ? "" : "1")}>
                <Bookmark size={16} aria-hidden="true" /> {t("library.savedFilter", { count: savedCount })}
              </button>
              <label>{t("library.sort")} <select value={sort} onChange={event => update("sort", event.target.value)}><option value="newest">{t("library.filter.year")}</option><option value="title">{t("library.sortTitle")}</option></select></label>
            </div>
            {activeFilters.length > 0 && (
              <ul className="vl-active-filters" aria-label={t("library.activeFilters")}>
                {activeFilters.map(({ field, label, option }) => (
                  <li key={`${field}-${option}`}>
                    <button type="button" aria-label={t("library.removeFilter", { label, option })} onClick={() => setFilter(field, option, false)}>
                      {option}<X size={14} aria-hidden="true" />
                    </button>
                  </li>
                ))}
                <li><button className="vl-clear-active" type="button" onClick={clearFilters}>{t("library.clearFilters")}</button></li>
              </ul>
            )}
            {catalogLoading ? <p role="status">{t("library.loading")}</p> : loadError ? <p role="status">{t("library.loadError")}</p> : pageResults.length ? <table className="vl-table">
              <thead><tr><th scope="col">{t("library.col.title")}</th><th scope="col">{t("library.col.author")}</th><th scope="col">{t("library.col.language")}</th><th scope="col">{t("library.col.actions")}</th></tr></thead>
              <tbody>{pageResults.map(book => (
                <tr key={book.id}>
                  <td><div className="vl-publication"><span className={`vl-cover vl-cover-${book.color}`} aria-hidden="true">{book.cover ? <img src={book.cover} alt="" loading="lazy" /> : <><BookOpen size={19} strokeWidth={1.4} /><small>FerMI</small></>}</span><div><button className="vl-book-title" onClick={() => update("book", book.id)}>{book.title}</button><small>{book.subject} · {book.type} · {book.year}</small></div></div></td>
                  <td className="vl-author">{book.author || "—"}</td><td className="vl-language">{book.language}</td>
                  <td>{book.file ? <div className="vl-actions"><a className="vl-read" href={pdfUrl(book.file)} target="_blank" rel="noopener noreferrer"><ExternalLink size={16} /> {t("library.readOnline")}</a><a className="vl-download" href={pdfUrl(book.file)} download><Download size={16} /> {t("library.download")}</a></div> : <span className="vl-note">Namuna · fayl biriktirilmagan</span>}</td>
                </tr>
              ))}</tbody>
            </table> : !savedOnly && !query.trim() && activeFilters.length === 0 ? (
              <div className="vl-empty" role="status">
                <BookOpen size={28} />
                <h3>{t("library.emptyTitle")}</h3>
                <p>{t("library.emptyDescription")}</p>
              </div>
            ) : <div className="vl-empty"><Search size={28} /><h3>{savedOnly && !savedCount ? t("library.noSaved") : t("library.notFound")}</h3>{savedOnly && !savedCount ? <button className="vl-text-button" onClick={() => update("saved", "")}>{t("library.backToCatalog")}</button> : <button className="vl-text-button" onClick={clear}><X size={16} /> {t("library.clearSearch")}</button>}</div>}
            {totalPages > 1 && (
              <div className="vl-pagination">
                <span>{offset + 1}–{offset + pageResults.length} / {total}</span>
                <Paginator page={page} totalPages={totalPages} onChange={next => {
                  update("page", next === 1 ? "" : String(next));
                  document.querySelector(".vl-results-head")?.scrollIntoView({ block: "start" });
                }} />
              </div>
            )}
            {facetError && !demo && <p className="vl-note" role="status">{t("library.facetError")}</p>}
            {demo && <p className="vl-note">Sinov katalogida institutning ikkita PDF nashri va namuna yozuvlari bor.</p>}
          </section>
        </div>
      )}
    </InnerPageLayout>
  );
}
