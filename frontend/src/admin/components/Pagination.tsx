interface PaginationProps {
  page: number;
  pageSize: number;
  total: number;
  onChange: (page: number) => void;
}

/** Page numbers to show: the first, the last and a few around the current one, with "…" for the gaps. */
function pageList(page: number, totalPages: number): (number | "gap")[] {
  const wanted = new Set([1, totalPages, page - 1, page, page + 1]);
  const numbers = [...wanted].filter((n) => n >= 1 && n <= totalPages).sort((a, b) => a - b);
  const result: (number | "gap")[] = [];
  numbers.forEach((n, i) => {
    if (i > 0 && n - numbers[i - 1] > 1) result.push("gap");
    result.push(n);
  });
  return result;
}

const BUTTON = "h-10 min-w-10 px-3 inline-flex items-center justify-center gap-1 rounded-md border border-background-300 bg-background-50 text-sm disabled:opacity-40 disabled:cursor-not-allowed hover:bg-background-100 cursor-pointer";

export default function Pagination({ page, pageSize, total, onChange }: PaginationProps) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  if (totalPages <= 1) return null;

  return (
    <nav aria-label="Sahifalar" className="flex flex-wrap items-center justify-between gap-3 mt-4 text-sm text-foreground-600">
      <span>
        Jami {total} ta yozuv — {page}/{totalPages} sahifa
      </span>
      <div className="flex flex-wrap items-center gap-1">
        <button type="button" disabled={page <= 1} onClick={() => onChange(page - 1)} aria-label="Oldingi sahifa" className={BUTTON}>
          <i className="ri-arrow-left-s-line" aria-hidden="true" />
          <span className="hidden sm:inline">Oldingi</span>
        </button>
        {pageList(page, totalPages).map((item, i) =>
          item === "gap" ? (
            <span key={`gap-${i}`} aria-hidden="true" className="px-1">…</span>
          ) : (
            <button
              key={item}
              type="button"
              onClick={() => onChange(item)}
              aria-label={`${item}-sahifa`}
              aria-current={item === page ? "page" : undefined}
              className={`${BUTTON} ${item === page ? "!bg-primary-600 !border-primary-600 text-white font-semibold hover:!bg-primary-600" : ""}`}
            >
              {item}
            </button>
          ),
        )}
        <button type="button" disabled={page >= totalPages} onClick={() => onChange(page + 1)} aria-label="Keyingi sahifa" className={BUTTON}>
          <span className="hidden sm:inline">Keyingi</span>
          <i className="ri-arrow-right-s-line" aria-hidden="true" />
        </button>
      </div>
    </nav>
  );
}
