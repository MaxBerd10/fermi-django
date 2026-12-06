import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import FormActionBar from "@/admin/components/FormActionBar";
import PageHeader from "@/admin/components/PageHeader";
import { useToast } from "@/admin/components/Toast";
import { nowLabel } from "@/admin/components/useUnsavedGuard";
import { getUser, createUser, updateUser, type AdminUserInput } from "@/api/adminUsers";
import { useAdminAuth } from "@/admin/AdminAuthContext";
import { ApiError } from "@/types/api";
import { adminErrorMessage } from "@/admin/hooks/useAdminList";

export default function UserFormPage() {
  const { id } = useParams();
  const isNew = !id;
  const navigate = useNavigate();
  const { user: currentUser } = useAdminAuth();
  const isSelf = !isNew && currentUser?.id === Number(id);

  const [form, setForm] = useState<AdminUserInput>({ status: 10, role: "user" });
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(!isNew);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const toast = useToast();
  const [savedAt, setSavedAt] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string[]>>({});

  useEffect(() => {
    if (!isNew) {
      getUser(Number(id))
        .then((data) => setForm({ username: data.username, email: data.email, status: data.status, role: data.role }))
        .catch((err) => setError(adminErrorMessage(err, "Foydalanuvchini yuklab bo'lmadi.")))
        .finally(() => setLoading(false));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  function set<K extends keyof AdminUserInput>(key: K, value: AdminUserInput[K]) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError("");
    setFieldErrors({});
    try {
      const payload = { ...form };
      if (password) payload.password = password;
      if (isNew) {
        const created = await createUser(payload);
        toast.success("Foydalanuvchi qo'shildi.");
        navigate(`/admin/users/${created.id}`, { replace: true });
      } else {
        await updateUser(Number(id), payload);
        setPassword("");
        setSavedAt(nowLabel());
        toast.success("Saqlandi.");
      }
    } catch (err) {
      let message: string;
      if (err instanceof ApiError && err.status === 400) {
        message = err.message;
        setFieldErrors(err.fields ?? {});
      } else {
        message = adminErrorMessage(err, "Saqlashda xatolik yuz berdi.");
      }
      setError(message);
      toast.error(message);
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

  return (
    <div className="mx-auto max-w-2xl">
      <PageHeader back={{ to: "/admin/users", label: "Foydalanuvchilar" }} title={isNew ? "Yangi foydalanuvchi" : "Foydalanuvchini tahrirlash"} />

      {error && <div role="alert" className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-800">{error}</div>}
      {isSelf && <div className="mb-4 p-3 rounded-lg bg-primary-50 border border-primary-200 text-sm text-primary-800">Bu — sizning o'z hisobingiz.</div>}

      <form onSubmit={onSubmit}>
        <div className="space-y-4 rounded-xl border border-background-200 bg-background-50 p-4 sm:p-5">
        <div>
          <label htmlFor="user-username" className="block text-sm font-medium text-foreground-700 mb-1.5">Login *</label>
          <input
            id="user-username"
            value={form.username ?? ""}
            onChange={(e) => set("username", e.target.value)}
            required
            className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
          />
          {fieldErrors.username && <p className="mt-1 text-xs text-red-600">{fieldErrors.username[0]}</p>}
        </div>

        <div>
          <label htmlFor="user-email" className="block text-sm font-medium text-foreground-700 mb-1.5">Email *</label>
          <input
            id="user-email"
            type="email"
            value={form.email ?? ""}
            onChange={(e) => set("email", e.target.value)}
            required
            className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
          />
          {fieldErrors.email && <p className="mt-1 text-xs text-red-600">{fieldErrors.email[0]}</p>}
        </div>

        <div>
          <label htmlFor="user-password" className="block text-sm font-medium text-foreground-700 mb-1.5">
            {isNew ? "Parol *" : "Yangi parol (bo'sh qoldirsangiz o'zgarmaydi)"}
          </label>
          <input
            id="user-password"
            type="text"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required={isNew}
            placeholder={isNew ? "" : "••••••••"}
            className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm font-mono focus:outline-none focus:border-primary-500"
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label htmlFor="user-status" className="block text-sm font-medium text-foreground-700 mb-1.5">Holat</label>
            <select
              id="user-status"
              value={form.status ?? 10}
              onChange={(e) => set("status", Number(e.target.value))}
              className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500"
            >
              <option value={10}>Faol</option>
              <option value={9}>Nofaol</option>
              <option value={0}>O'chirilgan</option>
            </select>
          </div>
          <div>
            <label htmlFor="user-role" className="block text-sm font-medium text-foreground-700 mb-1.5">Rol</label>
            <select
              id="user-role"
              value={form.role ?? "user"}
              disabled={isSelf}
              onChange={(e) => set("role", e.target.value as "user" | "admin")}
              className="w-full h-11 px-4 rounded-md border border-background-300 bg-background-50 text-sm focus:outline-none focus:border-primary-500 disabled:opacity-60"
            >
              <option value="user">Oddiy foydalanuvchi</option>
              <option value="admin">Administrator</option>
            </select>
            {isSelf ? (
              <p className="mt-1 text-xs text-foreground-400">O'z rolingizni bu yerdan o'zgartira olmaysiz.</p>
            ) : (
              <p className="mt-1 text-xs text-foreground-500">Administrator saytning hamma joyini o'zgartira oladi. Oddiy foydalanuvchi admin panelga kira olmaydi.</p>
            )}
          </div>
        </div>
        </div>
        <FormActionBar backTo="/admin/users" saving={saving} dirty={false} savedAt={savedAt} />
      </form>
    </div>
  );
}
