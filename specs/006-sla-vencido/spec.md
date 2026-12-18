# MDA-6 — SLA vencido: marcar el ticket y escalarlo

Historia: MDA-6 (Jira), «SLA vencido: marcar el ticket y escalarlo». Listada en la sección «Historias
cargadas en Jira» de [`README.md`](../../README.md); sin URL de Jira.

## Contexto

Mesa de Ayuda ya permite crear, consultar, asignar, responder, cerrar y escalar tickets, y cada ticket tiene
dos vencimientos de SLA fijados al crearlo: primera respuesta y resolución (MDA-1 a MDA-5). Esta fase agrega
la **revisión de vencimientos**: una operación explícita que marca los plazos vencidos y escala los tickets.

La revisión la puede pedir **cualquier agente** autenticado (por ejemplo, un proceso programado que actúa
como agente). El cliente no puede pedirla. No se suman roles nuevos.

La revisión se hace en un instante (el «ahora» de la revisión) y recorre los tickets que no están cerrados.
Un plazo está vencido cuando ese instante es **posterior** a su fecha de vencimiento:

- **Primera respuesta vencida:** el instante de revisión es posterior al vencimiento de primera respuesta y
  el ticket no tiene ninguna respuesta con fecha anterior o igual a ese vencimiento. Solo el agente
  asignado puede responder (MDA-2), así que cualquier respuesta cuenta como respuesta del asignado.
- **Resolución vencida:** el instante de revisión es posterior al vencimiento de resolución y el ticket no
  está cerrado.

Cada ticket lleva dos marcas, una por plazo, que empiezan sin marcar. Una marca puesta no se quita.

Escalamiento: cada marca que se pone por primera vez sube el nivel en uno, con tope en 3. Si en una misma
revisión se marcan los dos plazos, el ticket sube dos niveles (sin pasar de 3). Un ticket **sin asignar**
(estado `abierto`) se marca pero no se escala; si después se asigna, esa marca ya puesta no lo escala. Un
plazo ya marcado no se vuelve a marcar ni escala en revisiones siguientes. Los tickets cerrados no se
revisan.

La revisión no cambia el estado, la categoría, el asignado, las respuestas ni las fechas de vencimiento.
Solo cambia las marcas y el nivel.

Las fechas van en UTC, en formato ISO 8601 (ver `constitution.md`). Todos los datos son sintéticos.

## Historias

- Como **agente**, quiero pedir una revisión de vencimientos, para que los tickets con SLA vencido queden
  marcados y suban de nivel sin hacerlo a mano.
- Como **cliente**, quiero ver en mi ticket si se venció el plazo de primera respuesta o de resolución,
  para saber si mi pedido está demorado.
- Como **agente asignado**, quiero ver esas mismas marcas en el ticket que atiendo, para priorizarlo.

## Criterios

- **R1.** Cuando un agente pide una revisión y un ticket no cerrado tiene vencido el plazo de primera
  respuesta sin ninguna respuesta con fecha anterior o igual a ese vencimiento, el sistema deberá marcar
  ese ticket con primera respuesta vencida.
- **R2.** Cuando un agente pide una revisión y el ticket tiene una respuesta con fecha anterior o igual al
  vencimiento de primera respuesta, el sistema no deberá marcarlo con primera respuesta vencida.
- **R3.** Cuando un agente pide una revisión y un ticket no cerrado tiene vencido el plazo de resolución,
  el sistema deberá marcar ese ticket con resolución vencida.
- **R4.** Cuando una revisión pone por primera vez una marca de vencimiento en un ticket asignado cuyo
  nivel es menor que 3, el sistema deberá subir su nivel en uno por cada marca nueva, sin pasar de 3.
- **R5.** Si una revisión pone una marca nueva en un ticket que ya está en nivel 3, entonces el sistema
  deberá marcarlo sin modificar su nivel.
- **R6.** Si una revisión pone una marca nueva en un ticket sin asignar, entonces el sistema deberá
  marcarlo sin modificar su nivel.
- **R7.** Cuando una revisión encuentra un plazo que ya estaba marcado como vencido, el sistema no deberá
  volver a escalar el ticket por ese plazo.
- **R8.** Cuando un agente pide una revisión, el sistema no deberá marcar ni modificar los tickets
  cerrados.
- **R9.** Cuando una revisión marca o escala un ticket, el sistema no deberá modificar su estado ni sus
  fechas de vencimiento.
- **R10.** Cuando se crea, se consulta, se lista, se asigna, se cierra o se escala un ticket, el sistema
  deberá incluir sus dos marcas de vencimiento (primera respuesta y resolución) con los datos del ticket.
- **R11.** Cuando termina una revisión, el sistema deberá devolver los identificadores de los tickets que
  marcó en esa revisión.
- **R12.** Si quien pide la revisión no es un agente autenticado, entonces el sistema deberá rechazar la
  solicitud sin modificar ningún ticket.

## Fuera de alcance

- Reportes de cumplimiento de SLA y de abiertos por nivel (MDA-7).
- Revisar tickets cerrados, o marcar a posteriori un plazo que venció antes del cierre.
- Quitar una marca, pausar el SLA, horario hábil, feriados o zonas horarias distintas de UTC.
- Recalcular los vencimientos al escalar o al asignar (siguen fijos, como en MDA-4).
- Revisión automática dentro de la app (job o temporizador) o al leer un ticket: la revisión solo corre
  cuando se pide.
- Notificaciones (correo, mensajes) por vencimiento.
- Un rol de operaciones distinto de agente.
- Decisiones de stack, esquema de datos, nombres de campos, forma de los endpoints, códigos de respuesta y
  cómo se controla el reloj en las pruebas: se resuelven en el plan, no en este spec.

## Preguntas abiertas

Ninguna.
