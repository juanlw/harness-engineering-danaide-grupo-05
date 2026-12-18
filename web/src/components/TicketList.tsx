import type { Ticket } from "../types";
import { SlaDates } from "./SlaDates";

interface Props {
  tickets: Ticket[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}

export function TicketList({ tickets, selectedId, onSelect }: Props) {
  if (tickets.length === 0) {
    return <p className="text-sm text-slate-500">Todavía no tenés tickets.</p>;
  }
  return (
    <ul aria-label="Mis tickets" className="space-y-2">
      {tickets.map((ticket) => (
        <li key={ticket.id}>
          <button
            type="button"
            onClick={() => onSelect(ticket.id)}
            aria-current={ticket.id === selectedId ? "true" : undefined}
            className={`w-full rounded-lg border bg-white p-3 text-left hover:border-indigo-400 ${
              ticket.id === selectedId ? "border-indigo-500" : "border-slate-200"
            }`}
          >
            <p className="font-medium text-slate-800">{ticket.description}</p>
            <p className="mt-1 text-sm text-slate-600">
              Prioridad <strong>{ticket.priority}</strong> · Estado <strong>{ticket.status}</strong> · Nivel{" "}
              <strong>{ticket.level}</strong>
            </p>
            <div className="mt-2">
              <SlaDates ticket={ticket} />
            </div>
          </button>
        </li>
      ))}
    </ul>
  );
}
