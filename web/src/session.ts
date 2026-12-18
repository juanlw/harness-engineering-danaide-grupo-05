import type { Session } from "./types";

const KEY = "mesa-de-ayuda.session";

export function loadSession(): Session | null {
  const raw = localStorage.getItem(KEY);
  if (raw === null) return null;
  try {
    const data = JSON.parse(raw);
    if (typeof data?.token === "string" && typeof data?.name === "string") {
      return { token: data.token, name: data.name };
    }
  } catch {
    // Valor corrupto: se descarta.
  }
  localStorage.removeItem(KEY);
  return null;
}

export function saveSession(session: Session): void {
  localStorage.setItem(KEY, JSON.stringify(session));
}

export function clearSession(): void {
  localStorage.removeItem(KEY);
}
