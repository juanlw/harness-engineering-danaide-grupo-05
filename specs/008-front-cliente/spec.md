# MDA-8 — Front web de cliente: login, crear, ver y cerrar sus tickets

Historia: MDA-8, propuesta por el equipo (sin issue en Jira). Línea 008 de
[`specs/backlog.md`](../backlog.md).

## Contexto

Mesa de Ayuda tiene una API completa (MDA-1 a MDA-7) y ninguna interfaz para personas. Esta fase agrega la
primera parte del front web: las pantallas del **cliente**. Las pantallas de agente y de operaciones van en
MDA-9 y MDA-10. El stack del front está en `constitution.md`.

El front usa la API tal como está, sin cambiarla:

- **Login:** la API pide solo un nombre, sin contraseña, porque los datos son sintéticos. El front entra
  siempre con el rol cliente. La credencial se guarda en el navegador y sobrevive a recargar la página hasta
  que el cliente cierra sesión.
- **Mis tickets:** una lista resumida de los tickets del cliente y, al elegir uno, su detalle.
- **Crear ticket:** un formulario con categoría, prioridad y descripción. Categoría y prioridad se eligen de
  los conjuntos cerrados de MDA-1. La descripción no puede estar vacía y tiene como máximo 100 caracteres.
  El formulario valida eso antes de enviar.
- **Cerrar ticket:** el cliente dueño solo puede cerrar un ticket en estado `en proceso` (MDA-3). El botón
  aparece solo en esos tickets y pide confirmación.
- **SLA:** se muestran los dos vencimientos (MDA-4), convertidos a la hora local del navegador. Si el ticket
  tiene la marca de primera respuesta vencida o la de resolución vencida (MDA-6), se muestra un aviso de
  «vencido» junto a ese plazo.

Si la API rechaza una operación, el front muestra el motivo y no da la operación por hecha. Los textos de la
interfaz van en español. Todos los datos son sintéticos (ver `constitution.md`).

## Historias

- Como **cliente**, quiero entrar con mi nombre y seguir adentro al recargar, para no loguearme a cada rato.
- Como **cliente**, quiero ver mis tickets y el detalle de cada uno, con respuestas y plazos de SLA, para
  seguir mis pedidos.
- Como **cliente**, quiero crear un ticket desde un formulario que me avise si falta algo, para no mandar
  pedidos incompletos.
- Como **cliente**, quiero cerrar un ticket que ya está en proceso, para indicar que quedó resuelto.

## Criterios

- **R1.** Cuando el cliente ingresa su nombre en el login, el sistema deberá iniciar sesión con el rol
  cliente y mostrar la lista de sus tickets.
- **R2.** Mientras haya una sesión iniciada, el sistema deberá conservarla al recargar la página.
- **R3.** Cuando el cliente cierra sesión, el sistema deberá borrar la credencial guardada y volver al
  login.
- **R4.** Cuando se muestra la lista de tickets, el sistema deberá mostrar de cada ticket del cliente su
  descripción, prioridad, estado, nivel y sus dos fechas de vencimiento.
- **R5.** Cuando el cliente elige un ticket de la lista, el sistema deberá mostrar su detalle con las
  respuestas recibidas.
- **R6.** El sistema deberá mostrar las fechas de vencimiento en la hora local del navegador.
- **R7.** Si un ticket tiene marcado como vencido uno de sus plazos, entonces el sistema deberá mostrar un
  aviso de «vencido» junto a ese plazo.
- **R8.** Cuando el cliente envía el formulario de creación con datos válidos, el sistema deberá crear el
  ticket y mostrarlo en la lista.
- **R9.** Si falta un campo del formulario o la descripción supera los 100 caracteres, entonces el sistema
  no deberá enviar el formulario a la API.
- **R10.** El sistema deberá ofrecer la acción de cerrar solo en los tickets en estado `en proceso`.
- **R11.** Cuando el cliente confirma el cierre de un ticket, el sistema deberá cerrarlo y mostrarlo con
  estado `cerrado`.
- **R12.** Si la API rechaza una operación, entonces el sistema deberá mostrar el motivo del rechazo sin
  mostrar la operación como hecha.

## Fuera de alcance

- Pantallas de agente (MDA-9) y de operaciones (MDA-10).
- Cambios en la API: endpoints nuevos, contraseñas, registro de usuarios o CORS.
- Responder tickets desde el cliente (la API no lo permite), editar o reabrir tickets.
- Notificaciones en tiempo real o actualización automática de la lista.
- Cuenta regresiva hasta cada vencimiento.
- Diseño responsive para móviles más allá de que la pantalla se pueda usar, modo oscuro e
  internacionalización.
- Decisiones de estructura del proyecto `web/`, rutas, componentes, librerías y cómo se sirve y se prueba el
  front: se resuelven en el plan, no en este spec.

## Preguntas abiertas

- Hoy `gates/trazabilidad.py` y `verificar_cierre.py` solo reconocen tests de Python (`test_r<n>_…` en
  archivos `test_*.py`). Para cerrar esta fase tienen que reconocer también los tests del front. ¿El equipo
  acepta adaptar esos dos scripts como primera tarea del plan?
