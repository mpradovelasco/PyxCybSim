# Guía de uso de ai-shell y GitHub Copilot en PKMetrics

Documento de referencia para el uso de `ai-shell`, los prompt files de GitHub Copilot en VS Code y las convenciones de trabajo asociadas en PKMetrics.

## Propósito del documento

Esta guía reúne tres frentes de trabajo complementarios:

- uso de `ai-shell` en PowerShell para ejecución, debugging y operaciones sobre el repositorio;
- uso de GitHub Copilot en VS Code mediante prompt files para notebooks y creación de modelos;
- convenciones prácticas para revisión de notebooks y guardado de resúmenes de sesión.

La idea central es mantener una separación clara entre generación de código, ejecución, análisis de errores y trabajo iterativo sobre notebooks.

---

## 1. Arquitectura de uso recomendada

En PKMetrics conviene separar claramente los roles de cada entorno.

### 1.1 VS Code + Copilot

Usar principalmente para:

- generación de código;
- construcción y ampliación de notebooks;
- refactorización;
- revisión guiada por prompt files.

### 1.2 PowerShell + ai-shell

Usar principalmente para:

- ejecución de scripts y simulaciones;
- debugging de errores;
- inspección de logs;
- análisis rápido del último comando ejecutado;
- generación de comandos de shell;
- operaciones sobre el repositorio.

### 1.3 Regla operativa

La separación práctica recomendada es:

- **Copilot** para producir o modificar código y notebooks.
- **ai-shell** para ejecutar, inspeccionar, depurar y operar sobre el entorno.

---

## 2. AI Shell en PKMetrics: guía de uso en PowerShell

`ai-shell` aporta una capa de asistencia en terminal especialmente útil en flujos científicos y de simulación, incluyendo:

- debugging de simulaciones;
- análisis de errores en Python, OpenModelica y FMU;
- inspección de modelos y código;
- automatización de tareas frecuentes en PowerShell.

### 2.1 Comandos disponibles

| Comando | Uso principal |
|---|---|
| `ask` | Consulta general |
| `explain` | Análisis de errores y logs |
| `ai-status` | Diagnóstico del entorno |
| `ask-file` | Análisis de un fichero |
| `ask-last` | Análisis del último comando |
| `ask-cmd` | Generación de comandos de terminal |

### 2.2 `ask`: consulta general

Sirve para preguntas abiertas al modelo.

```powershell
ask "what does this function do?"
```

Usos típicos en PKMetrics:

- dudas sobre modelos;
- preguntas de diseño;
- ayuda rápida de scripting;
- interpretación de una función o una pieza de código.

### 2.3 `explain`: debugging de errores

Es el comando más importante para trabajo de ejecución y diagnóstico.

Ejemplos:

```powershell
python run_sim.py 2>&1 | explain
```

```powershell
Get-Content logs\simulation.log | explain
```

```powershell
explain "OpenModelica failed to build FMU"
```

Resultado esperado:

- causa probable;
- pasos de diagnóstico;
- solución sugerida.

Casos típicos en PKMetrics:

#### OpenModelica / FMU

```powershell
Get-Content sim_output\om_log.txt | explain
```

#### Python, PBPK y modelos

```powershell
pytest 2>&1 | explain
```

#### Errores numéricos

Especialmente útil ante:

- divergencia;
- `NaN`;
- `overflow`.

### 2.4 `ai-status`: diagnóstico del entorno

```powershell
ai-status
```

Muestra normalmente:

- backend activo, por ejemplo `mock` o `aider`;
- modelo configurado, por ejemplo `AIDER_MODEL`;
- API keys detectadas;
- ruta del repositorio;
- disponibilidad de `aider`.

Usos típicos:

- onboarding;
- comprobación de configuración;
- verificación rápida del entorno antes de depurar.

### 2.5 `ask-file`: análisis de código o de un fichero

Permite analizar el contenido completo de un fichero.

Ejemplos:

```powershell
ask-file .\models_py\linmodels.py "Explain this model"
```

```powershell
ask-file .\scenarios\runners.py "Describe execution flow"
```

Usos típicos en PKMetrics:

#### Modelos

```powershell
ask-file .\models_py\linmodels.py "Explain system structure"
```

#### Simulación

```powershell
ask-file .\scenarios\engines\simulation_manager.py "Explain solver design"
```

#### Métricas

```powershell
ask-file .\metrics\moments.py "Explain MRT computation"
```

Limitación práctica:

- tamaño máximo aproximado de `~200 KB`;
- para ficheros grandes, conviene usar fragmentos o trasladar el análisis a Copilot.

### 2.6 `ask-last`: análisis del último comando

Ejemplo:

```powershell
pytest
ask-last
```

Analiza normalmente:

- el último comando ejecutado;
- el código de salida;
- el último error relevante.

Usos típicos:

- debugging rápido;
- análisis sin copiar manualmente los logs;
- revisión inmediata tras una ejecución fallida.

Ejemplo en PKMetrics:

```powershell
python run_sim.py
ask-last
```

### 2.7 `ask-cmd`: generación de comandos

Ejemplo:

```powershell
ask-cmd "find all FMU files and list sizes"
```

Usos típicos en PKMetrics:

#### Datos

```powershell
ask-cmd "list all .mat files in data folder"
```

#### Outputs

```powershell
ask-cmd "find largest files in sim_output"
```

#### Notebooks

```powershell
ask-cmd "list notebooks modified this week"
```

---

## 3. Flujos de trabajo recomendados con ai-shell

### 3.1 Debugging de simulación

```powershell
python run_sim.py 2>&1 | explain
```

Alternativa:

```powershell
python run_sim.py
ask-last
```

### 3.2 Análisis de modelo

```powershell
ask-file .\models_py\linmodels.py "Explain assumptions"
```

### 3.3 Revisión de resultados

```powershell
Get-Content logs\output.log | explain
```

### 3.4 Operaciones sobre el repositorio

```powershell
ask-cmd "find all FMU files"
```

### 3.5 Buenas prácticas

#### Usar `.aiderignore`

Excluir, al menos, elementos pesados o poco útiles para el contexto conversacional:

```text
*.mat
*.fmu
*.h5
sim_output/
data/
```

#### Usar pipes con `explain`

```powershell
command 2>&1 | explain
```

#### Mantener separación de responsabilidades

- Copilot para código y notebooks.
- ai-shell para ejecución y debugging.

#### Evitar contexto excesivo

- no pasar ficheros muy grandes;
- formular preguntas concretas;
- aislar el log o fragmento relevante cuando sea posible.

---

## 4. Integración de ai-shell en el proyecto

Ubicación esperada de scripts:

```text
ai-shell/bin/
```

Las funciones se integran a través del perfil de PowerShell.

### 4.1 Ejemplo completo de uso

```powershell
# Ejecutar simulación
python run_sim.py 2>&1 | tee out.log

# Analizar error
Get-Content out.log | explain

# Revisar modelo
ask-file .\models_py\linmodels.py "Check correctness"

# Ver estado del entorno
ai-status

# Buscar archivos relevantes
ask-cmd "find all simulation outputs"
```

### 4.2 Conclusión operativa

`ai-shell` convierte la terminal en una capa inteligente de ejecución especialmente útil en:

- workflows científicos;
- simulación farmacocinética;
- modelos complejos;
- debugging técnico rápido.

Complementa bien el uso de:

- VS Code;
- GitHub Copilot;
- notebooks.

### 4.3 Evolución futura posible

Posibles extensiones:

- integración con outputs de PKMetrics;
- análisis automático de datasets;
- comandos específicos PBPK;
- validación automática de resultados fisiológicos.

---

## 5. GitHub Copilot en VS Code para PKMetrics

Esta parte describe el uso de prompt files para GitHub Copilot en VS Code, orientados tanto a la construcción incremental de notebooks como a la creación de modelos en PKMetrics.

### 5.1 Conceptos básicos

- Los **prompt files** se invocan como **slash commands**: `/...`.
- `@...` se usa para **chat participants**, por ejemplo `@workspace`.
- Las instrucciones de `.github/copilot-instructions.md` se aplican automáticamente al workspace.
- Los prompt files se invocan manualmente cuando interesa dirigir la interacción.
- En el chat de VS Code se puede escribir `/` para ver la lista de prompts y skills disponibles.

### 5.2 Estructura de carpetas

```text
.github/copilot-instructions.md
.github/prompts/*.prompt.md
```

---

## 6. Prompt pack de Copilot para notebooks

Este bloque organiza los prompt files orientados al trabajo incremental sobre notebooks.

### 6.1 Familias de prompts para notebooks

#### A. Base model prompts

- `model-straube-lti`
- `model-straube-nl`
- `model-bjornsson-lti`
- `model-generic-from-attached-module` This is created for a generic model.

Estos prompts fijan el contexto científico y de modelo, y remiten al notebook tutorial correspondiente.

#### B. Workflow prompts

Workflows de una sola capa (pensados para construcción incremental):

- `flow-model-lti`
- `flow-model-nl`
- `flow-sim-lti`
- `flow-sim-nl`
- `flow-sim-hybrid`
- `flow-sweeps`
- `flow-datasets`
- `flow-study`
- `flow-pknca`
- `flow-metrics-lti`

Workflows de revisión transversal entre capas:

- `review-failing-nb`
- `review-domain-nb`

Estos dos workflows de revisión no están ligados a una única capa. Su función es construir primero un mapa breve de capas implicadas en el notebook y, a partir de ahí, proponer correcciones mínimas y coherentes.

Se añade un workflow especial para la creación de un experimento completo para probar el modelo, desde instanciación, simulación con rango fácil de modificar, gráficos claros, exportación  mínima.

- `notebook-baseline-evaluation-from-module` Base para prueba inicial
- `notebook-model-evaluation-from-module` Completo con análisis estructural

#### C. Overlay prompts

- `overlay-op`
- `overlay-hierarchy`
- `overlay-results`

Los overlays refinan la intención actual sin sustituir el workflow principal. op operación, hierarchy estudios jerárquicos, results para mejorar o añadir variables a presentar.

#### D. Action prompts

- `action-start`
- `action-extend`
- `action-refactor-section`

Controlan el tipo de modificación que Copilot debe aplicar en la iteración actual.

### 6.2 Composición recomendada

Usar como máximo:

- `1` prompt de modelo base;
- `1` workflow prompt;
- opcionalmente `1` overlay;
- opcionalmente `1` action prompt.

Regla práctica habitual:

- `1` prompt de modelo cuando el notebook esté claramente centrado en Straube;
- `1` workflow;
- `0` o `1` overlay;
- `0` o `1` action prompt.

### 6.3 Ejemplos de composición

#### Experimento lineal base

```text
/model-straube-lti
/flow-sim-lti
/action-start
Create the initial cells for a baseline linear experiment.
```

#### Extensión con varios puntos de operación

```text
/model-straube-nl
/flow-model-nl
/overlay-op
/action-extend
Extend the current notebook with three operating points and a compact comparison plot.
```

#### Cohortes y estructura jerárquica

```text
/flow-datasets
/overlay-hierarchy
/action-extend
Add cohorts, subjects, therapies, and a compact summary of results.
```

#### Revisión de notebook con fallo computacional

```text
/review-failing-nb
Review the current notebook, find the first causal failure path, and propose the smallest coherent fix.
```

#### Revisión de plausibilidad científica

```text
/review-domain-nb
Use the attached behavior note as the expert criterion and review the notebook for scientific plausibility.
```

### 6.4 Notebooks tutorial referenciados por los prompts

Los prompt files remiten a los siguientes notebooks:

- `BuildingNonLinStraube.ipynb`
- `BuildingLTIStraube.ipynb`
- `SimulationManager_LinModel.ipynb`
- `SimulationManager_NonLinModel.ipynb`
- `SimulationManager_Hybrid.ipynb`
- `Sweep_Runners.ipynb`
- `Hybrid_dataset.ipynb`
- `Hybrid_studyAPI.ipynb`
- `PKNCA_dataset.ipynb` *(future)*
- `Metrics_Pattern.ipynb` *(future)*

Si alguno cambia de nombre, habrá que actualizar manualmente el `.prompt.md` correspondiente.

### 6.5 Principios de diseño codificados en los prompts

- construcción incremental del notebook;
- ejecución top-to-bottom;
- celdas pequeñas y enfocadas;
- supuestos explícitos sobre unidades y modelado;
- preservación de las fronteras arquitectónicas de PKMetrics;
- cambios mínimos al extender o revisar;
- diagnóstico transversal cuando el notebook cruza capas.

### 6.6 Flujo de trabajo sugerido

1. Empezar con un prompt de modelo y un workflow.
2. Usar `action-start` para obtener el primer esqueleto ejecutable.
3. Hacer crecer el notebook con `action-extend`.
4. Añadir un overlay solo cuando la intención se vuelva sistemática.
5. Usar un workflow de revisión cuando el notebook falle o cuando los resultados no sean científicamente plausibles.

---

## 7. Prompt pack de Copilot para creación de modelos

Esta parte recoge los prompts y plantillas dirigidos a generar módulos de modelos en `models_py`.

### 7.1 Plantillas incluidas

- `modelLTI.py`: plantilla LTI genérica.
- `modelLTI_mammillary.py`: plantilla LTI mamilar con extensión genérica.
- `modelLTI_pbpk_flt.py`: plantilla LTI PBPK flow-limited con `n` tejidos.
- `modelNL.py`: plantilla genérica no lineal o híbrida.

### 7.2 Prompt files para familias de modelos

- `.github/prompts/flow-create-model-py.prompt.md`
- `.github/prompts/create-model-lti.prompt.md`
- `.github/prompts/create-model-lti-mammillary.prompt.md`
- `.github/prompts/create-model-lti-pbpk-flt.prompt.md`
- `.github/prompts/create-model-nl.prompt.md`
- `.github/prompts/create-model-hybrid.prompt.md`

### 7.3 Slash commands recomendados

- modelo genérico: `/flow-create-model-py`
- modelo lineal genérico: `/create-model-lti`
- modelo lineal mamilar: `/create-model-lti-mammillary`
- modelo lineal PBPK FLT: `/create-model-lti-pbpk-flt`
- modelo no lineal puro: `/create-model-nl`
- modelo no lineal híbrido: `/create-model-hybrid`

### 7.4 Convenciones compartidas preservadas por las plantillas

- uso explícito de `UNSET` para parámetros obligatorios aún no especificados;
- comprobaciones `is_hurwitz(...)` en plantillas LTI específicas;
- `Kext` tratado como extensión genérica, no solo como extensión de depot.

### 7.5 Guía práctica de uso

Regla operativa:

- usar primero el prompt específico de familia si la familia del modelo ya está clara;
- usar `/flow-create-model-py` cuando también interese que Copilot organice el proceso de construcción del módulo.

En el mensaje específico conviene incluir:

- nombre del fichero destino;
- plantilla base;
- referencias;
- parámetros, estados e inputs;
- unidades;
- qué partes deben permanecer como `UNSET`.

Ejemplo:

```text
/flow-create-model-py
/create-model-lti-pbpk-flt

Create `pkmetrics/models_py/models/my_pbpk.py`.
Use `modelLTI_pbpk_flt.py` as template.
References: `straubeLTI.py`, `linmodels.py`, `linoperators.py`.
Compound: single compound.
Tissues: liver, kidney, muscle.
Leave unspecified physiological values as UNSET.
```

---

## 8. Guía práctica para notebooks en VS Code con Copilot

Esta sección resume casos de uso frecuentes ya listos para pegar en el chat de Copilot.

### 8.1 Secuencia típica mínima

```text
/model-straube-lti
/flow-sim-lti
/action-start
```

Después, crecer con:

```text
/action-extend
```

### 8.2 Casos de uso frecuentes

#### 1. Notebook inicial StraubeLTI desde modelo/sistema

```text
/model-straube-lti
/flow-model-lti
/action-start

Create starter cells to define the linear Straube model, build the realized system, and run a first baseline simulation.
```

Usarlo cuando el trabajo esté cerca de `LinModel` y `LinSystem`.

#### 2. Notebook inicial StraubeNL desde modelo/sistema

```text
/model-straube-nl
/flow-model-nl
/action-start

Create starter cells to define the nonlinear Straube model, build the realized system, and run a first baseline simulation.
```

#### 3. Notebook lineal basado en `simulation_manager`

```text
/model-straube-lti
/flow-sim-lti
/action-start

Create starter cells for a linear experiment using simulation_manager, with explicit simulation settings and a compact first plot.
```

Usarlo cuando el centro del trabajo sea la capa de ejecución, no la construcción manual del sistema.

#### 4. Notebook no lineal basado en `simulation_manager`

```text
/model-straube-nl
/flow-sim-nl
/action-start

Create starter cells for a nonlinear experiment using the simulation manager workflow, preserving current project conventions.
```

#### 5. Caso híbrido o split

```text
/flow-sim-hybrid
/action-start

Create starter cells for a hybrid Straube experiment using the hybrid simulation workflow.
```

Aquí no hace falta fijar un prompt de modelo si el caso híbrido ya está claro.

#### 6. Varios puntos de operación

```text
/model-straube-lti
/flow-sim-lti
/overlay-op
/action-extend

Extend the current notebook with several operating points and a compact comparison of responses.
```

El overlay define la forma del experimento; la capa sigue fijada por `flow-sim-lti`.

#### 7. Barrido jerárquico de bajo nivel

```text
/flow-sweeps
/overlay-hierarchy
/action-start

Create starter cells to define a hierarchical sweep structure with clear separation between case definition and execution.
```

Usarlo cuando se trabaje con `sweeps` y `runners`, no con la Study API.

#### 8. Cohortes, sujetos, terapias, dose events y datasets

```text
/flow-datasets
/overlay-hierarchy
/action-start

Create starter cells for an experiment with multiple cohorts, subjects, and therapies, including dose events, simulation, and dataset-oriented outputs.
```

Es el flujo natural para experimentos poblacionales estructurados con salida tabular.

#### 9. Estudio declarativo de alto nivel

```text
/flow-study
/overlay-hierarchy
/action-start

Create starter cells for a declarative high-level study with multiple cohorts, subjects, and therapies.
```

Usarlo cuando la estructura experimental deba vivir en la capa de estudio, no en código de bajo nivel.

#### 10. Preparación de dataset para PKNCA

```text
/flow-pknca
/action-start

Create starter cells to prepare a PKMetrics dataset suitable for later PKNCA use, with explicit assumptions and no unnecessary refactoring.
```

#### 11. Métricas LTI

```text
/model-straube-lti
/flow-metrics-lti
/action-start

Create starter cells to compute baseline LTI metrics from the current system and organize the results clearly.
```

#### 12. Añadir solo resultados y presentación

```text
/overlay-results
/action-extend

Extend the current notebook with compact result presentation cells: summary tables, concise plots, and short interpretive markdown.
```

Muy útil cuando ya no se quiere tocar la estructura principal.

#### 13. Ampliar un notebook ya empezado

```text
/action-extend

Extend the current notebook consistently with the previous cells. Reuse imports, naming, and assumptions already present.
```

Será, en la práctica, uno de los prompts más usados.

#### 14. Refactorizar una sección concreta del notebook

```text
/action-refactor-section

Refactor only the simulation setup section to make it clearer and more reusable, without changing behavior.
```

#### 15. Revisar un notebook que falla computacionalmente

```text
/review-failing-nb

Review the full notebook, identify the first causal failure path, and propose the smallest coherent fix.
```

Pensado para revisar el notebook completo aunque haya varias capas implicadas.

#### 16. Revisar un notebook que corre pero no cuadra científicamente

```text
/review-domain-nb

Review the full notebook for physiological-pharmacokinetic plausibility. Use the attached behavior note as expert guidance.
```

Aquí tiene sentido adjuntar un documento de comportamiento o directrices expertas.

### 8.3 Tres hábitos que ahorran tiempo

1. Pedir casi siempre **starter cells** antes que un notebook completo.
2. Usar `action-start` una sola vez y después crecer con `action-extend`.
3. Cuando el problema cruza varias capas, no forzar `flow-model-*` o `flow-sim-*`; usar directamente `review-failing-nb` o `review-domain-nb`.



### 8.2 Casos de uso tras crear un nuevo modelo

#### 1. 🟢 Baseline notebook

**Prompt:** `notebook-baseline-evaluation-from-module`
 **Cuándo usarlo:**

- Modelo nuevo o recién modificado
- Quieres un notebook rápido, limpio y ejecutable
- Validar que:
  - construye,
  - simula,
  - plotea correctamente

**Objetivo:**
 👉 *“Que funcione y se entienda”*

**Incluye:**

- Instanciación
- Simulación básica
- Plots
- Export mínimo

**No esperes:**

- análisis estructural profundo
- métricas avanzadas
- comparación entre modelos

------

#### 2. 🔵 Structural evaluation (principal)

**Prompt:** `notebook-structural-evaluation-from-module`

**Cuándo usarlo:**

- Modelo ya funcional
- Quieres análisis serio PK
- Nuevas estructuras (ej: lymph, hybrid, etc.)
- Antes de escribir paper / conclusiones

**Objetivo:**
 👉 *“Entender el sistema”*

**Incluye:**

- Inspección K, B, estructura
- Core vs extended
- Autovalores / modo terminal
- Vss, Vz, AUC, AUMC
- Detección flip-flop
- Sensibilidad básica

**Es el estándar para:**
 ✔ análisis científico
 ✔ validación teórica
 ✔ resultados de paper

------

#### 3. 🟡 Comparative notebook

*(usar structural + instrucción extra)*

**Cuándo usarlo:**

- Tienes 2 modelos:
  - baseline vs extendido
  - Straube vs Straube_lymph
- Quieres justificar un cambio estructural

**Objetivo:**
 👉 *“Qué cambia y por qué”*

**Añadir al prompt:**

```
Include a direct comparison with [model_X]:
- identical inputs
- compare trajectories
- compare Vss, Vz
- explain differences structurally
```

**Clave:**
 ✔ mismo input
 ✔ misma escala temporal
 ✔ comparación cuantitativa

------

#### 4. 🔴 Debug notebook (fallos computacionales)

**Prompt específico de debugging**

**Cuándo usarlo:**

- El notebook falla
- Errores numéricos o de integración
- Inestabilidad

**Objetivo:**
 👉 *“Que no falle”*

**Incluye:**

- revisión completa de celdas
- detección de errores
- corrección mínima necesaria

**No incluye:**

- análisis PK profundo

------

#### 5. 🟠 Expert validation notebook (resultados no fisiológicos)

**Prompt específico de validación experta**

**Cuándo usarlo:**

- El notebook corre pero:
  - resultados no tienen sentido PK
  - Vz raro, acumulación incorrecta, etc.

**Objetivo:**
 👉 *“Que tenga sentido fisiológico/matemático”*

**Incluye:**

- chequeo de hipótesis del modelo
- coherencia estructural
- interpretación PK
- posibles causas del problema

------

#### 6. 🟣 Workflow closing (resumen final)

**Prompt:** `session-summary / notebook-final-summary`

**Cuándo usarlo:**

- Has iterado varias veces
- Quieres cerrar el ciclo

**Objetivo:**
 👉 *“Dejar conocimiento consolidado”*

**Incluye:**

- qué se construyó
- qué se validó
- qué conclusiones hay
- siguientes pasos

------

#### ⚙️ Regla rápida mental

| Situación         | Prompt              |
| ----------------- | ------------------- |
| Empiezo modelo    | 🟢 Baseline          |
| Quiero entenderlo | 🔵 Structural        |
| Comparo modelos   | 🔵 + comparación     |
| Algo falla        | 🔴 Debug             |
| No cuadra PK      | 🟠 Expert validation |
| Cierro iteración  | 🟣 Summary           |

---



## 9. Guardado de resúmenes de sesión

Esta parte fija una convención práctica para guardar resúmenes de sesiones de trabajo en Copilot.

### 9.1 Variantes de resumen

Se contemplan dos variantes:

- `session-resume-tiny.prompt.md`: para un traspaso lo más rápido posible;
- `session-resume-short.prompt.md`: para un resumen breve con algo más de estructura y trazabilidad.

### 9.2 Criterio de elección

- usar `tiny` cuando solo se necesite continuidad mínima;
- usar `short` cuando interese conservar algo más de contexto operativo.

### 9.3 Convención de nombres recomendada

Formato por defecto:

```text
YYYY-MM-DD_area-topic_scope.md
```

Ejemplos:

- `2026-04-10_vdstraube_vdis-lti_notebook.md`
- `2026-04-10_straube_units_review.md`
- `2026-04-11_pkmetrics_fmu-tests_debug.md`

### 9.4 Criterios prácticos de nomenclatura

1. `YYYY-MM-DD` para ordenar cronológicamente.
2. `area-topic` con slugs cortos, estables, en minúsculas y con guiones.
3. `scope` para distinguir si se trata de `notebook`, `model`, `tests`, `review`, `debug`, etc.

### 9.5 Ubicación sugerida

Guardar estos resúmenes en una carpeta del tipo:

```text
copilot-sessions/
```

---

## 10. Resumen operativo final

### 10.1 Para terminal y ejecución

Usar `ai-shell` para:

- lanzar simulaciones;
- inspeccionar logs;
- depurar errores;
- analizar el último comando;
- generar comandos sobre el repositorio.

Comandos más útiles en la práctica:

- `explain`
- `ask-last`
- `ask-file`
- `ai-status`

### 10.2 Para notebooks y generación guiada

Usar Copilot con prompt files para:

- arrancar notebooks ejecutables;
- extenderlos por iteraciones;
- revisar notebooks que fallan;
- revisar plausibilidad científica;
- crear nuevos módulos de modelos.

### 10.3 Patrón de trabajo recomendado

- empezar pequeño;
- pedir celdas ejecutables antes que notebooks completos;
- mantener separación clara entre generación, ejecución y diagnóstico;
- minimizar cambios cuando el notebook ya existe;
- usar prompts de revisión cuando el problema cruce varias capas.

---

## 11. Referencia rápida

### AI Shell

```powershell
ask "what does this function do?"
python run_sim.py 2>&1 | explain
ai-status
ask-file .\scenarios\runners.py "Describe execution flow"
ask-last
ask-cmd "find all FMU files"
```

### Copilot para notebooks

```text
/model-straube-lti
/flow-sim-lti
/action-start
```

```text
/action-extend
```

```text
/review-failing-nb
```

```text
/review-domain-nb
```

### Copilot para creación de modelos

```text
/flow-create-model-py
/create-model-lti-pbpk-flt
```

---

## 12. Nota de mantenimiento

Si cambian nombres de notebooks tutorial, nombres de prompt files o la organización de carpetas del proyecto, conviene actualizar este documento a la vez que los `.prompt.md` afectados para evitar deriva entre documentación y uso real.

---

## 13. Prompts generales para reanudar sesiones y cerrar iteraciones de notebooks

Además de los prompts orientados a construcción, revisión y ampliación de notebooks, conviene disponer de prompts generales para retomar trabajo interrumpido y de un prompt específico para cerrar cada iteración de notebook con un resumen reutilizable.

### 13.1 Resumen rápido del propósito de cada prompt

#### `session-resume-general-short.prompt.md`

Usarlo cuando quieras retomar una sesión previa con suficiente contexto estructurado.

Es la opción recomendada cuando:

- hay varios archivos implicados;
- existen restricciones de arquitectura, API, unidades o comportamiento;
- quieres reducir el riesgo de que Copilot amplíe el alcance o rehaga trabajo sin necesidad;
- necesitas que valide primero si el estado guardado sigue siendo consistente con el workspace actual.

Este prompt fuerza a Copilot a:

- leer primero los ficheros relevantes;
- verificar la consistencia entre el resumen guardado y el estado real de los archivos;
- continuar exactamente desde el siguiente paso pendiente;
- aplicar cambios mínimos;
- detenerse si falta contexto importante o hay inconsistencias.

#### `session-resume-general-tiny.prompt.md`

Usarlo cuando quieres el traspaso más rápido posible, con contexto mínimo.

Es adecuado cuando:

- el siguiente paso está muy claro;
- intervienen pocos archivos;
- el riesgo de ambigüedad es bajo;
- no necesitas demasiada trazabilidad.

Mantiene las mismas garantías básicas, pero con una plantilla mucho más corta.

#### `session-close-iterative-notebook.prompt.md`

Usarlo al final de una sesión de trabajo iterativo sobre notebooks.

Su función no es reanudar, sino generar el resumen de cierre que luego servirá como base para una sesión futura.

Este prompt pide a Copilot que:

- inspeccione el notebook y los archivos de apoyo relevantes;
- resuma qué se ha completado realmente;
- deje explícito el estado de ejecución;
- fije restricciones que deben preservarse;
- deje indicado un único siguiente paso, concreto y operativo;
- proponga además un nombre de fichero para guardar la nota de sesión.

### 13.2 Criterio de elección

Regla práctica:

- usar `session-resume-general-short.prompt.md` como opción por defecto para reanudar trabajo con seguridad;
- usar `session-resume-general-tiny.prompt.md` solo cuando el contexto sea muy pequeño y el siguiente paso esté completamente claro;
- usar `session-close-iterative-notebook.prompt.md` al terminar una iteración de notebook, para cerrar correctamente el ciclo de trabajo incremental.

### 13.3 Ciclo recomendado para notebooks iterativos

El patrón de trabajo recomendado queda así:

1. arrancar o ampliar el notebook con los prompts de construcción habituales, por ejemplo `action-start`, `action-extend`, `flow-sim-*`, `flow-model-*` o `review-*` según el caso;
2. al cerrar la sesión, ejecutar `session-close-iterative-notebook.prompt.md` para generar una nota breve, precisa y reutilizable;
3. guardar esa nota con una convención estable de nombres;
4. en la siguiente sesión, reutilizar esa nota mediante `session-resume-general-short.prompt.md` o `session-resume-general-tiny.prompt.md`.

Esto ayuda a:

- mantener continuidad real entre sesiones;
- reducir rediseños innecesarios;
- evitar que Copilot infiera contexto que no está ya fijado;
- preservar decisiones científicas, numéricas y de arquitectura.

### 13.4 Convención de nombres para notas de sesión

La convención recomendada sigue siendo:

```text
YYYY-MM-DD_area-topic_scope.md
```

Ejemplos:

- `2026-04-10_vdstraube_vdis-lti_notebook.md`
- `2026-04-10_straube_units_review.md`
- `2026-04-11_pkmetrics_fmu-tests_debug.md`

Criterios:

- `YYYY-MM-DD` para ordenar cronológicamente;
- `area-topic` con slugs cortos y estables;
- `scope` para indicar si la sesión fue de `notebook`, `model`, `tests`, `review`, `debug` o similar.

### 13.5 Recomendación para `copilot-instructions.md`

Conviene reforzar este comportamiento también en las instrucciones globales del workspace.

Una regla útil es añadir algo equivalente a lo siguiente:

```md
When resuming sessions:
- never expand scope beyond the recorded pending step
- prefer continuation over redesign
- treat saved summaries as authoritative unless inconsistent with the current files
```

Esto mejora la coherencia entre prompts específicos y comportamiento general de Copilot.

### 13.6 Ficheros asociados

Para mantener sincronizados prompts y documentación, esta ampliación queda asociada a estos archivos:

- `session-resume-general-short.prompt.md`
- `session-resume-general-tiny.prompt.md`
- `session-close-iterative-notebook.prompt.md`

Si alguno cambia de nombre o de estructura, conviene actualizar también esta sección del documento.
