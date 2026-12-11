# MDA-2 — Asignar y responder tickets

Historia: MDA-2 (Jira), «Asignar y responder tickets». Listada en la sección «Historias cargadas en Jira» de
[`README.md`](../../README.md); sin URL de Jira.

## Contexto

Mesa de Ayuda ya permite crear y consultar tickets (MDA-1). Esta fase agrega asignación a un agente y
respuestas sobre el ticket.

La API distingue roles. En esta fase:
- **cliente:** crea y consulta sus tickets (MDA-1); no asigna ni responde.
- **agente:** asigna tickets a un agente identificado (login) y responde solo si es el asignado.

Una respuesta es un mensaje de texto del agente, con fecha de creación en UTC ISO 8601, asociado al ticket.
Un ticket puede tener varias respuestas. Al asignar, el estado del ticket pasa a `en proceso` (mismo estilo
que el estado inicial `abierto` de MDA-1). Responder no cambia el estado. Cerrar el ticket queda en MDA-3.

Todos los datos son sintéticos (ver `constitution.md`).

## Historias

- Como **agente**, quiero asignar un ticket a un agente identificado, para que alguien se haga cargo.
- Como **agente asignado**, quiero responder un ticket con un mensaje, para dejar constancia de la atención.
- Como **cliente**, quiero ver las respuestas de mis tickets al consultarlos, para seguir la conversación.

## Criterios

- **R1.** Cuando un agente autenticado asigna un ticket existente a un agente identificado, el sistema
  deberá registrar ese agente como asignado y devolver los datos del ticket, incluido el asignado.
- **R2.** Cuando se asigna un ticket, el sistema deberá establecer su estado en `en proceso`.
- **R3.** Si quien solicita la asignación no es un agente, entonces el sistema deberá rechazarla sin
  modificar el ticket.
- **R4.** Si se intenta asignar un ticket que no existe, entonces el sistema deberá responder 404 sin
  modificar nada.
- **R5.** Cuando el agente asignado a un ticket envía una respuesta con texto no vacío, el sistema deberá
  crear la respuesta asociada al ticket, con autor, texto y fecha de creación en UTC ISO 8601, y
  devolverla.
- **R6.** Cuando un ticket tiene varias respuestas y se consultan, el sistema deberá devolverlas todas,
  ordenadas de la más antigua a la más reciente.
- **R7.** Si el ticket no tiene asignado y se intenta responder, entonces el sistema deberá rechazar la
  respuesta sin crearla.
- **R8.** Si un agente autenticado que no es el asignado intenta responder, entonces el sistema deberá
  rechazar la respuesta sin crearla.
- **R9.** Si un cliente intenta asignar o responder, entonces el sistema deberá rechazar la solicitud sin
  modificar el ticket ni crear respuestas.
- **R10.** Cuando se recibe una solicitud de asignación o de respuesta sin autenticación válida, el sistema
  deberá responder 401 y no deberá modificar el ticket ni crear respuestas.
- **R11.** Si a la respuesta le falta el texto o el texto está vacío, entonces el sistema deberá rechazarla
  sin crear la respuesta.
- **R12.** Cuando un cliente consulta uno de sus tickets, el sistema deberá incluir las respuestas de ese
  ticket en la respuesta de la consulta.

## Fuera de alcance

- Cerrar tickets (MDA-3), escalar de nivel (MDA-5), SLA y vencimientos (MDA-4 y MDA-6) y reportes (MDA-7).
- Reasignar un ticket ya asignado, desasignar, o cambiar el asignado.
- Respuestas del cliente; edición o borrado de respuestas.
- Listado de tickets para agentes (filtros, colas, “mis asignados”).
- Roles de operaciones y permisos más allá de cliente y agente.
- Decisiones de stack, esquema de datos y forma de los endpoints: se resuelven en el plan, no en este spec.

## Preguntas abiertas

1. ¿Hay longitud máxima para el texto de una respuesta? (en MDA-1 la descripción del ticket tiene tope de 100).
2. ¿Un agente puede consultar un ticket por id aunque no sea el asignado, solo para asignarlo?
3. ¿Qué código HTTP exacto usan R3, R7, R8 y R9 (403 vs 400)? Se puede fijar en el plan si el equipo no lo define acá.
