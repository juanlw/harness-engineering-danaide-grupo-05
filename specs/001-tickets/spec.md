# MDA-1 — Crear y consultar tickets

Historia: MDA-1 (Jira), «Crear y consultar tickets». Listada en la sección «Historias cargadas en Jira» de
[`README.md`](../../README.md); sin URL de Jira.

## Contexto

Mesa de Ayuda es una API para gestionar tickets de soporte con SLA y escalamiento. Esta fase es la base de
las demás: define qué es un ticket y permite crearlo y consultarlo. Un ticket se crea con categoría,
prioridad y descripción. Las fases siguientes (asignar, responder, cerrar, escalar, SLA y reportes) se apoyan
en lo que se defina acá.

Un ticket tiene: identificador único, cliente, categoría, prioridad, descripción, estado, nivel y fecha de
creación. Al crearse queda sin asignar (la asignación es MDA-2).

La prioridad es un conjunto cerrado: Alta, Baja, Media y Crítica. La categoría es otro conjunto cerrado, distinto
del estado: Abierto, Cerrado y En proceso. La descripción tiene como máximo 100 caracteres. El cliente se
identifica mediante un login: quien crea, consulta y lista es quien inició sesión. El cliente del ticket se
toma de la sesión autenticada; no se envía en el cuerpo de la solicitud.

Todos los datos son sintéticos y las fechas van en UTC, en formato ISO 8601 (ver `constitution.md`).

## Historias

- Como **cliente**, quiero crear un ticket indicando categoría, prioridad y descripción, para que mi pedido
  de soporte quede registrado a mi nombre.
- Como **cliente**, quiero consultar uno de mis tickets por su identificador, para ver sus datos.
- Como **cliente**, quiero listar mis tickets, para ver los que registré.

## Criterios

- **R1.** Cuando se recibe una solicitud válida de creación de ticket con categoría, prioridad y descripción,
  el sistema deberá crear el ticket asociado al cliente autenticado y devolver sus datos, incluido un
  identificador único.
- **R2.** Cuando se crea un ticket, el sistema deberá establecer su estado en «abierto».
- **R3.** Cuando se crea un ticket, el sistema deberá establecer su nivel en 1.
- **R4.** Cuando se crea un ticket, el sistema deberá registrar su fecha de creación en UTC, en formato
  ISO 8601.
- **R5.** Si a la solicitud de creación le falta categoría, prioridad o descripción, entonces el sistema
  deberá rechazarla sin crear el ticket e indicar qué campos faltan.
- **R6.** Cuando el cliente que inició sesión consulta por identificador un ticket propio que existe, el
  sistema deberá devolver su cliente, categoría, prioridad, descripción, estado, nivel y fecha de creación.
- **R7.** Si se consulta un identificador de ticket que no existe, entonces el sistema deberá indicar que el
  ticket no existe, sin devolver datos.
- **R8.** Cuando el cliente que inició sesión solicita el listado de tickets, el sistema deberá devolver
  únicamente los tickets de ese cliente.
- **R9.** Cuando el cliente que inició sesión no tiene tickets y solicita el listado, el sistema deberá
  devolver un listado vacío.
- **R10.** Si la prioridad no es Alta, Baja, Media ni Crítica, entonces el sistema deberá rechazar la
  solicitud de creación sin crear el ticket.
- **R11.** Si la descripción supera los 100 caracteres, entonces el sistema deberá rechazar la solicitud de
  creación sin crear el ticket.
- **R12.** Si el cliente que inició sesión consulta un ticket que existe y pertenece a otro cliente, entonces
  el sistema deberá responder 404 indicando que el ticket no existe, sin devolver datos del ticket.
- **R13.** Si la categoría no es Abierto, Cerrado ni En proceso, entonces el sistema deberá rechazar la
  solicitud de creación sin crear el ticket.
- **R14.** Cuando se recibe una solicitud de creación, consulta o listado sin autenticación válida, el
  sistema deberá responder 401 y no deberá crear ni devolver ningún ticket.

## Fuera de alcance

- Asignar y responder tickets (MDA-2), cerrar (MDA-3), escalar de nivel (MDA-5), SLA y vencimientos
  (MDA-4 y MDA-6) y reportes (MDA-7).
- Roles de atención y de operaciones, y sus permisos. La consulta de un cliente al ticket de otro cliente
  queda en R12.
- Filtros, orden y paginación del listado.
- Modificar o eliminar tickets.
- Decisiones de stack, esquema de datos y forma de los endpoints: se resuelven en el plan, no en este spec.
  El código 404 de R12 ya está decidido.

## Preguntas abiertas

Ninguna.
