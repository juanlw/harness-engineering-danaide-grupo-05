# MDA-5 — Escalar de nivel (1, 2 y 3)

Historia: MDA-5 (Jira), «Escalar de nivel (1, 2 y 3)». Listada en la sección «Historias cargadas en Jira» de
[`README.md`](../../README.md); sin URL de Jira.

## Contexto

Mesa de Ayuda ya permite crear, consultar, asignar, responder y cerrar tickets (MDA-1 a MDA-3). Esta fase
agrega el escalamiento manual de nivel.

El nivel es el campo definido en MDA-1: al crear el ticket queda en 1. Los niveles válidos son 1, 2 y 3.
Escalar sube el nivel de a uno: de 1 a 2, o de 2 a 3. No se salta de nivel ni se baja.

Quién puede escalar: solo el **agente asignado** a ese ticket.

No se escala un ticket que ya está en nivel 3, ni uno cuyo estado es `cerrado`. Un ticket sin asignado no
tiene agente asignado, así que tampoco se escala. Al escalar, el estado del ticket (`abierto`, `en proceso`
o `cerrado`) no cambia: solo cambia el nivel.

El escalamiento automático por SLA vencido queda en MDA-6.

Los rechazos de permiso o de reglas de escalamiento no modifican el ticket. Sin autenticación válida la
solicitud se rechaza. Si el ticket no existe, se indica que no existe.

Todos los datos son sintéticos (ver `constitution.md`).

## Historias

- Como **agente asignado**, quiero subir el nivel de un ticket de a uno, para derivar la atención al
  siguiente nivel.

## Criterios

- **R1.** Cuando el agente asignado escala un ticket existente que no está cerrado y cuyo nivel es 1 o 2,
  el sistema deberá establecer el nivel en el inmediato siguiente (2 si era 1, 3 si era 2) y devolver los
  datos del ticket.
- **R2.** Cuando se escala un ticket, el sistema no deberá modificar su estado.
- **R3.** Si el ticket ya está en nivel 3 y se intenta escalar, entonces el sistema deberá rechazar la
  solicitud sin modificar el nivel.
- **R4.** Si el ticket está cerrado y se intenta escalar, entonces el sistema deberá rechazar la solicitud
  sin modificar el nivel.
- **R5.** Si quien solicita el escalamiento no es el agente asignado, entonces el sistema deberá rechazar
  la solicitud sin modificar el nivel.
- **R6.** Si se intenta escalar un ticket que no existe, entonces el sistema deberá indicar que el ticket
  no existe, sin modificar nada.
- **R7.** Cuando se recibe una solicitud de escalamiento sin autenticación válida, el sistema deberá
  rechazarla y no deberá modificar el ticket.

## Fuera de alcance

- Escalamiento automático por SLA vencido (MDA-6), vencimientos de SLA (MDA-4) y reportes (MDA-7).
- Bajar de nivel, saltar de nivel (por ejemplo de 1 a 3) o elegir un nivel destino distinto del siguiente.
- Cambiar el estado, la categoría, el asignado o el texto del ticket al escalar.
- Reabrir un ticket cerrado.
- Roles de operaciones más allá de cliente y agente.
- Decisiones de stack, esquema de datos, forma de los endpoints y códigos de respuesta: se resuelven en el
  plan, no en este spec.

## Preguntas abiertas

Ninguna.
