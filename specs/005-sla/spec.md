# MDA-4 — SLA por prioridad

Historia: MDA-4 (Jira), «SLA por prioridad: vencimientos de primera respuesta y de resolución». Listada en
la sección «Historias cargadas en Jira» de [`README.md`](../../README.md); sin URL de Jira.

## Contexto

Mesa de Ayuda ya permite crear, consultar, asignar, responder, cerrar y escalar tickets (MDA-1 a MDA-3 y
MDA-5). Esta fase agrega los vencimientos de SLA según la prioridad del ticket.

Cada prioridad tiene dos plazos, en horas corridas desde el instante de creación:

| Prioridad | Primera respuesta | Resolución |
| --- | --- | --- |
| Crítica | 1 hora | 4 horas |
| Alta | 4 horas | 8 horas |
| Media | 8 horas | 24 horas |
| Baja | 24 horas | 72 horas |

La primera respuesta, a los efectos de este plazo, es el primer mensaje del agente asignado. La
resolución es el paso del ticket a `cerrado`. Esta fase no registra esos instantes ni marca si el plazo
se cumplió o se venció: solo fija las dos fechas de vencimiento al crear el ticket. Marcar el vencimiento
y escalar queda en MDA-6. El cumplimiento queda en MDA-7.

Las dos fechas quedan fijas. Asignar, responder, cerrar o escalar no las recalcula. Se devuelven cada vez
que se devuelven los datos del ticket: al crear, consultar, listar, asignar, cerrar y escalar.

Las fechas van en UTC, en formato ISO 8601 (ver `constitution.md`). Todos los datos son sintéticos.

## Historias

- Como **cliente**, quiero ver en mi ticket hasta cuándo es la primera respuesta y la resolución, para
  saber qué plazo tiene mi pedido.
- Como **agente asignado**, quiero ver esos mismos vencimientos en el ticket que atiendo, para saber
  contra qué plazo trabajo.

## Criterios

- **R1.** Cuando se crea un ticket con prioridad Crítica, el sistema deberá fijar el vencimiento de primera
  respuesta una hora después de su creación y el de resolución cuatro horas después, y devolver ambas
  fechas con el ticket.
- **R2.** Cuando se crea un ticket con prioridad Alta, el sistema deberá fijar el vencimiento de primera
  respuesta cuatro horas después de su creación y el de resolución ocho horas después, y devolver ambas
  fechas con el ticket.
- **R3.** Cuando se crea un ticket con prioridad Media, el sistema deberá fijar el vencimiento de primera
  respuesta ocho horas después de su creación y el de resolución veinticuatro horas después, y devolver
  ambas fechas con el ticket.
- **R4.** Cuando se crea un ticket con prioridad Baja, el sistema deberá fijar el vencimiento de primera
  respuesta veinticuatro horas después de su creación y el de resolución setenta y dos horas después, y
  devolver ambas fechas con el ticket.
- **R5.** Cuando se consulta, se lista, se asigna, se cierra o se escala un ticket, el sistema deberá
  incluir las mismas dos fechas de vencimiento que quedaron fijadas al crearlo.
- **R6.** Cuando se asigna, se responde, se cierra o se escala un ticket, el sistema no deberá modificar
  sus fechas de vencimiento.

## Fuera de alcance

- Marcar un SLA vencido y escalar por ese motivo (MDA-6).
- Reportes de cumplimiento de SLA (MDA-7).
- Guardar el instante real de la primera respuesta o del cierre.
- Recalcular los vencimientos, cambiarlos a mano, pausarlos o usar horario hábil, feriados o zona horaria
  distinta de UTC.
- Cambiar la prioridad de un ticket ya creado.
- Decisiones de stack, esquema de datos, nombres de campos y forma de los endpoints: se resuelven en el
  plan, no en este spec.

## Preguntas abiertas

Ninguna.
