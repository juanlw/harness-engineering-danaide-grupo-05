# Constitución de Mesa de Ayuda

Acuerdos del proyecto. Cambian poco y con acuerdo del equipo.

## Misión y audiencia

- **Misión:** una API para gestionar tickets de soporte con SLA y escalamiento: crearlos, asignarlos,
  responderlos, escalarlos de nivel (1, 2 y 3) y cerrarlos, con vencimientos de SLA por prioridad y
  reportes de operaciones.
- **Audiencia:** los clientes que crean y consultan tickets. La API distingue roles (ver Seguridad),
  de modo que también la usan quienes atienden los tickets y operaciones.
- **Stakeholders:** Lucía (ingeniería), Martín (producto), Sofía (operaciones).

## Stack

- Python con FastAPI.
- PostgreSQL como base de datos.
- pytest para las pruebas.
- Front web: React con TypeScript, Vite y Tailwind CSS, en la carpeta `web/`. Consume la API; no accede a la
  base de datos.
- Todo corre con Docker Compose.
- No se suman otras herramientas o dependencias sin acuerdo del equipo.

## Calidad

- Cobertura de pruebas mínima del 80 %.
- Las pruebas se escriben con pytest y corren dentro de Docker Compose.
- En el front, las pruebas de componentes se escriben con Vitest y las de punta a punta, en navegador contra
  la API real, con Playwright. Corren dentro de Docker Compose y exigen la misma cobertura mínima del 80 %.

## Seguridad y datos

- **Autenticación y roles:** la API usa autenticación con roles. Los roles concretos y sus permisos se
  definen en el spec de la fase que los necesite.
- **Datos sintéticos:** todos los datos del proyecto son sintéticos. No se usan datos reales de personas
  ni de sistemas.
- **Secretos:** no hay secretos en el repo. La configuración se inyecta por variables de entorno.
- **Fechas:** siempre en UTC, en formato ISO 8601, en toda la API.

## Forma de trabajo

- **Spec primero:** no se escribe código sin el spec de la fase (`specs/NNN-<tema>/spec.md`).
- **Backlog:** `specs/backlog.md` lista las fases en orden de implementación, una por historia `MDA-n`.
  Se trabaja de a una fase por vez y se revisa entre fase y fase.
- **Ramas:** una rama por fase con la clave de la historia en el nombre (por ejemplo, `MDA-1-tickets`).
  El PR va al `main` del fork del grupo.
- **Revisión:** otro integrante revisa el PR antes de mergear. El merge cierra la fase.
- **Idioma:** specs y documentación en español; código e identificadores en inglés.
