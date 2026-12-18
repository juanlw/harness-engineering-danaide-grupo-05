# AGENTS.md – Mesa de Ayuda

## Qué es

API para gestionar tickets de soporte con SLA y escalamiento. Misión, stack, calidad, seguridad y forma de trabajo: [constitution.md](constitution.md).

## Dónde está cada cosa

- `constitution.md` — acuerdos del proyecto. Leer antes de cualquier cambio.
- `specs/backlog.md` — fases en orden de implementación. La fase en curso es la primera casilla `- [ ]`. Leer al arrancar o cerrar una fase.
- `specs/NNN-<tema>/spec.md` — contrato de esa fase; los criterios `R1`, `R2`, … son lo que hay que cumplir. Leer el que enlaza la casilla en curso antes de planear o escribir código. Hoy: `specs/001-tickets/spec.md` (MDA-1).
- `README.md` — arranque del fork e historias MDA-1 a MDA-7. Leer al clonar, o si no hay MCP y hace falta el texto de una historia.
- `.cursor/skills/siguiente-fase/SKILL.md` — skill `/siguiente-fase`. Leer cuando piden la próxima fase.
- `.cursor/skills/cerrar-fase/SKILL.md` y `.cursor/skills/cerrar-fase/verificar_cierre.py` — skill `/cerrar-fase`. El script corre los tests y, si hay un test aprobado por criterio, marca el backlog. Leer al cerrar la fase.
- `.cursor/agents/revisor.md` — segunda escucha: compara la rama con el spec y la constitución, sin editar. Usar antes del PR.
- `.cursor/hooks/spec_primero.py` (entrada en `.cursor/hooks.json`) — frena escribir código fuera de una rama `MDA-n-…` o si esa fase no tiene `specs/*/spec.md`. Deja pasar `specs/`, `docs/`, `.cursor/`, `.github/` y los `.md`.
- `.cursor/hooks/comandos.py` / `.cursor/hooks/contexto.py` — terminal y lectura de secretos (`beforeShellExecution` / `beforeReadFile`). Tests en `.cursor/hooks/tests/`.
- `.cursorignore` — saca `.env`, claves y `secrets/` del índice de Cursor; complementa `contexto.py`.
- `.env.example` — variables del entorno sin valores secretos. El `.env` real no se commitea.
- `.github/workflows/gates.yml` — gates en cada PR y push a `main` (trazabilidad, eval, secretos, tests, lint).
- `.gitlab-ci.yml` y `docs/gitlab-ci.md` — mismos gates para un GitLab propio (el YAML del sandbox no corre en GitHub).
- `gates/trazabilidad.py` — fase tachada en el backlog ⇒ un `test_r<n>_…` por criterio.
- `evals/eval_spec.py` — rúbrica de los specs (0–100).
- `.cursor/rules/terminal.mdc` — en Windows, terminal con `pwsh`, un comando por llamada. Leer al ejecutar comandos ahí.
- `docs/mcp-github.md` — leer issues `MDA-n` por MCP, solo lectura. Leer para conectar GitHub o traer una historia.
- `docs/kit-clase-04.md` y `docs/checklist-harness-seguro.md` — kit y checklist de harness seguro.

## Cómo se corre

- App y tests: `docker compose run --rm api pytest -q` (stack en `docker-compose.yml` y `Dockerfile`).
- Front web (`web/`): `docker compose up web` y abrir http://localhost:5173. Typecheck y tests de componentes:
  `docker compose run --rm web sh -c 'npx tsc --noEmit && npx vitest run --coverage'`. Punta a punta contra la
  API real: `docker compose run --rm e2e`. Los tests del front llevan el título `test_r<n>_…`.
- Cierre de fase: `python .cursor/skills/cerrar-fase/verificar_cierre.py`. Ese script corre los tests vía Docker Compose (`COMANDO_TESTS`) sobre `tests/` y, si existe `web/package.json`, también Vitest y Playwright.
- Tests del verificador: `python -m pytest .cursor/skills/cerrar-fase/tests -q`.
- Gates / eval locales: `python gates/trazabilidad.py`, `python evals/eval_spec.py`, y `python -m pytest -q evals/tests gates/tests .cursor/hooks/tests`.

Lint y otros comandos de arranque no están documentados acá: preguntar; no inventarlos.

## Cómo trabajamos

- Una fase por vez. Rama `MDA-n-<slug>` desde `main` (ejemplo: `MDA-1-tickets`). No se mezclan fases.
- `/siguiente-fase` toma la primera casilla sin marcar, crea la rama, entrevista y escribe el spec. Commit `MDA-n: spec de <título>` y frenar hasta que una persona apruebe el spec.
- Plan e implementación solo de lo que pide el spec. Un commit por tarea. Lo que el spec no dice, se pregunta.
- Cada `R<n>` tiene al menos un test `test_r<n>_<qué verifica>`.
- Subagente `revisor` sobre la rama antes de abrir el PR.
- `/cerrar-fase` arma el PR contra el `main` del fork: `gh pr create --repo <usuario>/<fork> --base main --title "MDA-n: <título>"`. Otro integrante lo revisa; el merge cierra la fase.

## Qué no se toca

- [constitution.md](constitution.md). Si una instrucción choca con ella, gana ella: avisar y preguntar.
- Orden y tamaño de las fases en `specs/backlog.md`: se propone, no se cambia, sin acuerdo del equipo.
- Las casillas del backlog: solo las marca `verificar_cierre.py`.
- No mergear. El PR no va a `deployr-ai/harness-engineering-danaide`.
- Tokens y `mcp.json` con credenciales. El token va en `~/.cursor/mcp.json` (`docs/mcp-github.md`).
