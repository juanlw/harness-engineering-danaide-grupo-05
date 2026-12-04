# AGENTS.md – Mesa de Ayuda

API para gestionar tickets de soporte con SLA y escalamiento. Se construye de a una fase por vez.
Este archivo es corto a propósito: los acuerdos viven en `constitution.md`, no se repiten acá.

## Leer primero

1. `constitution.md`: misión, stack, calidad, seguridad y datos, forma de trabajo. Manda sobre todo lo demás.
2. `specs/backlog.md`: fases en orden de implementación. La fase en curso es la primera casilla sin marcar.
3. `specs/NNN-<tema>/spec.md`: el spec de la fase en curso. Sus criterios `R1`, `R2`... son el contrato.

## Reglas

- **Spec primero.** No se escribe código sin el spec de la fase. El hook `spec_primero` frena la edición de
  código fuera de una rama `MDA-n-...` o sin spec.
- **Una fase por vez.** Una rama por fase, con la clave en el nombre (`MDA-1-tickets`). No se mezclan fases.
- **Stack fijo:** Python + FastAPI, PostgreSQL, pytest, Docker Compose. No sumar dependencias ni herramientas
  sin acuerdo del equipo.
- **Calidad:** cobertura mínima del 80 %. Todo corre y se prueba dentro de Docker Compose.
- **Un test por criterio.** Cada `R<n>` del spec tiene al menos un test llamado `test_r<n>_<qué verifica>`.
  Sin eso, `cerrar-fase` no cierra la fase.
- **Datos sintéticos.** Nunca datos reales de personas ni de sistemas, ni en código, ni en tests, ni en fixtures.
- **Sin secretos en el repo.** La configuración va por variables de entorno.
- **Fechas** en UTC, formato ISO 8601, en toda la API.
- **Idioma:** specs y documentación en español; código e identificadores en inglés.
- **Autenticación con roles.** Los roles y permisos concretos se definen en el spec de la fase que los necesite.

## Flujo de una fase

1. `/siguiente-fase`: toma la primera fase sin marcar, crea la rama, entrevista y escribe el spec. Frena
   hasta que una persona del equipo aprueba el spec.
2. Plan e implementación, solo sobre lo que pide el spec. Lo que el spec no dice se pregunta; no se inventa.
3. Subagente `revisor` sobre la rama (segunda escucha, no edita) antes de abrir el PR.
4. `/cerrar-fase`: verifica un test aprobado por criterio, marca la casilla del backlog y arma el PR.
5. El PR va al `main` **del fork** del grupo, no al repo de la cursada. Otro integrante lo revisa y el grupo lo
   mergea. Ese merge cierra la fase.

## Límites del agente

- No marcar casillas de `specs/backlog.md` a mano: lo hace `cerrar-fase`.
- No mergear ni abrir PR contra el repo de la cursada.
- No cambiar `constitution.md` ni el orden del backlog sin acuerdo del equipo: se propone, no se aplica.
- No commitear tokens ni `mcp.json` con credenciales (ver `docs/mcp-github.md`).
- Cuando una instrucción choque con la constitución, gana la constitución: avisar y preguntar.

## Terminal en Windows

Seguir `.cursor/rules/terminal.mdc`: usar `pwsh`, un comando simple por llamada y sin `&&`.
