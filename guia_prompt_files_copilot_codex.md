# Guía personal de uso de prompt files en PyxCybSim: GitHub Copilot y Codex

**Fecha:** 2026-05-25  
**Ámbito:** uso humano de los prompt files del proyecto, no instrucciones internas para agentes.

Esta guía explica cómo elegir y combinar los prompt files de PyxCybSim en dos entornos:

- **GitHub Copilot en VS Code**, para trabajo interactivo dentro del editor.
- **Codex**, para tareas agente más autónomas o multiarchivo.

La regla central es mantener una única fuente canónica de workflows:

```text
.github/copilot-instructions.md
.github/prompts/*.prompt.md
Ayuda_IA_PKMetrics.md
tools/agent/*.py
```

`ai-shell` y aider pueden reutilizar estos mismos prompts, pero no deben mantener una segunda versión divergente de los workflows.

---

## 1. Idea fundamental

En PyxCybSim los prompt files no deben usarse como prompts aislados sin contexto. Deben componerse por capas:

```text
instrucciones globales
  + workflow
  + acción
  + modelo específico, si aplica
  + overlay opcional
  + tarea concreta del usuario
```

La instrucción global siempre es:

```text
.github/copilot-instructions.md
```

Los workflows y prompts reutilizables están en:

```text
.github/prompts/
```

La validación operacional queda centralizada en:

```text
tools/agent/env_check.py
tools/agent/run_tests.py
tools/agent/run_notebook.py
tools/agent/inspect_notebook.py
tools/agent/preflight_runtime.py
```

---

## 2. Diferencia práctica entre Copilot y Codex

| Situación | Mejor opción | Motivo |
|---|---|---|
| Editar una celda o función concreta | Copilot | Contexto visual y cambios pequeños |
| Generar una sección nueva de notebook | Copilot o Codex | Depende de tamaño y validación |
| Refactor multiarchivo | Codex o aider | Mejor control de archivos y validación |
| Revisar un notebook fallido | Codex / aider + `tools/agent` | Necesita lectura, diagnóstico y ejecución |
| Desarrollo metodológico PK complejo | Primero ChatGPT/razonamiento; luego Codex/aider | Separar derivación de implementación |
| Crear modelo específico nuevo | Copilot si es guiado; Codex si toca varios archivos | Depende de alcance |
| Cerrar sesión larga | Copilot/Codex con prompt `session-*` | Requiere resumen reproducible |

---

## 3. Cómo usar prompt files en GitHub Copilot

### 3.1 Configuración esperada

En el repo deben existir:

```text
.github/copilot-instructions.md
.github/prompts/*.prompt.md
```

`copilot-instructions.md` se carga como instrucción de repositorio. Los archivos `*.prompt.md` son prompts reutilizables para tareas específicas.

### 3.2 Forma práctica de uso en VS Code

Usa el selector/comando de prompt files de Copilot Chat si tu versión de VS Code lo muestra. Como los prompt files están en preview y la interfaz puede cambiar, la regla práctica es:

1. Abre Copilot Chat.
2. Invoca el prompt file desde el selector o slash command disponible.
3. Añade una instrucción breve y concreta.
4. Añade archivos o selección relevante.
5. Pide validación mediante `tools/agent`.

Si el IDE no ofrece selector de prompt files, abre el archivo `.prompt.md`, copia su contenido al chat, y añade debajo la tarea concreta.

### 3.3 Patrón recomendado en Copilot

```text
Usa el prompt file <nombre>.prompt.md.
Contexto: <archivos/celdas seleccionadas>.
Tarea: <cambio preciso>.
Validación esperada: usa tools/agent/<script>.py.
No hagas cambios fuera del alcance indicado.
```

### 3.4 Ejemplo Copilot: extender módulo Python

Prompt file:

```text
.github/prompts/module-extend-python.prompt.md
```

Mensaje:

```text
Extiende core/metrics/moments.py con el mínimo cambio compatible con la API actual.
Mantén la semántica de unidades y añade/ajusta tests focales si procede.
Valida con:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py
```

### 3.5 Ejemplo Copilot: revisar notebook fallido

Prompt file:

```text
.github/prompts/review-failing-nb.prompt.md
```

Mensaje:

```text
Revisa el fallo del notebook guardado en disco.
No uses estado del kernel vivo.
Primero identifica la celda y la capa afectada.
Propón el cambio mínimo y valida con run_notebook.py.
```

---

## 4. Cómo usar prompt files en Codex

### 4.1 Diferencia clave respecto a Copilot

Codex no debe depender de que “sepa” automáticamente qué prompt file quieres. Para evitar ambigüedad, dile explícitamente qué archivos debe leer.

Ejemplo:

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/flow-metrics-lti.prompt.md
- .github/prompts/module-extend-python.prompt.md

Task:
Apply the minimal change needed in core/metrics/ltimetrics.py...
```

### 4.2 AGENTS.md recomendado

Codex debe tener un `AGENTS.md` en la raíz del repo que apunte a la fuente canónica, sin duplicarla completamente.

Plantilla recomendada:

```markdown
# AGENTS.md — PyxCybSim

## Canonical project instructions

Read and follow:

- `.github/copilot-instructions.md`
- `Ayuda_IA_PKMetrics.md`

## Prompt workflow policy

Workflow prompt files live in:

- `.github/prompts/*.prompt.md`

Do not duplicate or rewrite those prompts. When a task names a workflow, read the corresponding `.github/prompts/*.prompt.md` file and apply it.

## Validation policy

Use canonical wrappers under `tools/agent/`.

Do not replace them with ad-hoc `pytest` or `nbconvert` commands unless explicitly requested.

Typical commands:

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

## Scientific constraints

Respect PyxCybSim layer boundaries:

inputs → compilation → simulation → datasets → metrics

Preserve units, time semantics, event semantics, and scientific interpretability.
```

### 4.3 Patrón recomendado en Codex

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/<workflow>.prompt.md
- .github/prompts/<action or review>.prompt.md

Editable files:
- <file 1>
- <file 2>

Task:
<objetivo concreto>

Validation:
Run <tools/agent command> and report command, exit code and log path.
```

### 4.4 Ejemplo Codex: cambio LTI metrics

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/flow-metrics-lti.prompt.md
- .github/prompts/module-extend-python.prompt.md

Editable files:
- core/metrics/ltimetrics.py
- tests/test_ltimetrics_terminal_mode.py

Task:
Add the minimal compatibility extension needed for the new terminal-mode behavior.
Preserve existing public API unless a test explicitly requires a change.

Validation:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_terminal_mode.py
```

### 4.5 Ejemplo Codex: notebook completo

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/review-failing-nb.prompt.md

Editable files:
- experiments/VdStudy/Vdis_BjornssonFull.ipynb

Task:
Diagnose and fix the failing notebook with minimal changes.
Do not rely on live kernel state.
Do not add temporary diagnostic cells unless they are intentionally retained.

Validation:
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/Vdis_BjornssonFull.ipynb --clear-first --inplace
```

---

## 5. Catálogo práctico de prompt files

### 5.1 Prompts de acción

| Prompt | Cuándo usarlo |
|---|---|
| `action-start.prompt.md` | Crear una sección, notebook o módulo desde cero |
| `action-extend.prompt.md` | Añadir una sección/capacidad a algo existente |
| `action-refactor-section.prompt.md` | Reorganizar una parte sin cambiar semántica |

Regla: combínalos con un workflow. Ejemplo:

```text
flow-metrics-lti + action-extend
```

---

### 5.2 Prompts de creación de modelos

| Prompt | Uso |
|---|---|
| `create-model-lti.prompt.md` | Modelo LTI genérico |
| `create-model-lti-mammillary.prompt.md` | Modelo LTI mamilar |
| `create-model-lti-pbpk-flt.prompt.md` | Modelo PBPK flow-limited tissue |
| `create-model-nl.prompt.md` | Modelo no lineal |
| `create-model-hybrid.prompt.md` | Modelo híbrido linear + nonlinear correction |

Uso típico:

```text
flow-create-model-py + create-model-lti + action-start
```

---

### 5.3 Prompts de workflow

| Prompt | Capa |
|---|---|
| `flow-create-model-py.prompt.md` | creación de modelos Python |
| `flow-model-lti.prompt.md` | modelo LTI |
| `flow-model-nl.prompt.md` | modelo no lineal |
| `flow-sim-lti.prompt.md` | simulación LTI |
| `flow-sim-nl.prompt.md` | simulación NL |
| `flow-sim-hybrid.prompt.md` | simulación híbrida |
| `flow-sweeps.prompt.md` | barridos y Monte Carlo |
| `flow-study.prompt.md` | estudios/orquestación |
| `flow-datasets.prompt.md` | datasets/exportación |
| `flow-metrics-lti.prompt.md` | métricas LTI |
| `flow-pknca.prompt.md` | R/PKNCA |

Regla: normalmente usa **un solo `flow-*`** por tarea. Si necesitas dos, probablemente la tarea cruza capas y conviene dividirla.

---

### 5.4 Prompts de modelos concretos

| Prompt | Uso |
|---|---|
| `model-bjornsson-lti.prompt.md` | modelo Bjornsson buprenorfina |
| `model-straube-lti.prompt.md` | Straube LTI |
| `model-straube-nl.prompt.md` | Straube no lineal/híbrido |
| `model-generic-from-attached-module.prompt.md` | modelo a partir de módulo adjunto |

Uso típico:

```text
flow-model-lti + model-bjornsson-lti + action-extend
```

---

### 5.5 Prompts de módulos Python

| Prompt | Uso |
|---|---|
| `module-create-python.prompt.md` | crear un módulo nuevo |
| `module-extend-python.prompt.md` | extender módulo existente |
| `module-review-python.prompt.md` | revisar módulo sin editar o con cambios mínimos |

Uso típico para revisión:

```text
module-review-python
```

Uso típico para edición:

```text
flow-metrics-lti + module-extend-python
```

---

### 5.6 Prompts de notebooks

| Prompt | Uso |
|---|---|
| `notebook-model-evaluation-from-module.prompt.md` | notebook de evaluación de un modelo |
| `notebook-baseline-evaluation-from-module.prompt.md` | notebook baseline/comparativo desde módulo |
| `review-failing-nb.prompt.md` | notebook que falla |
| `review-domain-nb.prompt.md` | análisis científico de resultados |

Regla: si el notebook falla, usa primero `review-failing-nb`. Si ejecuta bien pero necesitas análisis científico, usa `review-domain-nb`.

---

### 5.7 Overlays

| Prompt | Uso |
|---|---|
| `overlay-hierarchy.prompt.md` | jerarquía cohort/subject/therapy/regimen |
| `overlay-op.prompt.md` | operación, ejecución, entorno |
| `overlay-results.prompt.md` | interpretación de resultados y presentación |

Los overlays no sustituyen al workflow. Sólo añaden énfasis.

Ejemplo:

```text
flow-study + overlay-hierarchy
```

---

### 5.8 Prompts de sesión

| Prompt | Uso |
|---|---|
| `session-close-general.prompt.md` | cerrar una sesión general |
| `session-close-iterative-notebook.prompt.md` | cerrar sesión iterativa de notebook |
| `session-handoff-continue.prompt.md` | continuar desde handoff |
| `session-resume-general-short.prompt.md` | reanudar sesión con resumen corto |
| `session-resume-general-tiny.prompt.md` | reanudar con mínimo contexto |

Regla: úsalos al final de trabajos largos o cuando vayas a pausar.

---

## 6. Combinaciones recomendadas por tarea

### 6.1 Crear modelo LTI nuevo

```text
flow-create-model-py.prompt.md
create-model-lti.prompt.md
action-start.prompt.md
```

### 6.2 Crear modelo PBPK FLT

```text
flow-create-model-py.prompt.md
create-model-lti-pbpk-flt.prompt.md
action-start.prompt.md
```

### 6.3 Extender modelo Bjornsson

```text
flow-model-lti.prompt.md
model-bjornsson-lti.prompt.md
action-extend.prompt.md
```

### 6.4 Corregir simulación LTI

```text
flow-sim-lti.prompt.md
module-review-python.prompt.md
```

Añadir `overlay-op.prompt.md` si el problema parece de entorno, ejecución o validación.

### 6.5 Revisar PKNCA

```text
flow-pknca.prompt.md
review-failing-nb.prompt.md
```

Si no falla, pero quieres análisis científico:

```text
flow-pknca.prompt.md
review-domain-nb.prompt.md
```

### 6.6 Analizar resultados de notebook ejecutado

```text
review-domain-nb.prompt.md
overlay-results.prompt.md
```

### 6.7 Reorganizar una sección de notebook

```text
review-domain-nb.prompt.md
action-refactor-section.prompt.md
```

### 6.8 Cerrar una sesión larga de notebook

```text
session-close-iterative-notebook.prompt.md
```

---

## 7. Reglas de composición

### 7.1 Máximo recomendado

Para evitar confusión, usa como máximo:

```text
1 instrucción global
+ 1 workflow
+ 1 acción
+ 1 modelo específico
+ 1 overlay opcional
```

Si necesitas más, divide la tarea.

### 7.2 Orden recomendado

```text
1. copilot-instructions
2. flow-*
3. create/model/module/review
4. action-*
5. overlay-*
6. tarea concreta
7. validación esperada
```

### 7.3 No mezclar workflows incompatibles

Evita combinar:

```text
flow-model-lti + flow-model-nl
```

salvo que estés trabajando explícitamente en un puente híbrido.

Evita combinar:

```text
flow-datasets + flow-metrics-lti + flow-study
```

si la tarea puede separarse.

---

## 8. Prompts listos para copiar

### 8.1 Copilot: módulo Python focal

```text
Usa el prompt file .github/prompts/module-extend-python.prompt.md.

Tarea:
<describe el cambio>

Archivos:
<lista de archivos relevantes>

Restricciones:
- cambios mínimos;
- preservar API pública;
- preservar semántica de unidades;
- no tocar notebooks;
- validar con tools/agent/run_tests.py.

Validación:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <test_path>
```

### 8.2 Copilot: notebook científico

```text
Usa el prompt file .github/prompts/review-domain-nb.prompt.md.

Tarea:
Actualiza el análisis científico del notebook guardado en disco.

Restricciones:
- no uses estado del kernel vivo;
- no introduzcas celdas diagnósticas temporales;
- distingue resultados, interpretación y limitaciones;
- valida si hay cambios ejecutables.

Validación:
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

### 8.3 Codex: tarea multiarchivo

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/<workflow>.prompt.md
- .github/prompts/<action_or_review>.prompt.md

Editable files:
- <file 1>
- <file 2>

Task:
<task>

Constraints:
- minimal coherent changes;
- preserve PyxCybSim layer boundaries;
- do not change scientific semantics silently;
- validate with tools/agent.

Validation:
<exact tools/agent command>
```

### 8.4 Codex: cierre de sesión

```text
Read and follow:
- .github/prompts/session-close-general.prompt.md

Create a concise handoff summary including:
- objective;
- files changed;
- commands run;
- exit codes;
- log paths;
- remaining risks;
- next recommended action.
```

---

## 9. Comprobaciones antes de delegar a un agente

Antes de iniciar una tarea importante:

```powershell
conda run -n om_env python tools/agent/env_check.py
```

Antes de notebooks grandes:

```powershell
conda run -n om_env python tools/agent/inspect_notebook.py <notebook.ipynb> --errors --large-outputs
```

Antes de PKNCA:

```powershell
conda run -n om_env python tools/agent/preflight_runtime.py r rpy2 pknca
```

Antes de FMU/Modelica:

```powershell
conda run -n om_env python tools/agent/preflight_runtime.py modelica fmu
```

---

## 10. Señales de que elegiste mal el prompt

Elegiste mal si el agente:

- propone editar capas no relacionadas;
- quiere ejecutar `python -m pytest` manual en vez de `tools/agent/run_tests.py`;
- usa outputs vivos del notebook como autoridad;
- reescribe grandes bloques sin necesidad;
- confunde modelo, simulación, dataset y métricas;
- no reporta comando, exit code y log;
- mezcla PKNCA, metrics y study sin mapa de capas.

En ese caso, detén la tarea y relanza con:

```text
Use exactly this workflow prompt:
.github/prompts/<correct_prompt>.prompt.md

Do not switch workflow layers.
First provide a layer map and a minimal edit plan.
```

---

## 11. Mantenimiento del sistema de prompts

Reglas:

1. Las reglas operacionales van en `copilot-instructions.md` y `Ayuda_IA_PKMetrics.md`.
2. Los workflows van en `.github/prompts`.
3. `ai-shell/prompts` sólo contiene perfiles terminales.
4. No duplicar workflows entre `.github` y `ai-shell`.
5. Si cambian los comandos de validación, actualizar primero `tools/agent` y después las instrucciones.
6. Si un prompt se vuelve demasiado largo, dividir por workflow, no por herramienta.

---

## 12. Resumen final

Usa Copilot para trabajo interactivo y cercano al editor.

Usa Codex para tareas multiarchivo, ejecución agente y validación más autónoma.

Usa los prompt files de `.github/prompts` como biblioteca común para ambos.

Usa `tools/agent` como autoridad de validación.

La combinación más estable es:

```text
.github/copilot-instructions.md
+ .github/prompts/<workflow>.prompt.md
+ .github/prompts/<action/review>.prompt.md
+ tarea concreta
+ comando tools/agent esperado
```

## PyxCybSim prompt files: cheatsheet

### Copilot

Use Copilot for editor-local tasks.

Typical combinations:

| Task                     | Prompts                                                      |
| ------------------------ | ------------------------------------------------------------ |
| New LTI model            | `flow-create-model-py` + `create-model-lti` + `action-start` |
| New PBPK-FLT model       | `flow-create-model-py` + `create-model-lti-pbpk-flt` + `action-start` |
| Extend Bjornsson         | `flow-model-lti` + `model-bjornsson-lti` + `action-extend`   |
| Metrics change           | `flow-metrics-lti` + `module-extend-python`                  |
| Failing notebook         | `review-failing-nb`                                          |
| Domain analysis notebook | `review-domain-nb` + `overlay-results`                       |
| PKNCA workflow           | `flow-pknca`                                                 |
| Session close            | `session-close-general` or `session-close-iterative-notebook` |

### Codex

Use Codex for multi-file or agentic tasks.

Template:

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/<workflow>.prompt.md
- .github/prompts/<action_or_review>.prompt.md

Editable files:
- ...

Task:
...

Validation:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox
```
