import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

// Las pruebas usan la API real a través del proxy del front (/api). Cada prueba usa un cliente propio para
// no depender de los datos de otras.
function uniqueName(prefix: string) {
  return `${prefix}-${Date.now()}-${Math.floor(Math.random() * 1e6)}`;
}

async function apiLogin(request: APIRequestContext, name: string, role: "client" | "agent") {
  const response = await request.post("/api/login", { data: { client: name, role } });
  expect(response.ok()).toBeTruthy();
  return (await response.json()).token as string;
}

async function apiCreate(request: APIRequestContext, token: string, description: string, priority = "Alta") {
  const response = await request.post("/api/tickets", {
    headers: { Authorization: `Bearer ${token}` },
    data: { category: "Abierto", priority, description },
  });
  expect(response.status()).toBe(201);
  return response.json();
}

async function apiAssignAndRespond(request: APIRequestContext, ticketId: string, text?: string) {
  const agent = uniqueName("agente");
  const token = await apiLogin(request, agent, "agent");
  const headers = { Authorization: `Bearer ${token}` };
  expect((await request.post(`/api/tickets/${ticketId}/assign`, { headers, data: { assignee: agent } })).ok()).toBeTruthy();
  if (text) {
    expect((await request.post(`/api/tickets/${ticketId}/responses`, { headers, data: { text } })).status()).toBe(201);
  }
  return agent;
}

async function uiLogin(page: Page, name: string) {
  await page.goto("/");
  await page.getByLabel("Tu nombre").fill(name);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await expect(page.getByRole("button", { name: "Cerrar sesión" })).toBeVisible();
}

function ticketItem(page: Page, description: string) {
  return page.getByRole("list", { name: "Mis tickets" }).getByRole("listitem").filter({ hasText: description });
}

test("test_r1_login_with_name_shows_own_tickets", async ({ page, request }) => {
  const name = uniqueName("cliente");
  const token = await apiLogin(request, name, "client");
  await apiCreate(request, token, "ticket propio e2e");
  await apiCreate(request, await apiLogin(request, uniqueName("otro"), "client"), "ticket ajeno e2e");

  await uiLogin(page, name);

  await expect(ticketItem(page, "ticket propio e2e")).toBeVisible();
  await expect(page.getByText("ticket ajeno e2e")).toHaveCount(0);
});

test("test_r2_and_r3_session_survives_reload_until_logout", async ({ page }) => {
  await uiLogin(page, uniqueName("cliente"));

  await page.reload();
  await expect(page.getByRole("button", { name: "Cerrar sesión" })).toBeVisible();

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await expect(page.getByLabel("Tu nombre")).toBeVisible();
  await page.reload();
  await expect(page.getByLabel("Tu nombre")).toBeVisible();
});

test("test_r4_r5_r6_list_and_detail_show_fields_responses_and_local_dates", async ({ page, request }) => {
  const name = uniqueName("cliente");
  const token = await apiLogin(request, name, "client");
  const ticket = await apiCreate(request, token, "detalle e2e", "Crítica");
  await apiAssignAndRespond(request, ticket.id, "lo estamos viendo e2e");

  await uiLogin(page, name);
  const item = ticketItem(page, "detalle e2e");
  await expect(item).toContainText("Prioridad Crítica");
  await expect(item).toContainText("Estado en proceso");
  await expect(item).toContainText("Nivel 1");

  const times = item.locator("time");
  await expect(times).toHaveCount(2);
  await expect(times.nth(0)).toHaveAttribute("datetime", ticket.first_response_due_at);
  const expectedLocal = new Intl.DateTimeFormat("es-AR", {
    dateStyle: "short",
    timeStyle: "short",
    hourCycle: "h23",
    timeZone: "America/Argentina/Buenos_Aires",
  }).format(new Date(ticket.first_response_due_at));
  await expect(times.nth(0)).toHaveText(expectedLocal);

  await item.click();
  const detail = page.getByRole("region", { name: "Detalle del ticket" });
  await expect(detail.getByRole("list", { name: "Respuestas" })).toContainText("lo estamos viendo e2e");
});

test("test_r8_and_r9_form_validates_and_creates_ticket", async ({ page }) => {
  await uiLogin(page, uniqueName("cliente"));
  const form = page.getByRole("form", { name: "Nuevo ticket" });

  await form.getByLabel("Categoría").selectOption("Abierto");
  await form.getByLabel("Prioridad").selectOption("Media");
  await form.getByLabel("Descripción").fill("x".repeat(101));
  await form.getByRole("button", { name: "Crear ticket" }).click();
  await expect(form.getByRole("list", { name: "Errores del formulario" })).toContainText("más de 100 caracteres");
  await expect(page.getByText("Todavía no tenés tickets.")).toBeVisible();

  await form.getByLabel("Descripción").fill("creado desde el front e2e");
  await form.getByRole("button", { name: "Crear ticket" }).click();
  await expect(ticketItem(page, "creado desde el front e2e")).toContainText("Prioridad Media");
});

test("test_r10_and_r11_close_ticket_in_progress", async ({ page, request }) => {
  const name = uniqueName("cliente");
  const token = await apiLogin(request, name, "client");
  await apiCreate(request, token, "sin asignar e2e");
  const assigned = await apiCreate(request, token, "para cerrar e2e");
  await apiAssignAndRespond(request, assigned.id);

  await uiLogin(page, name);
  const detail = page.getByRole("region", { name: "Detalle del ticket" });

  await ticketItem(page, "sin asignar e2e").click();
  await expect(detail).toContainText("sin asignar e2e");
  await expect(detail.getByRole("button", { name: "Cerrar ticket" })).toHaveCount(0);

  await ticketItem(page, "para cerrar e2e").click();
  await detail.getByRole("button", { name: "Cerrar ticket" }).click();
  await detail.getByRole("button", { name: "Confirmar cierre" }).click();
  await expect(detail.getByTestId("detail-status")).toHaveText("cerrado");
  await expect(ticketItem(page, "para cerrar e2e")).toContainText("Estado cerrado");
});

test("test_r12_api_rejection_is_shown_without_marking_done", async ({ page, request }) => {
  const name = uniqueName("cliente");
  const token = await apiLogin(request, name, "client");
  const ticket = await apiCreate(request, token, "cerrado por otro lado e2e");
  await apiAssignAndRespond(request, ticket.id);

  await uiLogin(page, name);
  await ticketItem(page, "cerrado por otro lado e2e").click();
  const detail = page.getByRole("region", { name: "Detalle del ticket" });
  await expect(detail.getByRole("button", { name: "Cerrar ticket" })).toBeVisible();

  // El ticket se cierra por fuera del front: el cierre desde la pantalla queda rechazado por la API.
  const closed = await request.post(`/api/tickets/${ticket.id}/close`, { headers: { Authorization: `Bearer ${token}` } });
  expect(closed.ok()).toBeTruthy();

  await detail.getByRole("button", { name: "Cerrar ticket" }).click();
  await detail.getByRole("button", { name: "Confirmar cierre" }).click();
  await expect(detail.getByRole("alert")).toContainText("el ticket ya está cerrado");
  await expect(detail.getByTestId("detail-status")).toHaveText("en proceso");
});
