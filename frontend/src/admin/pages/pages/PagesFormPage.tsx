import { useEffect, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { adminResource, translateTexts, type TranslationLang } from "@/api/admin";
import type { AdminPage } from "@/admin/types";
import FormActionBar from "@/admin/components/FormActionBar";
import LangTabs, { type Lang } from "@/admin/components/LangTabs";
import PageHeader from "@/admin/components/PageHeader";
import PagePlacement from "@/admin/components/PagePlacement";
import RichTextEditor from "@/admin/components/RichTextEditor";
import { useToast } from "@/admin/components/Toast";
import { useConfirm } from "@/admin/components/ConfirmDialog";
import { nowLabel, useUnsavedGuard } from "@/admin/components/useUnsavedGuard";
import { ApiError } from "@/types/api";
import type { PageLayout } from "@/types/content";
import { adminErrorMessage } from "@/admin/hooks/useAdminList";
import { isBlankHtml, withoutChips } from "@/admin/lib/translateHtml";

const pagesApi = adminResource<AdminPage>("pages");
const TARGET_LANGS = ["ru", "en"] as const;

const EMPTY: Partial<AdminPage> = {
  title_uz: "",
  title_ru: "",
  title_en: "",
  content_uz: "",
  content_ru: "",
  content_en: "",
};

const LAYOUT_OPTIONS: Array<{ value: PageLayout; label: string }> = [
  { value: "default", label: "Oddiy sahifa" },
  { value: "regulatory", label: "Qaror / normativ hujjat (faktlar jadvali + matn)" },
  { value: "regulatory_index", label: "Qarorlar ro'yxati" },
  { value: "council", label: "Kengash (kirish + vazifalar)" },
  { value: "council_decisions", label: "Kengash qarorlari" },
  { value: "abstracts", label: "Avtoreferatlar (kartochkalar)" },
  { value: "editorial", label: "Tahririyat (guruhlar)" },
  { value: "archive", label: "Arxiv (jurnal / gazeta)" },
  { value: "faq", label: "Savol-javob" },
  { value: "conference", label: "Konferensiyalar (mavzular ro'yxati)" },
];

function hasText(html: string | null | undefined) {
  return (html ?? "").replace(/<[^>]*>/g, "").replace(/&nbsp;/g, " ").trim() !== "";
}

export default function PagesFormPage() {
  const { id } = useParams();
  const isNew = !id;
  const navigate = useNavigate();
  const location = useLocation();
  const justCreated = Boolean((location.state as { created?: boolean } | null)?.created);
  const toast = useToast();
  const confirm = useConfirm();

  const [form, setForm] = useState<Partial<AdminPage>>(EMPTY);
  const [initial, setInitial] = useState(() => JSON.stringify(EMPTY));
  const [loading, setLoading] = useState(!isNew);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string[]>>({});
  const [lang, setLang] = useState<Lang>("uz");
  const [savedAt, setSavedAt] = useState<string | null>(null);
  const [translating, setTranslating] = useState(false);

  const dirty = JSON.stringify(form) !== initial;
  useUnsavedGuard(dirty);

  useEffect(() => {
    if (!isNew) {
      pagesApi
        .get(Number(id))
        .then((data) => {
          setForm(data);
          setInitial(JSON.stringify(data));
        })
        .catch((err) => setError(adminErrorMessage(err, "Sahifani yuklab bo'lmadi.")))
        .finally(() => setLoading(false));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  function set<K extends keyof AdminPage>(key: K, value: AdminPage[K]) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  /** Fills the ru and en title + text from the Uzbek ones. A draft: the editor reads it and corrects it before saving. */
  async function onTranslateClick() {
    const hasExisting = TARGET_LANGS.some((l) => form[`title_${l}`]?.trim() || !isBlankHtml(form[`content_${l}`]));
    if (
      hasExisting &&
      !(await confirm({
        title: "Mavjud RU va EN matnlar almashtirilsinmi?",
        message: "RU va EN maydonlaridagi yozilgan matn UZ matnining yangi tarjimasi bilan almashtiriladi. Jadval, PDF va boshqa maxsus bloklar o'zgarmaydi.",
        confirmLabel: "Ha, tarjima qilish",
      }))
    )
      return;
    setTranslating(true);
    setError("");
    try {
      const result = await translateTexts(
        { title: form.title_uz ?? "", content: isBlankHtml(form.content_uz) ? "" : withoutChips(form.content_uz ?? "") },
        [...TARGET_LANGS] as TranslationLang[],
      );
      setForm((f) => {
        const next = { ...f };
        for (const l of TARGET_LANGS) {
          const t = result[l];
          if (!t) continue;
          next[`title_${l}`] = t.title;
          next[`content_${l}`] = t.content;
        }
        return next;
      });
      toast.info("RU va EN tarjimalari to'ldirildi — saqlashdan oldin tekshirib chiqing.");
    } catch {
      toast.error("Tarjima qilib bo'lmadi. Internet aloqasini tekshirib, qayta urinib ko'ring.");
    } finally {
      setTranslating(false);
    }
  }

  async function onDelete() {
    const ok = await confirm({
      title: `«${form.title_uz || form.slug || "Sahifa"}» o'chirilsinmi?`,
      message: "Agar bu sahifa menyuda bo'lsa, menyudagi havola «topilmadi» xatosini beradi. Avval Menyu daraxtidan olib tashlang. O'chirilgan sahifani qaytarib bo'lmaydi.",
      confirmLabel: "Ha, o'chirish",
      danger: true,
    });
    if (!ok) return;
    try {
      await pagesApi.remove(Number(id));
      toast.success("Sahifa o'chirildi.");
      navigate("/admin/pages");
    } catch (err) {
      toast.error(adminErrorMessage(err, "O'chirib bo'lmadi."));
    }
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const hadTitle = Boolean((JSON.parse(initial) as Partial<AdminPage>).title_uz);
    if ((isNew || hadTitle) && !form.title_uz?.trim()) {
      setLang("uz");
      toast.error("O'zbekcha sarlavhani kiriting.");
      window.setTimeout(() => document.getElementById("page-title")?.focus(), 50);
      return;
    }
    setSaving(true);
    setError("");
    setFieldErrors({});
    try {
      if (isNew) {
        const created = await pagesApi.create(form);
        toast.success("Sahifa qo'shildi.");
        setInitial(JSON.stringify(created));
        navigate(`/admin/pages/${created.id}`, { replace: true, state: { created: true } });
      } else {
        // Show what was really stored: the server re-renders the content (and tables/PDFs stay as chips).
        const updated = await pagesApi.update(Number(id), form);
        setForm(updated);
        setInitial(JSON.stringify(updated));
        setSavedAt(nowLabel());
        toast.success("Saqlandi.");
      }
    } catch (err) {
      let message: string;
      if (err instanceof ApiError && err.status === 400) {
        message = err.message;
        setFieldErrors(err.fields ?? {});
        const bad = (["uz", "ru", "en"] as const).find((l) => err.fields?.[`title_${l}`] || err.fields?.[`content_${l}`]);
        if (bad) setLang(bad);
      } else {
        message = adminErrorMessage(err, "Saqlashda xatolik yuz berdi.");
      }
      setError(message);
      toast.error(message);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div className="py-16 flex justify-center">
        <i className="ri-loader-4-line w-8 h-8 flex items-center justify-center animate-spin text-primary-500 text-3xl" />
      </div>
    );
  }

  const filled = { uz: !!form.title_uz?.trim() || hasText(form.content_uz), ru: !!form.title_ru?.trim() || hasText(form.content_ru), en: !!form.title_en?.trim() || hasText(form.content_en) };
  const invalid = {
    uz: !!(fieldErrors.title_uz || fieldErrors.content_uz),
    ru: !!(fieldErrors.title_ru || fieldErrors.content_ru),
    en: !!(fieldErrors.title_en || fieldErrors.content_en),
  };
  const titleKey = `title_${lang}` as keyof AdminPage;
  const contentKey = `content_${lang}` as keyof AdminPage;

  return (
    <div className="mx-auto max-w-4xl">
      <PageHeader
        back={{ to: "/admin/pages", label: "Sahifalar" }}
        title={isNew ? "Yangi sahifa" : form.title_uz || form.menu_title || "Sahifani tahrirlash"}
        subtitle={
          isNew ? "Saqlagandan keyin sahifani saytning menyusiga qo'shish taklif qilinadi: menyuga qo'shilmaguncha u saytda ko'rinmaydi." : undefined
        }
      />

      {error && (
        <div role="alert" className="mb-4 flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">
          <i className="ri-error-warning-line mt-0.5 text-base" aria-hidden="true" />
          {error}
        </div>
      )}

      {!isNew && form.slug && (
        <PagePlacement slug={form.slug} title={form.title_uz || form.menu_title || ""} titleRu={form.title_ru} titleEn={form.title_en} justCreated={justCreated} />
      )}

      <form onSubmit={onSubmit}>
        <div className="mb-4 rounded-xl border border-background-200 bg-background-50 p-4 sm:p-5">
          <label htmlFor="page-layout" className="mb-1.5 block text-sm font-medium text-foreground-700">Sahifa maketi</label>
          <select
            id="page-layout"
            value={form.layout ?? "default"}
            onChange={(e) => set("layout", e.target.value as PageLayout)}
            className="w-full h-11 px-3 rounded-lg border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
          >
            {LAYOUT_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
          </select>
          <p className="mt-1.5 text-xs text-foreground-500">Matn va rasmlar bir xil qoladi, faqat saytda joylashuvi o'zgaradi. Ko'pchilik sahifalar uchun «Oddiy sahifa» to'g'ri.</p>
        </div>
        <section className="rounded-xl border border-background-200 bg-background-50 p-4 sm:p-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <LangTabs value={lang} onChange={setLang} filled={filled} invalid={invalid} />
            {form.raw_editing ? null : lang === "uz" ? (
              <button
                type="button"
                onClick={onTranslateClick}
                disabled={translating || (!form.title_uz?.trim() && isBlankHtml(form.content_uz))}
                className="flex h-9 cursor-pointer items-center gap-2 rounded-lg border border-primary-300 px-3 text-sm font-medium text-primary-700 hover:bg-primary-50 disabled:opacity-50"
              >
                <i className={`flex h-4 w-4 items-center justify-center ${translating ? "ri-loader-4-line animate-spin" : "ri-translate-2"}`} aria-hidden="true" />
                {translating ? "Tarjima qilinmoqda..." : "RU va EN ga tarjima qilish"}
              </button>
            ) : (
              <span className="text-xs text-foreground-500">UZ matnidan tarjima qilish uchun UZ tabidagi tarjima tugmasini bosing</span>
            )}
          </div>

          <details className="mb-4 rounded-lg bg-background-100 px-3 py-2 text-xs text-foreground-600">
            <summary className="cursor-pointer font-medium text-foreground-700">Jadval, PDF va boshqa maxsus bloklar haqida</summary>
            <p className="mt-2 leading-relaxed">
              Jadval, PDF-hujjat, galereya va boshqa maxsus bloklar matnda kulrang <b>«tahrirlanmaydi»</b> katakchalar
              ko'rinishida turadi: ularni sudrab joyini o'zgartirish yoki tanlab o'chirish mumkin, aks holda saqlashda o'zgarmaydi.
              Eski saytdan ko'chirilgan sahifalarning sarlavhasi menyudan olinadi, shuning uchun bu yerda bo'sh bo'lishi mumkin.
            </p>
          </details>

          <div className="mb-4">
            <label htmlFor="page-title" className="mb-1.5 block text-sm font-medium text-foreground-700">
              Sarlavha {lang === "uz" && (isNew || Boolean(form.title_uz)) && "*"}
            </label>
            <input
              id="page-title"
              value={(form[titleKey] as string) ?? ""}
              onChange={(e) => set(titleKey, e.target.value as never)}
              className="w-full h-11 px-4 rounded-lg border border-background-300 bg-background-50 text-sm font-medium focus:outline-none focus:border-primary-500"
            />
            {!form.title_uz && form.menu_title && lang === "uz" && (
              <p className="mt-1 text-xs text-foreground-500">Bu sahifaning nomi menyudan olinadi: «{form.menu_title}». Shu yerda yozsangiz, o'sha nom ishlatiladi.</p>
            )}
            {fieldErrors[`title_${lang}`] && <p className="mt-1 text-xs text-red-600">{fieldErrors[`title_${lang}`][0]}</p>}
          </div>

          <RichTextEditor
            key={lang}
            label="Matn"
            value={(form[contentKey] as string) ?? ""}
            onChange={(v) => set(contentKey, v as never)}
            allowFiles={lang === "uz"}
            allowBlocks={lang === "uz" && !form.raw_editing}
            pageId={form.id ? Number(form.id) : undefined}
            onGoUzbek={lang === "uz" ? undefined : () => setLang("uz")}
            rawHtml={Boolean(form.raw_editing)}
          />
          {fieldErrors[`content_${lang}`] && <p className="mt-1 text-xs text-red-600">{fieldErrors[`content_${lang}`][0]}</p>}
        </section>

        <FormActionBar backTo="/admin/pages" saving={saving} dirty={dirty} savedAt={savedAt} onDelete={isNew ? undefined : onDelete} />
      </form>
    </div>
  );
}
