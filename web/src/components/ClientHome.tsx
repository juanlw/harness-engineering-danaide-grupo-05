import { useCallback, useEffect, useState } from "react";
import { ApiError, closeTicket, createTicket, getTicket, listTickets } from "../api";
import type { NewTicket, Session, Ticket } from "../types";
import { ErrorMessage } from "./ErrorMessage";
import { NewTicketForm } from "./NewTicketForm";
import { TicketDetail } from "./TicketDetail";
import { TicketList } from "./TicketList";

interface Props {
  session: Session;
  onLogout: (reason?: string) => void;
}

export function ClientHome({ session, onLogout }: Props) {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [selected, setSelected] = useState<Ticket | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handle = useCallback(
    (err: unknown) => {
      if (err instanceof ApiError && err.status === 401) {
        onLogout(`Tu sesión ya no es válida (${err.message}). Ingresá de nuevo.`);
        return;
      }
      setError(err instanceof Error ? err.message : "Ocurrió un error.");
    },
    [onLogout],
  );

  const refresh = useCallback(async () => {
    setTickets(await listTickets(session.token));
  }, [session.token]);

  useEffect(() => {
    refresh().catch(handle);
  }, [refresh, handle]);

  async function select(id: string) {
    setError(null);
    try {
      setSelected(await getTicket(session.token, id));
    } catch (err) {
      handle(err);
    }
  }

  // Si la operación sale bien y falla lo que se recarga después, el error va a la página: la operación
  // quedó hecha y el formulario o el detalle no la muestran como fallida.
  async function create(ticket: NewTicket) {
    const created = await createTicket(session.token, ticket);
    setTickets((current) => [...current.filter((item) => item.id !== created.id), created]);
    setSelected(created);
    refresh().catch(handle);
  }

  async function close(id: string) {
    const closed = await closeTicket(session.token, id);
    setTickets((current) => current.map((item) => (item.id === id ? { ...item, ...closed } : item)));
    setSelected((current) => (current ? { ...current, ...closed, responses: current.responses } : closed));
    refresh().catch(handle);
  }

  return (
    <div className="mx-auto max-w-5xl p-6">
      <header className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-slate-800">Mesa de Ayuda</h1>
        <div className="flex items-center gap-3 text-sm">
          <span className="text-slate-600">
            Hola, <strong>{session.name}</strong>
          </span>
          <button type="button" onClick={() => onLogout()} className="rounded-md border border-slate-300 px-3 py-1.5">
            Cerrar sesión
          </button>
        </div>
      </header>
      <ErrorMessage message={error} />
      <div className="mt-4 grid gap-6 md:grid-cols-2">
        <section className="space-y-4">
          <NewTicketForm onCreate={create} />
          <div>
            <h2 className="mb-2 text-lg font-semibold text-slate-800">Mis tickets</h2>
            <TicketList tickets={tickets} selectedId={selected?.id ?? null} onSelect={select} />
          </div>
        </section>
        <div>
          {selected ? (
            <TicketDetail key={selected.id} ticket={selected} onClose={close} />
          ) : (
            <p className="text-sm text-slate-500">Elegí un ticket para ver su detalle.</p>
          )}
        </div>
      </div>
    </div>
  );
}
