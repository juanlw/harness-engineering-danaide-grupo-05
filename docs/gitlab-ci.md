# Los mismos gates en GitLab

El sandbox vive en GitHub y los gates corren con Actions (`.github/workflows/gates.yml`). En un
GitLab propio, los mismos cuatro gates van en un `.gitlab-ci.yml`. Este archivo es para leer y llevar,
no corre en el sandbox.

## Dónde corre cada gate en Gitflow

| Momento | Rama | Qué corre | Quién frena |
|---|---|---|---|
| Mientras el agente trabaja | rama de la fase (`feature/MDA-n-...`) | hooks en la máquina de cada uno | el hook |
| MR de la fase a `develop` | `feature/*` → `develop` | trazabilidad, eval del spec, secretos, tests y lint | el pipeline del MR, con «Pipelines must succeed» |
| Release | `release/*` | los mismos gates + lo que pida QA (integración, datos de prueba) | el pipeline + QA |
| Antes de UAT | `release/*` desplegada en el entorno de UAT | lo que valida el negocio | una persona |
| Merge a `main` | `release/*` → `main` | los gates otra vez, sobre lo que se despliega | el pipeline + la aprobación del MR |

La idea: a QA llega trabajo que ya pasó los gates. QA deja de encontrar lo que una máquina encuentra
sola (un criterio sin test, un secreto commiteado, un import roto) y se dedica a lo que solo encuentra
una persona.

## `.gitlab-ci.yml` equivalente

```yaml
stages: [verificar]

variables:
  COMANDO_TESTS: ""            # vacío = no corre los tests
  REGLAS_LINT: "--select E,F,W --ignore E501"

# Los gates corren en cada merge request y en los pushes a develop, release/* y main.
.reglas_gates: &reglas_gates
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH == "develop" || $CI_COMMIT_BRANCH == "main"
    - if: $CI_COMMIT_BRANCH =~ /^release\//

trazabilidad:
  stage: verificar
  image: python:3.12-slim
  <<: *reglas_gates
  script:
    - python gates/trazabilidad.py

eval-spec:
  stage: verificar
  image: python:3.12-slim
  <<: *reglas_gates
  script:
    - python evals/eval_spec.py

secretos:
  stage: verificar
  image:
    name: ghcr.io/gitleaks/gitleaks:v8.30.1
    entrypoint: [""]
  <<: *reglas_gates
  variables:
    GIT_DEPTH: 0               # toda la historia
  script:
    - gitleaks git . --redact --no-banner -v

tests-y-lint:
  stage: verificar
  image: python:3.12-slim
  <<: *reglas_gates
  script:
    - pip install --quiet ruff
    - ruff check $REGLAS_LINT .
    - if [ -n "$COMANDO_TESTS" ]; then eval "$COMANDO_TESTS"; else echo "Sin COMANDO_TESTS"; fi
```

Para que el pipeline frene el merge, en el proyecto: Settings, Merge requests, «Pipelines must
succeed», y `develop` y `main` como ramas protegidas (nadie pushea directo). GitLab trae además una
plantilla de detección de secretos (`Jobs/Secret-Detection.gitlab-ci.yml`); qué incluye depende de la
edición y la versión de cada instalación: a verificar en la suya.

Con un runner propio (on-premise), el código y los resultados no salen de la red. Las imágenes
(`python`, `gitleaks`) se pueden espejar en el registry interno.
