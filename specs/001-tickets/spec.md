# Spec 001 – Crear y consultar tickets

- **Historia:** MDA-1 – Crear y consultar tickets
- **Fase:** 001 (primera sin marcar de `specs/backlog.md`)
- **Constitución:** `constitution.md`

## Contexto

Mesa de Ayuda es una API para gestionar tickets de soporte con SLA y escalamiento. Esta fase es la base
de todas las demás: define qué es un ticket y permite crearlo y consultarlo. Un ticket se crea con
cliente, categoría, prioridad y descripción. Las fases siguientes (asignar, responder, cerrar, escalar,
SLA y reportes) se apoyan en lo que se defina acá.

Todos los datos son sintéticos y las fechas van en UTC, en formato ISO 8601 (ver `constitution.md`).

## Historias

- Como **cliente**, quiero crear un ticket indicando mi identificador, la categoría, la prioridad y una
  descripción, para que mi pedido de soporte quede registrado.
- Como **cliente**, quiero consultar un ticket por su identificador, para ver sus datos.
- Como **cliente**, quiero listar tickets, para ver los tickets registrados.

## Criterios de aceptación (EARS)

Un ticket tiene: identificador único, cliente, categoría, prioridad, descripción y fecha de creación.

- **R1.** Cuando se recibe una solicitud válida de creación de ticket con cliente, categoría, prioridad y
  descripción, el sistema deberá crear el ticket y devolver sus datos, incluido un identificador único.
- **R2.** Cuando se crea un ticket, el sistema deberá registrar su fecha de creación en UTC, en formato
  ISO 8601.
- **R3.** Si a la solicitud de creación le falta cliente, categoría, prioridad o descripción, entonces el
  sistema deberá rechazarla, no deberá crear el ticket e indicará qué campos faltan.
- **R4.** Si la categoría o la prioridad de la solicitud no es un valor permitido, entonces el sistema
  deberá rechazar la solicitud, no deberá crear el ticket e indicará qué campo es inválido.
- **R5.** Cuando se consulta un ticket por su identificador y existe, el sistema deberá devolver su
  cliente, categoría, prioridad, descripción y fecha de creación.
- **R6.** Cuando se solicita el listado de tickets, el sistema deberá devolver los tickets registrados.
- **R7.** Cuando no hay tickets registrados y se solicita el listado, el sistema deberá devolver un
  listado vacío.

## Fuera de alcance

- Asignar y responder tickets (MDA-2), cerrar (MDA-3), escalar de nivel (MDA-5), SLA y vencimientos
  (MDA-4 y MDA-6) y reportes (MDA-7).
- Estado y nivel del ticket: se definen en la fase que los necesite.
- Filtros y paginación del listado.
- Modificar o eliminar tickets.
- Roles y permisos finos: esta fase asume un usuario autenticado, sin distinguir qué rol puede crear o
  consultar.
- Decisiones de stack, esquema de datos y forma de los endpoints: se resuelven en el plan, no en este spec.

## Preguntas abiertas

1. ¿Cuáles son las prioridades válidas? (las necesita MDA-4 para definir los SLA).
2. ¿Cuáles son las categorías válidas, o son texto libre? R4 depende de esta respuesta.
3. ¿Cuál es el estado y el nivel inicial de un ticket recién creado?
4. ¿Qué debe pasar al consultar un identificador inexistente? (no se definió criterio en esta fase).
5. ¿Qué roles pueden crear y consultar tickets? ¿Un cliente ve solo sus tickets o todos?
6. ¿Qué orden tiene el listado y qué pasa cuando crece sin paginación?
7. ¿Hay longitud mínima o máxima de la descripción?
