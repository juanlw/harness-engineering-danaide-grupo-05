import type { NewTicket, Session, Ticket } from "./types";

const BASE = "/api";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function reason(status: number, body: unknown): string {
  if (body && typeof body === "object") {
    const data = body as { detail?: unknown; missing?: unknown };
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.missing) && data.missing.length > 0) {
      return `faltan campos: ${data.missing.join(", ")}`;
    }
  }
  return `la API respondió ${status}`;
}

async function request<T>(path: string, init: RequestInit = {}, token?: string): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  let response: Response;
  try {
    response = await fetch(`${BASE}${path}`, { ...init, headers });
  } catch {
    throw new ApiError("no se pudo conectar con la API", 0);
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(reason(response.status, body), response.status);
  return body as T;
}

export async function login(name: string): Promise<Session> {
  const data = await request<{ token: string; client: string }>("/login", {
    method: "POST",
    body: JSON.stringify({ client: name, role: "client" }),
  });
  return { token: data.token, name: data.client };
}

export function listTickets(token: string): Promise<Ticket[]> {
  return request<Ticket[]>("/tickets", {}, token);
}

export function getTicket(token: string, id: string): Promise<Ticket> {
  return request<Ticket>(`/tickets/${encodeURIComponent(id)}`, {}, token);
}

export function createTicket(token: string, ticket: NewTicket): Promise<Ticket> {
  return request<Ticket>("/tickets", { method: "POST", body: JSON.stringify(ticket) }, token);
}

export function closeTicket(token: string, id: string): Promise<Ticket> {
  return request<Ticket>(`/tickets/${encodeURIComponent(id)}/close`, { method: "POST" }, token);
}
