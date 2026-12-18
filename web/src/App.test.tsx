import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { saveSession } from "./session";
import { installFakeApi, makeTicket } from "./testing/fakeApi";

afterEach(() => {
  vi.unstubAllGlobals();
});

function loggedIn(name = "cliente-a") {
  saveSession({ token: `token-${name}`, name });
}

async function openTicket(user: ReturnType<typeof userEvent.setup>, description: string) {
  const list = await screen.findByRole("list", { name: "Mis tickets" });
  await user.click(within(list).getByText(description));
  return screen.findByRole("region", { name: "Detalle del ticket" });
}

async function fillForm(
  user: ReturnType<typeof userEvent.setup>,
  { category, priority, description }: { category?: string; priority?: string; description?: string },
) {
  const form = screen.getByRole("form", { name: "Nuevo ticket" });
  if (category) await user.selectOptions(within(form).getByLabelText("Categoría"), category);
  if (priority) await user.selectOptions(within(form).getByLabelText("Prioridad"), priority);
  if (description !== undefined) {
    const textarea = within(form).getByLabelText("Descripción");
    await user.clear(textarea);
    if (description) await user.click(textarea);
    if (description) await user.paste(description);
  }
  await user.click(within(form).getByRole("button", { name: "Crear ticket" }));
}

describe("login y sesión", () => {
  it("test_r1_login_starts_client_session_and_shows_tickets", async () => {
    const ticket = makeTicket({ description: "impresora trabada" });
    const api = installFakeApi([ticket]);
    const user = userEvent.setup();
    render(<App />);

    await user.type(screen.getByLabelText("Tu nombre"), "cliente-a");
    await user.click(screen.getByRole("button", { name: "Ingresar" }));

    expect(await screen.findByText("impresora trabada")).toBeInTheDocument();
    expect(api.calls[0]).toMatchObject({ method: "POST", path: "/login", body: { client: "cliente-a", role: "client" } });
    const listCall = api.calls.find((call) => call.path === "/tickets" && call.method === "GET");
    expect(listCall?.auth).toBe("Bearer token-cliente-a");
  });

  it("test_r1_login_requires_a_name", async () => {
    const api = installFakeApi();
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole("button", { name: "Ingresar" }));

    expect(screen.getByRole("alert")).toHaveTextContent("Ingresá tu nombre.");
    expect(api.calls).toHaveLength(0);
  });

  it("test_r2_session_survives_page_reload", async () => {
    installFakeApi([makeTicket({ description: "sigue logueado" })]);
    const user = userEvent.setup();
    const first = render(<App />);
    await user.type(screen.getByLabelText("Tu nombre"), "cliente-a");
    await user.click(screen.getByRole("button", { name: "Ingresar" }));
    await screen.findByText("sigue logueado");

    first.unmount();
    render(<App />);

    expect(await screen.findByText("sigue logueado")).toBeInTheDocument();
    expect(screen.queryByLabelText("Tu nombre")).not.toBeInTheDocument();
  });

  it("test_r3_logout_clears_credential_and_returns_to_login", async () => {
    loggedIn();
    installFakeApi();
    const user = userEvent.setup();
    const first = render(<App />);

    await user.click(await screen.findByRole("button", { name: "Cerrar sesión" }));

    expect(screen.getByLabelText("Tu nombre")).toBeInTheDocument();
    expect(localStorage.length).toBe(0);
    first.unmount();
    render(<App />);
    expect(screen.getByLabelText("Tu nombre")).toBeInTheDocument();
  });

  it("test_r12_expired_credential_returns_to_login_with_reason", async () => {
    loggedIn();
    installFakeApi([], (call) =>
      call.path === "/tickets" ? { status: 401, body: { detail: "login requerido" } } : undefined,
    );
    render(<App />);

    expect(await screen.findByLabelText("Tu nombre")).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent("login requerido");
    expect(localStorage.length).toBe(0);
  });
});

describe("mis tickets", () => {
  it("test_r4_list_shows_summary_fields_and_both_due_dates", async () => {
    loggedIn();
    installFakeApi([
      makeTicket({
        description: "no anda el wifi",
        priority: "Crítica",
        status: "en proceso",
        level: 2,
        first_response_due_at: "2026-01-10T13:00:00Z",
        resolution_due_at: "2026-01-10T16:00:00Z",
      }),
    ]);
    render(<App />);

    const list = await screen.findByRole("list", { name: "Mis tickets" });
    const item = within(list).getByRole("listitem");
    expect(item).toHaveTextContent("no anda el wifi");
    expect(item).toHaveTextContent("Prioridad Crítica");
    expect(item).toHaveTextContent("Estado en proceso");
    expect(item).toHaveTextContent("Nivel 2");
    expect(within(item).getByText(/Primera respuesta/)).toBeInTheDocument();
    expect(within(item).getByText(/Resolución/)).toBeInTheDocument();
    const times = within(item).getAllByRole("time" as never);
    expect(times.map((time) => time.getAttribute("datetime"))).toEqual([
      "2026-01-10T13:00:00Z",
      "2026-01-10T16:00:00Z",
    ]);
  });

  it("test_r4_empty_list_says_there_are_no_tickets", async () => {
    loggedIn();
    installFakeApi();
    render(<App />);

    expect(await screen.findByText("Todavía no tenés tickets.")).toBeInTheDocument();
  });

  it("test_r5_selecting_a_ticket_shows_detail_with_responses", async () => {
    loggedIn();
    const ticket = makeTicket({ description: "teclado roto", status: "en proceso", assignee: "agente-1" });
    installFakeApi([ticket], (call) =>
      call.method === "GET" && call.path === `/tickets/${ticket.id}`
        ? {
            body: {
              ...ticket,
              responses: [
                {
                  id: "r-1",
                  ticket_id: ticket.id,
                  author: "agente-1",
                  text: "ya lo estamos viendo",
                  created_at: "2026-01-10T12:30:00Z",
                },
              ],
            },
          }
        : undefined,
    );
    const user = userEvent.setup();
    render(<App />);

    const detail = await openTicket(user, "teclado roto");

    const responses = within(detail).getByRole("list", { name: "Respuestas" });
    expect(responses).toHaveTextContent("ya lo estamos viendo");
    expect(responses).toHaveTextContent("agente-1");
  });

  it("test_r5_detail_without_responses_says_so", async () => {
    loggedIn();
    installFakeApi([makeTicket({ description: "sin novedades" })]);
    const user = userEvent.setup();
    render(<App />);

    const detail = await openTicket(user, "sin novedades");

    expect(within(detail).getByText("Sin respuestas todavía.")).toBeInTheDocument();
  });

  it("test_r6_due_dates_are_shown_in_browser_local_time", async () => {
    loggedIn();
    installFakeApi([
      makeTicket({
        description: "hora local",
        first_response_due_at: "2026-01-10T13:00:00Z",
        resolution_due_at: "2026-01-11T02:30:00Z",
      }),
    ]);
    render(<App />);

    const list = await screen.findByRole("list", { name: "Mis tickets" });
    const [first, resolution] = within(list).getAllByRole("time" as never);
    // Zona de las pruebas: America/Argentina/Buenos_Aires (UTC-3).
    expect(first).toHaveTextContent("10:00");
    expect(first).toHaveTextContent("10/1/26");
    expect(resolution).toHaveTextContent("23:30");
    expect(resolution).toHaveTextContent("10/1/26");
  });

  it("test_r7_breached_deadline_shows_vencido_next_to_it", async () => {
    loggedIn();
    installFakeApi([
      makeTicket({ description: "solo primera", first_response_breached: true }),
      makeTicket({ description: "las dos", first_response_breached: true, resolution_breached: true }),
      makeTicket({ description: "a tiempo" }),
    ]);
    render(<App />);

    const list = await screen.findByRole("list", { name: "Mis tickets" });
    const [onlyFirst, both, onTime] = within(list).getAllByRole("listitem");
    expect(within(onlyFirst).getAllByText("vencido")).toHaveLength(1);
    expect(within(onlyFirst).getByText(/Primera respuesta/).parentElement).toHaveTextContent("vencido");
    expect(within(onlyFirst).getByText(/Resolución/).parentElement).not.toHaveTextContent("vencido");
    expect(within(both).getAllByText("vencido")).toHaveLength(2);
    expect(within(onTime).queryByText("vencido")).not.toBeInTheDocument();
  });
});

describe("crear ticket", () => {
  it("test_r8_valid_form_creates_ticket_and_shows_it_in_list", async () => {
    loggedIn();
    const api = installFakeApi();
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText("Todavía no tenés tickets.");

    await fillForm(user, { category: "Abierto", priority: "Media", description: "no imprime" });

    const list = await screen.findByRole("list", { name: "Mis tickets" });
    expect(within(list).getByText("no imprime")).toBeInTheDocument();
    const post = api.calls.find((call) => call.method === "POST" && call.path === "/tickets");
    expect(post?.body).toEqual({ category: "Abierto", priority: "Media", description: "no imprime" });
    expect(screen.getByLabelText("Descripción")).toHaveValue("");
  });

  it("test_r9_missing_fields_are_not_sent", async () => {
    loggedIn();
    const api = installFakeApi();
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText("Todavía no tenés tickets.");

    await fillForm(user, { description: "" });
    await fillForm(user, { category: "Abierto", description: "falta prioridad" });

    const errors = screen.getByRole("list", { name: "Errores del formulario" });
    expect(errors).toHaveTextContent("Elegí una prioridad.");
    expect(api.calls.filter((call) => call.method === "POST" && call.path === "/tickets")).toHaveLength(0);
  });

  it("test_r9_description_over_100_characters_is_not_sent", async () => {
    loggedIn();
    const api = installFakeApi();
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText("Todavía no tenés tickets.");

    await fillForm(user, { category: "Abierto", priority: "Alta", description: "x".repeat(101) });

    expect(screen.getByText("101/100")).toBeInTheDocument();
    expect(screen.getByRole("list", { name: "Errores del formulario" })).toHaveTextContent(
      "La descripción tiene más de 100 caracteres.",
    );
    expect(api.calls.filter((call) => call.method === "POST" && call.path === "/tickets")).toHaveLength(0);
  });

  it("test_r9_whitespace_description_is_not_sent", async () => {
    loggedIn();
    const api = installFakeApi();
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText("Todavía no tenés tickets.");

    await fillForm(user, { category: "Abierto", priority: "Alta", description: "   " });

    expect(screen.getByRole("list", { name: "Errores del formulario" })).toHaveTextContent("Escribí una descripción.");
    expect(api.calls.filter((call) => call.method === "POST" && call.path === "/tickets")).toHaveLength(0);
  });
});

describe("cerrar ticket", () => {
  it("test_r10_close_is_offered_only_for_tickets_in_progress", async () => {
    loggedIn();
    installFakeApi([
      makeTicket({ description: "sin asignar", status: "abierto" }),
      makeTicket({ description: "asignado", status: "en proceso", assignee: "agente-1" }),
      makeTicket({ description: "terminado", status: "cerrado", assignee: "agente-1" }),
    ]);
    const user = userEvent.setup();
    render(<App />);

    let detail = await openTicket(user, "sin asignar");
    expect(within(detail).queryByRole("button", { name: "Cerrar ticket" })).not.toBeInTheDocument();
    detail = await openTicket(user, "terminado");
    expect(within(detail).queryByRole("button", { name: "Cerrar ticket" })).not.toBeInTheDocument();
    detail = await openTicket(user, "asignado");
    expect(within(detail).getByRole("button", { name: "Cerrar ticket" })).toBeInTheDocument();
  });

  it("test_r11_confirmed_close_shows_ticket_closed", async () => {
    loggedIn();
    const ticket = makeTicket({ description: "para cerrar", status: "en proceso", assignee: "agente-1" });
    const api = installFakeApi([ticket]);
    const user = userEvent.setup();
    render(<App />);

    const detail = await openTicket(user, "para cerrar");
    await user.click(within(detail).getByRole("button", { name: "Cerrar ticket" }));
    expect(api.calls.some((call) => call.path.endsWith("/close"))).toBe(false);
    await user.click(within(detail).getByRole("button", { name: "Confirmar cierre" }));

    await waitFor(() =>
      expect(screen.getByRole("region", { name: "Detalle del ticket" })).toHaveTextContent("Estado cerrado"),
    );
    expect(api.calls.filter((call) => call.path === `/tickets/${ticket.id}/close`)).toHaveLength(1);
    const list = screen.getByRole("list", { name: "Mis tickets" });
    expect(within(list).getByRole("listitem")).toHaveTextContent("Estado cerrado");
    expect(screen.queryByRole("button", { name: "Cerrar ticket" })).not.toBeInTheDocument();
  });

  it("test_r11_cancel_does_not_close", async () => {
    loggedIn();
    const api = installFakeApi([makeTicket({ description: "me arrepiento", status: "en proceso" })]);
    const user = userEvent.setup();
    render(<App />);

    const detail = await openTicket(user, "me arrepiento");
    await user.click(within(detail).getByRole("button", { name: "Cerrar ticket" }));
    await user.click(within(detail).getByRole("button", { name: "Cancelar" }));

    expect(within(detail).getByTestId("detail-status")).toHaveTextContent("en proceso");
    expect(api.calls.some((call) => call.path.endsWith("/close"))).toBe(false);
  });
});

describe("rechazos de la API", () => {
  it("test_r12_rejected_close_shows_reason_and_keeps_status", async () => {
    loggedIn();
    const ticket = makeTicket({ description: "rechazado", status: "en proceso" });
    installFakeApi([ticket], (call) =>
      call.path.endsWith("/close") ? { status: 400, body: { detail: "el ticket no está asignado" } } : undefined,
    );
    const user = userEvent.setup();
    render(<App />);

    const detail = await openTicket(user, "rechazado");
    await user.click(within(detail).getByRole("button", { name: "Cerrar ticket" }));
    await user.click(within(detail).getByRole("button", { name: "Confirmar cierre" }));

    expect(await within(detail).findByRole("alert")).toHaveTextContent("el ticket no está asignado");
    expect(within(detail).getByTestId("detail-status")).toHaveTextContent("en proceso");
  });

  it("test_r12_rejected_create_shows_reason_and_adds_nothing", async () => {
    loggedIn();
    installFakeApi([], (call) =>
      call.method === "POST" && call.path === "/tickets"
        ? { status: 400, body: { missing: ["description"] } }
        : undefined,
    );
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText("Todavía no tenés tickets.");

    await fillForm(user, { category: "Abierto", priority: "Alta", description: "algo" });

    const form = screen.getByRole("form", { name: "Nuevo ticket" });
    expect(await within(form).findByRole("alert")).toHaveTextContent("faltan campos: description");
    expect(screen.getByText("Todavía no tenés tickets.")).toBeInTheDocument();
    expect(within(form).getByLabelText("Descripción")).toHaveValue("algo");
  });

  it("test_r12_rejected_login_shows_reason", async () => {
    installFakeApi([], (call) => (call.path === "/login" ? { status: 400, body: { detail: "rol inválido" } } : undefined));
    const user = userEvent.setup();
    render(<App />);

    await user.type(screen.getByLabelText("Tu nombre"), "cliente-a");
    await user.click(screen.getByRole("button", { name: "Ingresar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("rol inválido");
    expect(localStorage.length).toBe(0);
  });

  it("test_r12_create_done_but_reload_failed_is_not_shown_as_failed", async () => {
    loggedIn();
    let lists = 0;
    installFakeApi([], (call) => {
      if (call.method === "GET" && call.path === "/tickets") {
        lists += 1;
        if (lists > 1) return { status: 500, body: { detail: "error al listar" } };
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);
    await screen.findByText("Todavía no tenés tickets.");

    await fillForm(user, { category: "Abierto", priority: "Alta", description: "quedó creado" });

    const form = screen.getByRole("form", { name: "Nuevo ticket" });
    expect(await screen.findByRole("alert")).toHaveTextContent("error al listar");
    expect(within(form).queryByRole("alert")).not.toBeInTheDocument();
    expect(within(form).getByLabelText("Descripción")).toHaveValue("");
    const list = screen.getByRole("list", { name: "Mis tickets" });
    expect(within(list).getByText("quedó creado")).toBeInTheDocument();
  });

  it("test_r12_close_done_but_reload_failed_still_shows_closed", async () => {
    loggedIn();
    const ticket = makeTicket({ description: "cerrado igual", status: "en proceso" });
    let lists = 0;
    installFakeApi([ticket], (call) => {
      if (call.method === "GET" && call.path === "/tickets") {
        lists += 1;
        if (lists > 1) return { status: 500, body: { detail: "error al listar" } };
      }
      return undefined;
    });
    const user = userEvent.setup();
    render(<App />);

    const detail = await openTicket(user, "cerrado igual");
    await user.click(within(detail).getByRole("button", { name: "Cerrar ticket" }));
    await user.click(within(detail).getByRole("button", { name: "Confirmar cierre" }));

    await waitFor(() => expect(within(detail).getByTestId("detail-status")).toHaveTextContent("cerrado"));
    expect(within(detail).queryByRole("alert")).not.toBeInTheDocument();
    expect(await screen.findByRole("alert")).toHaveTextContent("error al listar");
  });

  it("test_r12_unreachable_api_shows_reason", async () => {
    loggedIn();
    vi.stubGlobal("fetch", vi.fn(async () => Promise.reject(new TypeError("network"))));
    render(<App />);

    expect(await screen.findByRole("alert")).toHaveTextContent("no se pudo conectar con la API");
  });
});
