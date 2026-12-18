import { useState, type FormEvent } from "react";
import { login, ApiError } from "../api";
import type { Session } from "../types";
import { ErrorMessage } from "./ErrorMessage";

interface Props {
  onLogin: (session: Session) => void;
  notice?: string | null;
}

export function Login({ onLogin, notice = null }: Props) {
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(notice);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const trimmed = name.trim();
    if (trimmed === "") {
      setError("Ingresá tu nombre.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      onLogin(await login(trimmed));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "No se pudo iniciar sesión.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto mt-24 max-w-sm rounded-xl bg-white p-6 shadow">
      <h1 className="mb-4 text-xl font-semibold text-slate-800">Mesa de Ayuda</h1>
      <form onSubmit={submit} className="space-y-3">
        <label className="block text-sm text-slate-700">
          Tu nombre
          <input
            value={name}
            onChange={(event) => setName(event.target.value)}
            className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
            autoFocus
          />
        </label>
        <ErrorMessage message={error} />
        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-md bg-indigo-600 px-3 py-2 font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          Ingresar
        </button>
      </form>
    </main>
  );
}
