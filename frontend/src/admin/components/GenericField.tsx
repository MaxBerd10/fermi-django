import { useEffect, useId, useState } from "react";
import { adminResource } from "@/api/admin";
import { getRegions, getDistricts, getQuarters } from "@/api/lookups";
import type { Region, District, Quarter } from "@/types/content";
import type { FieldSpec } from "../genericTypes";
import type { Lang } from "./LangTabs";
import MediaPicker from "./MediaPicker";
import RichTextEditor from "./RichTextEditor";
import { formatDateTime } from "../format";

type Values = Record<string, unknown>;

interface Props {
  field: FieldSpec;
  values: Values;
  onChange: (key: string, value: unknown) => void;
  /** Set by forms that show a UZ/RU/EN switch: lang-* fields then render only this language. */
  lang?: Lang;
}

function TextInput({ id, value, onChange, required }: { id?: string; value: string; onChange: (v: string) => void; required?: boolean }) {
  return (
    <input
      id={id}
      value={value ?? ""}
      onChange={(e) => onChange(e.target.value)}
      required={required}
      className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
    />
  );
}

const LANG_KEYS = ["uz", "ru", "en"] as const;

export default function GenericField({ field, values, onChange, lang }: Props) {
  // every label is tied to its input (a screen reader says what a box is for, and a click on the label focuses it)
  const uid = useId();
  // With `lang` set (the form has UZ/RU/EN tabs) only that language is shown, full width; the other inputs stay in
  // the page (hidden) so the form still posts them and a missing required Uzbek value is still caught.
  if (field.kind === "lang-text") {
    return (
      <div className={lang ? "" : "grid grid-cols-1 sm:grid-cols-3 gap-3"}>
        {LANG_KEYS.map((l) => (
          <div key={l} data-lang={l} className={lang && lang !== l ? "hidden" : ""}>
            <label htmlFor={`${uid}-${l}`} className={lang ? "block text-sm font-medium text-foreground-700 mb-1.5" : "block text-xs font-semibold text-foreground-500 uppercase mb-1"}>
              {lang ? field.label : `${field.label} (${l})`} {l === "uz" && field.requiredUz && "*"}
            </label>
            <TextInput
              id={`${uid}-${l}`}
              value={values[`${field.base}_${l}`] as string}
              onChange={(v) => onChange(`${field.base}_${l}`, v)}
              required={l === "uz" && field.requiredUz}
            />
          </div>
        ))}
      </div>
    );
  }

  if (field.kind === "lang-textarea") {
    return (
      <div className={lang ? "" : "grid grid-cols-1 sm:grid-cols-3 gap-3"}>
        {LANG_KEYS.map((l) => (
          <div key={l} data-lang={l} className={lang && lang !== l ? "hidden" : ""}>
            <label htmlFor={`${uid}-${l}`} className={lang ? "block text-sm font-medium text-foreground-700 mb-1.5" : "block text-xs font-semibold text-foreground-500 uppercase mb-1"}>
              {lang ? field.label : `${field.label} (${l})`} {l === "uz" && field.requiredUz && "*"}
            </label>
            <textarea
              id={`${uid}-${l}`}
              value={(values[`${field.base}_${l}`] as string) ?? ""}
              onChange={(e) => onChange(`${field.base}_${l}`, e.target.value)}
              required={l === "uz" && field.requiredUz}
              rows={4}
              className="w-full px-4 py-3 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
            />
          </div>
        ))}
      </div>
    );
  }

  if (field.kind === "lang-html") {
    const shown = lang ? [lang] : LANG_KEYS;
    return (
      <div className="space-y-4">
        {shown.map((l) => (
          <RichTextEditor
            key={l}
            label={lang ? field.label : `${field.label} (${l})`}
            value={(values[`${field.base}_${l}`] as string) ?? ""}
            onChange={(v) => onChange(`${field.base}_${l}`, v)}
            allowFiles={l === "uz"}
          />
        ))}
      </div>
    );
  }

  if (field.kind === "text") {
    return (
      <div>
        <label htmlFor={uid} className="block text-sm font-medium text-foreground-700 mb-1.5">
          {field.label} {field.required && "*"}
        </label>
        <TextInput id={uid} value={values[field.key] as string} onChange={(v) => onChange(field.key, v)} required={field.required} />
      </div>
    );
  }

  if (field.kind === "textarea") {
    return (
      <div>
        <label htmlFor={uid} className="block text-sm font-medium text-foreground-700 mb-1.5">
          {field.label} {field.required && "*"}
        </label>
        <textarea
          id={uid}
          value={(values[field.key] as string) ?? ""}
          onChange={(e) => onChange(field.key, e.target.value)}
          required={field.required}
          rows={4}
          className="w-full px-4 py-3 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
        />
      </div>
    );
  }

  if (field.kind === "html") {
    return <RichTextEditor label={field.label} value={(values[field.key] as string) ?? ""} onChange={(v) => onChange(field.key, v)} />;
  }

  if (field.kind === "media") {
    return <MediaPicker label={field.label} value={values[field.key] as string} onChange={(path) => onChange(field.key, path)} />;
  }

  if (field.kind === "number") {
    return (
      <div>
        <label htmlFor={uid} className="block text-sm font-medium text-foreground-700 mb-1.5">
          {field.label} {field.required && "*"}
        </label>
        <input
          id={uid}
          type="number"
          value={(values[field.key] as number) ?? ""}
          onChange={(e) => onChange(field.key, e.target.value === "" ? null : Number(e.target.value))}
          required={field.required}
          className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
        />
      </div>
    );
  }

  if (field.kind === "checkbox") {
    return (
      <label className="flex items-center gap-2 text-sm font-medium text-foreground-700 cursor-pointer">
        <input
          type="checkbox"
          checked={Boolean(values[field.key])}
          onChange={(e) => onChange(field.key, e.target.checked ? 1 : 0)}
          className="w-4 h-4"
        />
        {field.label}
      </label>
    );
  }

  if (field.kind === "select") {
    return (
      <div>
        <label htmlFor={uid} className="block text-sm font-medium text-foreground-700 mb-1.5">
          {field.label} {field.required && "*"}
        </label>
        <select
          id={uid}
          value={(values[field.key] as string | number) ?? ""}
          onChange={(e) => onChange(field.key, e.target.value)}
          required={field.required}
          className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
        >
          <option value="">Tanlang</option>
          {field.options.map((o) => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>
      </div>
    );
  }

  if (field.kind === "async-select") {
    return <AsyncSelectField field={field} values={values} onChange={onChange} />;
  }

  if (field.kind === "geo-selects") {
    return <GeoSelectsField field={field} values={values} onChange={onChange} />;
  }

  if (field.kind === "date") {
    return (
      <div>
        <label htmlFor={uid} className="block text-sm font-medium text-foreground-700 mb-1.5">{field.label}</label>
        <input
          id={uid}
          type="datetime-local"
          value={(values[field.key] as string)?.replace(" ", "T").slice(0, 16) ?? ""}
          onChange={(e) => onChange(field.key, e.target.value.replace("T", " ") + ":00")}
          className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
        />
      </div>
    );
  }

  if (field.kind === "readonly") {
    const raw = values[field.key];
    return (
      <div>
        <label className="block text-sm font-medium text-foreground-700 mb-1.5">{field.label}</label>
        <div className="min-h-11 px-4 py-2.5 rounded-md border border-background-200 bg-background-100 text-sm text-foreground-800 whitespace-pre-wrap break-words">
          {(field.format === "datetime" ? formatDateTime(raw) : String(raw ?? "")) || "—"}
        </div>
      </div>
    );
  }

  if (field.kind === "file-link") {
    const url = values[field.key] as string | null | undefined;
    const name = field.nameKey ? (values[field.nameKey] as string | undefined) : undefined;
    return (
      <div>
        <label className="block text-sm font-medium text-foreground-700 mb-1.5">{field.label}</label>
        {url ? (
          <a
            href={url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-2 h-11 px-4 rounded-md border border-primary-200 bg-primary-50 text-sm font-medium text-primary-700 hover:bg-primary-100 max-w-full"
          >
            <i className="ri-file-download-line" />
            <span className="truncate">{name || "Faylni ochish"}</span>
          </a>
        ) : (
          <div className="min-h-11 px-4 py-2.5 rounded-md border border-background-200 bg-background-100 text-sm text-foreground-500">
            Fayl biriktirilmagan
          </div>
        )}
      </div>
    );
  }

  return null;
}

function GeoSelectsField({
  field,
  values,
  onChange,
}: {
  field: Extract<FieldSpec, { kind: "geo-selects" }>;
  values: Values;
  onChange: (key: string, value: unknown) => void;
}) {
  const [regions, setRegions] = useState<Region[]>([]);
  const [districts, setDistricts] = useState<District[]>([]);
  const [quarters, setQuarters] = useState<Quarter[]>([]);

  const regionId = values[field.regionKey] as number | string | undefined;
  const districtId = values[field.districtKey] as number | string | undefined;

  useEffect(() => {
    getRegions().then(setRegions);
  }, []);

  useEffect(() => {
    if (!regionId) {
      setDistricts([]);
      return;
    }
    getDistricts(Number(regionId)).then(setDistricts);
  }, [regionId]);

  useEffect(() => {
    if (!field.quarterKey || !districtId) {
      setQuarters([]);
      return;
    }
    getQuarters(Number(districtId)).then(setQuarters);
  }, [districtId, field.quarterKey]);

  return (
    <div>
      <label className="block text-sm font-medium text-foreground-700 mb-1.5">
        {field.label} {field.required && "*"}
      </label>
      <div className={`grid grid-cols-1 ${field.quarterKey ? "sm:grid-cols-3" : "sm:grid-cols-2"} gap-3`}>
        <select
          value={regionId ?? ""}
          onChange={(e) => {
            onChange(field.regionKey, e.target.value);
            onChange(field.districtKey, "");
            if (field.quarterKey) onChange(field.quarterKey, "");
          }}
          required={field.required}
          aria-label="Viloyat"
          className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
        >
          <option value="">Viloyat</option>
          {regions.map((r) => (
            <option key={r.id} value={r.id}>{r.name}</option>
          ))}
        </select>

        <select
          value={districtId ?? ""}
          onChange={(e) => {
            onChange(field.districtKey, e.target.value);
            if (field.quarterKey) onChange(field.quarterKey, "");
          }}
          disabled={!regionId}
          required={field.required}
          aria-label="Tuman"
          className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500 disabled:opacity-60"
        >
          <option value="">Tuman</option>
          {districts.map((d) => (
            <option key={d.id} value={d.id}>{d.name}</option>
          ))}
        </select>

        {field.quarterKey && (
          <select
            value={(values[field.quarterKey] as number | string) ?? ""}
            onChange={(e) => onChange(field.quarterKey as string, e.target.value)}
            disabled={!districtId}
            required={field.required}
            aria-label="Mahalla"
            className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500 disabled:opacity-60"
          >
            <option value="">Mahalla</option>
            {quarters.map((q) => (
              <option key={q.id} value={q.id}>{q.name}</option>
            ))}
          </select>
        )}
      </div>
    </div>
  );
}

function AsyncSelectField({
  field,
  values,
  onChange,
}: {
  field: Extract<FieldSpec, { kind: "async-select" }>;
  values: Values;
  onChange: (key: string, value: unknown) => void;
}) {
  const [options, setOptions] = useState<{ value: number; label: string }[]>([]);
  const { optionsResource, optionsLabelKey } = field;

  useEffect(() => {
    adminResource<Record<string, unknown> & { id: number }>(optionsResource)
      .list({ pageSize: 300 })
      .then((r) => setOptions(r.items.map((it) => ({ value: it.id, label: String(it[optionsLabelKey] ?? it.id) }))));
  }, [optionsLabelKey, optionsResource]);

  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-foreground-700 mb-1.5">
        {field.label} {field.required && "*"}
      </label>
      <select
        id={id}
        value={(values[field.key] as string | number) ?? ""}
        onChange={(e) => onChange(field.key, e.target.value)}
        required={field.required}
        className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
      >
        <option value="">Tanlang</option>
        {options.map((o) => (
          <option key={o.value} value={o.value}>{o.label}</option>
        ))}
      </select>
    </div>
  );
}
