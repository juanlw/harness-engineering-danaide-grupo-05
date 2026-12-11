# MDA-3 — Cerrar tickets

Historia: MDA-3 (Jira), «Cerrar tickets». Listada en la sección «Historias cargadas en Jira» de
[`README.md`](../../README.md); sin URL de Jira.

## Contexto

Mesa de Ayuda ya permite crear, consultar, asignar y responder tickets (MDA-1 y MDA-2). Esta fase agrega
el cierre del ticket.

Estados conocidos hasta acá: `abierto` (al crear) y `en proceso` (al asignar). Al cerrar, el estado pasa a
`cerrado`. La categoría del ticket (conjunto cerrado de MDA-1: Abierto, Cerrado, En proceso) **no** se
modifica al cerrar: es un campo distinto del estado.

Quién puede cerrar:
- el **cliente dueño** del ticket, o
- el **agente asignado** a ese ticket.

Solo se cierra un ticket que está asignado (estado `en proceso`). No se cierra uno sin asignar (`abierto`).
Cerrar un ticket ya cerrado se rechaza. Sobre un ticket cerrado no se puede asignar ni responder.

Códigos: sin autenticación **401**; ticket inexistente **404**; rechazos de permiso o de reglas de cierre
**400** (igual que en MDA-2).

Todos los datos son sintéticos (ver `constitution.md`).

## Historias

- Como **agente asignado**, quiero cerrar un ticket, para dar por terminada la atención.
- Como **cliente dueño**, quiero cerrar mi ticket asignado, para indicar que el pedido quedó resuelto.

## Criterios

- **R1.** Cuando el cliente dueño o el agente asignado cierra un ticket existente que está en `en proceso`,
  el sistema deberá establecer su estado en `cerrado` y devolver los datos del ticket.
- **R2.** Cuando se cierra un ticket, el sistema no deberá modificar su categoría.
- **R3.** Si el ticket no tiene asignado (estado `abierto`) y se intenta cerrar, entonces el sistema deberá
  responder 400 sin modificar el ticket.
- **R4.** Si el ticket ya está en `cerrado` y se intenta cerrar de nuevo, entonces el sistema deberá
  responder 400 sin modificar el ticket.
- **R5.** Si quien solicita el cierre no es el cliente dueño ni el agente asignado, entonces el sistema
  deberá responder 400 sin modificar el ticket.
- **R6.** Si se intenta cerrar un ticket que no existe, entonces el sistema deberá responder 404 sin
  modificar nada.
- **R7.** Cuando se recibe una solicitud de cierre sin autenticación válida, el sistema deberá responder
  401 y no deberá modificar el ticket.
- **R8.** Si se intenta asignar un ticket cuyo estado es `cerrado`, entonces el sistema deberá responder
  400 sin modificar el ticket.
- **R9.** Si se intenta responder un ticket cuyo estado es `cerrado`, entonces el sistema deberá
  responder 400 sin crear la respuesta.

## Fuera de alcance

- Reabrir un ticket cerrado.
- Escalar de nivel (MDA-5), SLA y vencimientos (MDA-4 y MDA-6) y reportes (MDA-7).
- Cambiar la categoría al cerrar.
- Motivo de cierre, resolución formal u otros campos nuevos.
- Roles de operaciones más allá de cliente y agente.
- Decisiones de stack, esquema de datos y forma de los endpoints: se resuelven en el plan, no en este spec.
  Los códigos 401, 400 y 404 de esta fase ya están decididos.

## Preguntas abiertas

Ninguna.
