# Guía operativa de IA, agentes y validación en PyxCybSim

Documento canónico para el uso operativo de agentes en PyxCybSim: GitHub Copilot, Codex, aider, `ai-shell`, tareas de VS Code y scripts de validación bajo `tools/agent/`.

Esta guía sustituye a los documentos raíz históricos `Ayuda_IA_PKMetrics.md` y `aider_ai_shell_manual_pyxcybsim.md`, e incorpora únicamente lo todavía útil de `AI_SHELL_POWERSHELL_COMMANDS.md`. La guía humana para escoger prompt files se mantiene separada en:

```text
doc/guia_prompt_files_copilot_codex.md
```

## 1. Decisión de diseño

PyxCybSim debe tener un único contrato operativo para agentes. La fuente normativa primaria sigue siendo:

```text
.github/copilot-instructions.md
```

Esta guía no reemplaza esas instrucciones. Su función es explicar cómo usar operativamente ese contrato desde terminal, VS Code, Codex, aider y `ai-shell`.

Para el cierre de una campaña, aplicar la [política de revisión y publicación Git](../.github/copilot-instructions.md#política-de-revisión-y-publicación-git).

La estructura recomendada queda:

```text
.github/copilot-instructions.md              # contrato global de agente
.github/prompts/*.prompt.md                  # prompts de workflow, artefacto, acción y sesión
doc/guia_operativa_agentes_pyxcybsim.md      # esta guía operativa
doc/guia_prompt_files_copilot_codex.md       # guía humana de selección de prompt files
tools/agent/*.py                             # wrappers canónicos de validación
```

No debe mantenerse una segunda guía operativa paralela en la raíz del repositorio.

## 2. Separación de responsabilidades

| Elemento | Papel | Lectura habitual por agentes |
|---|---|---|
| `.github/copilot-instructions.md` | Contrato global: arquitectura, ciencia, validación, comandos, límites. | Siempre. |
| `.github/prompts/*.prompt.md` | Contexto acotado por artefacto, capa, acción, modelo o sesión. | Bajo demanda. |
| `doc/guia_operativa_agentes_pyxcybsim.md` | Uso operativo de agentes, aider, ai-shell, validación y configuración. | Siempre en aider/ai-shell; útil en Codex si la tarea es operacional. |
| `doc/guia_prompt_files_copilot_codex.md` | Ayuda humana para escoger y combinar prompt files. | No cargar siempre; usar cuando la tarea sea escoger prompts o documentar su uso. |
| `tools/agent/*.py` | Ejecución reproducible: tests, notebooks, preflight, inspección. | Invocar, no reinterpretar. |

Regla central: **los agentes no deben improvisar comandos de validación si existe un wrapper canónico bajo `tools/agent/`**.

## 3. Modelo operativo recomendado

PyxCybSim combina código científico, notebooks ejecutables, integración R/PKNCA, flujos OpenModelica/FMU, tests y documentación. Conviene separar cuatro roles:

| Capa | Uso principal | Herramienta preferida |
|---|---|---|
| Edición incremental | Crear o modificar módulos/notebooks. | VS Code + GitHub Copilot, Codex o aider. |
| Planificación y revisión | Reconstruir pipelines, diseñar cambios, revisar contratos. | Prompt files + Codex/aider/ai-shell. |
| Ejecución reproducible | Tests, notebooks, preflights, inspección. | `tools/agent/*.py`. |
| Cierre y transferencia | Resumen, comandos, logs, estado, riesgos. | Prompt files `session-*`. |

La separación práctica es:

- Copilot/Codex/aider editan o revisan artefactos.
- Los prompt files delimitan la tarea.
- `tools/agent/` valida contra disco y genera trazas reproducibles.
- `ai-shell` ayuda a diagnosticar logs, planificar y lanzar tareas terminales acotadas.

## 4. Contrato de ejecución para agentes

### 4.1 Autoridad del estado

El estado válido del proyecto es el guardado en disco. Un kernel vivo de VS Code, una salida anterior o una variable interactiva no validan cambios.

Un agente solo debe declarar validado un cambio si puede reportar:

- comando exacto;
- exit code;
- ruta de log cuando exista;
- preflight usado si hay runtime externo;
- tipo de validación: test focal, test de scope, inspección estática o ejecución completa de notebook.

### 4.2 Entorno Python

El entorno canónico es `om_env`. En shell no interactiva se debe preferir:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

No debe usarse `python`, `pytest`, `jupyter` o `Rscript` sin verificar antes que corresponden al entorno esperado.

### 4.3 Logs

Los scripts canónicos escriben logs bajo:

```text
notes/agent-runs/YYYY-MM-DD/
```

Los resúmenes de sesión se guardan, cuando proceda, bajo:

```text
notes/session-compress/
```

### 4.4 Watchdog de comandos

La definición normativa única del umbral de cinco minutos, las clasificaciones,
las acciones y los límites por clase de comando está en
`.github/copilot-instructions.md`, sección
`Long-running command watchdog policy`
(`pyxcybsim-command-watchdog-v1`). Esta guía no la duplica.

Los wrappers que usan `tools/agent/_common.py::run_logged` heredan el runner
monitorizado. Para una orden sin wrapper especializado se usa:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --review-after 300 --hard-timeout <SECONDS> -- <COMMAND> <ARGS>
```

El log se crea bajo `notes/agent-runs/YYYY-MM-DD/`; la orden se ejecuta sin
shell intermedia y con stdin cerrado. Los timeouts de los tests operativos son
configurables y no esperan cinco minutos reales.

## 5. Scripts canónicos bajo `tools/agent/`

La carpeta esperada es:

```text
tools/
  agent/
    run_monitored.py
    env_check.py
    preflight_runtime.py
    run_tests.py
    run_notebook.py
    inspect_notebook.py
    check_notebook_portability.py
    install_editable.py
    generate_model_from_spec.py     # .modelspec -> generated model module
    run_external_tutorials.py       # selected external tutorial/golden validation
```

### 5.1 `env_check.py`

Verifica que el entorno básico de PyxCybSim es utilizable:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
```

Con requisitos opcionales:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py --require excel
conda run --no-capture-output -n om_env python tools/agent/env_check.py --require r --require fmu
```

Debe ser el primer comando recomendado al iniciar una sesión larga o tras cambiar de entorno, rama, worktree o clon.

### 5.2 `preflight_runtime.py`

Comprueba runtimes externos antes de ejecutar notebooks o tests costosos:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py jupyter
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r rpy2 pknca
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py llm
```

Reglas:

- si el notebook usa PKNCA, usar preflight `r pknca` o `run_notebook.py --preflight r --preflight pknca`;
- si el test usa FMU/OpenModelica, usar preflight `modelica fmu` o scope `modelica`;
- si el test usa LLM local/remoto, usar preflight `llm`.

La [guía de perfiles y credenciales](../gui/pyxcybsim_workbench/resources/help/provider-credentials-worktrees.md)
describe los ámbitos USER y PROJECT, la selección del kernel y las pruebas
de conexión con consentimiento. El preflight LLM inspecciona la configuración
sin tráfico de proveedor. Indicar `--llm-profile` y, si corresponde, los
ámbitos explícitos con `--llm-user-root` y `--llm-project-root`. Verificar
por separado el origen de importación, el perfil seleccionado y la referencia
disponible en el proceso. Para validar un worktree sin cambiar el binding de
`om_env`, usar el instalador canónico desde un entorno aislado y comprobar el
origen en el intérprete que ejecutará las pruebas o el kernel.

### 5.3 `run_tests.py`

Wrapper canónico de pytest. Sustituye a comandos manuales equivalentes:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
```

Validación focal:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_input_compiler_and_state_jumps.py
```

Scopes habituales:

| Scope | Uso |
|---|---|
| `sandbox` | Validación local segura sin runtimes externos ni slow. |
| `sandbox-integration` | Integración local sin R/Modelica/LLM. |
| `notebook` | Tests marcados como notebook. |
| `r` | Integración R/PKNCA. |
| `modelica` | OpenModelica/FMU/FMPy. |
| `llm` | Proveedores LLM locales/remotos. |
| `external` | R, Modelica o LLM sin slow. |
| `safe` | Todo lo que no requiere runtime externo ni slow. |
| `all` | Todo salvo slow. |

No ejecutar scopes externos salvo que el runtime sea relevante y esté disponible, o el usuario lo pida explícitamente.

### 5.4 `run_notebook.py`

Ejecuta notebooks de forma reproducible mediante `nbconvert` y genera log:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/VdStudy/Vdis_BjornssonFull.ipynb --clear-first --inplace
```

Con R/PKNCA:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/VdStudy/notebook.ipynb --clear-first --inplace --preflight r --preflight pknca
```

La validación final de un notebook es ejecución completa top-to-bottom contra el fichero guardado en disco. La ejecución parcial de celdas solo sirve para depuración.

### 5.5 `inspect_notebook.py`

Inspección no destructiva del notebook guardado en disco:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/VdStudy/notebook.ipynb --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/VdStudy/notebook.ipynb --cells
```

Debe usarse antes de revisar notebooks grandes ejecutados o cuando se sospeche que hay errores guardados en outputs.

### 5.6 `check_notebook_portability.py`

Revisión de portabilidad shell antes de ejecutar notebooks con comandos de sistema:

```powershell
conda run --no-capture-output -n om_env python tools/agent/check_notebook_portability.py experiments/VdStudy/notebook.ipynb
```

Debe evitar errores por `sh`, `bash`, heredocs o sintaxis POSIX en Windows.

### 5.7 `install_editable.py`

Si `core` no se importa desde el checkout activo, corregir con:

```powershell
conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps
```

Si cambiaron dependencias, extras o metadatos de empaquetado:

```powershell
conda run --no-capture-output -n om_env python tools/agent/install_editable.py
```

Después repetir la comprobación de origen de importación.

### 5.8 `generate_model_from_spec.py`

Es el wrapper operativo para generar módulos Python derivados de `.modelspec`:

```powershell
conda run --no-capture-output -n om_env python tools/agent/generate_model_from_spec.py models/models_py/<model>.modelspec --overwrite
```

Reglas:

- usarlo para `.modelspec` -> `models/models_py/*.py` cuando se solicite generación;
- no editar módulos generados a mano si la fuente de verdad es el `.modelspec`;
- validar después con tests focales de parser/validator/lowering/codegen o import/build del modelo generado;
- no usarlo para `.experimentspec`: todavía no hay script equivalente de generación de experimentos.

### 5.9 `run_external_tutorials.py`

Valida los tutoriales y golden examples externos seleccionados para la capa OpenModelica/FMU:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
```

Para obtener evidencia con runtime real:

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
```

Reglas:

- `fake-first` valida el recorrido tutorial sin exigir OpenModelica/FMPy operativo;
- `real-runtime` debe ir precedido por `preflight_runtime.py modelica fmu` o reportar skips de runtime explícitos;
- los resúmenes de ejecución se guardan bajo `notes/agent-runs/YYYY-MM-DD/`.

### 5.10 Wrappers canónicos de fuentes CybSim Modelica

Para revisar, validar o preparar cambios en fuentes Modelica de la librería externa CybSim, usar los wrappers canónicos bajo `tools/agent/`:

```text
tools/agent/cybsim_sources_context_check.py
tools/agent/cybsim_env_check.py
tools/agent/cybsim_validate_class.py
tools/agent/cybsim_validate_package.py
tools/agent/cybsim_validate_matrix.py
```

Comandos típicos:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_sources_context_check.py --cybsim-root CybSim --bundle-dir artifacts/cybsim_sources_bundles
conda run --no-capture-output -n om_env python tools/agent/cybsim_env_check.py --cybsim-root CybSim --load-package
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_class.py <CLASS> --cybsim-root CybSim --stages load,exists,restriction,check,instantiate
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_package.py <PACKAGE> --cybsim-root CybSim --roots <ROOTS> --max-classes <N>
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_matrix.py --matrix <APPROVED_JSON> --mode capture
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_matrix.py --matrix <APPROVED_JSON> --mode compare --baseline <BASELINE_JSON>
```

Reglas:

- resolver y reportar por separado los repositorios PyxCybSim y CybSim;
- guardar logs, reports, workdirs, resultados y fingerprints fuera de CybSim, normalmente en `notes/agent-runs/YYYY-MM-DD/`;
- usar `cybsim_sources_context_check.py` antes de tratar bundles como contexto fresco; si el resultado es `STALE`, `MISSING` o `UNVERIFIABLE`, usar fuente viva o reportar el bloqueo;
- usar `cybsim_env_check.py` para preflight real de entorno y carga de paquete;
- usar `cybsim_validate_class.py` para `loadFile`, existencia, tipo, `checkModel`, `instantiateModel` y simulación explícita de una clase;
- usar `cybsim_validate_package.py` para paquetes o subárboles acotados;
- usar `cybsim_validate_matrix.py` solo con una matriz estructurada aprobada que declare clases, stages, variables, grids, solver, tolerancias y baseline;
- no componer cadenas OpenModelica opacas cuando un wrapper cubre la operación;
- detenerse ante runtime requerido ausente, bundle stale/unverifiable cuando se necesita contexto fresco, archivos CybSim objetivo sucios, raíces/clases inexistentes o matriz aprobada ausente.

Los scripts `scripts/build_cybsim_sources_bundles.py` y `scripts/cybsim_list_models.py` siguen siendo útiles como soporte inspeccionado, pero no sustituyen a los wrappers canónicos de validación. `build_cybsim_sources_bundles.py` genera bundles derivados bajo `artifacts/cybsim_sources_bundles/`; `cybsim_list_models.py` lista modelos candidatos mediante OpenModelica/OMPython, pero no simula ni valida una edición de fuente CybSim.

## 6. Matriz de validación recomendada

| Tipo de cambio | Validación mínima |
|---|---|
| Solo documentación/prompt | Revisión estática; confirmar rutas/nombres, referencias con `rg`, `git diff --check`, y que no se modificaron artefactos fuera de alcance. |
| Prompt system CybSim | Revisión estática; confirmar separación entre `flow-sim-modelica` y `cybsim-*`, presencia de los prompt files, y ausencia de cambios en Python runtime, `.modelspec`, `.experimentspec`, notebooks, FMUs o fuentes CybSim `.mo`. |
| `.modelspec` | Parse/validate/lower del fichero; si se genera módulo, usar `generate_model_from_spec.py` cuando exista + tests focales. |
| `.experimentspec` | Parse/validate/model-bound/lower del fichero; ejecución con `run_experiment_spec_file` solo si se pide o se cambia ejecución/datasets/métricas. |
| Módulo Python puro | `env_check.py` + `run_tests.py --scope sandbox --paths <tests>`. |
| Cambio cross-layer puro | `run_tests.py --scope sandbox-integration` o paths focales. |
| Notebook sin runtime externo | `inspect_notebook.py` si procede + `run_notebook.py --clear-first --inplace`. |
| Notebook con R/PKNCA | `run_notebook.py --preflight r --preflight pknca --clear-first --inplace`. |
| FMU/OpenModelica | `preflight_runtime.py modelica fmu` + test/notebook focal. |
| Fuentes CybSim `.mo` | Revisión estática de `.mo`, `package.mo` y `package.order`; `cybsim_sources_context_check.py` si se usan bundles; `cybsim_env_check.py --load-package` para preflight real; `cybsim_validate_class.py` o `cybsim_validate_package.py` para validación estructural; `cybsim_validate_matrix.py` solo con matriz aprobada para fingerprints. |
| Tutoriales externos OpenModelica/FMU | `run_external_tutorials.py --mode fake-first`; para evidencia real, `preflight_runtime.py modelica fmu` + `run_external_tutorials.py --mode real-runtime`. |
| LLM local/remoto | `preflight_runtime.py llm` + tests `--scope llm` solo si procede. |
| Configuración de agente | Revisión estática + comando de comprobación mínimo si existe. |

No convertir fallos de entorno en cambios de código. Primero clasificar: paquete ausente, intérprete incorrecto, fallo R/PKNCA, fallo OpenModelica/FMU, permisos/rutas, outputs obsoletos, tests obsoletos o regresión real.

## 7. Uso desde VS Code: tareas recomendadas

Las tareas de VS Code deben llamar a los mismos scripts canónicos que los agentes usan desde terminal. No sustituyen a los prompt files; facilitan lanzar validaciones desde `Terminal > Run Task...`.

Tareas útiles:

```text
PyxCybSim: agent env check
PyxCybSim: agent tests sandbox
PyxCybSim: agent tests sandbox integration
PyxCybSim: agent tests focused file
PyxCybSim: agent tests focused file safe
PyxCybSim: inspect active notebook
PyxCybSim: inspect prompted notebook
PyxCybSim: run active notebook clear inplace
PyxCybSim: run prompted notebook clear inplace
PyxCybSim: agent preflight Jupyter
PyxCybSim: agent preflight R/PKNCA
PyxCybSim: agent preflight Modelica/FMU
PyxCybSim: agent preflight LLM
Ruff: Lint (PyxCybSim)
Ruff: Format (PyxCybSim)
Ruff: Fix (PyxCybSim)
Ruff: Lint (Current File)
Ruff: Format (Current File)
FMU: List models (prompt roots)
FMU: Export (prompt model, ME)
FMU: Export (prompt model, CS)
FMU: Export (env CYBSIM_MODEL, ME)
AI: Ask (PyxCybSim)
AI: Ask about current file
AI: Explain last command
```

## 8. GitHub Copilot, Codex y prompt files

Los prompt files viven en:

```text
.github/prompts/*.prompt.md
```

Las instrucciones globales viven en:

```text
.github/copilot-instructions.md
```

La guía humana ampliada para escoger prompt files vive en:

```text
doc/guia_prompt_files_copilot_codex.md
```

Composición conceptual:

1. **Artefacto:** módulo, notebook, modelo, review o sesión.
2. **Flujo:** capa de trabajo: modelo, simulación, datasets, PKNCA, métricas, study, sweeps.
3. **Overlay:** intención adicional sin cambiar la capa principal.
4. **Acción:** comenzar, extender, revisar, refactorizar o cerrar sesión.

Ejemplos:

```text
/create-model-linear-spec
/create-model-nonlinear-hybrid-spec
/create-experiment-spec
/create-experiment-spec-baseline-from-module
/flow-study
```

```text
/model-straube-lti
/flow-sim-lti
/action-start
```

```text
/flow-study
/overlay-results
/action-extend
```

```text
/review-failing-nb
```

Los prompt files no deben contener comandos manuales extensos de `pytest` o `nbconvert`. Deben referir el contrato central y los wrappers bajo `tools/agent/`.

### 8.1 Mantener la proyección de prompts instalados

Ejecutar desde la raíz del checkout activo, con el entorno `om_env` y la
procedencia de importación comprobada según la sección 5.7. Tras editar la
fuente de autoría, inspeccionar las huellas registradas y observadas, las
secciones seleccionadas y el diff de los cuerpos proyectados.

```powershell
conda run --no-capture-output -n om_env python tools/agent/manage_prompt_projection.py --report
```

Si cambia la huella de la fuente y los cuerpos coinciden, usar la primera
variante de actualización. Si cambia el contenido proyectado, revisar el
diff y usar la segunda variante con el valor que el informe muestra como
`Review SHA256`. Repetir el informe si se vuelve a editar la fuente o la
selección. La actualización verifica la receta y genera ambos recursos.
La receta conserva su versión y revisión base. Si la revisión base se
actualiza, declarar explícitamente el commit de las fuentes revisadas en
`SOURCE_REVISION`. Reservar los cambios de versión para una decisión
explícita sobre el contrato de proyección.

```powershell
conda run --no-capture-output -n om_env python tools/agent/manage_prompt_projection.py --update
# Variante para un cambio de contenido proyectado ya revisado.
conda run --no-capture-output -n om_env python tools/agent/manage_prompt_projection.py --update --acknowledge 'SHA256_DEL_INFORME'
```

Verificar la reproducción y el catálogo instalado, y ejecutar las pruebas
focales. Para tareas potencialmente bloqueantes aplicar la sección 4.4.

```powershell
conda run --no-capture-output -n om_env python tools/agent/manage_prompt_projection.py --check
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_prompts.py tests/test_manage_prompt_projection.py --timeout 1800
git diff --check
```

Preparar el commit de la fuente, la receta `core/llm/prompt_manifest.py` y
los dos derivados generados, `prompt_projection.json` y
`_prompt_projection_pin.py`. Revisar `git diff --cached` para comprobar que
el cambio está completo. Aplicar la [política de revisión y publicación Git](../.github/copilot-instructions.md#política-de-revisión-y-publicación-git)
para la revisión independiente y el avance rápido con autorización del autor
para la campaña concreta.

Un archivo nuevo solo se incorpora al producto por decisión explícita. Para
registrar una familia científica, declarar la fuente y sus secciones o
delimitadores en `SOURCES` o `FLOW_SOURCES` y la composición en `FAMILIES`.
Revisar la compatibilidad de artefacto e intención en `core/llm/prompts.py`,
cubrir la selección y composición con pruebas y revisar la proyección antes
de aprobar su regeneración. Cualquier cambio de disponibilidad en una
distribución requiere evidencia de su instalación según la fase aplicable.

Si una interrupción conserva `core/llm/.prompt_projection_update/`, comprobar
que el proceso terminó. Revisar las copias `.before` contra Git y restaurar
los archivos afectados antes de retirar el directorio y repetir `--report`.

## 9. Configuración recomendada de aider

Aider debe cargar siempre un contexto pequeño y estable:

```text
.github/copilot-instructions.md
doc/guia_operativa_agentes_pyxcybsim.md
ai-shell/prompts/system/pyxcybsim-core.md
ai-shell/prompts/system/shared-coding-conventions.md
```

No conviene cargar todo `.github/prompts/` automáticamente. Los prompts de workflow se cargan bajo demanda.

Configuración recomendada de `.aider.conf.yml` en la raíz:

```yaml
auto-commits: false
pretty: true
dark-mode: true
cache-prompts: true
restore-chat-history: true
watch-files: false
edit-format: diff
map-tokens: 4096

read:
  - .github/copilot-instructions.md
  - doc/guia_operativa_agentes_pyxcybsim.md
  - ai-shell/prompts/system/pyxcybsim-core.md
  - ai-shell/prompts/system/shared-coding-conventions.md

test-cmd: conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox
lint-cmd: conda run --no-capture-output -n om_env python -m ruff check core tests tools --force-exclude
```

Criterios:

- `read:` contiene contexto global, no workflows específicos;
- `test-cmd` llama al wrapper canónico;
- `auto-commits: false` evita commits automáticos no revisados;
- `edit-format: diff` reduce ediciones destructivas.

## 10. Configuración recomendada de `ai-shell`

`ai-shell/config/ai-shell.ps1` debe incluir `CoreReadFiles` con la guía en `doc/`:

```powershell
$Global:AiShell = @{
    Home                    = $aiShellHome
    RepoRoot                = $repoRoot
    LogDir                  = Join-Path $aiShellHome "logs"
    PromptRoot              = Join-Path $aiShellHome "prompts"
    Backend                 = "aider"
    ReadOnly                = $true
    AiderConfig             = Join-Path $repoRoot ".aider.conf.yml"
    DefaultAskProfile       = "ask"
    DefaultPlanProfile      = "plan"
    DefaultEditProfile      = "refactor"
    DefaultArchitectProfile = "architect"
    AutoAcceptArchitect     = $false

    CoreReadFiles           = @(
        ".github\copilot-instructions.md",
        "doc\guia_operativa_agentes_pyxcybsim.md",
        "ai-shell\prompts\system\pyxcybsim-core.md",
        "ai-shell\prompts\system\shared-coding-conventions.md"
    )
}
```

`backend.ps1` debe añadir esos `CoreReadFiles` como `--read` en todas las llamadas aider-backed. Así `ask`, `ai-plan` y `ai-arch` usan siempre el contrato operacional del proyecto.

La carpeta `ai-shell/prompts` no debe duplicar `.github/prompts`. Debe contener solo perfiles terminales y reglas de backend:

```text
ai-shell/prompts/profiles/ask.md
ai-shell/prompts/profiles/plan.md
ai-shell/prompts/profiles/verify.md
ai-shell/prompts/profiles/refactor.md
ai-shell/prompts/profiles/architect.md
ai-shell/prompts/system/pyxcybsim-core.md
ai-shell/prompts/system/shared-coding-conventions.md
```

## 11. Comandos útiles de `ai-shell`

Estos comandos pueden existir como envoltorios PowerShell bajo `ai-shell/bin/`. No necesitan una guía separada si quedan resumidos aquí.

| Comando | Uso |
|---|---|
| `ask` | Consulta rápida con contexto del proyecto. |
| `explain` | Explicar tracebacks, logs, avisos o salida de comandos. |
| `ai-status` | Mostrar backend activo, repo root, modelo y claves disponibles. |
| `ask-file` | Preguntar por un fichero concreto pequeño o mediano. |
| `ask-last` | Analizar el último comando, `LASTEXITCODE` y último error PowerShell. |
| `ask-cmd` | Generar comandos PowerShell acotados. |
| `ai-plan` | Planificación/verificación sin editar. |
| `ai-arch` | Diseño e implementación guiada si el backend lo permite. |

Ejemplos:

```powershell
Get-Content notes\agent-runs\2026-05-22\pytest.log | explain
```

```powershell
ai-plan "Plan the minimal fix" -ReadFiles .github\prompts\review-failing-nb.prompt.md
```

```powershell
ai-arch "Refactor the input-compilation path minimally" `
  -Files core\scenarios\input_compiler.py `
  -Files tests\test_input_compiler_and_state_jumps.py `
  -ReadFiles .github\prompts\flow-sim-lti.prompt.md
```

## 12. Uso de prompts `.github` desde `ai-shell`

Regla: `ai-shell/prompts/profiles/*.md` define el modo terminal; `.github/prompts/*.prompt.md` define el workflow PyxCybSim.

Ejemplo para extender un notebook existente:

```powershell
ai-arch "Add a compact SimulationManager section to this existing notebook; preserve current direct simulation cells" `
  -Files experiments\tutorial\two_comp_depot_baseline_from_module.ipynb `
  -ReadFiles .github\prompts\notebook-edit.prompt.md `
  -ReadFiles .github\prompts\flow-sim-lti.prompt.md `
  -ReadFiles .github\prompts\action-extend.prompt.md
```

Validación canónica:

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments\tutorial\two_comp_depot_baseline_from_module.ipynb --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments\tutorial\two_comp_depot_baseline_from_module.ipynb --clear-first --inplace
```

## 13. Uso de prompts `.github` desde aider directo

Abrir aider desde la raíz:

```powershell
aider
```

Cargar workflow específico:

```text
/read .github/prompts/flow-metrics-lti.prompt.md
```

Añadir archivos editables:

```text
/add core/metrics/ltimetrics.py
/add tests/test_ltimetrics_terminal_mode.py
```

Pedir el cambio:

```text
Apply the minimal implementation consistent with the loaded workflow prompt.
```

Validar fuera de aider:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_terminal_mode.py
```

## 14. Cuándo usar cada herramienta

| Situación | Recomendación |
|---|---|
| Cambio local pequeño en módulo o notebook | Copilot o Codex con prompt file específico. |
| Refactor multiarchivo con diffs inspeccionables | aider directo. |
| Planificación sin editar | `ai-plan` o Codex en modo análisis. |
| Diagnóstico de log o traceback | `explain`. |
| Validación reproducible | Siempre `tools/agent/*.py`. |
| Trabajo largo con varias decisiones | aider directo o Codex con archivos editables explícitos. |
| Selección de prompt files | Consultar `doc/guia_prompt_files_copilot_codex.md`. |

## 15. Flujos declarativos de modelos y experimentos

Regla de propiedad: `models/models_py/` contiene las declaraciones `.modelspec`
y los módulos, plantillas y demás artefactos Python de modelos propiedad del
proyecto. `core/models_py/` contiene infraestructura reutilizable de modelos y
runtime, incluida la implementación declarativa bajo `core/models_py/specs/`.
No se deben trasladar modelos concretos a `core/` ni implementar el DSL bajo
`models/`.

### 15.1 Crear o actualizar un `.modelspec`

Usar:

```text
.github/copilot-instructions.md
.github/prompts/create-model-linear-spec.prompt.md
# o
.github/prompts/create-model-nonlinear-hybrid-spec.prompt.md
```

Si se solicita el módulo Python derivado y el wrapper existe:

```powershell
conda run --no-capture-output -n om_env python tools/agent/generate_model_from_spec.py models/models_py/<model>.modelspec --overwrite
```

Después validar con tests focales de `tests/test_model_spec_*` o import/build del modelo generado.

### 15.2 Crear o actualizar un `.experimentspec`

Para el primer baseline mínimo desde un módulo interno existente o generado desde `.modelspec`, usar:

```text
.github/copilot-instructions.md
.github/prompts/create-experiment-spec-baseline-from-module.prompt.md
.github/prompts/flow-study.prompt.md
```

Ese prompt debe producir una fuente pequeña con modelo, unidades, tiempo, estados iniciales, un regimen o entrada mínima, estudio, ejecución, outputs y un dataset long si está soportado. No debe añadir métricas, población, notebooks, runners ni política de runtime externo salvo petición explícita.

Para crear o ampliar una especificación declarativa más completa, usar:

```text
.github/copilot-instructions.md
.github/prompts/create-experiment-spec.prompt.md
.github/prompts/<flujo dominante>.prompt.md
```

Validación mínima directa:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; from core.scenarios.experiment_specs import parse_experiment_spec_file, validate_experiment_spec, validate_experiment_spec_model_bound, lower_experiment_spec; p=Path(r'<SPEC_PATH>'); spec=parse_experiment_spec_file(p); r=validate_experiment_spec(spec); rb=validate_experiment_spec_model_bound(spec); lowered=lower_experiment_spec(spec); print(spec.name, r.ok, rb.ok, len(lowered.dataset_specs), len(lowered.metric_specs))"
```

No existe todavía un `generate_experiment_from_spec.py`; la ejecución debe usar las APIs implementadas (`run_experiment_spec` / `run_experiment_spec_file`) y solo cuando proceda.

Para extender un notebook generado desde una fuente `.experimentspec`, mantener el `.experimentspec` como fuente reproducible y usar `notebook-edit.prompt.md` con `action-extend.prompt.md`.

## 16. Flujos prácticos recomendados

### 16.1 Revisar o corregir un módulo Python

1. Leer módulos implicados y reconstruir el pipeline.
2. Aplicar el cambio mínimo.
3. Ejecutar test focal.
4. Ampliar a `sandbox` o `sandbox-integration` si toca contratos compartidos.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_nombre.py
```

### 16.2 Revisar un notebook con fallo

1. Inspeccionar errores guardados.
2. Identificar la primera celda fallida real.
3. Editar con herramienta notebook-aware, no con `apply_patch` textual.
4. Ejecutar completo desde disco.

```powershell
conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/VdStudy/notebook.ipynb --errors --large-outputs
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/VdStudy/notebook.ipynb --clear-first --inplace
```

### 16.3 Revisar un notebook con PKNCA

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_notebook.py experiments/VdStudy/notebook.ipynb --clear-first --inplace --preflight r --preflight pknca
```

Si falla, reportar si el fallo procede de R, `rpy2`, paquete PKNCA, datos exportados, unidades o código Python.

### 16.4 Revisar FMU/OpenModelica

```powershell
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_fmu_interface.py tests/test_fmu_run_smoke.py
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode fake-first
conda run --no-capture-output -n om_env python tools/agent/run_external_tutorials.py --mode real-runtime
```

Este flujo valida contratos PyxCybSim de binding/ejecución/datasets con runtimes externos. No es un flujo de edición de fuentes CybSim `.mo`.

### 16.4.1 Revisar o crear fuentes CybSim Modelica

Usar prompts `cybsim-*` cuando la tarea pida revisar, crear, editar o refactorizar fuentes Modelica de CybSim. El contexto preferente son los bundles de:

```text
artifacts/cybsim_sources_bundles/
```

Antes de usarlos como contexto fresco:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_sources_context_check.py --cybsim-root CybSim --bundle-dir artifacts/cybsim_sources_bundles
```

Si el bundle está obsoleto, ausente o no verificable, usar el árbol CybSim vivo o detenerse si la tarea exige contexto fresco. Si se requiere evidencia real OpenModelica, usar los wrappers canónicos:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_env_check.py --cybsim-root CybSim --load-package
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_class.py <CLASS> --cybsim-root CybSim --stages load,exists,restriction,check,instantiate
conda run --no-capture-output -n om_env python tools/agent/cybsim_validate_package.py <PACKAGE> --cybsim-root CybSim --roots <ROOTS> --max-classes <N>
```

Para fingerprints numéricos o comparación antes/después, usar `cybsim_validate_matrix.py` solo con una matriz estructurada aprobada. No reparar fallos de fuente CybSim cambiando wrappers PyxCybSim, ni reparar fallos de wrappers/runtime PyxCybSim cambiando fuentes CybSim.

#### Regla GUI para conectores Modelica

Al crear o modificar un icono o diagrama Modelica, inventariar todos los conectores visibles y condicionales antes de aceptar la geometría. Reservar posiciones no solapadas también para los conectores que puedan habilitarse después; separarlos con claridad y distribuirlos regularmente o según su significado, sin imponer una plantilla universal de coordenadas. Comprobar tanto la extensión ordinaria como una instancia ampliada y distinguir la geometría de clase (`Icon`, `Diagram`, `iconTransformation`) de la escala y orientación de una instancia (`Placement(transformation(extent=...))`). Revisar etiquetas, extremos de las líneas y posibles solapamientos bajo todas las configuraciones condicionales relevantes. La mera existencia estática de un conector o de una `Line(...)` no demuestra legibilidad: cuando la puerta lo exija, la aceptación visual sigue requiriendo revisión manual en OMEdit.

### 16.4.2 Preparar y producir figuras del libro CybSim

Usar `.github/prompts/flow-cybsim-book-figures.prompt.md` y
`doc/cybsim_book_figure_operations.md`. La petición declarativa pertenece al
libro y expresa intención; el manifiesto es evidencia generada y no se rellena
a mano.

Antes de pedir capturas OMEdit, generar la hoja determinista:

```powershell
conda run --no-capture-output -n om_env python tools/agent/cybsim_book_figures.py prepare `
  --campaign <request-id-or-json> `
  --simulation-root C:\path\to\Simulation `
  --cybsim-root C:\path\to\CybSim
```

La hoja calcula nombre y directorio raw, perfil, ancho LaTeX y píxeles nativos
mínimos para 300 dpi. Las capturas manuales reales se conservan sin modificar
en `latex/figures/manual-input/<campaign>/`; no se permite upscale ni contenido
GUI fabricado. Computer Use es opcional, no un requisito del flujo.

Para ejecución y evidencia usar, según corresponda, `audit`, `build`, `verify`
y `report`. Las gráficas con runtime real se componen con
`flow-sim-modelica.prompt.md`; la integración y el build del libro se componen
con `latex-operational-local.prompt.md`. Frescura, validación técnica y revisión
del autor permanecen estados independientes.

Una campaña genérica declara `phase_order` y, por artefacto, fase y lane. La
lane manual exige raws OMEdit pero no evidencia científica; la científica
exige runtime/datos pero no raws; la `book_native` enlaza una fuente versionada
con una derivación determinista sin fingir ninguno de los otros dos tipos.
`--execution-phase` autoriza la fase activa, conserva aprobaciones exactas de
fases anteriores y mantiene como propuestas las posteriores. Las campañas
históricas Phase 10G conservan sin migración sus etiquetas y resúmenes
`PRE10G_*`/`PHASE10G_*`.

El backlog Phase 10G se importa para prepopular un paquete compacto de
decisiones no resueltas. No se pide al autor rellenar 54 esquemas completos y
no se considera ejecutable hasta aplicar decisiones, emitir una petición v1 y
generar la hoja de captura.

### 16.5 Cierre de sesión larga

Usar un prompt `session-*` y guardar un resumen bajo:

```text
notes/session-compress/
```

El resumen debe incluir objetivo, capas afectadas, archivos leídos/modificados, comandos, exit codes, logs, riesgos, supuestos y siguiente paso recomendado.

El handoff es temporal: al cerrar la fase o investigación, promover su contenido
duradero a `doc/`, archivar el contexto histórico o retenerlo explícitamente
como evidencia operativa. Una decisión canónica no debe existir solo en un
handoff. Aplicar `doc/documentation_lifecycle.md` y ejecutar, cuando corresponda,
`tools/agent/check_notes_lifecycle.py`.

Documentation closure:

- [ ] durable decisions promoted to doc/
- [ ] historical material archived or labeled
- [ ] raw logs left under notes/
- [ ] stale handoff references removed
- [ ] book candidates recorded
- [ ] canonical replacement linked

## 17. Migración de documentos

Estado recomendado:

```text
doc/guia_operativa_agentes_pyxcybsim.md      # conservar; guía operativa única
doc/guia_prompt_files_copilot_codex.md       # conservar; guía humana de prompts
```

Archivos raíz a retirar tras confirmar que no hay referencias internas:

```text
Ayuda_IA_PKMetrics.md
aider_ai_shell_manual_pyxcybsim.md
```

Archivo `doc/AI_SHELL_POWERSHELL_COMMANDS.md`:

- no debe mantenerse como guía separada si solo describe `explain`, `ai-status`, `ask-file`, `ask-last` y `ask-cmd`;
- su contenido útil queda resumido en la sección 11;
- puede conservarse solo si actúa como documentación técnica de instalación de scripts concretos bajo `ai-shell/bin/`, no como guía operativa general.

## 18. Regla de oro

Para cualquier tarea de agente en PyxCybSim:

```text
.github/copilot-instructions.md
+ prompt file específico bajo .github/prompts/ si procede
+ doc/guia_operativa_agentes_pyxcybsim.md para operación/validación
+ tools/agent/*.py para validar
```

No duplicar contratos, no validar desde estado interactivo y no convertir fallos de entorno en cambios científicos o de código.
