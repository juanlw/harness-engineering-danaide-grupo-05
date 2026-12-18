# MDA-7 — Reportes para operaciones: abiertos por nivel y cumplimiento de SLA

Historia: MDA-7 (Jira), «Reportes para operaciones: abiertos por nivel y cumplimiento de SLA». Listada en
la sección «Historias cargadas en Jira» de [`README.md`](../../README.md); sin URL de Jira.

## Contexto

Mesa de Ayuda ya permite crear, consultar, asignar, responder, cerrar y escalar tickets. Cada ticket tiene
vencimientos de SLA (MDA-4) y dos marcas de vencimiento, una de primera respuesta y otra de resolución, que
pone la revisión de vencimientos (MDA-6). Esta fase agrega dos reportes de solo lectura para operaciones.

**Rol nuevo: operaciones.** Se suma el rol operaciones a los existentes (cliente y agente). Se obtiene
igual que los otros roles: con login. En esta fase su único permiso nuevo es ver los reportes. Los reportes
solo los ve operaciones: ni el cliente ni el agente pueden verlos.

**Reporte de abiertos por nivel.** Cuenta los tickets que no están cerrados (estados `abierto` y
`en proceso`), agrupados por nivel. Siempre trae los tres niveles (1, 2 y 3), con cero si no hay tickets en
ese nivel.

**Reporte de cumplimiento de SLA.** Se calcula solo sobre los tickets **cerrados**: los que no están
cerrados todavía pueden vencer y no cuentan. Se usan las marcas de MDA-6, sin guardar datos nuevos. Para
cada plazo (primera respuesta y resolución) se informan:

- **cerrados:** cantidad de tickets cerrados;
- **vencidos:** cerrados que tienen la marca de ese plazo;
- **cumplidos:** cerrados que no tienen la marca de ese plazo;
- **porcentaje de cumplimiento:** cumplidos sobre cerrados, de 0 a 100, redondeado a un decimal. Si no hay
  cerrados, el porcentaje va vacío (sin valor) en lugar de cero.

El reporte trae esos valores para el total y para cada prioridad (Crítica, Alta, Media y Baja). Siempre
trae las cuatro prioridades, con cantidades en cero si no hay tickets de esa prioridad.

El cumplimiento depende de que se haya pedido la revisión de vencimientos (MDA-6) antes del cierre: un
ticket que venció y se cerró sin que corriera una revisión no tiene marca y cuenta como cumplido. Es una
limitación aceptada de esta fase.

Los reportes no modifican ningún ticket. Todos los datos son sintéticos (ver `constitution.md`).

## Historias

- Como **operaciones**, quiero ver cuántos tickets pendientes hay en cada nivel, para repartir la carga
  entre los equipos de nivel 1, 2 y 3.
- Como **operaciones**, quiero ver qué parte de los tickets cerrados cumplió cada plazo de SLA, en total y
  por prioridad, para saber dónde no llegamos a tiempo.

## Criterios

- **R1.** Cuando se pide login con el rol operaciones, el sistema deberá emitir una credencial con ese rol.
- **R2.** Cuando operaciones pide el reporte de abiertos por nivel, el sistema deberá devolver, para cada
  nivel 1, 2 y 3, la cantidad de tickets en estado `abierto` o `en proceso`, con cero en los niveles sin
  tickets.
- **R3.** Cuando operaciones pide el reporte de abiertos por nivel, el sistema no deberá contar los tickets
  cerrados.
- **R4.** Cuando operaciones pide el reporte de cumplimiento, el sistema deberá devolver, para cada plazo
  (primera respuesta y resolución), la cantidad de tickets cerrados, la de vencidos (con la marca de ese
  plazo) y la de cumplidos (sin la marca).
- **R5.** Cuando operaciones pide el reporte de cumplimiento, el sistema deberá devolver, para cada plazo,
  el porcentaje de cumplidos sobre cerrados, redondeado a un decimal.
- **R6.** Si no hay tickets cerrados para un plazo y una agrupación, entonces el sistema deberá devolver
  las cantidades en cero y el porcentaje vacío.
- **R7.** Cuando operaciones pide el reporte de cumplimiento, el sistema deberá devolver los valores del
  total y de cada una de las cuatro prioridades, incluidas las prioridades sin tickets.
- **R8.** Cuando operaciones pide el reporte de cumplimiento, el sistema no deberá contar los tickets que
  no están cerrados.
- **R9.** Cuando operaciones pide cualquiera de los dos reportes, el sistema no deberá modificar ningún
  ticket.
- **R10.** Si un cliente o un agente pide cualquiera de los dos reportes, entonces el sistema deberá
  rechazar la solicitud.
- **R11.** Si se pide cualquiera de los dos reportes sin autenticación válida, entonces el sistema deberá
  rechazar la solicitud.

## Fuera de alcance

- Filtros por rango de fechas, por cliente, por agente o por categoría.
- Calcular el cumplimiento desde el instante real de la primera respuesta o del cierre (no se guardan
  instantes nuevos), o marcar a posteriori los tickets cerrados sin revisión.
- Otros permisos del rol operaciones: crear, asignar, responder, cerrar, escalar o revisar vencimientos.
  Esta fase no cambia lo que pueden hacer los otros endpoints con cada rol.
- Exportar reportes (CSV, planillas), gráficos o tableros.
- Historial o evolución en el tiempo de los reportes.
- Decisiones de stack, esquema de datos, nombres de campos, forma de los endpoints y códigos de respuesta:
  se resuelven en el plan, no en este spec.

## Preguntas abiertas

- Hoy la consulta de un ticket por id deja pasar a cualquier rol que no sea cliente.
  Con el rol nuevo, operaciones podría consultar cualquier ticket por id. ¿Se acepta así o se restringe a
  agentes? Esta fase no lo cambia salvo que el equipo lo pida (ver «Fuera de alcance»).
