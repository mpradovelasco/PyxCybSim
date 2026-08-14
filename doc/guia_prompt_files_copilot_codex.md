# Guía personal ampliada de uso de prompt files en PyxCybSim: GitHub Copilot, Codex, aider y ai-shell

**Fecha:** 2026-05-26  
**Ámbito:** guía humana para escoger, combinar y aplicar prompt files del proyecto PyxCybSim. Esta guía no sustituye a `.github/copilot-instructions.md`; explica cómo usar los prompt files sin redundancia ni ambigüedad.

---

## 1. Principio rector

En PyxCybSim debe existir una única fuente canónica para las reglas generales de arquitectura, estilo, validación, unidades, semántica científica y límites de actuación del agente:

```text
.github/copilot-instructions.md
```

Los prompt files de `.github/prompts/*.prompt.md` no deben repetir esa política global. Su función es acotar una tarea concreta por **artefacto**, **capa**, **acción**, **modelo específico**, **overlay** o **estado de sesión**.

La regla práctica es:

```text
copilot-instructions.md
+ prompt de artefacto
+ prompt de capa/workflow, si procede
+ prompt de acción, si procede
+ prompt de modelo específico, si procede
+ overlay, solo si procede
+ tarea concreta del usuario
+ validación explícita
```

No conviene usar muchos prompt files a la vez. Conviene usar pocos, pero bien escogidos.

---

## 2. Separación de responsabilidades

### 2.1 Prompt global

| Archivo | Papel |
|---|---|
| `.github/copilot-instructions.md` | Autoridad global del repo. Debe contener arquitectura, contratos científicos, validación general, estilo, separación por capas y restricciones de PyxCybSim. |

Este archivo se da por supuesto en Copilot cuando está bien configurado como instrucción de repositorio. En Codex, aider o ai-shell conviene nombrarlo explícitamente.

### 2.2 Prompts de artefacto

Estos definen **qué tipo de objeto se va a tocar**.

Para los prompts de modelos, la frontera de propiedad es estable:
`models/models_py/` contiene las declaraciones `.modelspec` y los artefactos
Python de modelos propiedad del proyecto; `core/models_py/` contiene la
infraestructura reutilizable de modelos y runtime, incluida la implementación
del DSL bajo `core/models_py/specs/`.

| Familia | Uso correcto | No usar para |
|---|---|---|
| `module-*` | Módulos Python reutilizables: crear, extender, revisar. | Crear o arreglar notebooks completos. |
| `notebook-*` | Crear notebooks desde módulos o editar notebooks existentes con cambios localizados. | Refactorizar módulos fuente. |
| `review-*-nb` | Revisar notebooks ya existentes, fallidos o científicamente sospechosos. | Crear modelos o rediseñar módulos salvo causa demostrada. |
| `create-model-*` | Crear módulos o especificaciones declarativas de modelos. | Notebooks de análisis. |
| `create-experiment-spec` | Crear o revisar experimentos declarativos `.experimentspec`. | Modelos estructurales, notebooks o módulos Python directos. |
| `create-experiment-spec-baseline-from-module` | Crear el primer baseline mínimo `.experimentspec` desde un módulo existente o generado desde `.modelspec`. | Métricas, notebooks, runners o lógica de ejecución ampliada. |
| `session-*` | Cerrar, reanudar o transferir contexto. | Implementar cambios de código. |

### 2.3 Prompts de capa o workflow

Los `flow-*` no son prompts autosuficientes. Seleccionan la capa de PyxCybSim que debe guiar el razonamiento.

| Familia | Papel |
|---|---|
| `flow-model-*` | Capa de definición/instanciación de modelos. |
| `flow-sim-*` | Capa de ejecución numérica. |
| `flow-sim-modelica` | Flujo PyxCybSim de lectura/ejecución/binding con modelos externos Modelica/OpenModelica/FMU. No edita fuentes CybSim `.mo`. |
| `flow-cybsim-book-figures` | Peticiones, hojas de captura, generación, validación e integración reproducible de figuras del libro CybSim. |
| `flow-sweeps` | Barridos, Monte Carlo y runners. |
| `flow-study` | API declarativa de estudios. |
| `flow-datasets` | Exportación y construcción de datasets. |
| `flow-metrics-lti` | Métricas LTI y estimadores PK. |
| `flow-pknca` | Integración PKNCA/R y tablas compatibles. |
| `flow-create-model-py` | Creación de módulos de modelos Python. |

### 2.3.1 Prompts CybSim Modelica source

Estos prompts abren una línea separada para revisar o crear fuentes Modelica de la librería externa CybSim. No sustituyen a `flow-sim-modelica`, que sigue siendo el flujo PyxCybSim de ejecución/binding externo.

| Prompt | Uso correcto |
|---|---|
| `flow-sim-modelica.prompt.md` | Listar clases Modelica, exportar FMUs, usar OpenModelica/OMPython, ejecutar tutoriales externos o convertir resultados externos en datasets PyxCybSim. |
| `cybsim-model-frmgen-review.prompt.md` | Revisar un modelo CybSim Modelica existente con estructura frame-like, usando `.mo`, `package.mo` y `package.order` como fuente. |
| `cybsim-model-frmgen-create.prompt.md` | Crear un nuevo modelo CybSim Modelica frame-based solo tras extraer el patrón real desde `UseCases.Papers.PBPK.frmRyu2022` y recibir la definición científica del nuevo modelo. |

Los prompts `cybsim-*` deben apoyarse en la capa operativa canónica: `cybsim_sources_context_check.py` para frescura de bundles, `cybsim_env_check.py` para preflight real, `cybsim_validate_class.py` para una clase, `cybsim_validate_package.py` para subárboles acotados y `cybsim_validate_matrix.py` para fingerprints solo cuando exista una matriz estructurada aprobada. No deben sustituir esos wrappers por cadenas OpenModelica opacas ni mezclar validación de fuentes CybSim con fixes del runtime externo PyxCybSim.

Ejemplo: `flow-sim-lti.prompt.md` no significa “crea un notebook”. Significa “razona desde la capa de simulación LTI”. Para un módulo se combina con `module-*`; para un notebook se combina con `notebook-*` o `review-*-nb`.

### 2.4 Prompts de acción

Los `action-*` describen la intención de cambio, no el artefacto.

| Prompt | Uso |
|---|---|
| `action-plan-roadmap.prompt.md` | Diseñar un roadmap técnico por fases antes de implementar; es solo planificación. |
| `action-execute-roadmap-phases.prompt.md` | Ejecutar fases desde un roadmap existente, usando el prompt de fase registrado. |
| `action-start.prompt.md` | Crear el primer andamiaje mínimo de un artefacto o sección. |
| `action-extend.prompt.md` | Añadir una capacidad acotada a algo existente. |
| `action-refactor-section.prompt.md` | Reorganizar una sección acotada sin cambiar semántica ni contrato. |

No deben usarse solos. Siempre deben ir acompañados de un prompt de artefacto o de una instrucción concreta.

### 2.5 Prompts de modelo específico

Los `model-*` contienen contexto de modelos concretos o de módulos adjuntos.

| Prompt | Uso principal |
|---|---|
| `model-bjornsson-lti.prompt.md` | Notebooks o análisis centrados en el modelo LTI de Bjornsson. |
| `model-straube-lti.prompt.md` | Notebooks o análisis del modelo Straube LTI. |
| `model-straube-nl.prompt.md` | Notebooks o análisis del modelo Straube NL. |
| `model-generic-from-attached-module.prompt.md` | Notebook o evaluación a partir de un módulo adjunto no cubierto por prompts específicos. |

Regla importante: un prompt `model-*` suele ser notebook-oriented. No debe utilizarse para refactorizar el módulo fuente salvo que la tarea lo diga explícitamente y se combine con `module-*`.

### 2.6 Overlays

Los `overlay-*` solo modifican la organización o presentación de un notebook existente. No deben cambiar la semántica científica.

| Prompt | Uso |
|---|---|
| `overlay-hierarchy.prompt.md` | Añadir o refinar jerarquía cohorte/sujeto/terapia. |
| `overlay-op.prompt.md` | Comparar puntos de operación preservando el workflow. |
| `overlay-results.prompt.md` | Mejorar la presentación de resultados, tablas, figuras o resumen. |

---

## 3. Árbol de decisión rápido

Antes de llamar a un agente, decide en este orden:

### 3.0 ¿La tarea es planificar antes de implementar?

| Respuesta | Prompt principal |
|---|---|
| Sí, roadmap/fases/plan técnico | `action-plan-roadmap.prompt.md` + prompt de capa dominante |
| No, ejecutar una fase ya planificada | `action-execute-roadmap-phases.prompt.md` + roadmap existente |
| No, implementación directa | seguir el árbol normal |

### 3.1 ¿Qué artefacto se va a tocar?

| Respuesta | Prompt principal |
|---|---|
| Módulo Python nuevo | `module-create-python.prompt.md` |
| Módulo Python existente | `module-extend-python.prompt.md` o `module-review-python.prompt.md` |
| Modelo Python nuevo | `create-model-*.prompt.md` + `flow-create-model-py.prompt.md` |
| Modelo declarativo `.modelspec` | `create-model-linear-spec.prompt.md` o `create-model-nonlinear-hybrid-spec.prompt.md` |
| Modelo CybSim `.mo` existente | `cybsim-model-frmgen-review.prompt.md` |
| Modelo CybSim `.mo` nuevo frame-based | `cybsim-model-frmgen-create.prompt.md` |
| Figuras reproducibles del libro CybSim | `flow-cybsim-book-figures.prompt.md` + prompt Modelica, módulo o LaTeX que corresponda |
| Baseline mínimo `.experimentspec` desde módulo | `create-experiment-spec-baseline-from-module.prompt.md` + `flow-study.prompt.md` |
| Experimento declarativo `.experimentspec` | `create-experiment-spec.prompt.md` + flujo dominante (`flow-study`, `flow-sweeps`, `flow-datasets`, `flow-metrics-lti`, etc.) |
| Notebook nuevo desde un módulo | `notebook-model-evaluation-from-module.prompt.md` |
| Notebook baseline compacto | `notebook-baseline-evaluation-from-module.prompt.md` |
| Notebook existente a extender/modificar localmente | `notebook-edit.prompt.md` + `action-extend.prompt.md` |
| Notebook que falla | `review-failing-nb.prompt.md` |
| Notebook que ejecuta pero no convence | `review-domain-nb.prompt.md` |
| Cierre/reanudación de trabajo | `session-*.prompt.md` |

### 3.2 ¿Qué capa científica o software domina?

| Capa | Prompt de workflow |
|---|---|
| Modelo LTI | `flow-model-lti.prompt.md` |
| Modelo NL | `flow-model-nl.prompt.md` |
| Simulación LTI | `flow-sim-lti.prompt.md` |
| Simulación NL | `flow-sim-nl.prompt.md` |
| Simulación híbrida/split | `flow-sim-hybrid.prompt.md` |
| Modelos externos Modelica/OpenModelica/FMU usados por PyxCybSim | `flow-sim-modelica.prompt.md` |
| Figuras, capturas OMEdit y manifiestos del libro CybSim | `flow-cybsim-book-figures.prompt.md` |
| Fuentes CybSim Modelica `.mo` | `cybsim-model-frmgen-review.prompt.md` o `cybsim-model-frmgen-create.prompt.md` |
| Sweeps/runners | `flow-sweeps.prompt.md` |
| Study API / `.experimentspec` | `flow-study.prompt.md`; para baseline mínimo usar además `create-experiment-spec-baseline-from-module.prompt.md`; para especificaciones más amplias usar `create-experiment-spec.prompt.md` |
| Datasets/export | `flow-datasets.prompt.md` |
| Métricas LTI/PK | `flow-metrics-lti.prompt.md` |
| PKNCA/R | `flow-pknca.prompt.md` |
| Creación de modelo Python | `flow-create-model-py.prompt.md` |

### 3.3 ¿Qué acción se quiere?

| Acción | Prompt adicional |
|---|---|
| Planificar roadmap/fases antes de implementar | `action-plan-roadmap.prompt.md` |
| Ejecutar fases desde un roadmap existente | `action-execute-roadmap-phases.prompt.md` |
| Empezar desde cero | `action-start.prompt.md` |
| Extender algo existente | `action-extend.prompt.md` |
| Reordenar sin cambiar semántica | `action-refactor-section.prompt.md` |

### 3.4 ¿Qué validación corresponde?

| Artefacto/capa | Validación típica |
|---|---|
| `.modelspec` | Parse/validate/lower del fichero; si se genera módulo, usar `tools/agent/generate_model_from_spec.py` y tests focales. |
| `.experimentspec` | Parse/validate/model-bound/lower del fichero; ejecución con `run_experiment_spec_file` solo si la tarea lo pide. |
| Módulo Python | `tools/agent/run_tests.py` con tests focales. |
| Notebook | `tools/agent/inspect_notebook.py <notebook.ipynb> --errors --large-outputs` + `tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace`. |
| Notebook fallido | `inspect_notebook.py` para localizar fallo + `run_notebook.py`. |
| PKNCA/R | `preflight_runtime.py` para R/PKNCA + tests o notebook. |
| OpenModelica/FMU | `preflight_runtime.py modelica fmu`, tests marcados `modelica`/`integration`, y para tutoriales/golden externos seleccionados `run_external_tutorials.py --mode fake-first` o `--mode real-runtime` tras preflight. |
| Fuentes CybSim Modelica | `cybsim_sources_context_check.py` para bundles; `cybsim_env_check.py --load-package`; `cybsim_validate_class.py` o `cybsim_validate_package.py`; `cybsim_validate_matrix.py` solo con matriz aprobada. |
| Cambios de entorno | `env_check.py`. |

---

## 4. Catálogo detallado de prompt files

### 4.0 `action-plan-roadmap.prompt.md`

Úsalo cuando el usuario pida un roadmap, plan técnico, plan por fases, definición de fases o siguiente fase antes de implementar.

Es un prompt de planificación: por defecto no edita código ni artefactos. Debe combinarse con el `flow-*` dominante y, si procede, con el prompt de artefacto que se vaya a crear o modificar después.

Alias canonico: `/action-plan-roadmap`.

**Debe producir:** contexto, capacidad objetivo, no objetivos, capas y archivos afectados, contrato arquitectónico, fases con contratos/validación/riesgos/exclusiones/dependencias, fase inicial recomendada, prompt listo para implementar esa fase y una sección `Roadmap execution handoff`.

El handoff debe recomendar `.github/prompts/action-execute-roadmap-phases.prompt.md`, modo por defecto `ROADMAP_EXECUTION_MODE = stop_after_each_phase`, el primer prompt de fase, y recordar que este prompt de planificación no implementa nada. La continuación automática requiere el prompt ejecutor y un modo explícito.

**Ejemplos de combinación:**

- `.experimentspec`: `action-plan-roadmap.prompt.md` + `flow-study.prompt.md` + `create-experiment-spec.prompt.md`.
- OpenModelica/FMU: `action-plan-roadmap.prompt.md` + `flow-sim-modelica.prompt.md`.
- Métricas o modelos declarativos: `action-plan-roadmap.prompt.md` + `flow-metrics-lti.prompt.md`, `flow-pknca.prompt.md`, `flow-model-lti.prompt.md` o `flow-model-nl.prompt.md`.

### 4.0.x `action-execute-roadmap-phases.prompt.md`

Úsalo cuando ya exista un roadmap con fases y un prompt listo para la fase siguiente.

Alias canonico: `/action-execute-roadmap-phases`.

La tarea debe empezar con uno de estos modos:

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
```

```text
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
```

El modo recomendado por defecto es `stop_after_each_phase`: ejecuta una sola fase, valida, actualiza el roadmap si es editable y se detiene esperando confirmación del usuario.

`auto_continue_until_blocked` es aceptable solo cuando el usuario lo pide explícitamente, el roadmap permite continuidad, la validación pasa, el estado del repo está entendido y no hay ambigüedad arquitectónica o científica. Se recomienda añadir `MAX_PHASES_PER_RUN = 2` o `3`.

Condiciones de parada: validación fallida, prompt de fase impreciso, mismatch entre fase y roadmap, cambio semántico fuera del contrato, cambio inesperado de API pública, edición directa de artefacto generado cuando manda la fuente, fallo de runtime externo oculto, estado Git no entendido, o petición de confirmación antes de continuar.

El cierre de cada fase debe reportar archivos inspeccionados/cambiados, resumen de implementación, contratos preservados, exclusiones, comandos de validación con exit code y resumen de log/salida, fallos o tests omitidos, actualizaciones del roadmap, fase recomendada siguiente y prompt listo para esa fase.

### 4.0.1 `flow-sim-modelica.prompt.md`

Úsalo para tareas de simulación y experimentos con modelos externos
Modelica/OpenModelica/FMU: sesiones OpenModelica/OMPython, exportación o
simulación FMU, adaptadores/runners externos, integración `.experimentspec`
futura, datasets derivados de resultados externos y métricas solo a través de
contratos explícitos.

No lo uses como sustituto de implementación. Combínalo con
`action-plan-roadmap.prompt.md` para roadmaps, con
`create-experiment-spec.prompt.md` para trabajo declarativo y con
`module-extend-python.prompt.md` solo si la tarea pide implementación explícita.

Para validar tutoriales o golden examples externos seleccionados, pide la capa
operativa `tools/agent/run_external_tutorials.py --mode fake-first`. Para
evidencia con runtime real, usa antes `preflight_runtime.py modelica fmu` y
después `run_external_tutorials.py --mode real-runtime`.

Ejemplo de roadmap:

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-plan-roadmap.prompt.md
- .github/prompts/flow-sim-modelica.prompt.md
- .github/prompts/create-experiment-spec.prompt.md

Task:
Plan the implementation of .experimentspec support for external Modelica/FMU
studies. Do not implement code. Produce a phased roadmap with contracts,
affected files, validation, risks, exclusions, and a ready-to-use prompt for
Phase 1.
```

Ejemplo de implementación explícita:

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/flow-sim-modelica.prompt.md
- .github/prompts/module-extend-python.prompt.md

Task:
Implement <specific, already planned phase>. Only edit the files listed in the
phase contract. Preserve external adapter boundaries and run focused tests.
```

### 4.0.2 `flow-cybsim-book-figures.prompt.md`

Úsalo cuando la tarea trate peticiones declarativas de figuras del libro
CybSim, hojas previas de captura, ingestión de PNG reales de OMEdit, generación
determinista de plots, manifiestos, DPI, integración LaTeX o revisión visual de
las páginas afectadas.

La petición del libro expresa intención y el manifiesto contiene evidencia
observada. Las capturas raw se preservan, no se permite upscale ni GUI
fabricada, Computer Use es opcional y revisión del autor no se infiere de la
validación técnica.

Composición recomendada:

- con `flow-sim-modelica.prompt.md` para simulación real o adquisición de resultados;
- con `cybsim-model-frmgen-review.prompt.md` para inspección read-only de clases, herencia o componentes;
- con `module-extend-python.prompt.md` al ampliar el tooling;
- con `latex-operational-local.prompt.md` para integración, build y QA visual del PDF.

La guía operativa y el esquema estable están en
`doc/cybsim_book_figure_operations.md` y
`doc/schemas/cybsim_book_figure_request_v1.schema.json`. Un backlog Phase 10G
es contexto de importación, no autorización para ejecutar la fase ni un prompt
canónico efectivo.

### 4.1 `module-create-python.prompt.md`

Úsalo cuando quieras crear un módulo Python reutilizable dentro de `core/`, `tests/` u otra parte estable del repo.

**Patrón recomendado:**

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/module-create-python.prompt.md
- .github/prompts/<flow>.prompt.md

Task:
Create <module path> to provide <capability>.
Respect existing layer boundaries and public API conventions.

Editable files:
- <new module>
- <test file>

Validation:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <test file>
```

**Cuándo combinarlo con `create-model-*`:** si el módulo nuevo es un modelo científico concreto, por ejemplo `models/models_py/newModel.py`.

---

### 4.2 `module-extend-python.prompt.md`

Úsalo para añadir funcionalidad a un módulo existente con cambios mínimos y compatibles.

**Adecuado para:**

- añadir argumentos a una función pública;
- corregir semántica de unidades;
- ampliar un estimador;
- añadir validaciones;
- actualizar docstrings y tests focales.

**No adecuado para:**

- arreglar un notebook si no se ha demostrado que el fallo está en el módulo;
- rediseñar varias capas simultáneamente;
- crear un workflow experimental completo.

**Ejemplo:**

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/module-extend-python.prompt.md
- .github/prompts/flow-metrics-lti.prompt.md

Editable files:
- core/metrics/moments.py
- tests/test_moments_extended.py

Task:
Extend VCLz_moments so that CL is always read from the explicit CL argument and never inferred internally.
Do not preserve backward compatibility for removed arguments unless needed by tests.
Update docstrings and focal tests.

Validation:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py
```

---

### 4.3 `module-review-python.prompt.md`

Úsalo cuando quieras auditoría técnica sin edición automática, o con edición solo tras identificar causa raíz.

**Salida esperada:**

- capa afectada;
- contratos públicos;
- riesgos de unidades/tiempo/eventos;
- inconsistencias internas;
- cambios mínimos propuestos;
- tests recomendados.

**Ejemplo:**

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/module-review-python.prompt.md
- .github/prompts/flow-sim-lti.prompt.md

Read-only files:
- core/scenarios/engines/simulation_manager.py
- core/scenarios/input_compiler.py
- tests/test_state_jumps_uniform_dt_invariance.py

Task:
Review whether state jumps and ZOH policies are semantically consistent.
Do not edit files. Report root causes, risks, and minimal tests if changes are needed.
```

---
### 4.4.x `create-model-linear-spec.prompt.md`

La puntuación .x es porque esta entrada se ha añadido posteriormente y no se ha renumerado lo demás. 

Úsalo para crear o revisar especificaciones declarativas `.modelspec` de modelos `TYPE: linear`.

Debe producir como fuente de verdad un `.modelspec`, no un módulo Python escrito a mano. El modelo se declara como un sistema LTI en coordenadas de cantidad,

```text
dA/dt = K A + B u(t)
```

con estados, entradas, matrices `K` y `B`, observables y unidades explícitas. La convención matricial es siempre:

```text
K[destino, origen]
```

Adecuado para:

* modelos LTI estructurales;
* modelos mamilares o no mamilares lineales;
* modelos con realización core/extended;
* modelos con depots, absorción o extensiones lineales;
* especificaciones que puedan generar `LinModel` mediante la capa declarativa.

No adecuado para:

* modelos no lineales o híbridos, que deben usar `create-model-nonlinear-hybrid-spec.prompt.md`;
* modelos Python escritos directamente;
* notebooks, escenarios, datasets, métricas, PKNCA, covariables poblacionales o lógica de régimen.

Si se solicita generar el módulo Python derivado, usar la capa operativa `tools/agent/generate_model_from_spec.py` cuando esté disponible, no escribir el módulo generado a mano.

### 4.4.x `create-model-nonlinear-hybrid-spec.prompt.md`

Úsalo para crear o revisar especificaciones declarativas `.modelspec` de modelos `TYPE: nonlinear`, con o sin bloque híbrido explícito.

Debe producir como fuente de verdad un `.modelspec`, no un módulo Python escrito a mano. Si se declara bloque híbrido, este debe incluir explícitamente `HYBRID INPUTS`, `HYBRID K NONZERO`, `HYBRID B NONZERO` y `HYBRID G`; el agente no debe inferir automáticamente la descomposición híbrida desde el RHS no lineal.

Adecuado para:

* modelos no lineales estructurales;
* modelos TMDD u otros sistemas con términos racionales/productos no lineales compatibles con la gramática v0.1;
* especificaciones que puedan generar `NonLinModel`;
* especificaciones con split explícito para `HybridLinNLModel`.

No adecuado para:

* modelos lineales, que deben usar `create-model-linear-spec.prompt.md`;
* modelos Python escritos directamente;
* notebooks, escenarios, datasets, métricas, PKNCA o lógica poblacional.

### 4.4.x `create-experiment-spec.prompt.md`

Úsalo para crear o revisar especificaciones declarativas `.experimentspec` de experimentos in silico.

Debe producir como fuente de verdad un fichero `.experimentspec`, no un notebook ni un script Python. La especificación puede declarar modelo enlazado, unidades, tiempo, estados iniciales, regímenes, cohortes, arms, grids, ejecución, outputs, datasets, métricas, población o entradas dinámicas según la versión soportada por `core/scenarios/experiment_specs`.

Adecuado para:

* estudios declarativos sobre modelos PyxCybSim existentes;
* grids de dosis, cohorts, arms y regimens;
* datasets long, dose-events, NONMEM/PKNCA y métricas declarativas cuando estén soportadas;
* experimentos reproducibles que deban bajar a `run_experiment_spec[_file]`.

No adecuado para:

* declarar ecuaciones estructurales de modelos, que pertenecen a `.modelspec`;
* generar módulos Python de modelo;
* notebooks de análisis;
* callables Python arbitrarios o lógica de simulación manual.

Validación típica:

```powershell
conda run --no-capture-output -n om_env python -c "from pathlib import Path; from core.scenarios.experiment_specs import parse_experiment_spec_file, validate_experiment_spec, validate_experiment_spec_model_bound, lower_experiment_spec; p=Path(r'<SPEC_PATH>'); spec=parse_experiment_spec_file(p); r=validate_experiment_spec(spec); rb=validate_experiment_spec_model_bound(spec); lowered=lower_experiment_spec(spec); print(spec.name, r.ok, rb.ok, len(lowered.dataset_specs), len(lowered.metric_specs))"
```

No existe todavía un script equivalente a `generate_model_from_spec.py` para `.experimentspec`.

### 4.4.y `create-experiment-spec-baseline-from-module.prompt.md`

Úsalo para crear el primer `.experimentspec` mínimo y validable desde un módulo de modelo PyxCybSim existente, incluyendo módulos Python generados desde `.modelspec`.

Debe producir una fuente declarativa pequeña con modelo, unidades, tiempo, estados iniciales, un regimen o entrada mínima, estudio, ejecución, outputs y al menos un dataset long cuando esté soportado. Su propósito es obtener una línea base reproducible antes de añadir métricas, población, grids, entradas dinámicas, runners o notebooks.

Adecuado para:

* convertir un contrato de modelo ya existente en un primer experimento declarativo;
* crear un smoke baseline de `.experimentspec` para un módulo generado desde `.modelspec`;
* validar parseo, validación estática, model-bound validation y lowering antes de ampliar el estudio.

No adecuado para:

* ampliar una especificación con métricas, población, grids o dinámica avanzada; usa `create-experiment-spec.prompt.md`;
* generar o editar notebooks; usa prompts de notebook;
* modificar el módulo de modelo o la especificación `.modelspec`;
* introducir lógica Python, callables arbitrarios o política de runtime externo.

Para extender un notebook generado a partir de una fuente `.experimentspec`, no hace falta un prompt nuevo: usa `notebook-edit.prompt.md` con `action-extend.prompt.md`, manteniendo el `.experimentspec` como fuente reproducible.


### 4.4 `create-model-lti.prompt.md`

Úsalo para un modelo lineal general en coordenadas de cantidad:

```text
dA/dt = K A + B u(t)
```

**Debe producir:**

- dataclass de parámetros con unidades;
- builder de matrices;
- `make_model()`;
- metadatos de estados/inputs;
- tests de importación, dimensiones y estabilidad si procede.

**Combínalo con:** `flow-create-model-py.prompt.md` y, si aplica, `module-create-python.prompt.md`.

---

### 4.5 `create-model-lti-mammillary.prompt.md`

Úsalo cuando el modelo es mamilar: compartimento central, periféricos conectados al central, transferencias sin periferia-periferia salvo justificación explícita.

**Puntos críticos:**

- convención `K[j,i] = k_{i→j}`;
- eliminación central/periférica declarada;
- volúmenes y clearances dimensionalmente consistentes;
- separación entre estructura y administración.

---

### 4.6 `create-model-lti-pbpk-flt.prompt.md`

Úsalo para PBPK lineal con tejidos limitados por flujo.

**Puntos críticos:**

- estados por tejido;
- flujos fisiológicos;
- partición tejido/plasma;
- eliminación tisular si existe;
- unidades de flujo, volumen y concentración;
- interpretación de Vss/MRT por ruta de entrada.

---

### 4.7 `create-model-nl.prompt.md`

Úsalo para un modelo no lineal que debe exponerse como `NonLinModel`.

**No debe crear híbrido automáticamente.** Si quieres una descomposición lineal + corrección no lineal, usa `create-model-hybrid.prompt.md`.

---

### 4.8 `create-model-hybrid.prompt.md`

Úsalo para modelos con forma:

```text
dA/dt = K A + B u(t) + g(A,t,u)
```

**Debe separar:**

- parte lineal `K,B`;
- término no lineal `g`;
- unidades y dimensiones;
- compatibilidad con split engine;
- tests de consistencia mínima.

---

### 4.9 `notebook-model-evaluation-from-module.prompt.md`

Úsalo para crear o extender un notebook técnico de evaluación de un modelo desde su módulo Python.

**Estructura esperada del notebook:**

1. objetivo y alcance;
2. imports;
3. configuración editable;
4. carga de parámetros nominales;
5. construcción de sistema;
6. inspección de dimensiones y unidades;
7. simulación mínima;
8. métricas o checks si proceden;
9. figuras/tablas;
10. resumen técnico final.

**Ejemplo:**

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/notebook-model-evaluation-from-module.prompt.md
- .github/prompts/model-generic-from-attached-module.prompt.md
- .github/prompts/flow-sim-lti.prompt.md

Editable files:
- experiments/ModelChecks/MyModel_eval.ipynb

Context files:
- models/models_py/myModel.py

Task:
Create an executable technical evaluation notebook for myModel.
Use only public module functions. Do not invent route mappings.

Validation:
conda run -n om_env python tools/agent/run_notebook.py experiments/ModelChecks/MyModel_eval.ipynb --clear-first --inplace
```

---

### 4.10 `notebook-baseline-evaluation-from-module.prompt.md`

Úsalo para un notebook más corto, orientado a smoke test, baseline estructural o evaluación rápida.

**Diferencia con `notebook-model-evaluation-from-module`:** menor profundidad, menos análisis de dominio, más foco en comprobar que el módulo construye y simula correctamente.

---


### 4.10.1 `notebook-edit.prompt.md`

Úsalo para **editar o extender un notebook existente** con cambios localizados, preservando su estructura, celdas ya validadas y semántica científica.

**Adecuado para:**

- añadir una sección nueva a un notebook que ya funciona;
- incorporar una comparación, tabla, figura o interpretación breve;
- añadir un ejemplo de `SimulationManager` a un notebook de simulación directa;
- ajustar markdown a outputs ya validados;
- hacer una reparación local de notebook cuando no se ha demostrado un bug reusable en módulos.

**No adecuado para:**

- crear un notebook completo desde cero;
- diagnosticar el primer fallo real de un notebook roto;
- revisar conclusiones científicas sospechosas sin error de ejecución;
- refactorizar módulos fuente.

**Combínalo con:**

- `action-extend.prompt.md` para añadir secciones;
- `action-refactor-section.prompt.md` para reorganizar una sección sin cambiar semántica;
- `flow-sim-lti.prompt.md`, `flow-sim-nl.prompt.md`, `flow-datasets.prompt.md`, `flow-metrics-lti.prompt.md` u otro flujo dominante según la capa afectada;
- overlays (`overlay-results`, `overlay-hierarchy`, `overlay-op`) si la modificación es principalmente de presentación u organización.

**Validación mínima:**

```powershell
conda run -n om_env python tools/agent/inspect_notebook.py <notebook.ipynb> --errors --large-outputs
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

Si la edición es estrictamente markdown-only, la inspección estática es obligatoria y la ejecución limpia es recomendable; si se omite, el agente debe justificarlo.

**Ejemplo:**

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/notebook-edit.prompt.md
- .github/prompts/flow-sim-lti.prompt.md
- .github/prompts/action-extend.prompt.md

Editable files:
- experiments/tutorial/two_comp_depot_baseline_from_module.ipynb

Task:
Add a compact SimulationManager section after the direct LinSystem simulation section.
Preserve existing simulation cells and generated outputs semantics.

Validation:
conda run -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/two_comp_depot_baseline_from_module.ipynb --errors --large-outputs
conda run -n om_env python tools/agent/run_notebook.py experiments/tutorial/two_comp_depot_baseline_from_module.ipynb --clear-first --inplace
```


### 4.11 `review-failing-nb.prompt.md`

Úsalo cuando el notebook falla computacionalmente.

**Reglas importantes:**

- trabajar sobre el notebook guardado en disco;
- no depender del estado vivo del kernel;
- localizar el primer fallo real;
- distinguir síntoma de causa raíz;
- aplicar cambio mínimo;
- ejecutar con kernel limpio.

**Ejemplo:**

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/review-failing-nb.prompt.md

Editable files:
- experiments/VdStudy/Vdis_BjornssonFull.ipynb

Task:
Diagnose and fix the failing cell. Do not add broad refactors.
Preserve scientific semantics and route-specific assumptions.

Validation:
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/Vdis_BjornssonFull.ipynb --clear-first --inplace
```

---

### 4.12 `review-domain-nb.prompt.md`

Úsalo cuando el notebook ejecuta, pero los resultados no son plausibles o hay sospecha metodológica.

**Ejemplos de uso:**

- Vss/Vz con error inesperado;
- PKNCA y NCA interno divergen;
- rutas EV/IV no están emparejadas;
- una métrica usa CLz extendida en vez de CLz core;
- un gráfico contradice las tablas;
- una conclusión no está soportada por outputs.

**Debe revisar:**

- hipótesis científicas;
- ruta de entrada;
- observables;
- unidades;
- dosis efectiva;
- matrices core vs extended;
- validación contra métricas true.

---

### 4.13 `flow-model-lti.prompt.md`

Úsalo cuando la capa dominante es el modelo LTI y sus matrices.

**Compatible con:**

- `module-review-python` para revisar un modelo;
- `module-extend-python` para ajustar builder/metadatos;
- `notebook-*` para evaluar un modelo;
- `create-model-lti*` para crear uno nuevo.

**No implica notebook por sí mismo.**

---

### 4.14 `flow-sim-lti.prompt.md`

Úsalo cuando la tarea depende de `SimulationManager`, `SimSpec`, ZOH, `B_override`, `state_jumps`, inputs o grid temporal.

**Preguntas que debe forzar:**

- ¿la entrada es callable, constante, pw-const o eventos?;
- ¿hay bolos como state jumps?;
- ¿hay infusiones que crean canales adicionales?;
- ¿qué política ZOH se usa?;
- ¿B original o `B_override`?;
- ¿unidades de `A0`, `u`, `t` y salida?;
- ¿se valida con notebook o tests de engine?

---

### 4.15 `flow-sim-nl.prompt.md`

Úsalo para simulaciones con `SimulationManagerNL` o `NonLinModel`.

**Puntos críticos:**

- firma `rhs(A,t,u)`;
- dimensión de `u`;
- conversión de unidades;
- composición `u_base + u_events`;
- estabilidad numérica;
- reproducibilidad del notebook.

---

### 4.16 `flow-sim-hybrid.prompt.md`

Úsalo para split/hybrid engine.

**Puntos críticos:**

- separación `K A + B u` frente a `g(A,t,u)`;
- elección de `nl_method`;
- `nl_substeps`, `nl_dt_max`, `nl_clip_nonneg`;
- posible Strang splitting;
- preservación de semántica de eventos.

---

### 4.17 `flow-sweeps.prompt.md`

Úsalo para barridos, Monte Carlo, `SweepPlan`, `Case`, `RunnerSpec`, agrupación y ejecución batch.

**Adecuado para:**

- arreglar keys de casos;
- revisar metadatos de cohortes;
- modificar una estructura de barrido;
- garantizar agrupación por régimen;
- depurar columnas ID o salida wide/long.

---

### 4.18 `flow-study.prompt.md`

Úsalo para la API declarativa de estudios: cohortes, arms, regimens, execution policy.

**Diferencia con `flow-sweeps`:** `flow-study` es más alto nivel y declarativo; `flow-sweeps` es más bajo nivel y operacional.

---

### 4.19 `flow-datasets.prompt.md`

Úsalo para generación/exportación de datasets, `VarSpec`, long-form dataframes, NONMEM, PKNCA tables, Excel o formatos de análisis.

**Puntos críticos:**

- `ID` estable;
- `CASE_IDX` estable;
- unidades exportadas;
- variables observables;
- filtrado por `VAR`;
- columnas mínimas sin ruido;
- consistencia entre datasets relacionados.

---

### 4.20 `flow-metrics-lti.prompt.md`

Úsalo para métricas LTI: Vss, Vz, CL, CLz, MRT, AUC/AUMC, flip-flop, terminal mode.

**Puntos críticos:**

- core vs extended;
- observación central vs observable general `C`;
- dirección de entrada `b`;
- normalización de `u`;
- terminal mode no forzado vs forzado;
- compatibilidad con unidades;
- relación con NCA/semi-NCA.

---

### 4.21 `flow-pknca.prompt.md`

Úsalo cuando la tarea toca PKNCA, R wrapper, tablas de concentración/dosis o validación externa con R.

**Puntos críticos:**

- `conc` y `dose` tables separadas;
- columnas `ID`, `TIME`, `CONC`, `DOSE`, `RATE`, `DUR` si aplica;
- unidad de tiempo, dosis y concentración;
- emparejamiento EV/IV;
- compatibilidad con `PKNCAWrapper` y R script;
- preflight de R.

---

### 4.22 `model-bjornsson-lti.prompt.md`

Úsalo cuando el notebook o análisis depende del modelo Bjornsson buprenorfina LTI.

**Recordatorios críticos:**

- el módulo estructural separa estructura, administración y población;
- el extended input por defecto es reducido;
- depots directos pueden cargarse con IC/state jumps;
- rutas SL, Q1W, Q4W requieren construcción externa del régimen;
- evitar volver a patrones antiguos de vectores de entrada extendidos incorrectos.

---

### 4.23 `model-straube-lti.prompt.md` y `model-straube-nl.prompt.md`

Úsalos para notebooks/modelos centrados en Straube.

**LTI:** linealización, matrices, core/extended, depot, métricas true.  
**NL:** TMDD completo, rhs no lineal, comparación con LTI/híbrido si procede.

---

### 4.24 `session-*`

Úsalos para preservar continuidad entre sesiones de agentes.

| Prompt | Uso |
|---|---|
| `session-close-general` | Cerrar cualquier sesión con resumen útil. |
| `session-close-iterative-notebook` | Cerrar una sesión larga de notebook con estado exacto. |
| `session-handoff-continue` | Continuar desde una nota en `notes/session-compress/`. |
| `session-resume-general-short` | Reanudar con contexto estructurado medio. |
| `session-resume-general-tiny` | Reanudar de forma mínima. |

---

## 5. Patrones de uso en GitHub Copilot

### 5.1 Patrón general

```text
Usa el prompt file <prompt principal>.
Combínalo con <prompt de capa> si procede.

Contexto:
- <archivos abiertos o seleccionados>

Tarea:
<instrucción precisa>

Restricciones:
- No cambies archivos fuera de <lista>.
- No alteres semántica de unidades/tiempo/eventos.
- Mantén compatibilidad pública salvo indicación explícita.

Validación:
<tools/agent command>
```

### 5.2 Copilot para edición pequeña de módulo

```text
Usa:
- .github/prompts/module-extend-python.prompt.md
- .github/prompts/flow-metrics-lti.prompt.md

Contexto seleccionado:
- función VCLz_moments en core/metrics/moments.py
- tests/test_moments_extended.py

Tarea:
Simplifica la firma para que CL sea siempre explícito y elimina inferencias internas de CL.
No mantengas compatibilidad atrás salvo que un test existente lo requiera.
Actualiza docstring y tests focales.

Validación:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py
```

### 5.3 Copilot para revisión de dominio de notebook

```text
Usa:
- .github/prompts/review-domain-nb.prompt.md
- .github/prompts/flow-metrics-lti.prompt.md
- .github/prompts/flow-pknca.prompt.md

Contexto:
- notebook ejecutado con outputs guardados
- análisis previo en Markdown, si existe

Tarea:
Revisa si las conclusiones sobre Vss, Vz, CLz y PKNCA están soportadas por los outputs.
Distingue error computacional, problema metodológico y limitación esperada del estimador.
No edites todavía; entrega diagnóstico.
```

### 5.4 Copilot para añadir una sección a notebook

```text
Usa:
- .github/prompts/notebook-edit.prompt.md
- .github/prompts/action-extend.prompt.md
- .github/prompts/overlay-results.prompt.md

Contexto:
- notebook actual
- módulo del modelo si la nueva sección depende de él

Tarea:
Añade una sección final de resumen técnico con una tabla compacta de métricas y un bloque Markdown de interpretación.
No cambies las celdas de simulación previas.

Validación:
conda run -n om_env python tools/agent/inspect_notebook.py <notebook.ipynb> --errors --large-outputs
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
```

---

## 6. Patrones de uso en Codex

Codex debe recibir siempre rutas explícitas. No conviene decir solo “usa el prompt de métricas”; conviene listar los archivos.

### 6.1 Patrón general Codex

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/<artifact>.prompt.md
- .github/prompts/<flow>.prompt.md

Editable files:
- <file 1>
- <file 2>

Read-only context files:
- <file 3>

Task:
<objetivo concreto>

Constraints:
- Minimal changes.
- Preserve units, time semantics, event semantics and public API unless explicitly stated.
- Do not edit files outside the editable list.

Validation:
<command>
Report command, exit code and log path.
```

### 6.1.1 Codex para roadmap de `.experimentspec` / study layer

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-plan-roadmap.prompt.md
- .github/prompts/flow-study.prompt.md
- .github/prompts/create-experiment-spec.prompt.md

Task:
Plan the next .experimentspec capability for <capability>. Do not implement code.
Produce a phased roadmap that preserves experiment structure, model references,
unit context, time grid, regimens, cohorts, arms, execution policy, outputs,
datasets, metrics, and metadata semantics.

Output:
End with the recommended first phase and a ready-to-use implementation prompt
for that phase.
```

### 6.1.2 Codex para roadmap OpenModelica/FMU o modelo externo

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-plan-roadmap.prompt.md
- .github/prompts/flow-sim-modelica.prompt.md
- .github/prompts/create-experiment-spec.prompt.md

Read-only context files:
- doc/<external-model-guide-or-design>.md
- core/models_mo/<relevant-module>.py

Task:
Plan the implementation of .experimentspec support for external Modelica/FMU
studies. Do not implement code. Preserve solver behavior, input trajectory
semantics, time grids, event semantics, external-runtime preflight policy, and
generated artifact boundaries.

Output:
Produce a phased roadmap with validation commands, including the relevant
Modelica/FMU preflight command where applicable, and a ready-to-use Phase 1
implementation prompt.
```

### 6.1.3 Codex para roadmap de métricas o model-spec

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/action-plan-roadmap.prompt.md
- .github/prompts/<dominant-flow>.prompt.md

Optional artifact prompt:
- .github/prompts/create-model-linear-spec.prompt.md
- .github/prompts/create-model-nonlinear-hybrid-spec.prompt.md

Task:
Plan <metrics-or-model-spec-capability>. Do not implement code.
Preserve units, dimensions, `K[dest, origin]`, state/input ordering,
observables, dose/event semantics, dataset columns, metrics definitions, and
public APIs.

Output:
Produce phases with editable files, read-only context files, contracts,
validation, acceptance criteria, risks, exclusions, dependencies, and a
ready-to-use prompt for Phase 1.
```

### 6.2 Codex para módulo + tests

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/module-extend-python.prompt.md
- .github/prompts/flow-metrics-lti.prompt.md

Editable files:
- core/metrics/ltimetrics.py
- tests/test_ltimetrics_terminal_mode.py

Task:
Add support for an explicit general observable C in the relevant terminal-volume helper.
Preserve central-observation wrappers.
Update tests to cover central and non-central observables.

Validation:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_terminal_mode.py
Report command, exit code and log path.
```

### 6.3 Codex para notebook fallido

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/review-failing-nb.prompt.md

Editable files:
- experiments/VdStudy/Vdis_BjornssonFull.ipynb

Task:
Diagnose the first failing cell from the saved notebook and apply the minimal correction.
Do not rely on live kernel state.
Do not add temporary diagnostic cells unless intentionally retained.

Validation:
conda run -n om_env python tools/agent/run_notebook.py experiments/VdStudy/Vdis_BjornssonFull.ipynb --clear-first --inplace
Report command, exit code and log path.
```

### 6.4 Codex para dataset/Excel/PKNCA

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/flow-datasets.prompt.md
- .github/prompts/flow-pknca.prompt.md
- .github/prompts/module-extend-python.prompt.md

Editable files:
- core/scenarios/datasets.py
- tests/test_pknca_helpers.py

Task:
Ensure that exported PKNCA dose and concentration tables use stable ID keys derived from df_long, and avoid extra columns that create noise in R import.
Do not change simulation or metric semantics.

Validation:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_pknca_helpers.py
```

### 6.5 Codex para refactor acotado de una sección

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/module-extend-python.prompt.md
- .github/prompts/action-refactor-section.prompt.md
- .github/prompts/flow-sim-lti.prompt.md

Editable files:
- core/scenarios/engines/simulation_manager.py
- tests/test_pwconst_snap.py

Task:
Refactor only the internal helper <name> for clarity.
Do not change public behavior, public signatures or solver semantics.
Add or update only focal tests if needed.

Validation:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_pwconst_snap.py
```

---

## 7. Patrones para aider y ai-shell

La política recomendada es no mantener prompts divergentes para aider/ai-shell. Deben reutilizar la misma fuente canónica.

### 7.1 Patrón aider para módulo

```text
/read .github/copilot-instructions.md
/read .github/prompts/module-extend-python.prompt.md
/read .github/prompts/flow-metrics-lti.prompt.md

Editable files:
- core/metrics/moments.py
- tests/test_moments_extended.py

Task:
<objetivo concreto>

Validation:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_moments_extended.py
```

### 7.2 Patrón aider para notebook

```text
/read .github/copilot-instructions.md
/read .github/prompts/review-failing-nb.prompt.md

Editable file:
- experiments/<path>/<notebook>.ipynb

Task:
Diagnose and fix the first failing cell with minimal changes.

Validation:
conda run -n om_env python tools/agent/run_notebook.py experiments/<path>/<notebook>.ipynb --clear-first --inplace
```

### 7.3 Patrón ai-shell

En ai-shell conviene crear comandos o snippets que solo referencien los prompt files, no copien su contenido. Ejemplo conceptual:

```text
Use canonical prompts:
- .github/copilot-instructions.md
- .github/prompts/<artifact>.prompt.md
- .github/prompts/<flow>.prompt.md

Task:
<user task>

Validation:
<tools/agent command>
```

---

## 8. Combinaciones recomendadas por tarea frecuente

| Tarea frecuente | Combinación recomendada |
|---|---|
| Planificar roadmap/fases antes de implementar | `/action-plan-roadmap` + flujo dominante y, si procede, prompt de artefacto |
| Ejecutar una fase de roadmap existente | `/action-execute-roadmap-phases` + roadmap existente + `ROADMAP_EXECUTION_MODE = stop_after_each_phase` |
| Crear modelo declarativo lineal | `create-model-linear-spec` |
| Crear modelo declarativo no lineal/híbrido | `create-model-nonlinear-hybrid-spec` |
| Crear baseline mínimo `.experimentspec` desde módulo | `create-experiment-spec-baseline-from-module` + `flow-study` |
| Crear experimento declarativo | `create-experiment-spec` + flujo dominante (`flow-study`, `flow-datasets`, `flow-metrics-lti`, etc.) |
| Planificar o implementar modelos externos Modelica/OpenModelica/FMU | `flow-sim-modelica` + `action-plan-roadmap` o `module-extend-python` si hay implementación explícita |
| Preparar o producir figuras reproducibles del libro CybSim | `flow-cybsim-book-figures` + `flow-sim-modelica`, `cybsim-model-frmgen-review`, `module-extend-python` o `latex-operational-local` según la capa |
| Revisar fuente CybSim Modelica frame-based | `cybsim-model-frmgen-review` |
| Crear fuente CybSim Modelica frame-based | `cybsim-model-frmgen-create` |
| Crear modelo LTI genérico | `module-create-python` + `flow-create-model-py` + `create-model-lti` |
| Crear modelo mamilar | `module-create-python` + `flow-create-model-py` + `create-model-lti-mammillary` |
| Crear modelo PBPK-FLT | `module-create-python` + `flow-create-model-py` + `create-model-lti-pbpk-flt` |
| Crear modelo NL | `module-create-python` + `flow-create-model-py` + `create-model-nl` |
| Crear modelo híbrido | `module-create-python` + `flow-create-model-py` + `create-model-hybrid` |
| Revisar modelo existente | `module-review-python` + `flow-model-lti` o `flow-model-nl` |
| Extender simulación LTI | `module-extend-python` + `flow-sim-lti` |
| Extender simulación NL | `module-extend-python` + `flow-sim-nl` |
| Extender split engine | `module-extend-python` + `flow-sim-hybrid` |
| Arreglar sweep | `module-extend-python` o `review-failing-nb` + `flow-sweeps` |
| Arreglar export dataset | `module-extend-python` + `flow-datasets` |
| Arreglar PKNCA | `module-extend-python` o `review-domain-nb` + `flow-pknca` |
| Añadir métrica LTI | `module-extend-python` + `flow-metrics-lti` |
| Crear notebook Bjornsson | `notebook-model-evaluation-from-module` + `model-bjornsson-lti` + `flow-sim-lti` |
| Editar notebook existente | `notebook-edit` + `action-extend` o `action-refactor-section` + flujo dominante |
| Crear notebook Straube LTI | `notebook-model-evaluation-from-module` + `model-straube-lti` + `flow-sim-lti` |
| Crear notebook Straube NL | `notebook-model-evaluation-from-module` + `model-straube-nl` + `flow-sim-nl` |
| Revisar notebook fallido | `review-failing-nb` |
| Revisar notebook científicamente sospechoso | `review-domain-nb` + `flow-*` correspondiente |
| Mejorar presentación de resultados | prompt notebook/review + `overlay-results` |
| Añadir jerarquía cohorte/sujeto | prompt notebook/review + `overlay-hierarchy` |
| Comparar operating points | prompt notebook/review + `overlay-op` |
| Cerrar sesión | `session-close-general` o `session-close-iterative-notebook` |

---

## 9. Combinaciones que conviene evitar

| Combinación problemática | Motivo | Alternativa |
|---|---|---|
| `flow-model-lti` solo | Es un selector de capa, no una tarea. | Añadir `module-*`, `notebook-*` o `review-*`. |
| `action-refactor-section` solo | No define artefacto ni capa. | Combinar con `module-extend-python` o prompt de notebook. |
| `model-bjornsson-lti` para refactorizar `bjornssonLTI.py` | Es principalmente notebook/model-context; puede sesgar a outputs. | `module-review-python` + `flow-model-lti` + contexto Bjornsson. |
| `notebook-model-evaluation-from-module` para corregir función interna | Lleva al agente hacia notebooks. | `module-extend-python` + flow adecuado. |
| `notebook-model-evaluation-from-module` para una edición local de un notebook existente | Puede sobredimensionar la tarea como si fuese creación/evaluación completa. | `notebook-edit` + `action-extend` + flujo dominante. |
| `review-failing-nb` para resultados raros sin error de ejecución | Se centra en fallo computacional. | `review-domain-nb`. |
| `flow-pknca` sin artefacto principal | No decide si hay que tocar notebook, módulo o script R. | Añadir `module-*` o `review-*-nb`. |
| Muchos `flow-*` simultáneos | Puede producir mezcla de capas. | Elegir el flujo dominante y mencionar capas secundarias en la tarea. |

---

## 10. Validación operacional

### 10.1 Comandos base

```powershell
conda run -n om_env python tools/agent/env_check.py
conda run -n om_env python tools/agent/run_tests.py --scope sandbox
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
conda run -n om_env python tools/agent/inspect_notebook.py <notebook.ipynb>
conda run -n om_env python tools/agent/preflight_runtime.py
```

### 10.2 Selección de validación por cambio

| Cambio | Validación mínima |
|---|---|
| Solo docstring/comentario | Import/test focal si afecta API documentada; si no, revisión estática. |
| Nueva función en módulo | Test focal nuevo o existente. |
| Cambio en métrica | Test numérico con caso conocido + regresión existente. |
| Cambio en simulación | Test de engine y, si procede, notebook smoke. |
| Cambio en dataset/export | Test de columnas/IDs/unidades. |
| Cambio en notebook | Ejecución completa con kernel limpio. |
| Cambio PKNCA/R | Preflight R + test/notebook que construya tablas. |
| Cambio Modelica/FMU | Tests `modelica`/`integration` si están disponibles. |

### 10.3 Qué debe reportar el agente

Siempre que ejecute validación debe reportar:

```text
Command:
<command>

Exit code:
<0/nonzero>

Log/path/output summary:
<resumen>
```

No basta con decir “tests passed”.

---

## 11. Plantillas listas para copiar

### 11.1 Plantilla mínima para módulo

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/module-extend-python.prompt.md
- .github/prompts/<flow>.prompt.md

Editable files:
- <module.py>
- <test.py>

Task:
<precise module task>

Constraints:
- Minimal changes.
- Preserve public API unless explicitly requested.
- Preserve units, time/event semantics and numerical meaning.

Validation:
conda run -n om_env python tools/agent/run_tests.py --scope sandbox --paths <test.py>
Report command, exit code and log path.
```

### 11.2 Plantilla mínima para notebook fallido

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/review-failing-nb.prompt.md

Editable files:
- <notebook.ipynb>

Task:
Diagnose and fix the first real failure from the saved notebook.
Do not rely on live kernel state.
Apply the minimal correction.

Validation:
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
Report command, exit code and log path.
```

### 11.3 Plantilla mínima para revisión de dominio de notebook

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/review-domain-nb.prompt.md
- .github/prompts/<dominant-flow>.prompt.md

Read-only context:
- <executed notebook.ipynb>
- <previous analysis.md if any>

Task:
Review the scientific and computational consistency of the outputs.
Separate expected estimator limitations from implementation errors.
Do not edit files unless a root cause is demonstrated and explicitly requested.

Output:
- root-cause analysis
- affected layers
- evidence from notebook outputs
- recommended minimal correction if needed
```

### 11.4 Plantilla para creación de notebook desde módulo

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/notebook-model-evaluation-from-module.prompt.md
- .github/prompts/model-generic-from-attached-module.prompt.md
- .github/prompts/<flow>.prompt.md

Editable files:
- <new_notebook.ipynb>

Context files:
- <model_module.py>

Task:
Create an executable technical evaluation notebook from the model module.
Use public module functions and documented metadata only.
Do not invent route mappings, covariates, or observables.

Validation:
conda run -n om_env python tools/agent/run_notebook.py <new_notebook.ipynb> --clear-first --inplace
```

### 11.5 Plantilla para crear `.experimentspec`

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/create-experiment-spec.prompt.md
- .github/prompts/<dominant-flow>.prompt.md

Editable files:
- experiments/tutorial/<example>.experimentspec

Context files:
- models/models_py/<model>.py
- models/models_py/<model>.modelspec, if the model is generated

Task:
Create a declarative in-silico experiment specification.
Use only implemented `.experimentspec` language features.
Do not write notebooks, ad-hoc Python execution scripts, or arbitrary callables.

Validation:
conda run --no-capture-output -n om_env python -c "from pathlib import Path; from core.scenarios.experiment_specs import parse_experiment_spec_file, validate_experiment_spec, validate_experiment_spec_model_bound, lower_experiment_spec; p=Path(r'<SPEC_PATH>'); spec=parse_experiment_spec_file(p); r=validate_experiment_spec(spec); rb=validate_experiment_spec_model_bound(spec); lowered=lower_experiment_spec(spec); print(spec.name, r.ok, rb.ok, len(lowered.dataset_specs), len(lowered.metric_specs))"
Report command, exit code and log path if available.
```

### 11.5.1 Plantilla para baseline mínimo `.experimentspec` desde módulo

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/create-experiment-spec-baseline-from-module.prompt.md
- .github/prompts/flow-study.prompt.md

Editable files:
- experiments/experiment_specs/<baseline>.experimentspec

Context files:
- models/models_py/<model>.py
- models/models_py/<model>.modelspec, if the model is generated

Task:
Create the smallest valid declarative baseline for this model.
Include model binding, units, time, initial state, one minimal regimen or input,
one study case, execution, outputs, and one long dataset when supported.
Do not add metrics, population, notebooks, runners, external runtime policy, or
model changes.

Validation:
Use implemented experiment-spec parser/validator/model-bound/lowering support
or the narrowest relevant tests through tools/agent/.
Report command, exit code and log path if available.
```

### 11.6 Plantilla para editar un notebook existente

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/notebook-edit.prompt.md
- .github/prompts/<dominant-flow>.prompt.md
- .github/prompts/action-extend.prompt.md

Editable files:
- <notebook.ipynb>

Context files:
- <model_module.py if needed>

Task:
Add or modify only the requested focused section.
Preserve existing working cells, variable names, units and scientific semantics.
Do not edit modules unless a reusable bug is demonstrated and explicitly allowed.

Validation:
conda run -n om_env python tools/agent/inspect_notebook.py <notebook.ipynb> --errors --large-outputs
conda run -n om_env python tools/agent/run_notebook.py <notebook.ipynb> --clear-first --inplace
Report command, exit code and log path.
```

### 11.7 Plantilla para cierre de sesión

```text
Read and follow:
- .github/copilot-instructions.md
- .github/prompts/session-close-general.prompt.md

Task:
Summarize the current work state for future continuation.
Include changed files, decisions, validation commands, open issues, and next safe step.
Do not perform new implementation work.
```

---

## 12. Checklist antes de enviar una tarea al agente

1. ¿El artefacto principal es módulo, notebook, modelo, dataset, sesión o documentación?
2. ¿La capa dominante es modelo, input, ejecución, sweeps, study, datasets, métricas, PKNCA o integración externa?
3. ¿Qué archivos puede editar y cuáles son solo contexto?
4. ¿La tarea requiere cambios mínimos o rediseño explícito?
5. ¿Qué unidades, observables, rutas de entrada o semántica temporal son críticas?
6. ¿Qué comando exacto debe ejecutar para validar?
7. ¿Debe reportar outputs, ruta de log y código de salida?
8. ¿Hay dependencias opcionales como R, PKNCA, OpenModelica o FMU?
9. ¿Hay notebooks con outputs guardados que deben leerse como evidencia?
10. ¿Hay que preservar compatibilidad atrás o se permite ruptura deliberada?

---

## 13. Reglas de calidad específicas para PyxCybSim

Estas reglas deben aparecer en la tarea concreta cuando el riesgo sea alto:

- No mezclar definición de modelo con construcción de régimen.
- No codificar covariates o dosis dentro de builders estructurales salvo que el modelo lo requiera explícitamente.
- No alterar `K` para representar ventanas de dosificación que pertenecen a inputs/eventos.
- No confundir core PK system con sistema extendido con depots.
- No usar CLz extendida cuando el método exige CLz del core.
- No sustituir observable general `C A` por concentración central salvo hipótesis explícita.
- No cambiar unidades silenciosamente.
- No depender del estado vivo del kernel en notebooks.
- No usar comandos ad hoc si existe wrapper en `tools/agent`.
- No introducir columnas de dataset que generen ruido si el objetivo es compatibilidad PKNCA/R.

---

## 14. Ejemplos de frases breves útiles

### Para limitar alcance

```text
No hagas refactor amplio; cambia solo lo necesario para resolver este comportamiento.
```

```text
No edites módulos fuente salvo que demuestres que el fallo del notebook procede de una función reutilizable.
```

### Para proteger semántica científica

```text
Preserva la distinción core vs extended y documenta cuál se usa en cada métrica.
```

```text
No reemplaces un observable general C A por A_c/Vc salvo que la hipótesis sea explícita.
```

### Para validación

```text
Ejecuta el wrapper canónico de tools/agent y reporta comando, exit code y log path.
```

```text
Si la validación falla, reporta el primer fallo real y no ocultes el error con cambios de entorno.
```

---

## 15. Uso recomendado por entorno

| Entorno | Mejor uso |
|---|---|
| GitHub Copilot en VS Code | Cambios locales, edición de funciones/celdas, ayuda contextual rápida. |
| Codex | Tareas multiarchivo, ejecución de validación, arreglos completos con control de archivos. |
| aider | Refactor de código con diffs claros, especialmente módulos y tests. |
| ai-shell | Comandos repetibles y workflows predefinidos que referencian prompts canónicos. |
| ChatGPT | Razonamiento científico/metodológico previo, derivaciones, diseño de cambios complejos. |

La secuencia más segura para trabajos metodológicos complejos es:

```text
ChatGPT: derivación/diseño científico
→ Codex/aider: implementación mínima siguiendo prompt files
→ tools/agent: validación reproducible
→ ChatGPT/Copilot: revisión de resultados y redacción
```

---

## 16. Conclusión operativa

La guía práctica se reduce a tres decisiones:

1. **Artefacto:** módulo, notebook, modelo, review, dataset o sesión.
2. **Capa:** modelo, simulación, sweeps, study, datasets, métricas, PKNCA.
3. **Validación:** tests, notebook limpio, preflight externo o revisión estática.

Con esas decisiones explícitas, los prompt files quedan composables y no redundan con `copilot-instructions.md`.
