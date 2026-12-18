# Backlog

Fases en orden de implementación, una por historia de Jira. Se marca la casilla al mergear la fase.
El número de la fase no es el número de la historia: el orden lo decide el equipo.

- [x] 001 – MDA-1 – Crear y consultar tickets → [spec](001-tickets/spec.md)
- [x] 002 – MDA-2 – Asignar y responder tickets → [spec](002-asignar-responder/spec.md)
- [x] 003 – MDA-3 – Cerrar tickets → [spec](003-cerrar/spec.md)
- [x] 004 – MDA-5 – Escalar de nivel (1, 2 y 3) → [spec](004-escalar/spec.md)
- [x] 005 – MDA-4 – SLA por prioridad: vencimientos de primera respuesta y de resolución → [spec](005-sla/spec.md)
- [x] 006 – MDA-6 – SLA vencido: marcar el ticket y escalarlo → [spec](006-sla-vencido/spec.md)
- [x] 007 – MDA-7 – Reportes para operaciones: abiertos por nivel y cumplimiento de SLA → [spec](007-reportes/spec.md)
- [ ] 008 – MDA-8 – Front web de cliente: login, crear, ver y cerrar sus tickets → [spec](008-front-cliente/spec.md)
- [ ] 009 – MDA-11 – Listado de tickets para agentes en la API (`specs/009-listado-agentes`)
- [ ] 010 – MDA-9 – Front web de agente: asignar, responder, escalar, cerrar y revisar vencimientos (`specs/010-front-agente`)
- [ ] 011 – MDA-10 – Front web de operaciones: tablero de abiertos por nivel y cumplimiento de SLA (`specs/011-front-operaciones`)

## Diferidas

Historias anotadas en el replanning, sin fase asignada. Pasan arriba, con casilla, cuando el equipo las
prioriza.

- MDA-12 – Cumplimiento exacto de SLA: guardar el instante de primera respuesta y de cierre. Se difiere porque
  hoy alcanza con las marcas de MDA-6 (limitación aceptada en MDA-7).
- MDA-13 – Revisión de vencimientos programada. Se difiere porque la pantalla de agente (MDA-9) ya permite
  pedirla a mano.
