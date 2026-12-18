import { vi } from "vitest";
import type { Ticket } from "../types";

export interface Call {
  method: string;
  path: string;
  body: unknown;
  auth: string | null;
}

type Handler = (call: Call) => { status?: number; body: unknown } | undefined;

let counter = 0;

export function makeTicket(overrides: Partial<Ticket> = {}): Ticket {
  counter += 1;
  return {
    id: `00000000-0000-4000-8000-${String(counter).padStart(12, "0")}`,
    client: "cliente-a",
    category: "Abierto",
    priority: "Alta",
    description: `pantalla en negro ${counter}`,
    status: "abierto",
    level: 1,
    created_at: "2026-01-10T12:00:00Z",
    assignee: null,
    first_response_due_at: "2026-01-10T16:00:00Z",
    resolution_due_at: "2026-01-10T20:00:00Z",
    first_response_breached: false,
    resolution_breached: false,
    ...overrides,
  };
}

/**
 * API simulada en memoria para los tests de componentes. Responde como la API real a login, listado,
 * detalle, creación y cierre; un handler extra puede pisar cualquier respuesta.
 */
export function installFakeApi(initial: Ticket[] = [], override?: Handler) {
  const tickets = new Map(initial.map((ticket) => [ticket.id, { ...ticket }]));
  const calls: Call[] = [];

  const fetchMock = vi.fn(async (input: RequestInfo | URL, init: RequestInit = {}) => {
    const url = typeof input === "string" ? input : input.toString();
    const path = url.replace(/^\/api/, "");
    const method = (init.method ?? "GET").toUpperCase();
    const headers = (init.headers ?? {}) as Record<string, string>;
    const body = init.body ? JSON.parse(String(init.body)) : null;
    const call: Call = { method, path, body, auth: headers.Authorization ?? null };
    calls.push(call);

    const reply = (status: number, data: unknown) =>
      new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });

    const custom = override?.(call);
    if (custom) return reply(custom.status ?? 200, custom.body);

    if (method === "POST" && path === "/login") {
      return reply(200, { token: `token-${body.client}`, client: body.client, role: body.role });
    }
    if (method === "GET" && path === "/tickets") {
      return reply(200, [...tickets.values()]);
    }
    if (method === "POST" && path === "/tickets") {
      const created = makeTicket({ ...body, client: "cliente-a" });
      tickets.set(created.id, created);
      return reply(201, created);
    }
    const detail = path.match(/^\/tickets\/([^/]+)$/);
    if (method === "GET" && detail) {
      const ticket = tickets.get(decodeURIComponent(detail[1]));
      return ticket ? reply(200, { responses: [], ...ticket }) : reply(404, { detail: "el ticket no existe" });
    }
    const close = path.match(/^\/tickets\/([^/]+)\/close$/);
    if (method === "POST" && close) {
      const ticket = tickets.get(decodeURIComponent(close[1]));
      if (!ticket) return reply(404, { detail: "el ticket no existe" });
      ticket.status = "cerrado";
      return reply(200, ticket);
    }
    return reply(404, { detail: "ruta no simulada" });
  });

  vi.stubGlobal("fetch", fetchMock);
  return { calls, tickets, fetchMock };
}
