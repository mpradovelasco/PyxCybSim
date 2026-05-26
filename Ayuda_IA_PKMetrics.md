# Guía operativa de IA, agentes y validación en PyxCybSim

Documento de referencia para trabajar con PyxCybSim usando GitHub Copilot, prompt files, `ai-shell`, tareas de VS Code y los scripts canónicos de ejecución bajo `tools/agent/`.

La regla central de esta versión es simple: **los agentes no deben improvisar comandos de validación si existe un script canónico del proyecto**. La generación y edición pueden hacerse desde VS Code/Copilot o desde `ai-shell`, pero la ejecución reproducible debe pasar por los wrappers del repositorio.

---

## 1. Modelo operativo recomendado

PyxCybSim combina código científico, notebooks ejecutables, integración con R/PKNCA, flujos OpenModelica/FMU y pruebas automatizadas. Por ello conviene separar claramente cuatro roles.

| Capa | Uso principal | Herramienta preferida |
|---|---|---|
| Edición incremental | crear o modificar módulos/notebooks | VS Code + GitHub Copilot |
| Planificación y revisión | reconstruir pipeline, revisar contratos, diseñar cambios | prompt files + `ai-shell` |
| Ejecución reproducible | tests, notebooks, preflights | `tools/agent/*.py` |
| Cierre de sesión | resumen, comandos ejecutados, logs, estado | prompt files `session-*` |

La separación práctica es:

- **Copilot** construye, extiende o revisa artefactos.
- **Prompt files** delimitan el tipo de tarea.
- **Scripts `tools/agent/`** validan desde disco y generan logs.
- **`ai-shell`** ayuda a diagnosticar logs, planificar y ejecutar operaciones terminales acotadas.

---

## 2. Contrato de ejecución para agentes

### 2.1 Autoridad del estado

El estado válido del proyecto es el guardado en disco. Un kernel vivo de VS Code, una salida previa o una variable interactiva no validan cambios.

Un agente solo debe declarar validado un cambio si puede reportar:

- comando exacto;
- exit code;
- ruta de log cuando exista;
- preflight usado si hay runtime externo;
- tipo de validación: test focal, test de scope o ejecución completa de notebook.

### 2.2 Entorno Python

El entorno canónico es `om_env`. La forma preferida es:

```powershell
conda run -n om_env python tools/agent/env_check.py
```

No debe usarse `python`, `pytest` o `jupyter` sin verificar antes que corresponden al entorno correcto.

### 2.3 Logs

Los scripts canónicos escriben logs bajo:

```text
notes/agent-runs/YYYY-MM-DD/
```

Los resúmenes de sesión siguen usando, cuando proceda:

```text
notes/session-compress/
```

---

## 3. Scripts canónicos bajo `tools/agent/`

La carpeta esperada es:

```text
tools/
  agent/
    env_check.py
    preflight_runtime.py
    run_tests.py
    run_notebook.py
    inspect_notebook.py
```

### 3.1 `env_check.py`

Verifica que el entorno básico de PyxCybSim es utilizable.

```powershell
conda run -n om_env python tools/agent/env_check.py
```

Uso con grupos opcionales elevados a requisito:

```powershell
conda run -n om_env python tools/agent/env_check.py --require excel
conda run -n om_env python tools/agent/env_check.py --require r --require fmu
```

Debe ser el primer comando recomendado al iniciar una sesión larga o tras cambiar de entorno.

### 3.2 `preflight_runtime.py`

Comprueba runtimes externos antes de ejecutar notebooks o tests costosos.

```powershell
conda run -n om_env python tools/agent/preflight_runtime.py jupyter
conda run -n om_env python tools/agent/preflight_runtime.py r rpy2 pknca
conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run -n om_env python tools/agent/preflight_runtime.py llm
```

Regla:

- si el notebook usa PKNCA, ejecutar `r rpy2 pknca` o usar `run_notebook.py --preflight r --preflight pknca`;
- si el test usa FMU/OpenModelica, ejecutar `modelica fmu` o usar `run_tests.py --scope modelica`;
- si el test usa LLM local/remoto, ejecutar `llm`.

### 3.3 `run_tests.py`

Wrapper canónico de pytest. Debe sustituir a comandos manuales `python -m pytest ...` en los prompts y en la validación de agentes.

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox
```

Validación focal:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_input_compiler_and_state_jumps.py
```

Scope ampliado sin runtimes externos:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox-integration
```

R/PKNCA:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope r --paths tests/test_utils_r_system.py
```

Modelica/FMU:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_fmu_interface.py tests/test_fmu_run_smoke.py
```

Tabla de scopes:

| Scope | Expresión pytest |
|---|---|
| `sandbox` | `sandbox and not slow` |
| `sandbox-integration` | `sandbox and integration and not slow` |
| `notebook` | `notebook and not slow` |
| `r` | `r and not slow` |
| `modelica` | `modelica and not slow` |
| `llm` | `llm and not slow` |
| `external` | `(r or modelica or llm) and not slow` |
| `safe` | `not r and not modelica and not llm and not slow` |
| `all` | `not slow` |

### 3.4 `run_notebook.py`

Ejecuta notebooks de forma reproducible mediante `nbconvert` y genera log.

```powershell
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/Vdis_BjornssonFull.ipynb --clear-first --inplace
```

Con preflight R/PKNCA:

```powershell
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/notebook.ipynb --clear-first --inplace --preflight r --preflight pknca
```

A un artefacto separado:

```powershell
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/notebook.ipynb --clear-first --no-inplace --output notes/agent-runs/notebook_executed.ipynb
```

Regla de validación:

- la validación final de un notebook es ejecución completa top-to-bottom;
- ejecución parcial de celdas solo sirve para debugging;
- si falla `run_notebook.py`, se reporta el fallo y no se continúa con celdas posteriores como si el notebook estuviera validado.

### 3.5 `inspect_notebook.py`

Inspección no destructiva del notebook guardado en disco.

```powershell
conda run -n om_env python tools/agent/inspect_notebook.py experiments/VdStudy/notebook.ipynb --errors --large-outputs
conda run -n om_env python tools/agent/inspect_notebook.py experiments/VdStudy/notebook.ipynb --cells
```

Debe usarse antes de pedir a un agente que revise notebooks grandes ejecutados, o cuando se sospeche que hay errores guardados en outputs.

---

## 4. Matriz de validación recomendada

| Tipo de cambio | Validación mínima |
|---|---|
| Solo documentación/prompt | revisión estática; no requiere tests salvo que toque comandos |
| Módulo Python puro | `env_check.py` + `run_tests.py --scope sandbox --paths <tests>` |
| Cambio cross-layer puro | `run_tests.py --scope sandbox-integration` o paths focales |
| Notebook sin runtime externo | `inspect_notebook.py` si procede + `run_notebook.py --clear-first --inplace` |
| Notebook con R/PKNCA | `run_notebook.py --preflight r --preflight pknca --clear-first --inplace` |
| FMU/OpenModelica | `preflight_runtime.py modelica fmu` + tests/notebook focal |
| LLM local/remoto | `preflight_runtime.py llm` + tests `--scope llm` solo si procede |

No se deben convertir fallos de entorno en cambios de código. Primero se distingue entre:

- paquete ausente;
- intérprete incorrecto;
- fallo R/PKNCA;
- fallo OpenModelica/FMU;
- permisos/rutas;
- regresión real del código.

---

## 5. Uso desde VS Code: tareas recomendadas

El paquete de actualización incluye `.vscode/tasks.json` y también un fragmento `tasks.agent-tools.fragment.json` para integración manual.

Las tareas propuestas llaman a los mismos scripts canónicos que los agentes deben usar desde terminal. No sustituyen a los prompt files; solo facilitan lanzar validaciones desde `Terminal > Run Task...`.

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



---

## 6. GitHub Copilot y prompt files

Los prompt files viven en:

```text
.github/prompts/*.prompt.md
```

Las instrucciones globales viven en:

```text
.github/copilot-instructions.md
```

### 6.1 Composición conceptual

Los prompts se deben combinar por capas:

1. **Modelo**: contexto científico o plantilla de modelo.
2. **Flujo**: capa de trabajo, por ejemplo simulación LTI, datasets, PKNCA, métricas.
3. **Overlay**: intención adicional sin cambiar la capa principal.
4. **Acción**: comenzar, extender, revisar, refactorizar o cerrar sesión.

Ejemplo para un notebook lineal:

```text
/model-straube-lti
/flow-sim-lti
/action-start
```

Ejemplo para añadir resultados:

```text
/flow-study
/overlay-results
/action-extend
```

Ejemplo para un notebook que falla:

```text
/review-failing-nb
```

Ejemplo para revisar plausibilidad científica:

```text
/review-domain-nb
```

### 6.2 Regla tras la refactorización

Los prompt files ya no deben llevar comandos manuales extensos de `pytest` o `nbconvert`. Deben apuntar a los contratos centrales y a `tools/agent/`.

Si un agente propone un comando manual equivalente, se le debe redirigir al script canónico correspondiente.

---

## 7. `ai-shell`: uso complementario

`ai-shell` sigue siendo útil para diagnóstico y planificación acotada.

Comandos principales:

| Comando | Uso |
|---|---|
| `ask` | consulta rápida |
| `explain` | interpretar logs, tracebacks y errores |
| `ask-file` | analizar un fichero concreto |
| `ask-last` | analizar el último comando |
| `ask-cmd` | generar comandos PowerShell |
| `ai-plan` | planificación/verificación sin editar |
| `ai-arch` | diseño e implementación guiada, si el backend lo permite |

Ejemplo moderno de flujo con scripts canónicos:

```powershell
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 1
Get-Content .\notes\agent-runs\2026-05-22\pytest_sandbox_all_testpaths_*.log | explain
```

Ejemplo de planificación antes de tocar código:

```powershell
ai-plan "Trace the pipeline inputs -> compilation -> simulation -> datasets -> metrics for this issue." -ReadFiles .\core\scenarios\dose_events.py,.\core\scenarios\input_compiler.py,.\core\scenarios\datasets.py -Profile plan
```

---

## 8. Flujos prácticos recomendados

### 8.1 Revisar o corregir un módulo Python

1. Pedir al agente que lea los módulos implicados y reconstruya el pipeline.
2. Aplicar el cambio mínimo.
3. Ejecutar test focal.
4. Ampliar a `sandbox` o `sandbox-integration` si toca contratos compartidos.

Comandos:

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_nombre.py
```

### 8.2 Revisar un notebook con fallo

1. Inspeccionar el notebook guardado.
2. Ejecutarlo completo con `run_notebook.py` si se requiere reproducir el fallo.
3. Corregir el mínimo conjunto coherente de celdas.
4. Reejecutar completo.

Comandos:

```powershell
conda run -n om_env python tools/agent/inspect_notebook.py experiments/VdStudy/notebook.ipynb --errors --large-outputs
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/notebook.ipynb --clear-first --inplace
```

### 8.3 Revisar un notebook con PKNCA

```powershell
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/notebook.ipynb --clear-first --inplace --preflight r --preflight pknca
```

Si falla el preflight, no se debe tocar el código científico hasta separar fallo de entorno y fallo lógico.

### 8.4 Revisar FMU/OpenModelica

```powershell
conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu
conda run -n om_env python tools/agent/run_tests.py --scope modelica --paths tests/test_fmu_interface.py tests/test_fmu_run_smoke.py
```

### 8.5 Cierre de sesión larga

Usar los prompts `session-*` y exigir que el resumen incluya:

- objetivo;
- archivos tocados;
- comandos ejecutados;
- logs;
- exit codes;
- estado: validado, fallo reproducido, pendiente por entorno o pendiente científico.

---

## 9. Cómo usar esta ayuda a partir de ahora

### 9.1 Para uso humano rápido

Usa esta guía como mapa de decisión:

- ¿quieres validar entorno? → sección 3.1.
- ¿quieres ejecutar tests? → sección 3.3.
- ¿quieres ejecutar notebook? → sección 3.4.
- ¿hay R/PKNCA, Modelica, FMU o LLM? → sección 3.2.
- ¿trabajas desde VS Code? → sección 5.
- ¿vas a pedir trabajo a Copilot? → sección 6.

### 9.2 Para Copilot o Codex

Cuando abras una sesión nueva, puedes decir:

```text
Use the project instructions and the canonical agent tools. Validate with tools/agent scripts, not with ad-hoc pytest or nbconvert commands.
```

Para notebooks:

```text
After editing, validate with tools/agent/run_notebook.py using --clear-first --inplace. Report command, exit code and log path.
```

Para módulos:

```text
After editing, run the narrowest relevant tools/agent/run_tests.py scope and report command, exit code and log path.
```

### 9.3 Cambio principal respecto a la versión anterior

Antes esta ayuda mezclaba:

- comandos directos `pytest`;
- ejecución manual de notebooks;
- diagnóstico con `ai-shell`;
- composición de prompts.

Ahora la regla queda centralizada:

```text
Copilot/prompt files plan and edit; tools/agent scripts execute and validate; ai-shell diagnoses and plans from logs/files.
```

Este es el cambio operativo esencial.

---

## 10. Referencia rápida

```powershell
# Entorno
conda run -n om_env python tools/agent/env_check.py

# Tests sandbox
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 1

# Tests focales
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_input_compiler_and_state_jumps.py

# Notebook completo
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/notebook.ipynb --clear-first --inplace

# Notebook con PKNCA
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/notebook.ipynb --clear-first --inplace --preflight r --preflight pknca

# Inspección no destructiva
conda run -n om_env python tools/agent/inspect_notebook.py experiments/VdStudy/notebook.ipynb --errors --large-outputs

# R/PKNCA
conda run -n om_env python tools/agent/preflight_runtime.py r rpy2 pknca

# Modelica/FMU
conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu
```
