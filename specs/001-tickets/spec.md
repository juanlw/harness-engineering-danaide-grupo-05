# MDA-1 — Crear y consultar tickets

Historia: MDA-1 (Jira), «Crear y consultar tickets». Listada en la sección «Historias cargadas en Jira» de
[`README.md`](../../README.md); sin URL de Jira.

## Contexto

Mesa de Ayuda es una API para gestionar tickets de soporte con SLA y escalamiento. Esta fase es la base de
las demás: define qué es un ticket y permite crearlo y consultarlo. Un ticket se crea con cliente, categoría,
prioridad y descripción. Las fases siguientes (asignar, responder, cerrar, escalar, SLA y reportes) se apoyan
en lo que se defina acá.

Un ticket tiene: identificador único, cliente, categoría, prioridad, descripción, estado, nivel y fecha de
creación. Al crearse queda sin asignar (la asignación es MDA-2).

Todos los datos son sintéticos y las fechas van en UTC, en formato ISO 8601 (ver `constitution.md`).

## Historias

- Como **cliente**, quiero crear un ticket indicando cliente, categoría, prioridad y descripción, para que mi
  pedido de soporte quede registrado.
- Como **cliente**, quiero consultar uno de mis tickets por su identificador, para ver sus datos.
- Como **cliente**, quiero listar mis tickets, para ver los que registré.

## Criterios

- **R1.** Cuando se recibe una solicitud válida de creación de ticket con cliente, categoría, prioridad y
  descripción, el sistema deberá crear el ticket y devolver sus datos, incluido un identificador único.
- **R2.** Cuando se crea un ticket, el sistema deberá establecer su estado en «abierto».
- **R3.** Cuando se crea un ticket, el sistema deberá establecer su nivel en 1.
- **R4.** Cuando se crea un ticket, el sistema deberá registrar su fecha de creación en UTC, en formato
  ISO 8601.
- **R5.** Si a la solicitud de creación le falta cliente, categoría, prioridad o descripción, entonces el
  sistema deberá rechazarla sin crear el ticket e indicar qué campos faltan.
- **R6.** Cuando un cliente consulta por su identificador un ticket propio que existe, el sistema deberá
  devolver su cliente, categoría, prioridad, descripción, estado, nivel y fecha de creación.
- **R7.** Si se consulta un identificador de ticket que no existe, entonces el sistema deberá indicar que el
  ticket no existe, sin devolver datos.
- **R8.** Cuando un cliente solicita el listado de tickets, el sistema deberá devolver únicamente los tickets
  de ese cliente.
- **R9.** Cuando un cliente sin tickets solicita el listado, el sistema deberá devolver un listado vacío.

## Fuera de alcance

- Asignar y responder tickets (MDA-2), cerrar (MDA-3), escalar de nivel (MDA-5), SLA y vencimientos
  (MDA-4 y MDA-6) y reportes (MDA-7).
- Ver tickets de otros clientes: roles de atención y de operaciones, y sus permisos.
- Filtros, orden y paginación del listado.
- Modificar o eliminar tickets.
- Validar los valores de categoría y de prioridad (ver preguntas abiertas).
- Decisiones de stack, esquema de datos y forma de los endpoints: se resuelven en el plan, no en este spec.

## Preguntas abiertas

1. ¿Cuáles son las prioridades válidas? Mientras no se definan, el sistema no puede rechazar una prioridad
   inválida. MDA-4 las necesita para definir los SLA.
2. ¿Las categorías son texto libre o un conjunto cerrado? Mismo efecto: sin esto no hay criterio de rechazo
   por categoría inválida.
3. ¿Cómo se identifica al cliente que consulta? R6 y R8 suponen un cliente autenticado; falta definir si el
   campo «cliente» de la creación debe coincidir con él o se toma de la autenticación.
4. ¿Qué responde el sistema al consultar el ticket existente de otro cliente? ¿Igual que uno inexistente
   (R7) o un rechazo por falta de permiso?
5. ¿Hay longitud mínima o máxima de la descripción?
