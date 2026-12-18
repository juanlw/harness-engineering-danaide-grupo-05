import { useState } from "react";
import { formatLocal } from "../format";
import type { Ticket } from "../types";
import { ErrorMessage } from "./ErrorMessage";
import { SlaDates } from "./SlaDates";

interface Props {
  ticket: Ticket;
  onClose: (id: string) => Promise<void>;
}

export function TicketDetail({ ticket, onClose }: Props) {
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const responses = ticket.responses ?? [];

  async function confirmClose() {
    setBusy(true);
    setError(null);
    try {
      await onClose(ticket.id);
      setConfirming(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cerrar el ticket.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label="Detalle del ticket" className="space-y-4 rounded-xl bg-white p-5 shadow">
      <header>
        <h2 className="text-lg font-semibold text-slate-800">{ticket.description}</h2>
        <p className="text-sm text-slate-600">
          {ticket.category} · Prioridad {ticket.priority} · Nivel {ticket.level} · Estado{" "}
          <strong data-testid="detail-status">{ticket.status}</strong>
        </p>
      </header>

      <SlaDates ticket={ticket} />

      <div>
        <h3 className="mb-2 font-medium text-slate-700">Respuestas</h3>
        {responses.length === 0 ? (
          <p className="text-sm text-slate-500">Sin respuestas todavía.</p>
        ) : (
          <ol aria-label="Respuestas" className="space-y-2">
            {responses.map((response) => (
              <li key={response.id} className="rounded-md bg-slate-100 px-3 py-2 text-sm">
                <p>{response.text}</p>
                <p className="mt-1 text-xs text-slate-500">
                  {response.author} · {formatLocal(response.created_at)}
                </p>
              </li>
            ))}
          </ol>
        )}
      </div>

      <ErrorMessage message={error} />

      {ticket.status === "en proceso" &&
        (confirming ? (
          <div className="flex items-center gap-2">
            <span className="text-sm text-slate-700">¿Confirmás el cierre del ticket?</span>
            <button
              type="button"
              onClick={confirmClose}
              disabled={busy}
              className="rounded-md bg-red-600 px-3 py-1.5 text-sm font-medium text-white disabled:opacity-50"
            >
              Confirmar cierre
            </button>
            <button
              type="button"
              onClick={() => setConfirming(false)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            >
              Cancelar
            </button>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => setConfirming(true)}
            className="rounded-md border border-red-300 px-3 py-1.5 text-sm font-medium text-red-700 hover:bg-red-50"
          >
            Cerrar ticket
          </button>
        ))}
    </section>
  );
}
