# Guía de uso de ai-shell y GitHub Copilot en PyxCybSim

Documento de referencia para el uso de `ai-shell`, los prompt files de GitHub Copilot en VS Code y las convenciones de trabajo asociadas en PyxCybSim.

## Propósito del documento

Esta guía reúne tres frentes de trabajo complementarios:

- uso de `ai-shell` en PowerShell para ejecución, debugging y operaciones sobre el repositorio;
- uso de GitHub Copilot en VS Code mediante prompt files para notebooks y creación de modelos;
- convenciones prácticas para revisión de notebooks y guardado de resúmenes de sesión.

La idea central es mantener una separación clara entre generación de código, ejecución, análisis de errores y trabajo iterativo sobre notebooks.

---

## 1. Arquitectura de uso recomendada

En PyxCybSim conviene separar claramente los roles de cada entorno y, dentro del terminal, distinguir también entre consulta, análisis, planificación y edición controlada.

### 1.1 VS Code + Copilot

Usar principalmente para:

- generación y ampliación de código;
- construcción incremental de notebooks;
- revisión guiada por prompt files;
- creación de módulos y esqueletos de trabajo.

### 1.2 PowerShell + ai-shell

Usar principalmente para:

- ejecución de scripts, tests y simulaciones;
- debugging técnico a partir de logs, errores y último comando ejecutado;
- lectura guiada de ficheros concretos;
- planificación técnica acotada desde terminal;
- diseño arquitectónico con contexto de ficheros editables y de solo lectura;
- operaciones rápidas sobre el repositorio.

### 1.3 Regla operativa

La separación práctica recomendada es:

- **Copilot** para construir o extender código y notebooks desde VS Code.
- **ai-shell** para ejecutar, inspeccionar, diagnosticar, planificar y dirigir cambios desde terminal.

### 1.4 Idea central

`ai-shell` ya no debe entenderse solo como un conjunto de alias de conveniencia. En su estado actual es una capa terminal con:

- wrappers de PowerShell;
- configuración local por repositorio;
- perfiles de prompt especializados;
- integración con `aider` como backend real;
- separación explícita entre lectura, planificación y edición arquitectónica.

---

## 2. AI Shell en PyxCybSim: filosofía, concepto y arquitectura

### 2.1 Qué aporta `ai-shell`

`ai-shell` aporta una interfaz terminal ligera y controlada para trabajar con el proyecto sin mezclar innecesariamente ejecución, análisis y modificación de código.

Su objetivo no es sustituir el IDE, sino complementar el flujo del repositorio cuando interesa:

- lanzar algo y analizar inmediatamente el resultado;
- inspeccionar un fichero con una pregunta concreta;
- preparar una intervención multiarchivo con contexto explícito;
- usar perfiles de prompt estables y reutilizables en el propio proyecto.

### 2.2 Filosofía de uso

La filosofía práctica es la siguiente:

- **leer antes de tocar**;
- **planificar antes de editar**;
- **delimitar el contexto** mediante `-Files` y `-ReadFiles` cuando el trabajo lo requiera;
- **mantener fronteras arquitectónicas** entre inputs, compilación, simulación, datasets y métricas;
- **usar perfiles acotados** para evitar respuestas genéricas o derivas conversacionales.

En otras palabras, `ai-shell` no es un chat abierto incrustado en PowerShell, sino una fachada terminal para flujos técnicos más controlados.

### 2.3 Alcance actual del deploy

El deploy actual amplía el alcance de `ai-shell` con tres capas complementarias:

#### A. Capa de comandos terminales

| Comando | Uso principal |
|---|---|
| `ask` | Consulta general rápida |
| `explain` | Análisis de logs, warnings, tracebacks y errores |
| `ai-status` | Diagnóstico de instalación, backend y perfiles |
| `ask-file` | Análisis guiado de un fichero concreto |
| `ask-last` | Análisis del último comando y del último error visible |
| `ask-cmd` | Generación de comandos de PowerShell |
| `ai-plan` | Planificación técnica o verificación acotada con perfiles |
| `ai-arch` | Diseño arquitectónico y edición guiada con backend compatible |

#### B. Capa de perfiles de prompt

El deploy instala perfiles especializados en `ai-shell/prompts/profiles/`:

- `ask`: lectura y explicación sin entrar en refactors no pedidos;
- `plan`: análisis arquitectónico y planificación, sin editar;
- `architect`: diseño primero e implementación después, con flujo obligatorio;
- `verify`: auditoría acotada de contratos, invariantes y riesgos, basada solo en la evidencia visible;
- `refactor`: refactor estricto conservando comportamiento.

Estos perfiles permiten que el terminal no dependa solo del prompt libre, sino también de modos de trabajo repetibles dentro del proyecto.

#### C. Capa de sistema compartido

Además de los perfiles, el deploy instala prompts de sistema comunes en:

```text
ai-shell/prompts/system/
```

En particular:

- `pyxcybsim-core.md`
- `shared-coding-conventions.md`

y los registra en `.aider.conf.yml` como contexto de solo lectura para el backend `aider`.

### 2.4 Arquitectura del despliegue

La estructura que instala el paquete es, conceptualmente, la siguiente:

```text
ai-shell/
  bin/
  config/
  logs/
  prompts/
    profiles/
    system/
.aider.conf.yml
```

#### `ai-shell/bin`

Contiene los wrappers terminales ejecutables:

- `ask.ps1`
- `explain.ps1`
- `ai-status.ps1`
- `ask-file.ps1`
- `ask-last.ps1`
- `ask-cmd.ps1`
- `ai-plan.ps1`
- `ai-arch.ps1`

#### `ai-shell/config`

Contiene la configuración operativa:

- `ai-shell.ps1`: configuración base del repositorio;
- `backend.ps1`: resolución del backend e invocación de `aider` o `mock`;
- `user.local.ps1`: configuración privada del usuario, no versionada.

#### `ai-shell/prompts`

Contiene el material de prompt reutilizable del proyecto:

- perfiles terminales en `profiles/`;
- prompts de sistema compartidos en `system/`.

#### `ai-shell/logs`

Se usa para trazas ligeras de algunas operaciones, por ejemplo consultas con `ask` y explicaciones con `explain`.

#### `.aider.conf.yml`

Se instala en la raíz del repositorio y centraliza la configuración base de `aider`, incluyendo los prompts de sistema cargados como lectura fija.

### 2.5 Backends y modo de trabajo

La configuración base del deploy deja inicialmente:

- `Backend = "mock"`
- `ReadOnly = $true`

Esto permite instalar primero la capa terminal sin depender de que `aider` o las claves del proveedor estén ya configuradas.

El backend real previsto es:

- `aider`

La activación práctica se realiza en `ai-shell/config/user.local.ps1`, por ejemplo:

```powershell
$Global:AiShell.Backend = "aider"
$env:AIDER_MODEL = "gpt-4o"
# o el modelo que corresponda en tu entorno
```

También pueden definirse ahí:

- `AIDER_EDITOR_MODEL`
- claves de proveedor (`OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`)
- ajustes como `AutoAcceptArchitect`

### 2.6 Instalación y carga en perfiles

El deploy se realiza con:

```powershell
.\install-ai-shell.ps1
```

Y puede forzarse la sobreescritura de plantillas versionadas con:

```powershell
.\install-ai-shell.ps1 -Force
```

El instalador:

- crea `ai-shell/` dentro del repositorio;
- instala scripts, configuración y prompts;
- crea `user.local.ps1` si no existe;
- instala `.aider.conf.yml` en la raíz del repo;
- actualiza el perfil canónico de PowerShell;
- añade bloques loader en perfiles de PowerShell 7 y Windows PowerShell;
- elimina bloques antiguos de funciones cuando procede;
- desbloquea los ficheros instalados.

Operativamente, el perfil canónico queda centralizado en:

```text
Documents\PowerShell\Profile.ps1
```

y los perfiles específicos de host cargan ese perfil canónico mediante un bloque loader.

---

## 3. Comandos y perfiles de trabajo en ai-shell

### 3.1 `ask`: consulta general rápida

Sirve para preguntas abiertas cuando no hace falta pasar ficheros concretos.

```powershell
ask "what does this function do?"
```

Usos típicos en PyxCybSim:

- dudas rápidas sobre una función o una idea de diseño;
- interpretación general de una parte del proyecto;
- ayuda breve de scripting;
- cuestiones operativas sobre el repositorio.

Notas prácticas:

- registra la consulta en `ai-shell/logs/ask-YYYYMMDD.log`;
- en el deploy actual no adjunta automáticamente un perfil especializado;
- es útil para preguntas breves, no para análisis estructurales largos.

### 3.2 `explain`: debugging de errores y logs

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
- comprobaciones más relevantes;
- corrección o mitigación sugerida.

Casos típicos en PyxCybSim:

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
- `overflow`;
- incompatibilidades de unidades o dimensiones visibles en trazas.

### 3.3 `ai-status`: diagnóstico del entorno

```powershell
ai-status
```

Muestra normalmente:

- versión y edición del shell;
- host actual;
- rutas de perfiles relevantes;
- backend activo;
- `RepoRoot`, `LogDir`, `PromptRoot` y `AiderConfig`;
- perfiles por defecto configurados;
- `AutoAcceptArchitect`;
- disponibilidad de `aider`;
- variables `AIDER_MODEL` y `AIDER_EDITOR_MODEL`;
- estado de las claves de proveedor.

Usos típicos:

- onboarding;
- comprobación de instalación tras el deploy;
- verificación rápida antes de depurar o editar;
- detección de si el backend real sigue en `mock`.

### 3.4 `ask-file`: análisis de un fichero concreto

Permite analizar el contenido completo de un fichero con una pregunta concreta.

Ejemplos:

```powershell
ask-file .\core\models_py\linmodels.py "Explain this module"
```

```powershell
ask-file .\core\scenarios
unners.py "Describe execution flow"
```

Usos típicos en PyxCybSim:

#### Modelos

```powershell
ask-file .\core\models_py\models\straubeLTI.py "Explain system structure and assumptions"
```

#### Simulación

```powershell
ask-file .\core\scenarios\engines\simulation_manager.py "Explain solver design"
```

#### Métricas

```powershell
ask-file .\core\metrics\moments.py "Explain MRT computation"
```

Limitación práctica:

- tamaño máximo aproximado de `~200 KB` por fichero;
- para ficheros más grandes conviene pasar fragmentos o usar un flujo más guiado.

### 3.5 `ask-last`: análisis del último comando

Ejemplo:

```powershell
pytest
ask-last
```

Analiza normalmente:

- el último comando del historial de PowerShell;
- `LASTEXITCODE`;
- el error más reciente accesible en la sesión.

Usos típicos:

- debugging rápido;
- análisis sin copiar manualmente el último error;
- revisión inmediata tras una ejecución fallida.

Ejemplo en PyxCybSim:

```powershell
python run_sim.py
ask-last
```

### 3.6 `ask-cmd`: generación de comandos de PowerShell

Ejemplo:

```powershell
ask-cmd "find all FMU files and list sizes"
```

Usos típicos en PyxCybSim:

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

### 3.7 `ai-plan`: planificación técnica y verificación acotada

`ai-plan` ejecuta un flujo de análisis con perfil explícito y soporte para contexto de ficheros.

Sintaxis conceptual:

```powershell
ai-plan "<prompt>" -Files <editable-files> -ReadFiles <read-only-files> -Profile <perfil>
```

Uso base:

```powershell
ai-plan "Trace the dose-event pipeline from events to dataset export."
```

Uso con ficheros explícitos:

```powershell
ai-plan   "Trace the verified path from regimen inputs to NONMEM export."   -ReadFiles .\core\scenarios\dose_events.py,.\core\scenarios\input_compiler.py,.\core\scenarios\datasets.py
```

Uso recomendado para verificación acotada:

```powershell
ai-plan   "Audit unit consistency across the visible pipeline."   -ReadFiles .\core\scenarios\dose_events.py,.\core\scenarios\input_compiler.py,.\core\scenarios\engines\simulation_manager.py,.\core\scenarios\datasets.py   -Profile verify
```

Cuándo usarlo:

- para reconstruir un pipeline antes de tocar código;
- para preparar una intervención multiarchivo;
- para hacer una auditoría bounded con el perfil `verify`;
- para planificar cambios sin entrar todavía en edición.

### 3.8 `ai-arch`: diseño arquitectónico y edición guiada

`ai-arch` está pensado para intervenciones más dirigidas, especialmente cuando el backend es `aider` y se quiere pasar un conjunto explícito de ficheros editables y de solo lectura.

Sintaxis conceptual:

```powershell
ai-arch "<prompt>" -Files <editable-files> -ReadFiles <read-only-files>
```

Ejemplo de diseño antes de cambio:

```powershell
ai-arch   "Design a minimal change to support an additional export field without breaking current dataset contracts."   -Files .\core\scenarios\datasets.py   -ReadFiles .\core\scenarios\dose_events.py,.	ests	est_pknca_units_resolution.py
```

Ejemplo con aceptación automática del modo arquitecto:

```powershell
ai-arch   "Design and implement the smallest safe fix for this bounded issue."   -Files .\core\scenarios\datasets.py   -ReadFiles .\core\scenarios\dose_events.py,.	ests	est_pknca_units_resolution.py   -AutoAcceptArchitect
```

Cuándo usarlo:

- cuando el cambio ya está acotado;
- cuando interesa preservar explícitamente la separación entre diseño e implementación;
- cuando el conjunto de ficheros editables puede indicarse con precisión.

### 3.9 Perfiles terminales: uso recomendado

En el estado actual del deploy, el patrón más útil es:

- `ask` para preguntas generales;
- `ai-plan -Profile plan` para análisis técnico sin edición;
- `ai-plan -Profile verify` para auditorías acotadas;
- `ai-arch -Profile architect` para diseño e implementación guiada;
- `refactor` como perfil disponible en el árbol de prompts para flujos de refactor controlado cuando se use un wrapper o invocación compatible.

Ejemplo de lectura acotada:

```powershell
ai-plan   "Explain the verified responsibilities of the visible modules."   -ReadFiles .\core\scenarios\dose_events.py,.\core\scenarios\input_compiler.py,.\core\scenarios\datasets.py   -Profile plan
```

Ejemplo de verificación:

```powershell
ai-plan   "Verify contracts and risks in the visible export path."   -ReadFiles .\core\scenarios\datasets.py,.\core\scenarios\dose_events.py   -Profile verify
```

---

## 4. Flujos de trabajo recomendados con ai-shell

### 4.1 Debugging de simulación

```powershell
python run_sim.py 2>&1 | explain
```

Alternativa:

```powershell
python run_sim.py
ask-last
```

### 4.2 Análisis rápido de un módulo

```powershell
ask-file .\core\models_py\linmodels.py "Explain assumptions and simulation interfaces"
```

### 4.3 Reconstrucción de pipeline antes de modificar

```powershell
ai-plan   "Reconstruct the pipeline inputs -> compilation -> simulation -> datasets for the attached files."   -ReadFiles .\core\scenarios\dose_events.py,.\core\scenarios\input_compiler.py,.\core\scenarios\engines\simulation_manager.py,.\core\scenarios\datasets.py
```

### 4.4 Verificación acotada de contratos

```powershell
ai-plan   "Audit unit handling and contract boundaries in the visible path."   -ReadFiles .\core\scenarios\dose_events.py,.\core\scenarios\input_compiler.py,.\core\scenarios\datasets.py   -Profile verify
```

### 4.5 Preparación de una edición controlada

```powershell
ai-arch   "Design the smallest safe change for the bounded issue and then implement it."   -Files .\core\scenarios\datasets.py   -ReadFiles .\core\scenarios\dose_events.py,.	ests	est_pknca_units_resolution.py
```

### 4.6 Operaciones sobre el repositorio

```powershell
ask-cmd "find all FMU files"
```

### 4.7 Buenas prácticas

#### Usar `.aiderignore`

Excluir, al menos, elementos pesados o poco útiles para el contexto conversacional:

```text
*.mat
*.fmu
*.h5
sim_output/
data/
```

#### Usar `-ReadFiles` y `-Files` con intención explícita

- `-ReadFiles` para fijar contexto no editable;
- `-Files` solo para el conjunto acotado de ficheros a intervenir;
- evitar pasar más contexto del necesario.

#### Usar pipes con `explain`

```powershell
command 2>&1 | explain
```

#### Mantener separación de responsabilidades

- Copilot para generación y ampliación de notebooks o código desde VS Code.
- ai-shell para ejecución, diagnóstico, planificación y cambios terminales acotados.

#### Evitar contexto excesivo

- no pasar ficheros muy grandes;
- formular preguntas concretas;
- aislar el log o fragmento relevante cuando sea posible;
- hacer primero verificación o planificación antes de abrir edición multiarchivo.

### 4.8 Ejemplo completo de sesión

```powershell
# 1. Verificar estado del entorno
ai-status

# 2. Ejecutar una simulación o un test
pytest 2>&1 | Tee-Object -FilePath out.log

# 3. Explicar el error
Get-Content .\out.log | explain

# 4. Reconstruir el pipeline implicado
ai-plan   "Trace the verified pipeline for the failing path."   -ReadFiles .\core\scenarios\dose_events.py,.\core\scenarios\input_compiler.py,.\core\scenarios\engines\simulation_manager.py,.\core\scenarios\datasets.py

# 5. Hacer una verificación bounded
ai-plan   "Audit verified risks and contracts in the visible files."   -ReadFiles .\core\scenarios\datasets.py,.\core\scenarios\dose_events.py   -Profile verify

# 6. Preparar cambio dirigido
ai-arch   "Design and implement the smallest safe fix for the bounded issue."   -Files .\core\scenarios\datasets.py   -ReadFiles .\core\scenarios\dose_events.py,.	ests	est_pknca_units_resolution.py
```

### 4.9 Integración de ai-shell en el proyecto

Ubicación esperada de scripts y configuración:

```text
ai-shell/bin/
ai-shell/config/
ai-shell/prompts/
ai-shell/logs/
```

Conclusión operativa:

`ai-shell` convierte la terminal en una capa inteligente de ejecución, análisis y planificación especialmente útil en:

- workflows científicos;
- simulación farmacocinética;
- modelos complejos;
- debugging técnico rápido;
- verificación acotada y diseño controlado de cambios.

Complementa bien el uso de:

- VS Code;
- GitHub Copilot;
- notebooks.

### 4.10 Evolución natural del enfoque

Con el alcance actual, la evolución natural de `ai-shell` dentro del proyecto ya no pasa solo por añadir aliases, sino por seguir consolidando:

- perfiles terminales más precisos;
- flujos con contexto explícito de lectura y edición;
- reutilización estable de prompts del proyecto;
- trazabilidad entre análisis, verificación y cambio aplicado.

---

## 5. GitHub Copilot en VS Code para PyxCybSim

Esta parte describe el uso de prompt files para GitHub Copilot en VS Code, orientados tanto a la construcción incremental de notebooks como a la creación de modelos en PyxCybSim.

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
- preservación de las fronteras arquitectónicas de PyxCybSim;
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

Create `PyxCybSim/models_py/models/my_pbpk.py`.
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

Create starter cells to prepare a PyxCybSim dataset suitable for later PKNCA use, with explicit assumptions and no unnecessary refactoring.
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
- `2026-04-11_pyxcybsim_fmu-tests_debug.md`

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

### 10.1 Para terminal, análisis y edición controlada

Usar `ai-shell` para:

- lanzar simulaciones y tests;
- inspeccionar logs y tracebacks;
- depurar errores;
- analizar el último comando;
- leer ficheros concretos;
- reconstruir pipelines antes de modificar;
- hacer verificaciones acotadas;
- preparar cambios dirigidos con contexto explícito.

Comandos más útiles en la práctica:

- `explain`
- `ask-last`
- `ask-file`
- `ai-status`
- `ai-plan`
- `ai-arch`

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
ask-file .\core\scenarios\runners.py "Describe execution flow"
ask-last
ask-cmd "find all FMU files"
ai-plan "Trace the pipeline" -ReadFiles .\core\scenarios\dose_events.py,.\core\scenarios\datasets.py
ai-plan "Audit verified risks" -ReadFiles .\core\scenarios\datasets.py -Profile verify
ai-arch "Design the smallest safe change" -Files .\core\scenarios\datasets.py -ReadFiles .\tests\test_pknca_units_resolution.py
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

Si cambian nombres de notebooks tutorial, nombres de prompt files, la organización de `ai-shell/prompts/`, la configuración de `.aider.conf.yml` o la estructura de carpetas del proyecto, conviene actualizar este documento a la vez que los archivos afectados para evitar deriva entre documentación y uso real.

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
- `2026-04-11_pyxcybsim_fmu-tests_debug.md`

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

---

## 10. Prompt pack de Copilot para módulos Python generales

Además de los prompts de notebooks y de modelos específicos, el paquete incluye tres prompts orientados al ciclo de vida de módulos Python reutilizables en PyxCybSim. Su objetivo es trabajar con Copilot desde VS Code y, más adelante, reutilizar el mismo material con Codex App o Codex CLI.

### 10.1 Nuevos prompt files

```text
.github/prompts/module-create-python.prompt.md
.github/prompts/module-review-python.prompt.md
.github/prompts/module-extend-python.prompt.md
```

Slash commands recomendados en VS Code:

- `/module-create-python`: crear un nuevo módulo Python con diseño previo, contrato explícito y tests mínimos.
- `/module-review-python`: revisar un módulo existente sin editar por defecto, separando defectos confirmados, riesgos y mejoras.
- `/module-extend-python`: ampliar un módulo existente con diff mínimo, preservando API, unidades y comportamiento previo.

### 10.2 Cuándo usar cada prompt

Usa `/module-create-python` cuando vayas a añadir una unidad reutilizable nueva, por ejemplo:

```text
/module-create-python
Create a new helper module under core/scenarios/ for validating regimen-level study inputs. Preserve the separation between study API and input compilation. Add minimal tests.
```

Usa `/module-review-python` cuando quieras auditar un fichero antes de tocarlo:

```text
/module-review-python
Review core/scenarios/datasets.py for unit handling and PKNCA export contracts. Do not edit yet. Identify confirmed issues and missing tests.
```

Usa `/module-extend-python` cuando el módulo ya existe y la petición es una ampliación concreta:

```text
/module-extend-python
Extend core/metrics/ltimetrics.py with a helper for selecting the terminal mode shared by Vz_no_flipflop_matrix and CLz_general_matrix. Preserve current public behavior and add regression tests.
```

### 10.3 Regla de composición

Para trabajo sobre módulos, evita mezclar demasiados prompts. La combinación habitual debe ser:

```text
/module-create-python | /module-review-python | /module-extend-python
[opcional: un prompt de modelo o de workflow si el contexto científico lo requiere]
[prompt concreto del usuario]
```

No combines simultáneamente un prompt de notebook y un prompt de módulo salvo que la tarea exija explícitamente migrar lógica desde un notebook hacia un módulo. En ese caso, el prompt de módulo debe gobernar la implementación reusable y el prompt de notebook debe limitarse al ejemplo o validación.

### 10.4 Contratos que estos prompts fuerzan

Los prompts de módulos fuerzan explícitamente:

- identificar la capa arquitectónica antes de editar;
- declarar responsabilidad y no-responsabilidades del módulo;
- preservar API pública, rutas de importación, unidades y comportamiento numérico;
- mantener la ruta lógica `inputs -> compilation -> simulation -> datasets -> metrics` cuando aplique;
- añadir o actualizar tests mínimos;
- cerrar la tarea con comandos exactos de validación.

### 10.5 Relación con los prompts de modelos

Los prompts `create-model-*` siguen siendo preferibles cuando el módulo nuevo es un modelo científico concreto en `core/models_py/models/`. Los prompts `module-*` son más generales y deben usarse para infraestructura, datasets, métricas, integración, utilidades, tests o revisiones transversales.

---

## 11. Uso de los prompts desde Codex App y Codex CLI

### 11.1 Ubicación recomendada

Mantén los prompts versionados en el mismo repositorio:

```text
PyxCybSim/.github/copilot-instructions.md
PyxCybSim/.github/prompts/*.prompt.md
```

Esta ubicación sigue siendo la más natural para GitHub Copilot en VS Code. Para Codex App y Codex CLI también es útil porque deja las instrucciones junto al código, versionadas y revisables.

### 11.2 Uso desde Codex App

En Codex App, abre o concede acceso al folder raíz del repositorio `PyxCybSim`. Para una tarea concreta, referencia el prompt file por ruta y pide que lo use como instrucción de trabajo. Ejemplo:

```text
Use .github/prompts/module-extend-python.prompt.md as the task prompt.
Task: extend core/scenarios/datasets.py to ...
Read also: .github/copilot-instructions.md
```

Si el flujo requiere una política global estable, añade explícitamente:

```text
Follow .github/copilot-instructions.md for project-wide constraints.
```

### 11.3 Uso desde Codex CLI

Desde la raíz del repositorio, puedes pasar el contenido del prompt como contexto de la petición. El patrón más robusto es mantener el prompt en `.github/prompts/` y componer la instrucción desde terminal. Ejemplo conceptual:

```powershell
$prompt = Get-Content .github/prompts/module-review-python.prompt.md -Raw
codex "$prompt`n`nReview core/metrics/ltimetrics.py. Do not edit. Return confirmed issues, risks, and validation commands."
```

Para una tarea de edición:

```powershell
$prompt = Get-Content .github/prompts/module-extend-python.prompt.md -Raw
codex "$prompt`n`nExtend core/metrics/ltimetrics.py with ... Preserve API and add tests."
```

La sintaxis exacta puede variar según la versión instalada de Codex CLI. La parte estable es conservar los prompts como ficheros versionados y pasarlos explícitamente como contexto al iniciar la tarea.

### 11.4 Recomendación práctica

- En VS Code, usa slash commands (`/module-create-python`, `/module-review-python`, `/module-extend-python`).
- En Codex App, referencia la ruta del prompt dentro del repo.
- En Codex CLI, concatena el contenido del prompt con la tarea concreta.
- Mantén `.github/prompts/` como fuente única versionada para no duplicar instrucciones entre herramientas.

---

## 12. Cierre de sesión para tareas sobre módulos

El prompt `session-close-general.prompt.md` se ha ampliado para registrar también notas específicas de tareas sobre módulos:

- ruta del módulo;
- capa arquitectónica;
- responsabilidad y no-responsabilidades;
- API añadida o preservada;
- dependencias inspeccionadas;
- contratos de unidades, dimensiones y comportamiento numérico;
- tests añadidos, pendientes o no ejecutados;
- comandos de validación.

Uso recomendado al terminar una sesión de módulo:

```text
/session-close-general
Close this session focusing on the Python module task. Include module path, layer, API contract, dependencies inspected, tests, validation commands, and the next minimal step.
```
