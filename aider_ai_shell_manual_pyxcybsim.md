# Aider, ai-shell y prompt tree en PyxCybSim

## 1. Decisión de diseño

La configuración recomendada es usar **un único árbol canónico de instrucciones de workflow** y una capa terminal ligera para `ai-shell`.

La fuente canónica debe ser:

```text
.github/copilot-instructions.md
.github/prompts/*.prompt.md
Ayuda_IA_PKMetrics.md
tools/agent/*.py
```

La capa `ai-shell/prompts` no debe duplicar esos prompts. Debe contener sólo **perfiles terminales**:

```text
ai-shell/prompts/profiles/ask.md
ai-shell/prompts/profiles/plan.md
ai-shell/prompts/profiles/verify.md
ai-shell/prompts/profiles/refactor.md
ai-shell/prompts/profiles/architect.md
ai-shell/prompts/system/pyxcybsim-core.md
ai-shell/prompts/system/shared-coding-conventions.md
```

Esto evita deriva entre GitHub Copilot y aider. Los prompts `.github/prompts/*.prompt.md` se pueden usar también con aider porque son Markdown normal.

---

## 2. Qué debe cargar siempre aider

Aider debe tener siempre un contexto pequeño y estable:

```text
.github/copilot-instructions.md
Ayuda_IA_PKMetrics.md
ai-shell/prompts/system/pyxcybsim-core.md
ai-shell/prompts/system/shared-coding-conventions.md
```

Estos archivos contienen:

- arquitectura de PyxCybSim;
- contratos de validación;
- uso de `tools/agent`;
- reglas de notebooks;
- reglas de tests;
- separación de capas.

No conviene cargar todo `.github/prompts/` automáticamente. Los prompts de workflow se cargan bajo demanda.

---

## 3. Configuración recomendada de `.aider.conf.yml`

En la raíz del repositorio:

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
  - Ayuda_IA_PKMetrics.md
  - ai-shell/prompts/system/pyxcybsim-core.md
  - ai-shell/prompts/system/shared-coding-conventions.md

test-cmd: conda run -n om_env python tools/agent/run_tests.py --scope sandbox
lint-cmd: conda run -n om_env python -m ruff check core tests tools --force-exclude
```

Criterio:

- `read:` contiene contexto global, no workflows específicos;
- `test-cmd` llama al wrapper canónico;
- `auto-commits: false` evita commits automáticos no revisados;
- `edit-format: diff` reduce ediciones destructivas.

---

## 4. Configuración recomendada de ai-shell

`ai-shell/config/ai-shell.ps1` debe incluir una lista `CoreReadFiles`:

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
        "Ayuda_IA_PKMetrics.md",
        "ai-shell\prompts\system\pyxcybsim-core.md",
        "ai-shell\prompts\system\shared-coding-conventions.md"
    )
}
```

`backend.ps1` debe añadir esos `CoreReadFiles` como `--read` en todas las llamadas aider-backed. Así `ask`, `ai-plan` y `ai-arch` usan siempre el contrato operacional del proyecto.

---

## 5. Cómo usar prompts de `.github` desde ai-shell

Los prompts de notebook deben elegirse según el objetivo:

- `.github/prompts/notebook-baseline-evaluation-from-module.prompt.md`: crear un notebook compacto nuevo desde un módulo.
- `.github/prompts/notebook-model-evaluation-from-module.prompt.md`: crear un notebook técnico más completo desde un módulo.
- `.github/prompts/notebook-edit.prompt.md`: modificar o extender un notebook existente con cambios localizados.
- `.github/prompts/review-failing-nb.prompt.md`: diagnosticar y corregir un notebook que falla.
- `.github/prompts/review-domain-nb.prompt.md`: revisar un notebook que ejecuta pero cuyos resultados son científicamente sospechosos.

Ejemplo para extender un notebook existente sin tratarlo como fallo:

```powershell
ai-arch "Add a compact SimulationManager section to this existing notebook; preserve current direct simulation cells" `
  -Files experiments\tutorial\two_comp_depot_baseline_from_module.ipynb `
  -ReadFiles .github\prompts\notebook-edit.prompt.md `
  -ReadFiles .github\prompts\flow-sim-lti.prompt.md `
  -ReadFiles .github\prompts\action-extend.prompt.md
```

Validación canónica para edición de notebooks:

```powershell
conda run -n om_env python tools/agent/inspect_notebook.py experiments\tutorial\two_comp_depot_baseline_from_module.ipynb --errors --large-outputs
conda run -n om_env python tools/agent/run_notebook.py experiments\tutorial\two_comp_depot_baseline_from_module.ipynb --clear-first --inplace
```


Los prompts de `.github/prompts` se cargan como read-only context cuando la tarea lo requiere.

Ejemplo para planificar métricas LTI:

```powershell
ai-plan "Plan the minimal update for this metrics change" `
  -Files core\metrics\ltimetrics.py `
  -ReadFiles .github\prompts\flow-metrics-lti.prompt.md
```

Ejemplo para revisar un notebook fallido:

```powershell
ai-plan "Diagnose the failing notebook without editing yet" `
  -ReadFiles .github\prompts\review-failing-nb.prompt.md `
  -ReadFiles experiments\VdStudy\my_notebook.ipynb
```

Ejemplo para arquitectura con posibilidad de edición:

```powershell
ai-arch "Refactor the input-compilation path minimally" `
  -Files core\scenarios\input_compiler.py `
  -Files tests\test_input_compiler_and_state_jumps.py `
  -ReadFiles .github\prompts\flow-sim-lti.prompt.md
```

Regla: `ai-shell/prompts/profiles/*.md` define el modo; `.github/prompts/*.prompt.md` define el workflow.

---

## 6. Cómo usar prompts de `.github` desde aider directo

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
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_terminal_mode.py
```

---

## 7. Cuándo usar aider directamente

Usa `aider` directamente cuando necesites una sesión interactiva multi-paso:

- vas a añadir y quitar archivos con `/add` y `/drop`;
- necesitas preguntar con `/ask` antes de editar;
- quieres cargar varios prompts con `/read`;
- quieres inspeccionar diffs antes de aceptar;
- estás haciendo un refactor o cambio multiarchivo;
- necesitas iterar con varias validaciones.

Ejemplo:

```powershell
aider --model o3
```

Dentro:

```text
/read .github/prompts/module-extend-python.prompt.md
/add core/metrics/moments.py
/add tests/test_moments_extended.py
/ask Explain current VCLz_moments API compatibility.
```

Después de editar:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py
```

---

## 8. Cuándo usar ai-shell

Usa `ai-shell` cuando quieras una operación terminal acotada:

- explicación rápida;
- análisis de log;
- planificación sin edición;
- revisión con perfil estricto;
- una orden puntual a aider con contexto explícito;
- trabajo desde PowerShell sin entrar en una sesión aider larga.

Comandos típicos:

```powershell
ask "What does this error mean?"
```

```powershell
Get-Content notes\agent-runs\2026-05-22\pytest.log | explain
```

```powershell
ai-plan "Plan the minimal fix" -ReadFiles .github\prompts\review-failing-nb.prompt.md
```

```powershell
ai-arch "Design and implement this small refactor" `
  -Files core\scenarios\runners.py `
  -Files tests\test_runners.py `
  -ReadFiles .github\prompts\flow-sim-lti.prompt.md
```

Regla: si la tarea va a durar más de unos pocos turnos o requiere varias decisiones, abre `aider` directamente.

---

## 9. Uso combinado recomendado

### Caso A: duda rápida

```powershell
ask "Explain the difference between run_tests.py --scope sandbox and --scope sandbox-integration"
```

### Caso B: log fallido

```powershell
Get-Content notes\agent-runs\2026-05-22\pytest_sandbox.log | explain
```

### Caso C: planificación sin edición

```powershell
ai-plan "Plan how to extend Vz estimation to this case" `
  -ReadFiles .github\prompts\flow-metrics-lti.prompt.md
```

### Caso D: cambio multiarchivo

```powershell
aider --model o3
```

Dentro de aider:

```text
/read .github/prompts/flow-metrics-lti.prompt.md
/add core/metrics/ltimetrics.py
/add core/metrics/moments.py
/add tests/test_ltimetrics_terminal_mode.py
```

### Caso E: notebook

Primero inspección:

```powershell
conda run -n om_env python tools/agent/inspect_notebook.py experiments\VdStudy\notebook.ipynb --errors --large-outputs
```

Después aider sólo si el notebook está manejable:

```text
/read .github/prompts/review-failing-nb.prompt.md
/add experiments/VdStudy/notebook.ipynb
```

Validación final:

```powershell
conda run -n om_env python tools/agent/run_notebook.py experiments\VdStudy\notebook.ipynb --clear-first --inplace
```

---

## 10. Cómo asegurarse de que está bien configurado

### 10.1 Comprobar ai-shell

```powershell
ai-status
```

Debe mostrar:

- `Backend: aider`
- `RepoRoot` correcto
- `PromptRoot` apuntando a `ai-shell\prompts`
- `AiderConfig` apuntando a `.aider.conf.yml`
- `Aider: available`
- modelo configurado

### 10.2 Comprobar entorno del proyecto

```powershell
conda run -n om_env python tools/agent/env_check.py
```

Debe terminar con:

```text
REQUIRED_FAILURES=0
```

### 10.3 Comprobar que aider carga instrucciones

Prueba segura:

```powershell
ai-plan "List the canonical validation command for a pure Python module change. Do not edit files."
```

Respuesta esperada: debe mencionar `tools/agent/run_tests.py`, no `python -m pytest` manual.

### 10.4 Comprobar workflow prompt `.github`

```powershell
ai-plan "State the notebook validation authority for this project." `
  -ReadFiles .github\prompts\review-failing-nb.prompt.md
```

Respuesta esperada: debe mencionar `tools/agent/run_notebook.py --clear-first --inplace` o equivalente.

### 10.5 Comprobar aider directo

```powershell
aider --message "State the canonical validation command for sandbox tests. Do not edit files."
```

Respuesta esperada: debe mencionar:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox
```

---

## 11. Regla de oro para prompts cruzados

No mantengas dos versiones paralelas del mismo workflow.

Correcto:

```text
.github/prompts/flow-metrics-lti.prompt.md  ← workflow canónico
ai-shell/prompts/profiles/plan.md           ← modo terminal
```

Incorrecto:

```text
.github/prompts/flow-metrics-lti.prompt.md
ai-shell/prompts/profiles/metrics-lti.md    ← duplicado divergente
```

Si necesitas un nuevo workflow, créalo en `.github/prompts` y úsalo tanto desde Copilot como desde aider/ai-shell.

---

## 12. Seguridad

No versionar nunca:

```text
ai-shell/config/user.local.ps1
```

Si ese archivo contiene claves API en texto plano:

1. revoca/rota esas claves;
2. asegúrate de que el archivo está en `.gitignore`;
3. conserva sólo una plantilla sin secretos.

Ejemplo seguro:

```powershell
# user.local.template.ps1
$Global:AiShell.Backend = "aider"
$env:AIDER_MODEL = "o3"
# $env:OPENAI_API_KEY = "<set outside the repo>"
```

---

## 13. Resumen operativo

| Necesidad | Herramienta |
|---|---|
| Explicar algo rápido | `ask` |
| Diagnosticar error/log | `explain` / `ask-last` |
| Planificar sin editar | `ai-plan` |
| Cambio pequeño con perfil | `ai-arch` |
| Sesión multiarchivo interactiva | `aider` directo |
| Validar tests | `tools/agent/run_tests.py` |
| Validar notebook | `tools/agent/inspect_notebook.py` + `tools/agent/run_notebook.py` |
| Editar notebook existente | `.github/prompts/notebook-edit.prompt.md` + prompt de flujo dominante |
| Preflight externo | `tools/agent/preflight_runtime.py` |

Flujo recomendado:

```text
diseño/reflexión -> prompt workflow .github -> aider/ai-shell -> tools/agent -> log -> resumen
```
