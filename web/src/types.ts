export type Priority = "Crítica" | "Alta" | "Media" | "Baja";
export type Category = "Abierto" | "Cerrado" | "En proceso";
export type Status = "abierto" | "en proceso" | "cerrado";

export const CATEGORIES: Category[] = ["Abierto", "Cerrado", "En proceso"];
export const PRIORITIES: Priority[] = ["Crítica", "Alta", "Media", "Baja"];
export const MAX_DESCRIPTION_LENGTH = 100;

export interface TicketResponse {
  id: string;
  ticket_id: string;
  author: string;
  text: string;
  created_at: string;
}

export interface Ticket {
  id: string;
  client: string;
  category: Category;
  priority: Priority;
  description: string;
  status: Status;
  level: number;
  created_at: string;
  assignee: string | null;
  first_response_due_at: string;
  resolution_due_at: string;
  first_response_breached: boolean;
  resolution_breached: boolean;
  responses?: TicketResponse[];
}

export interface NewTicket {
  category: Category;
  priority: Priority;
  description: string;
}

export interface Session {
  token: string;
  name: string;
}
