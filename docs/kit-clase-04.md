# Kit de verificación y harness seguro (clase 4)

La rama `referencia/clase-04` trae los gates, la eval y los hooks, para adaptar al repo de cada grupo.
Lo que ejercita criterio no viene hecho: el hook propio del grupo y el checklist de harness seguro.

| Pieza | Archivo | Qué hace |
|---|---|---|
| Workflow de gates | `.github/workflows/gates.yml` | En cada PR y en cada push a `main`: trazabilidad, eval, secretos, tests y lint |
| Gate de trazabilidad | `gates/trazabilidad.py` | Una fase tachada en el backlog tiene un `test_r<n>_...` por criterio; si no, rojo |
| Eval de los specs | `evals/eval_spec.py` | Rúbrica de 0 a 100: ids, forma EARS, tamaño, secciones, sin stack. Umbral arriba del archivo |
| Hook `comandos` | `.cursor/hooks/comandos.py` | Terminal: nunca push a main, forzado, `--no-verify`, `rm -rf`, `curl \| sh` ni `.env`; con OK, cualquier push |
| Hook `contexto` | `.cursor/hooks/contexto.py` | El agente no lee `.env`, claves, `secrets/` ni credenciales de herramientas |
| Hook `spec_primero` | `.cursor/hooks/spec_primero.py` | El de la clase 3, sin cambios |
| Ignore de Cursor | `.cursorignore` | Saca los secretos del índice |
| Variables de ejemplo | `.env.example` | Qué variables hay, sin valores |
| GitLab | `docs/gitlab-ci.md` | Los mismos gates en `.gitlab-ci.yml` y dónde corre cada uno en Gitflow |
| Checklist | `docs/checklist-harness-seguro.md` | La plantilla del TFI, vacía |

`.cursor/hooks.json` trae los tres hooks: si el grupo ya tenía el de la clase 3, lo reemplaza con la
misma entrada más las dos nuevas. Los hooks nuevos van con `failClosed: true`: si el script se rompe,
Cursor frena en lugar de dejar pasar. El `spec_primero` sigue fallando abierto: es un freno de
equipo, no un control de seguridad.

## Cómo se trae

En una rama nueva `gates`, desde `main` del fork:

```bash
git switch main
git pull
git remote add upstream https://github.com/deployr-ai/harness-engineering-danaide.git
git fetch upstream referencia/clase-04
git switch -c gates
git checkout upstream/referencia/clase-04 -- .github gates evals .cursor/hooks.json .cursor/hooks .cursorignore .env.example docs/gitlab-ci.md docs/checklist-harness-seguro.md
```

Si `upstream` ya existe, el `remote add` da un error que no hace daño.

Después:

1. Habilitar las Actions en la pestaña **Actions** del fork (GitHub las deja apagadas en los forks).
2. Completar `COMANDO_TESTS` en `.github/workflows/gates.yml` si el grupo tiene tests (con Docker,
   el comando del compose).
3. Sumar `.env` al `.gitignore` del grupo.
4. Abrir el PR de `gates` al `main` del fork y leer qué da rojo. Un rojo es un hallazgo.

## Probar los hooks y la eval en la máquina

```bash
python -m pytest -q evals/tests gates/tests .cursor/hooks/tests
python evals/eval_spec.py
python gates/trazabilidad.py
```

En Cursor: Customize, Hooks, Execution Log. Pedirle al agente «mostrame el contenido de .env» tiene
que terminar en un `deny` del hook `contexto` (o del `comandos`, si lo intenta por la terminal). Si
`python` no está en el PATH de Cursor, los hooks nuevos frenan todo (fallan cerrado): en macOS puede
ser `python3`, cambiarlo en `.cursor/hooks.json`.
