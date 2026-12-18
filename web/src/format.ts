const FORMATTER = new Intl.DateTimeFormat("es-AR", {
  dateStyle: "short",
  timeStyle: "short",
  hourCycle: "h23",
});

/** Fecha ISO 8601 de la API (UTC) en la hora local del navegador. */
export function formatLocal(iso: string): string {
  return FORMATTER.format(new Date(iso));
}
