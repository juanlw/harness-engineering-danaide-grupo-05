import { formatLocal } from "../format";
import type { Ticket } from "../types";

function Deadline({ label, due, breached }: { label: string; due: string; breached: boolean }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-slate-500">{label}:</span>
      <time dateTime={due}>{formatLocal(due)}</time>
      {breached && (
        <span className="rounded-full bg-red-100 px-2 py-0.5 text-xs font-semibold text-red-700">vencido</span>
      )}
    </div>
  );
}

export function SlaDates({ ticket }: { ticket: Ticket }) {
  return (
    <div className="space-y-1 text-sm">
      <Deadline
        label="Primera respuesta"
        due={ticket.first_response_due_at}
        breached={ticket.first_response_breached}
      />
      <Deadline label="Resolución" due={ticket.resolution_due_at} breached={ticket.resolution_breached} />
    </div>
  );
}
