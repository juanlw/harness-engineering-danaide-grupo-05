import { useState, type FormEvent } from "react";
import { CATEGORIES, MAX_DESCRIPTION_LENGTH, PRIORITIES, type Category, type NewTicket, type Priority } from "../types";
import { ErrorMessage } from "./ErrorMessage";

interface Props {
  onCreate: (ticket: NewTicket) => Promise<void>;
}

export function validate(category: string, priority: string, description: string): string[] {
  const problems: string[] = [];
  if (category === "") problems.push("Elegí una categoría.");
  if (priority === "") problems.push("Elegí una prioridad.");
  if (description.trim() === "") problems.push("Escribí una descripción.");
  if (description.length > MAX_DESCRIPTION_LENGTH) {
    problems.push(`La descripción tiene más de ${MAX_DESCRIPTION_LENGTH} caracteres.`);
  }
  return problems;
}

export function NewTicketForm({ onCreate }: Props) {
  const [category, setCategory] = useState<Category | "">("");
  const [priority, setPriority] = useState<Priority | "">("");
  const [description, setDescription] = useState("");
  const [problems, setProblems] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const found = validate(category, priority, description);
    setProblems(found);
    setError(null);
    if (found.length > 0 || category === "" || priority === "") return;
    setBusy(true);
    try {
      await onCreate({ category, priority, description });
      setCategory("");
      setPriority("");
      setDescription("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo crear el ticket.");
    } finally {
      setBusy(false);
    }
  }

  const tooLong = description.length > MAX_DESCRIPTION_LENGTH;

  return (
    <form onSubmit={submit} aria-label="Nuevo ticket" className="space-y-3 rounded-xl bg-white p-5 shadow" noValidate>
      <h2 className="text-lg font-semibold text-slate-800">Nuevo ticket</h2>
      <div className="grid grid-cols-2 gap-3">
        <label className="text-sm text-slate-700">
          Categoría
          <select
            value={category}
            onChange={(event) => setCategory(event.target.value as Category | "")}
            className="mt-1 w-full rounded-md border border-slate-300 px-2 py-2"
          >
            <option value="">Elegí…</option>
            {CATEGORIES.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm text-slate-700">
          Prioridad
          <select
            value={priority}
            onChange={(event) => setPriority(event.target.value as Priority | "")}
            className="mt-1 w-full rounded-md border border-slate-300 px-2 py-2"
          >
            <option value="">Elegí…</option>
            {PRIORITIES.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </label>
      </div>
      <label className="block text-sm text-slate-700">
        Descripción
        <textarea
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          rows={3}
          className="mt-1 w-full rounded-md border border-slate-300 px-3 py-2"
        />
      </label>
      <p className={`text-right text-xs ${tooLong ? "text-red-600" : "text-slate-500"}`}>
        {description.length}/{MAX_DESCRIPTION_LENGTH}
      </p>
      {problems.length > 0 && (
        <ul aria-label="Errores del formulario" className="list-inside list-disc text-sm text-red-700">
          {problems.map((problem) => (
            <li key={problem}>{problem}</li>
          ))}
        </ul>
      )}
      <ErrorMessage message={error} />
      <button
        type="submit"
        disabled={busy}
        className="rounded-md bg-indigo-600 px-4 py-2 font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
      >
        Crear ticket
      </button>
    </form>
  );
}
