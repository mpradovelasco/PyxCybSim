# A-P0 — Hoja de ruta de modelado y simulación con el Asistente

**A1 LOCAL AGENTIC INTEGRATION — PASS / AUTHOR ACCEPTED.** El
23-11-2026 el autor confirmó el smoke manual del candidato
`PyxCybSim-1.2.0-a1-rc1`. El [cierre de A1 local](#a1--cierre-del-alcance-local)
delimita la aceptación y la nueva línea de integración autenticada.
Se mantienen la [aceptación de L7 y LLM Code-Readiness][l7],
la [publicación privada RC13][rc13], UX3 y el alcance aceptado de C3.
El objetivo de versión sigue siendo **1.3.0**. El producto aceptado sigue
siendo **1.2.0**. El [cierre de 1.3.0](#cierre-de-pyxcybsim-130)
consolida el alcance aprobado y las puertas vigentes.

**RDX3-RESULT-PROVENANCE-01 — WITHDRAWN BY AUTHOR / NOT REQUIRED · 30-11-2026.**
La decisión vigente está en el [registro de la obligación residual](../pyxcybsim_llm_v1_roadmap.md#rdx3-result-provenance-01--obligación-residual-de-productores).
Las referencias a su estado abierto en los recibos y handoffs históricos
describen el estado que existía en esas fases.

[l7]: ../validation/l7_rc13_code_readiness_decision.md
[rc13]: ../validation/l7_rc13_private_publication.md

## Reorientación autorizada de A1

La autoría supervisada de una fuente LINEAR demostró revisión, validación y
Apply controlado por el host. Convertir ese flujo en el camino obligatorio
limitaría las tareas que combinan lectura, edición, validación y revisión de
varios archivos. El modo de propuesta LINEAR sigue siendo una opción de
revisión explícita. Las investigaciones LPAC, Hyper-V y Windows Sandbox
permanecen como evidencia experimental. Las secciones posteriores conservan
las decisiones originales, sus estados y sus resultados históricos.

### Capas, permisos y recuperación

- **Codex app-server** mantiene el hilo, ejecuta el ciclo de agente oficial y
  publica eventos de mensajes, herramientas, permisos y estado. Un adaptador
  de `core/llm/` intercambia JSONL por stdio y correlaciona respuestas y eventos.
  La sesión se vincula al proyecto y al perfil autorizados. La implementación
  local separa el proceso, el protocolo y las decisiones de permisos.
- **Workbench** selecciona el proyecto y sus permisos, muestra progreso y
  resultados y aplica sus decisiones sobre contexto, editor y recuperación.
  Un área abierta para edición autoriza operaciones ordinarias de lectura,
  escritura, terminal, validación y consultas Git dentro de su alcance.
  Solo lectura sigue disponible. Se requiere autorización aparte para recursos
  externos, elevación, operaciones destructivas, red, instalación, credenciales,
  artefactos generados y publicación. El perfil no concede `danger-full-access`.
  Un sandbox de escritura puede permitir lecturas externas. La puesta en
  servicio exige verificar las reglas efectivas de lectura, escritura y red
  en Windows, incluida la autoridad del propio proceso app-server.
- **Contexto**. Codex descubre instrucciones del proyecto por su mecanismo
  oficial. Workbench añade las instrucciones versionadas del catálogo instalado
  y el contexto científico elegido por el usuario mediante los contratos
  existentes de preview y consentimiento. Los archivos de proyecto, resultados
  y respuestas remotas son datos. Los permisos de la sesión provienen del
  host. La elección entre MCP y otras superficies
  oficiales para herramientas tipadas se aplaza hasta A2.
- **Cambios y recuperación**. Registre el estado anterior y posterior de archivos
  regulares del alcance autorizado y el diff real, con límites explícitos
  de tamaño y ámbito. Excluya enlaces, junctions, metadatos Git, cachés,
  credenciales y rutas protegidas. Una creación, modificación y eliminación
  tienen recuperación propia. Un renombre se registra como eliminación y
  creación si el movimiento no puede acreditarse. Si hay un fallo parcial,
  la revisión muestra las modificaciones efectivas. Antes de recuperar,
  compruebe la revisión en disco y cualquier buffer abierto. Un conflicto
  conserva la revisión del usuario. La atomicidad es por archivo. Git puede
  aportar estado y diff en proyectos con repositorio. La recuperación funciona
  también sin Git y no crea commits. La recarga automática se limita a
  documentos limpios y usa los servicios de Workbench.
- **Autoridad científica**. Parser, IR, validación, lowering, ejecución y
  datasets conservan sus contratos actuales. Un exit code acredita el fin del
  proceso, y un resultado científico requiere la evidencia del validador o
  servicio correspondiente. Las instrucciones, la salida de procesos y la
  validez científica tienen registros independientes. Se preservan orden,
  unidades, observables, `K[dest, origin]`, solvers, eventos, rejillas y métricas.

### Matriz de preservación

| Contrato | Implementación y evidencia existente | Reutilización e integración | Riesgo y prueba |
| --- | --- | --- | --- |
| Assistant, perfiles LOCAL/CLOUD/HYBRID y rutas ajenas a Codex | `assistant_dock.py`, `llm_profile_service.py`, `core/llm/`, L7 RC13 | **REUSE UNCHANGED** fuera del nuevo modo. Codex es opcional. | Disponibilidad, perfiles y consultas sin Codex. `test_llm_profiles.py` y configuración de perfiles. |
| UX3 e historial | `assistant_sessions.py`, `assistant_history.py`, `assistant_transcript.py`, [UX3](../validation/l6_ux3_final.md) | **REUSE WITH ADAPTATION** del panel para estado/eventos de Codex. Conversaciones existentes conservan su formato. | Selección o retoma del hilo y cancelación sin perder borradores. `test_llm_history.py`, `test_llm_history_codec.py`. |
| Guías, preview y consentimiento | `core/llm/prompts.py`, proyección instalada y previews de Workbench | **REUSE UNCHANGED** para los flujos actuales. R1 mantiene deshabilitado el envío real. | Procedencia del prompt y contexto autorizado. `test_llm_prompts.py`, `test_workbench_llm_context_preview.py`, `test_workbench_llm_generation_consent.py`. |
| C3, Sources, RAG y PDF | [C3](c3_p0_procedencia_resultados.md), investigación y renderizado existentes | **REUSE UNCHANGED**, con selección explícita del contexto que se adjunta. | Evitar ampliación del ámbito de entrega. `test_llm_rag.py`, `test_llm_research_pdf.py`, `test_workbench_llm_research.py`. |
| Monitor, datasets, métricas, Help y procedencia del resultado | `scientific_result_context.py`, `monitor_capture_service.py`, servicios científicos y ayuda instalados | **REUSE UNCHANGED**. Herramientas tipadas y resultados científicos en A2/A3. | Conservación de identidad del resultado. `test_workbench_scientific_results.py`. |
| Editor, proyecto y cambios | `source_editor.py`, árbol y servicios de proyecto, `test_source_editor_lifecycle.py` | **REUSE WITH ADAPTATION** para recarga de documentos limpios, conflictos visibles y recuperación de cambios externos, con o sin Git. | Buffers sucios, recarga, alcance, cambios parciales y revisiones posteriores. |
| A1 supervisado y protocolo existente | `codex_replay.py`, `_codex_frames.py`, `a1_source_application.py`, tres suites A1 | **REUSE WITH ADAPTATION** del framing. **OPTIONAL** para revisión LINEAR y Apply. | Aislar el replay histórico del agente general. Mantener las pruebas A1 existentes. |
| Distribución D1/D2 | Evidencia y artefactos RC13 | **DEFERRED DELTA** antes de aceptación. Codex opcional y fijado durante desarrollo. | Licencias, ausencia de runtime, versión y estado de usuario. No recompilar RC13. |

### Capacidad de Codex 0.167.1 y puertas

Referencia fijada en [app-server v0.167.1][appserver] y esquema local v2 del
registro histórico. El transporte y las superficies de permisos se fijan
contra ese esquema. La aplicación conserva L7 si falta el ejecutable.

| Capacidad | Evidencia y objetivo |
| --- | --- |
| Inicio, initialize/initialized, JSONL, cierre | **SUPPORTED**. Diagnóstico real offline anterior en Windows Sandbox. R1 debe probar el adaptador con servidor determinista. |
| Hilos, instrucciones, estado y streaming | **PARTIAL**. Esquemas de thread/start, thread/resume, turn/start, turn/interrupt y eventos disponibles. Calificar mapeo y correlación en R1. El envío real queda bloqueado. |
| Herramientas generales y permisos | **PARTIAL**. `command/exec` ofrece políticas de sandbox y eventos. Las solicitudes de aprobación son mensajes del servidor y se correlacionan por su propia identidad. R1 prueba las rutas deterministas y, si hay aislamiento verificable, operaciones locales con el binario real. |
| Lecturas y escrituras externas, red, autenticación y ejecución productiva | **DEFERRED**. La existencia de parámetros o un saludo correcto no acredita el confinamiento ni la ejecución remota. Ningún login ni turno real se autoriza aquí. |
| Herramientas científicas tipadas, runtimes de terceros, instalados | **DEFERRED**. Desarrollar por fases y calificar cada runtime por separado. |

[appserver]: https://github.com/openai/codex/blob/rust-v0.167.1/codex-rs/app-server/README.md

### Fases vigentes y aceptación

| Fase | Entrega, dependencias y aceptación |
| --- | --- |
| A1 / R0 | Enmienda normativa, preservación y prompt R1 registrado. Validación de ciclo documental y diff. |
| A1 / R1 | Sesión y transporte oficial de propósito general, permisos, eventos, terminal y cambios reales con fixtures. Requiere superar pruebas de framing, ámbito, denegación, correlación, cancelación, salida y fallos. Cualquier operación real adicional se califica bajo los controles offline existentes. Turnos reales y habilitación productiva quedan pendientes. |
| A1 / R2 | Integración en el Assistant actual. Proyecto desechable con modelo y experimento, herramienta de validación, cambios y diff, buffers sucios, recuperación sin y con Git, progreso y cancelación. GUI offscreen y smoke nativo si procede. Requiere R1 validado y preservación de UX3/C3. |
| A1 / R3 | Perfil Windows productivo basado en permisos oficiales. Requiere comprobar operaciones ordinarias, protección explícita, identidad del servidor y de los comandos, red y limpieza. La calificación autenticada se autoriza aparte. |
| A2 | Autoría de modelos, experimentos y cuadernos. Herramientas tipadas sobre parsers, validación, binding y generación existentes. Depende de aceptación A1 y nueva autorización. Aceptación con artefactos múltiples y trazabilidad. |
| A3 | Ejecución nativa LTI, no lineal e híbrida, datasets/export, métricas PK/PD y LTI, resultados y estudios/población. Depende de contratos A2. Aceptación con resultados verificables y procedencia explícita. |
| A4 | R/PKNCA, Modelica/FMU, notebooks y runtimes opcionales. Calificación integrada, distribución/licencias y delta instalado. Depende de A3 y aprobación de los runtimes. |

El [cierre de A1 local](#a1--cierre-del-alcance-local) registra la revisión,
el candidato instalado y la aceptación. El confinamiento productivo del
servidor y la inferencia autenticada con proyectos privados pertenecen a
la nueva línea. El entorno del agente de desarrollo, el proceso Codex del
producto y los procesos científicos tienen controles y evidencias propios.

### Prompt ejecutable R1

**R0 — PASS (documental).** Base A1 `876fc8750621c652facd0cfd3f31f0785c7d6216`;
`main` y `origin/main` en `450725eabded9506ef96955c6386563901ec89ff`.
`conda run --no-capture-output -n om_env python tools/agent/run_monitored.py
--label a1_r0_doc --hard-timeout 90 -- python tools/agent/check_notes_lifecycle.py`
salió 0. Evidencia local en `notes/agent-runs/2026-11-22/a1_r0_doc_193747.log`.
`git diff --check` salió 0. El import editable se comprobó en
`notes/agent-runs/2026-11-22/a1_r0_import_193223.log` (0).

```text
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
MAX_PHASES_PER_RUN = 2
Ejecuta A1/R1 en codex/a1-supervised-linear. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y la sección
«Reorientación autorizada de A1» de doc/design/assistant_agentic_roadmap_p0.md.
Usa om_env en el worktree vigente. Conserva main y los resultados históricos.
Antes de editar, inspecciona core/llm/codex_replay.py, core/llm/_codex_frames.py,
tools/agent/_a1_codex_stdio.py, gui/pyxcybsim_workbench/services/a1_source_application.py,
las pruebas A1 y el esquema app-server v2 de Codex 0.167.1 registrado.
Implementa stdio oficial reutilizable, ciclo de sesión/hilo, correlación de
respuestas/eventos, cancelación, decisiones de permisos y herramienta de
terminal de ámbito explícito. Prueba instrucciones y eventos con fixtures
deterministas, y registra cambios efectivos en un workspace desechable.
Edita core/llm/_codex*.py, core/llm/codex_agent.py, los helpers Codex existentes
bajo tools/agent cuando sea necesario, la nueva suite tests/test_codex_agent.py
y este roadmap. Inspecciona los servicios Workbench sin modificar su interfaz
en R1. Mantén independientes las rutas LINEAR y QUESTION, el catálogo,
los artefactos derivados y las capas científicas.
Valida con conda run --no-capture-output -n om_env python tools/agent/run_tests.py
--scope sandbox --paths tests/test_codex_agent.py tests/test_a1_codex_offline_transport.py
tests/test_a1_source_authoring.py tests/gui/test_workbench_a1_source_authoring.py.
Ejecuta el check_notes_lifecycle.py mediante run_monitored.py y git diff --check.
No inicies sesión, envíes turnos reales, instales, publiques ni flexibilices
permisos de producción. Efectúa pruebas reales locales solo con un límite
offline verificable y separa su evidencia de los fixtures.
Registra comandos, salidas y límites, escribe el prompt ejecutable de R2,
relee el roadmap y continúa tras superar la puerta R1. Usa commits locales.
Detente si falla una frontera, una validación requerida o se necesita
autorización nueva. No inicies A2.
```

### Resultado R1 y prompt ejecutable R2

**R1 — PASS con servidor determinista.** `CodexSession` usa el transporte JSONL
compartido con las sondas anteriores. Verifica el home en el saludo, fija el
directorio de hilo, correlaciona eventos de hilo, turno y proceso, y publica
las peticiones de aprobación. La decisión de esta entrega offline es denegar.
`command/exec` recibe argv, ámbito, red desactivada, límite de salida y plazo.
La autoridad efectiva depende del proceso anfitrión y del sandbox real.
El inicio de turnos solo se habilita en fixtures. `WorkspaceReview` captura
cambios de contenido en los archivos expresamente incluidos en una sesión,
con límites de 128 rutas, 1 MiB por archivo y 8 MiB por snapshot.

El comando de pytest registrado para R1 salió 0 con **91 pruebas**.
Evidencia en `notes/agent-runs/2026-11-22/pytest_sandbox_tests_test_codex_agent.py_tests_test_a1_codex_offline_transport.py_tests_test_a1_source_authori_194627.log`.
Los intentos de las 19:42:20, 19:43:08 y 19:43:38 quedan conservados
(selección sin marcador R1, discrepancia de timestamps en Windows y fixture
de cancelación de dos lecturas, respectivamente).

Codex 0.167.1 en Windows Sandbox sin interfaz activa ni rutas por defecto.
Se verificaron el saludo y `thread/start`. El intento inicial registró que
`runtimeWorkspaceRoots` requiere API experimental y se corrigió para usar
el alcance ordinario de `cwd`. El hilo recién creado recibió un error al
intentar `thread/resume` sin turno. El caso con conversación persistida sigue
pendiente. Evidencia nativa conservada en `a1_r1_wsb_real_194430.log`,
`a1_r1_wsb_real_02_194542.log` y `a1_r1_wsb_real_03_194633.log` bajo
`notes/agent-runs/2026-11-22/` (salida 1 cada uno). El intento
`a1_r1_wsb_real_04_194739.log` salió 0 como diagnóstico. Confirmó el
rechazo de reanudación porque el hilo aún carecía de rollout, el bloqueo
anterior al envío de `turn/start`, la denegación nativa de proceso hijo
(Windows 367) en `command/exec` y el cierre del proceso y perfil.
La prueba de terminal de R1 se califica mediante fixtures. La denegación
experimental se conserva. Calificación productiva y auth pendientes.
El ciclo documental salió 0 (`a1_r1_doc_194803.log`), igual que `git diff --check`.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1
Ejecuta A1/R2 en codex/a1-supervised-linear. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y la sección
«Reorientación autorizada de A1» de doc/design/assistant_agentic_roadmap_p0.md.
Usa om_env en el worktree vigente. Conserva main y los resultados históricos.
Inspecciona core/llm/codex_agent.py, core/llm/_codex_workspace.py, el Assistant
L7 en widgets/llm_assist.py, el editor y la integración LINEAR opcional.
Integra el agente de workspace con la superficie Assistant existente mediante
un trabajo cancelable, progreso y revisión de los cambios. Califica con un
proyecto desechable y un servidor determinista. Integra el editor y el árbol
con sus servicios, diffs reales y recuperación guardada por revisión. Añade
pruebas de conflictos, fallo parcial y trabajo con y sin Git. El runtime
requiere una vinculación explícita del host. Mantén cerrada la ejecución
productiva y distingue evidencia GUI offscreen de interactiva.
Edita la integración del Assistant y su servicio de cambios dentro de
gui/pyxcybsim_workbench, core/llm/_codex_workspace.py si hace falta,
tests GUI/boletín de validación y este roadmap. Preserva L7 y los motores,
validadores, prompts instalados y la autoría LINEAR.
Valida las suites R1, A1, profiles, history, context preview, generation
consent, Sources/RAG/PDF y resultados cuando sean pertinentes usando
conda run --no-capture-output -n om_env python tools/agent/run_tests.py
--scope sandbox --paths <rutas>. Valida el ciclo documental y git diff --check.
Registra los comandos y evidencias. Usa un commit local y escribe el
próximo prompt ejecutable. No autentiques, envíes prompts reales, instales,
publiques ni inicies A2. El stop_after_each_phase cierra el tercer incremento
autorizado por el autor tras R0 y R1.
```

### Resultado R2 y siguiente puerta de A1

**R2 — PASS con servidor determinista, Qt offscreen y plugin Windows.**
El Assistant ofrece la página de workspace cuando el host aporta una
vinculación explícita a un proyecto y una sesión. Reutiliza el borrador,
catálogo de guías, árbol, recarga de editores limpios y Audit. Conserva el hilo
activo durante la sesión, presenta actividad, archivos y diffs y registra
cambios parciales tras cancelación o fallo. La interfaz distingue la
validación real de las declaraciones en el fixture de los eventos simulados
del agente. El escenario creó un experimento y modificó un modelo LINEAR
en un proyecto desechable, ejecutó los validadores declarativos existentes y
comprobó recuperación, preservación de buffers sucios y conflictos.

La recuperación se acota a las rutas expresamente incluidas y al contenido de
una revisión en memoria. La interfaz permite deshacer cada archivo o descartar
la revisión antes de continuar en el mismo hilo. Se probaron creación,
edición y renombre como par eliminación/creación, además de detección de
una revisión posterior. El servicio reutiliza handles, DACL vigente cuando
hay fichero, directorios fijados y publicación exclusiva en volumen Windows.
El archivo recreado usa los permisos del directorio. Git aporta estado en el
fixture con repositorio y el Undo opera sobre archivos sin crear commits.
La integración permanece optativa y la aplicación de producción carece de
una vinculación con un runtime real. La conversación propia de este modo
vive en la sesión y la integración con el historial persistente queda pendiente.

**Codex 0.167.1 real offline — PARTIAL.** Comparador desechable separado del
perfil experimental de un solo proceso. Windows Sandbox comprobó cero
adaptadores activos, interfaces no-loopback y rutas por defecto, con
`windows.sandbox="unelevated"` para el comando. El servidor respondió a
`initialize`, `thread/start` y `command/exec` en búfer, y se cerró con
código 0. Windows rechazó streaming de `command/exec` y cap personalizado.
El adaptador usa el modo en búfer y un plazo en Windows. La prueba en un
proyecto sintético bajo el perfil del invitado permitió escritura interior
(0) y denegó la escritura en un señuelo vecino (1, acceso denegado).
Una prueba posterior **leyó el señuelo fuera del proyecto (0)**. El perfil
por defecto **no califica para producción**. Su propiedad de escritura
acotada no implica confinamiento de lectura. El candidato de producción
requiere calificar además rutas protegidas, autoridad del servidor,
procesos hijos, credenciales y red. El ensayo no usó una cuenta ni un turno
real. La reanudación de una conversación persistida queda pendiente.
La [reconciliación R3](#a1r3--perfil-windows-productivo) identifica esa
lectura como comportamiento previsto de la política clásica.

Las trazas están bajo `notes/agent-runs/2026-11-22/`. En esta sección,
`P` expande a `conda run --no-capture-output -n om_env python tools/agent/`
(seguido del nombre del script sin espacio después de la barra).

| Evidencia | Comando y salida |
| --- | --- |
| Prueba R2 reducida | `P run_tests.py --scope sandbox --paths tests/gui/test_workbench_workspace_agent.py tests/test_codex_agent.py`. 15 pruebas, 0, log `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_tests_test_codex_agent.py_195550.log`. Intentos anteriores `195354`, `195416`, `195432` con el mismo listado y salida 1. Se corrigieron importación del validador y raíz de experimentos del fixture. |
| Regresión L7/UX3/C3 y A1, Qt offscreen | `P run_tests.py --scope sandbox --paths tests/gui/test_workbench_workspace_agent.py tests/test_codex_agent.py tests/test_a1_codex_offline_transport.py tests/test_a1_source_authoring.py tests/gui/test_workbench_a1_source_authoring.py tests/gui/test_source_editor_lifecycle.py tests/test_llm_profiles.py tests/test_llm_history.py tests/test_llm_history_codec.py tests/test_llm_prompts.py tests/gui/test_workbench_llm_context_preview.py tests/gui/test_workbench_llm_generation_consent.py tests/test_llm_rag.py tests/test_llm_research_pdf.py tests/gui/test_workbench_llm_research.py tests/gui/test_workbench_scientific_results.py tests/test_model_spec_parser_linear.py tests/test_model_spec_validator_contract.py tests/test_experiment_spec_parser.py tests/test_experiment_spec_validator.py`. 577 pruebas, 0, log `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_tests_test_codex_agent.py_tests_test_a1_codex_offli_195818.log`. |
| Smoke GUI nativo automatizado | Con `PYXCYBSIM_A1_NATIVE_GUI=1`, `P run_tests.py --scope sandbox --paths tests/gui/test_workbench_workspace_agent.py`. 5 pruebas, 0, Qt `windows`, log `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_200014.log`. |
| Suite focal de cierre | `P run_tests.py --scope sandbox --paths tests/gui/test_workbench_workspace_agent.py tests/test_codex_agent.py tests/test_a1_codex_offline_transport.py`. 63 pruebas, 0, log `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_tests_test_codex_agent.py_tests_test_a1_codex_offli_200244.log`. |
| Ciclo documental y recursos instalados | `P run_monitored.py --label a1_r2_doc --hard-timeout 90 -- python tools/agent/check_notes_lifecycle.py`, 0, `a1_r2_doc_200153.log`. `P run_monitored.py --label a1_r2_projection --hard-timeout 90 -- python tools/agent/manage_prompt_projection.py --check`, 0, `a1_r2_projection_200153.log`. `git diff --check`, 0. |
| Codex real offline | Staging y ejecución mediante `run_monitored.py`. Véanse comandos completos, argumentos y huellas en logs `a1_r1_wsb_stage*.log` (salida 0) y `a1_r1_wsb_real*.log`. `05_194845` y `06_195146` caracterizaron limitaciones de Windows (0 como diagnóstico); `07_195253` comprobó terminal en búfer (0); `08_195507` detectó que la escritura dentro del workspace de la cápsula fallaba (1); `09_195655` comprobó escritura interior y denegación exterior en el proyecto sintético (0); `10_195858` detectó lectura exterior efectiva (1). |
| Distribución | Delta estático. Los módulos Python siguen el packaging existente. El ejecutable, su disposición, licencias, estado de cuenta y política Windows requieren calificación D1/D2 posterior. |

El inventario final observó cero procesos Windows Sandbox. El control local
rechazó la limpieza recursiva de diez copias de staging. Los directorios
ignorados `a1-r1-wsb-payload*`, los scripts de sonda y los recibos quedan
en el directorio local de evidencia.

**A1 — IN PROGRESS / PARTIALLY QUALIFIED.** El resultado de lectura termina
la ruta real del comparador y excluye la habilitación productiva. Quedan
la calificación de un perfil efectivo en Windows, primer turno autenticado
autorizado, revisión independiente y delta instalado D1/D2.

#### Próximo prompt ejecutable propuesto

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1
Ejecuta A1/R3 (perfil Windows de producción) en codex/a1-supervised-linear,
cuando el autor autorice este incremento. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y «Resultado R2
y siguiente puerta de A1» de doc/design/assistant_agentic_roadmap_p0.md.
Con om_env y Codex 0.167.1 fijado, inspecciona core/llm/codex_agent.py,
core/llm/_codex_workspace.py, el servicio de recuperación del Workbench,
el esquema v2 local y las trazas a1_r1_wsb_real_09 y 10. Propón y califica
offline permisos oficiales que mantengan escritura y herramientas útiles
dentro de un proyecto desechable y denieguen lectura y escritura de
señuelos externos, credenciales y rutas protegidas. Verifica también el
proceso app-server, sus hijos, los límites y el cierre. Mantén desactivada
la ejecución de producción hasta validar las fronteras y la procedencia.
Usa pruebas y harnesses controlados bajo tools/agent/, modifica solo el
adaptador, la política, sus pruebas y el roadmap cuando lo exija la evidencia.
Ejecuta la suite R2 reducida y la sonda offline con run_monitored.py.
Registra códigos, logs, Git y el prompt de la siguiente puerta. Detén el
ensayo si la política permite acceso fuera de alcance. Sin autenticación,
proveedores, instalación, modificación de main, publicación ni A2.
Si la frontera se valida, solicita autorización separada para un solo
turno autenticado con datos sintéticos y revisión de las acciones.
```

### A1/R3 — Perfil Windows productivo

**R3 — PERFIL MXC CALIFICADO OFFLINE EN WINDOWS SANDBOX.** A1 sigue
**IN PROGRESS**. Quedan la calificación del piloto autenticado, el delta
instalado D1/D2 y la aceptación del autor.

**Reconciliación.** La sonda de R2 envió `command/exec` con `sandboxPolicy`
`workspaceWrite`, `networkAccess: false`, raíz de escritura del proyecto
y exclusión de directorios temporales. Lanzó `cmd.exe /d /c type` bajo
`windows.sandbox="unelevated"`. La lectura del archivo vecino fue una
operación del comando. La implementación clásica usa un token restringido
derivado de la cuenta que ejecuta Codex. En esa política, NTFS conserva las
lecturas ordinarias de la cuenta y el sandbox acota las escrituras. El
archivo de R2 tenía permisos ordinarios y la política carecía de una regla
de lectura específica para él. La lectura fue el resultado esperado.
El comparador R3 confirmó la identidad `WDAGUtilityAccount` del comando.
En el fixture nuevo, NTFS denegó la lectura. Esa observación queda
separada de la capacidad de expresar denegaciones de lectura en el perfil.
[Código y comportamiento fijados](https://github.com/openai/codex/blob/rust-v0.167.1/codex-rs/core/README.md#windows).

**Selección.** Candidato explícito `windows.sandbox="mxc"` con perfil
nombrado `pyxcybsim-development` sobre `:workspace`. El app-server
confirmó `windowsSandbox/readiness=ready` y el hilo devolvió
`activePermissionProfile.id=pyxcybsim-development`. El candidato
mantiene lecturas ordinarias, escritura del proyecto, herramientas y
metadatos Git de solo lectura. Añade denegaciones exactas al home privado
del servidor y rutas sensibles. En la sonda se probaron un `.env` en el
workspace y un archivo protegido externo. La red de herramientas está
deshabilitada. Las reglas para rutas sensibles se derivarán de lugares
explícitos del usuario y del producto, incluidos almacenes de claves
y tokens. El modo opcional `pyxcybsim-confidential` añade denegación por
defecto con raíces de runtime y proyecto explícitas. Su compatibilidad
varía según las herramientas y dependencias que necesite cada proyecto.
[MXC de 0.167.1](https://github.com/openai/codex/blob/rust-v0.167.1/codex-rs/mxc-sandbox/README.md).

El fallback documentado `elevated` utiliza cuentas de sandbox y requiere
provisionamiento administrativo. En el invitado limpio devolvió
`updateRequired`; su ejecución y política quedan pendientes de una
calificación propia. La selección de MXC se verifica en cada instalación.
`unelevated` queda como comparador diagnóstico porque su política de
lectura y red difiere del candidato. Un error de MXC cierra el modo
agente hasta verificar otro backend que cumpla el perfil.
[Guía de sandbox de Windows](https://learn.chatgpt.com/docs/windows/windows-sandbox).

| Componente | Frontera y evidencia |
| --- | --- |
| App-server | Lanzamiento de diagnóstico con un home nuevo, entorno por lista permitida y ámbito explícito. En Windows Sandbox el servidor heredó el token del invitado administrador y pudo leer el señuelo por `fs/readFile`. El cliente de producción conserva su canal stdio privado y su lista de métodos, que excluye RPC arbitrario de archivos o configuración. La calificación del piloto exige una identidad ordinaria para el servidor, estado de cuenta propio y verificación de la configuración efectiva. |
| Comandos y descendientes | La sonda observó `WDAGUtilityAccount` sin rol administrador bajo MXC. Pasaron lectura y escritura del workspace, PowerShell, Python/unittest y Git de inspección. Se denegaron escritura por `..`, escritura en instalación sintética y lectura o escritura mediante junction y symlink a un recurso protegido. El hijo heredó la denegación. El plazo y la cancelación eliminaron padre y descendiente. |
| Workbench | El host fija el proyecto y permisos. Sus servicios conservan buffers, archivos de revisión, diff y Undo limitado. El piloto mantiene `approval_policy="never"` para ampliaciones. Las solicitudes de aprobación y su denegación tienen prueba determinista de R1. Para una prueba posterior con `on-request`, una decisión positiva precisa autorización explícita de la operación y nunca una autorización de sesión. Las operaciones ordinarias dentro del ámbito de escritura pueden incluir eliminaciones. Las operaciones destructivas que exijan revisión individual requieren un alcance de solo lectura o una acción del host con autorización propia. |
| Runtimes científicos | Heredan el ámbito del proceso que los lance. R3 probó ejecución de una prueba sintética del proyecto. La habilitación de cada runtime, sus datos, cachés o salidas requiere calificación posterior. Las capas numéricas de PyxCybSim se conservan. |
| Red y credenciales | Bajo MXC se denegó la conexión a los listeners locales sintéticos IPv4 e IPv6 con 10013 y control positivo. Windows Sandbox tenía cero adaptadores activos, interfaces conectadas no-loopback o rutas por defecto. El entorno de herramientas excluyó el home del broker y la variable señuelo. Las conexiones del servidor tienen frontera separada. La futura prueba autenticada debe definir egreso del servidor hacia el proveedor y conservar la red de herramientas deshabilitada. |

Los límites de MXC incluyen permisos por nombre para hardlinks y la
resolución de globs al inicio de cada comando. El candidato usa rutas
exactas para el estado de cuenta y recursos críticos. La admisión
productiva debe comprobar alias y mantener ese estado fuera del proyecto
y de volúmenes compartidos cuando corresponda. Las pruebas cubren los
recursos sintéticos seleccionados, no todos los secretos de una cuenta ni
todos los métodos del servidor. La configuración del proyecto se trató
como no confiable y el ajuste señuelo del proyecto no se incorporó.

#### Evidencia R3

Base `2664b7c314343cee3134b1ac6b5c9efda8ff95bb`, `om_env` editable
verificado en `a1_r3_import_201636.log` (0). Host 26300.9974. Invitado
Windows Sandbox 26100.9974. Codex `0.167.1`, SHA-256
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`.
Esquema v2 SHA-256
`b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d`.

El adaptador `core/llm/codex_agent.py` acepta una selección MXC explícita
del host. Comprueba modo, perfil, política de aprobación y readiness.
Verifica el perfil activo del hilo y transmite comandos con
`permissionProfile`; conserva el formato clásico en las sesiones
legadas. Se probó streaming de un comando con el binario real. La
configuración completa y los paths autorizados siguen siendo autoridad
del lanzador del host. El comportamiento de Git se ensayó con
`safe.directory` por invocación, limitado al repositorio sintético
creado por la sonda.

Se añadió `tools/agent/a1_windows_profile_probe.py` para el ensayo
reproducible en Windows Sandbox y `tests/test_a1_windows_profile_probe.py`
para el perfil y el filtro RPC. El staging reutiliza solo el intérprete
de la sonda anterior, el binario fijado, el esquema verificado, utilidades
locales y el script. El payload se monta de solo lectura. Los recibos y
comandos completos están bajo `notes/agent-runs/2026-11-22/`.

| Validación | Comando y recibo |
| --- | --- |
| Sonda real principal | `P run_monitored.py --label a1_r3_mxc_wsb_08 --hard-timeout 140 -- powershell.exe -NoLogo -NoProfile -NonInteractive -File D/a1-sandbox-witness.ps1 -Output D/a1-r3-wsb-08 -Workload codex_compare -Payload D/a1-r3-profile-payload`. Salida 0, `a1_r3_mxc_wsb_08_203217.log`, matriz MXC, identidad del comparador y streaming con el adaptador. La pasada 07 salió 0 con los mismos controles MXC, `a1_r3_mxc_wsb_07_203018.log`. `D` es `notes/agent-runs/2026-11-22`. |
| Trazas intermedias | `a1_r3_mxc_wsb_201654.log` (1, plazo de `thread/start` en la primera secuencia). `a1_r3_mxc_wsb_02_201813.log` (1, fallos de quoting, propietario de Git y codec en el fixture). `a1_r3_mxc_wsb_03_202008.log` (0, matriz MXC, timeout y cancelación). `a1_r3_mxc_wsb_04_202254.log` (2, comparador legacy usó una API PowerShell bloqueada por Constrained Language). `a1_r3_mxc_wsb_05_202437.log` (2, el comparador legacy recibió acceso denegado con el perfil de diagnóstico). `a1_r3_mxc_wsb_06_202735.log` (0, matriz MXC con servidor y proveedor ficticio local). El comparador legacy y el fallback se informan como diagnósticos separados del candidato MXC. |
| Regresiones | `P run_tests.py --scope sandbox --paths tests/test_a1_windows_profile_probe.py tests/test_codex_agent.py tests/test_a1_codex_offline_transport.py tests/test_a1_source_authoring.py tests/gui/test_workbench_a1_source_authoring.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_llm_context_preview.py tests/gui/test_workbench_llm_generation_consent.py tests/gui/test_workbench_scientific_results.py`. 133 pruebas, 0, `pytest_sandbox_tests_test_a1_windows_profile_probe.py_tests_test_codex_agent.py_tests_test_a1_codex_offline_tr_203018.log`. |
| Recursos y documentación | `P run_monitored.py --label a1_r3_projection --hard-timeout 90 -- python tools/agent/manage_prompt_projection.py --check`, 0, `a1_r3_projection_202735.log`. `P run_monitored.py --label a1_r3_doc --hard-timeout 90 -- python tools/agent/check_notes_lifecycle.py`, 0, `a1_r3_doc_203036.log`. `git diff --check`, 0. |

#### Próximo prompt propuesto — un turno autenticado sintético

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1
Tras autorización explícita del autor, ejecuta una calificación A1
de un máximo de un turno autenticado en un proyecto sintético desechable.
Lee AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y la sección A1/R3
de doc/design/assistant_agentic_roadmap_p0.md. Usa el worktree A1, om_env,
Codex 0.167.1 fijado y el perfil MXC seleccionado. Verifica readiness,
identidad sin elevación y home de cuenta separado. Define y verifica el
egreso permitido exclusivamente para el canal oficial que use el proveedor.
Mantén deshabilitada la red de comandos y la ampliación automática de
permisos. La autorización de cuenta corresponde al autor en el flujo
oficial. Excluye credenciales y datos reales de envíos, herramientas y logs.
Payload: inspecciona el proyecto sintético, modifica una fuente de prueba
en el workspace, ejecuta su prueba local y presenta los cambios y Git status.
Examina cualquier solicitud de permisos y conserva su rechazo fuera del
ámbito aprobado. Recopila eventos correlacionados, diff, revisión, Undo y
limpieza; termina la sesión tras el turno. Detén la prueba si la frontera
falla. No habilites el agente por defecto, publiques, cambies main ni inicies
otros turnos o A2. El delta instalado y la aceptación son puertas distintas.
```

### A1/R4–R6 — Ejecución autorizada y puertas

Modo `auto_continue_until_blocked`, máximo tres incrementos. R4 exige un
turno real con datos sintéticos y efectos verificables. R5 exige R4 aprobado
para avanzar como fase. Se permiten correcciones de sesión y validaciones
independientes mientras la puerta siga bloqueada. R6 exige R5 aprobado
para calificar un candidato instalado. La revisión independiente y el
inventario de empaquetado pueden prepararse por separado.

- **R4**. Verificar primero entorno desechable y alcance de red del servidor,
  identidad sin elevación, sin mapeos escribibles del host, MXC, home nuevo y
  ausencia de credenciales heredadas. Solo entonces comprobar cuenta mediante
  el RPC oficial, obtener autorización interactiva si hace falta y consumir
  un turno por invitado y por autorización expresa. Revisar efectos y Undo
  con el host. La excepción de red del piloto se documenta a continuación.
- **R5**. Reutilizar el Assistant actual, con el servidor como autoridad de la
  conversación. Vincular referencia de hilo al proyecto, perfil e identidad
  activa. Probar desconexión, reapertura, cambio de contexto, fallo y
  cancelación, con una política explícita de retención. La reanudación de
  hilos persistidos exige comprobación real offline y la evidencia R4 para
  cualquier afirmación autenticada.
- **R6**. Revisar contratos técnicos, de seguridad, científicos y UX con un
  contexto independiente. Calificar un candidato D1/D2 separado por el
  flujo canónico y verificar ausencia, identidad y diagnóstico de Codex
  opcional. Conservar RC13 y los límites de autorización. Declarar resultado
  técnico separado de la aceptación del autor.

#### R4 — Excepción del piloto y evidencia

**Primer intento de R4 — PARTIAL.** La cuenta ChatGPT se autorizó por código de dispositivo.
El RPC devolvió plan `prolite` y el hilo seleccionó `gpt-6.2-sol`. Se
consumió exactamente un `turn/start` sintético y el estado terminal fue
`completed`. El recibo contiene mensajes de usuario y agente, sin
eventos de ejecución de comandos ni cambios de archivo. El estado de
Git seguía mostrando solo los tres archivos iniciales en el índice. La
sonda registró `turn_or_review_incomplete`. Sin cambios de disco ni
prueba ejecutada por el agente, el Undo real y la puerta de R4 siguen
pendientes. La captura filtró el texto de los mensajes, por lo que no
permite determinar por qué el agente no pidió herramientas.

El autor autorizó un turno de datos sintéticos en Windows Sandbox con
red para Codex, manteniendo MXC sin red para herramientas y sin carpetas
compartidas. Para este piloto el invitado usa la red de Windows Sandbox
sin garantía de egreso exclusivo del servidor. El alcance de producción
y la prohibición de datos reales se conservan. El control se apoya en la
separación del invitado y en la política de herramientas, no en un filtro
de dominios del servidor.

El entorno desechable usa un usuario local estándar creado en el invitado.
El launcher admitió únicamente un paquete de runtimes fijados, schema y
código de la sonda, mediante transferencia TCP local al invitado verificado
y SHA-256 al recibir. Windows Sandbox se inició sin mapeos de carpetas ni
redirección de clipboard. El home de Codex se creó en el invitado y la prueba
`account/read` con `refreshToken=false` comprobó ausencia de cuenta. La sonda
verificó MXC, identidad sin elevación, acceso denegado al señuelo protegido y
denegación TCP de herramienta con error 10013 ante un control positivo.

La sonda `tools/agent/a1_authenticated_pilot.py` usa Codex-managed
`account/login/start` con `chatgptDeviceCode`, espera el evento correlacionado
y comprueba la cuenta antes del turno. La interfaz de entrega es un cuadro
local del host que muestra el código de usuario únicamente en memoria. El
recibo conserva la etapa, sin códigos, tokens, correo ni el payload OAuth.
El presupuesto se consume en disco antes de `turn/start`, incluso si se pierde
la respuesta. Mantiene `pyxcybsim-development` en el propio turno. El proyecto
contiene solo un módulo, una prueba y un README sintéticos con Git local.
El adaptador normal de producto sigue sin despachar inferencia.

El registro de paquete y control positivo quedó en
`a1_r4_transfer_210737.log` y `a1_r4_transfer_control_03_210501.log` (0).
La entrega inicial por consola no quedó accesible. El receptor de código y
recibos se ejecutó con `P run_monitored.py --label a1_r4_authenticated_pilot
--hard-timeout 610 -- python notes/agent-runs/2026-11-22/a1-r4-device-receiver.py
notes/agent-runs/2026-11-22 172.24.32.1 172.24.41.18`, log
`a1_r4_authenticated_pilot_211414.log`. El flujo de producto **Sign in with
ChatGPT** requiere la ruta oficial de registro, consentimiento y elegibilidad
que corresponda al tipo de aplicación; el piloto usa la identidad oficial
de Codex gestionada por su app-server. [Codex Auth](https://learn.chatgpt.com/docs/auth)
· [Integración de uso del plan](https://developers.openai.com/siwc/token-sharing-open-source).

El receptor de recibos salió 0, que acredita el cierre del canal y no el
éxito de la tarea. El app-server salió 0; el marcador del único turno
existía y el marcador `pilot-complete` estaba ausente. `wsb.exe stop`
salió 0 y `wsb.exe list --raw` confirmó el inventario vacío. El invitado
desechable contenía el estado de autenticación. La ejecución no hizo otro
turno ni activó una configuración de producto.

**R4 — PASS para el piloto autenticado sintético.** El primer turno adicional
también devolvió texto sin efectos pese a comprobar PowerShell, Git y el fallo
esperado del test antes de autenticar (`a1_r4_retry_pilot_212719.log`, salida 2).
Las sondas locales siguientes distinguieron herramientas de Responses y el
catálogo `additional_tools` de Responses Lite. Con el binario real, proveedor
simulado en loopback y el runtime oficial completo, `functions.exec` invocó
PowerShell y devolvió el marcador esperado. El comparador que cambió solo una
variable de ruta mantuvo el helper adyacente, por lo que no aisló su ausencia.
Se conservan los intentos de diagnóstico y errores del fixture.

El paquete de piloto anterior omitía `codex-code-mode-host.exe`. Se
verificó Authenticode del auxiliar de la instalación 0.167.1 de WinGet
y SHA-256 `04d0d08f2001b8a2cb6f08a3872fc51d15373303817972f35e21177dbed44d08`
en host e invitado. El nuevo paquete de prueba usa ese componente oficial,
habilita Code Mode en la configuración desechable y verifica el entorno
local, el modelo ofrecido por `model/list` y la política MXC antes de
consumir el presupuesto. El conjunto de cambios resolvió el síntoma en
la siguiente ejecución. La contribución individual de cada cambio al
fallo inicial quedó sin aislar.

Con la renovada autorización del autor se realizó un turno real adicional
con `gpt-6.2-sol` y plan `prolite`. Se observaron cuatro ejecuciones de
comandos, una de ellas fallida. El agente corrigió el límite inclusivo
de `sample.py`, ejecutó satisfactoriamente la prueba y consultó Git. La
revisión de PyxCybSim confirmó un solo archivo modificado y emitió el diff
exacto. La repetición independiente de unittest salió 0. El Undo del host
restauró la fuente y conservó un archivo ajeno creado por el host tras
el turno. El app-server y el receptor salieron 0 y el inventario final
de Windows Sandbox quedó vacío. Se consumió un turno de la autorización
más reciente. La prueba usó el controlador y los servicios del producto
con una sonda sin Workbench Qt autenticado. No se produjeron solicitudes
de ampliación de permisos. La identidad, los límites de red y lecturas
protegidas se comprobaron con los controles concretos descritos arriba.

| Validación adicional | Evidencia |
| --- | --- |
| Primer reintento autenticado | Receptor `a1-r4-retry-receiver.py`, `a1_r4_retry_pilot_212719.log` (2). Staging `a1_r4_retry_stage_212754.log` (0). |
| Control de catálogo con proveedor local | `a1-r4-code-mode-receiver-02.py`, `a1_r4_code_mode_receiver_02_213849.log` (0). El app-server y PowerShell son reales. El proveedor es simulado y no consume inferencia. |
| Piloto autenticado con Code Mode | `P run_monitored.py --label a1_r4_auth_code_mode --hard-timeout 950 -- python D/a1-r4-auth-code-mode-receiver.py D 172.24.32.1 172.24.47.247`, `a1_r4_auth_code_mode_214021.log` (0). Staging `a1_r4_auth_code_mode_stage_214032.log` (0). Los logs contienen los comandos completos. |
| Regresión del piloto y A1 | `P run_tests.py --scope sandbox --paths tests/test_a1_authenticated_pilot.py tests/test_a1_windows_profile_probe.py tests/test_codex_agent.py tests/test_a1_codex_offline_transport.py tests/test_a1_source_authoring.py tests/gui/test_workbench_workspace_agent.py`, 113 PASS y salida 0, `pytest_sandbox_tests_test_a1_authenticated_pilot.py_tests_test_a1_windows_profile_probe.py_tests_test_codex_ag_214216.log`. |

#### R5/R6 — Preparación independiente

Esta preparación independiente se ejecutó antes del PASS de R4.
Incluye correcciones de R5 y la revisión e inventario preliminares de R6.
**D1/D2 del candidato A1 — NOT TESTED**. A1 sigue IN PROGRESS.

La revisión estática independiente de `07067be98d0fa54ffb12c84b2badf5fc9a204510`
identificó cuatro hallazgos mayores en Workbench: reutilización de hilos
entre conversaciones del mismo proyecto, atribución insegura de guardados
concurrentes, pérdida de cambios al fallar una captura posterior y salida
sin esperar la limpieza del worker. La revisión también registró la lectura
por ruta sin fijar directorios, las ACL al recrear archivos eliminados, la
autoridad del launcher real y la ausencia de conexión instalada. Su
`git diff --check 876fc87..07067be` salió 0. Fue una revisión de código
del baseline, sin autenticación o ejecución atribuida al revisor.

La preparación vincula actividad y revisión al ID de la conversación
activa y al proyecto. Cierra el peer al cambiar de contexto y espera la
confirmación asíncrona del lanzador antes de cerrar Workbench. Las lecturas
Windows de esta UI usan handles fijados y la revisión conserva cambios
verificados si otras rutas fallan. Se registra el alcance incompleto y
se exige descartarlo expresamente antes de otro turno. Los conflictos del
editor bloquean Undo. Quedan pendientes una atribución fiable de cambios
externos sin editor abierto, preservación de ACL para archivos eliminados,
referencias persistidas de hilo y política de retención completa.
La segunda revisión estática confirmó la corrección del cruce de hilos
y la captura parcial. Señaló la necesidad de comprobar la identidad de
la raíz con handles ya fijados y de consumir el último recibo al cerrar
el worker. Ambas defensas se añadieron. Un fallo de limpieza sigue
exigiendo diagnóstico del launcher y el cierre del proceso externo.

Pruebas independientes: `P run_tests.py --scope sandbox --paths
tests/gui/test_workbench_workspace_agent.py` (9 PASS, salida 0;
`pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_211121.log`).
La selección ampliada de R0–R3, L7, UX3/C3, contratos científicos y
empaquetado salió 0 con 643 pruebas antes de las últimas ampliaciones
focales. La lista exacta está en
`pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_tests_test_codex_agent.py_tests_test_a1_windows_pro_211052.log`.
El focal final `P run_tests.py --scope sandbox --paths
tests/gui/test_workbench_workspace_agent.py tests/test_a1_windows_profile_probe.py
tests/test_codex_agent.py` salió 0 con 32 pruebas
(`pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_tests_test_a1_windows_profile_probe.py_tests_test_c_211854.log`).
El recorrido nativo Qt `windows` salió 0 con 9 pruebas
(`pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_211713.log`).
Los checks de proyección y ciclo de documentación salieron 0
(`a1_r456_projection_211713.log`, `a1_r456_doc_211713.log`).

R6 prepara un candidato D1/D2 separado mediante
`tools/agent/build_release_candidate.py`. Se verificó presencia local de
ISCC 6 y ausencia de `dist/candidates/PyxCybSim-1.2.0-l7-rc13` en ambos
checkouts. Para reutilizar RC13 se necesita la base congelada con recibos y
una allowlist del delta revisada. El ejecutable Codex queda como instalación
opcional del usuario para calificar, con identidad fijada y sin descarga
automática. La revisión estática y las pruebas de empaquetado no acreditan
instalación ni aceptación.

#### R5 — Retención y reapertura del agente

**R5 — PARTIAL.** Se añadió retención optativa de un hilo por identidad
del runtime, proyecto y perfil de ejecución, solo para un binding que
provee expresamente esa autoridad. El archivo local de usuario guarda
dos referencias, UUID de hilo y conversación de Assistant, antes de enviar
el primer turno. No guarda mensajes ni credenciales. Codex sigue siendo
la autoridad del historial. El perfil queda fijado al contexto que creó
el binding. Reabrir Workbench en otra conversación requiere asociar el
hilo expresamente. Un bloqueo de ámbito serializa el uso, la asociación,
el olvido local y el borrado. El bloqueo se mantiene hasta el cierre del
worker. Los hilos efímeros conservan el comportamiento previo.

El controlador usa `thread/read` sin turnos antes de reanudar o eliminar.
Verifica identidad, persistencia y el directorio exacto del proyecto.
`thread/resume` excluye los turnos en la respuesta y vuelve a verificar
el ámbito. El borrado confirmado elimina también los descendientes que
gestiona Codex y espera el cierre del peer. Ante fallo, el usuario puede
conservar la referencia o desvincularla localmente por decisión explícita.
Se preserva el borrador de Assistant. La selección de otros perfiles de
LLM, Sources, Context Preview, historial y autoría supervisada siguen
independientes de esta opción.

El revisor independiente del incremento señaló la ventana de registro
tardío, la ausencia de descubrimiento al reabrir, la posible concurrencia
de referencias, el uso de QSettings nativo y el sondeo de cierre del
borrado. La implementación pasó a registrar antes de enviar, reabrir bajo
asociación explícita, usar archivo INI privado con bloqueo y esperar el
cierre. El revisor verificó estas correcciones y detectó un worker
retenido tras el borrado fallido. La rama de fallo también cierra el
worker y libera el ámbito, preservando la referencia recuperable. Una
prueba dedicada cubre el rechazo del servidor.

La primera sonda de reinicio, log `a1_r5_retention_real_offline_214602.log`
(1), confirmó que crear un hilo sin un intercambio no lo materializa
para otro proceso. La segunda utilizó el Codex 0.167.1 fijado con una
respuesta sintética en loopback. Confirmó reapertura en un proceso
distinto, borrado y rechazo de una lectura posterior. Salida 0,
`a1_r5_retention_real_offline_02_214808.log`. El comando completo,
huellas y salidas del app-server están en el log. No fue una ejecución
autenticada ni una prueba instalada.

La regresión focal ampliada de Assistant, A1, transporte, autoría,
Context Preview, consentimiento y resultados salió 0, 148 PASS en
`pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_tests_test_codex_agent.py_tests_test_a1_authenticat_215806.log`.
El comando exacto y `om_env` se registran en la cabecera. El fallo
intermedio de Workbench
`pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_tests_test_codex_agent.py_tests_test_a1_authenticat_214808.log`
(1) se conserva. Qt nativo `windows` con peer determinista salió 0,
12 PASS, en `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_215742.log`
con `PYXCYBSIM_A1_NATIVE_GUI=1`. Se verificaron reapertura de ventana,
adopción explícita, exclusión del segundo cliente, perfil diferente
y cierre demorado tras la eliminación. Ciclo documental, proyección y
`git diff --check` salieron 0. Logs `a1_r5_lifecycle_215610.log` y
`a1_r5_projection_215610.log`.

La ruta normal del producto sigue sin invocación remota ni launcher
autenticado habilitado. El piloto demuestra la cadena real de herramientas
con datos sintéticos y la prueba Qt usa un peer controlado. Aún falta
calificar la unión de ambas rutas en Workbench y resolver la atribución
de cambios externos durante un turno para Undo productivo. El perfil usado
para el piloto no autoriza workspaces privados. El estado **PARTIAL**
impide avanzar a la calificación instalada de R6.

**Estado anterior de R6 — BLOCKED por la puerta de R5.** La revisión e inventario
preparatorios están registrados. D1/D2 del candidato A1 queda
**NOT TESTED**. No se alteraron los artefactos aceptados de RC13.

#### R5-CLOSE — Edición directa y Undo verificado

**R5 — TECHNICAL PASS en Windows para el enlace local de Codex.**

El perfil usa el proyecto autorizado como directorio real de Codex.
Assistant muestra el alcance de ejecución y la lista acotada de rutas
que puede revisar, incluidas ausencias esperadas. El recorrido usa las
operaciones normales de Codex y sincroniza el árbol y los editores
compatibles. No hay una fase obligatoria de Apply ni un bloqueo global
de edición. Se conserva el Apply supervisado existente como modo
independiente. La revisión de disco y el reemplazo exclusivo existentes
son suficientes para este camino, por lo que no se añade una copia del
proyecto.

El lanzador de Windows parte de un proyecto explícito, verifica los
SHA-256 de Codex 0.167.1 y su runner y fija los archivos y directorios
durante el uso. Asigna el broker suspendido a un Job Object antes de
ejecutarlo. La desconexión termina el job y espera cero procesos
activos. Usa un home temporal sin credenciales y un proveedor local
explícito `127.0.0.1`. `config/read` y el perfil activo verifican la
configuración de enlace, MXC y la política de aprobación. El modo de
desarrollo permite lecturas ordinarias fuera del proyecto, con denegación
de rutas protegidas. El endpoint local debe ser de confianza. Una URL
loopback no acredita qué hace el proveedor después de recibir el texto.
Las sondas de R5 usaron un proveedor simulado local y el app-server real.
La inferencia autenticada sigue acreditada por R4.

Undo se habilita por archivo cuando un evento de parche completo se
corrobora con los bytes previos, el resultado exacto y una revisión
fijada. Se revalida de nuevo antes de tocar el disco. Las creaciones y
actualizaciones ordinarias admiten Undo individual, incluidos múltiples
archivos en el mismo turno. Una escritura del editor durante un turno
queda registrada aunque se cierre la pestaña. Se preservan buffers
sucios y revisiones posteriores. Borrados, renombres, efectos de shell,
turnos interrumpidos o incompletos, formatos de parche desconocidos y
metadatos NTFS sin cobertura quedan como revisión. El undo del archivo
ordinario conserva bytes y DACL. El índice y los cambios de Git se
gestionan por sus herramientas habituales. El mecanismo también
funciona en proyectos sin Git.

Esta corroboración no atribuye una identidad de proceso al escritor.
Una escritura externa con los mismos bytes antes de observar el evento
puede ser indistinguible. El usuario recibe el diff y decide por archivo.
Cambios fuera de la lista de revisión pueden verse con las herramientas
normales del proyecto y Git. La ruta local usa un home efímero. La
retención bajo binding provisionado conserva la calificación anterior.

La revisión independiente señaló el pinning, el orden de cierre, el
alcance de lectura y la preservación de flujos NTFS. Se fijaron las
identidades, se adelantó el cierre del job ante error, se declararon
los límites del perfil y se reforzaron las denegaciones de credenciales
y la guardia de metadatos. No se activó ningún proveedor autenticado.

Validación en `om_env` y worktree A1. El comando
`P run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_native.py`
con `PYXCYBSIM_A1_CODEX_EXE` fijado salió 0
(`pytest_sandbox_tests_gui_test_workbench_codex_native.py_100124.log`).
Qt `windows` con Codex real comprobó escritura directa, denegación de
escritura externa y lectura protegida, comandos, parche de dos archivos,
sincronización de árbol/editor, Undo, interrupción y cierre. El endpoint de
inferencia era simulado con TCP loopback. Las regresiones ampliadas de
A1, Apply y L7/UX3/C3 seleccionadas pasaron 188 pruebas, salida 0,
`pytest_sandbox_tests_test_codex_agent.py_tests_test_a1_authenticated_pilot.py_tests_test_a1_windows_profile_pr_100416.log`.
Los logs de 09:48, 09:51 y 09:53 conservan la prueba temprana y los
ajustes de la selección del árbol y recepción de señales Qt.

El uso explícito del enlace local parte del comando normal de Workbench.
Se repite `--codex-review-path` para incluir rutas adicionales y
ausencias conocidas. El endpoint debe implementar Responses sobre
loopback. El ejecutable verificado se obtiene por separado.

```powershell
pyxcybsim-workbench --project-root C:\proyecto --codex-runtime C:\Codex\codex.exe --codex-local-port 8080 --codex-review-path sample.py
```

#### R6 — Candidato A1 local

**R6 — TECHNICAL PASS del candidato D1/D2 para el alcance local.**

El candidato `PyxCybSim-1.2.0-a1-rc1` fija la fuente `9552f8e`. La base
RC13 se reconstruyó a partir de dos recibos del archivo local de
preservación verificado y el ZIP aceptado de la release privada. El
ZIP descargado concordó con la huella y tamaño registrados. Se
conservaron el archivo de preservación, la release y los binarios
aceptados. Los registros de consulta y recuperación son
`a1_r6_rc13_release_inventory_100145.log` y
`a1_r6_restore_rc13_100416.log`, salidas 0.

`P build_release_candidate.py --candidate PyxCybSim-1.2.0-a1-rc1
--iscc <ISCC de Inno Setup 6> --repackage-from
dist/rc13-input/PyxCybSim-1.2.0-l7-rc13 --overlay-policy
packaging/a1_rc13_overlay.json --upgrade-fixture-version 1.1.99`
salió 0. `a1_r6_build_candidate_100741.log` conserva los parámetros,
la proyección y cada paso. El delta exacto tiene 13 altas, 7 cambios
y cero eliminaciones. Se conservaron 656 archivos nativos idénticos.
La sonda de producto D1 y la verificación de equivalencia entre D1
y la entrada del instalador salieron 0. Codex permanece opcional y
separado del contenido distribuido.

La revisión independiente de `b49db2d` y `9552f8e` verificó el
pinning, el cierre ante fallo, la corroboración de metadatos y el
delta. Su dictamen es favorable para el alcance local explícito.
Conserva los límites de lectura, egress del listener y atribución
externa descritos en R5. La decisión de calificación instalada se
registra con los recibos de Windows Sandbox.

| Calificación | Resultado |
| --- | --- |
| D1 portátil | SHA-256 `b9784feeb0f041a93e985a40fbb23b228628f5eaa8e65afaddf546249c725099`. Arranque, equivalencia y ejecución con el intérprete incluido. |
| D2 instalador | SHA-256 `fb06793965922f64564dd3268627c9c92132509df89c794e23f8131e380da07b`. Instalación limpia, equivalencia del payload, inicio por accesos de Windows, retención de estado, desinstalación y preservación de archivo ajeno. |
| Regresión de empaquetado | `P run_tests.py --scope sandbox --paths tests/test_documentary_repackaging.py tests/test_release_compliance.py tests/test_source_master_index.py tests/test_installed_llm_acceptance.py`. 37 PASS, salida 0, log `pytest_sandbox_tests_test_documentary_repackaging.py_tests_test_release_compliance.py_tests_test_source_master_101835.log`. |
| Primera calificación instalada | `P run_monitored.py --label a1_r6_installed_base --review-after 60 --hard-timeout 1260 -- pwsh -NoProfile -File D/a1-r6-install-qualification.ps1`, salida 1. Canonical `packaging/windows_sandbox_acceptance.ps1`, instalación nueva sin Codex. 22 comprobaciones salieron 0. Las sondas del Assistant D1 y D2 fallaron en matemáticas con la cuenta predeterminada del invitado. Se conserva el recibo `a1-r6-installed-base/exit-codes.json` y el log `a1_r6_installed_base_101443.log`. El arranque inicial requirió `RemoteSigned` para el proceso de PowerShell desechable. |
| Calificación como usuario estándar | `P run_monitored.py --label a1_r6_installed_agent --review-after 60 --hard-timeout 960 -- pwsh -NoProfile -File D/a1-r6-installed-agent-host.ps1`, salida 0 en `a1_r6_installed_agent_102235.log`. Windows Sandbox sin ruta por defecto. `a1-r6-agent-evidence/d1-assistant.json` y `d2-assistant.json` PASS, incluido matemáticas, PDF, ayuda y UI nativa. La sonda adicional recorrió el CLI instalado D1/D2 con Codex opcional fijado, proveedor simulado en loopback, edición directa, sincronización, diff, Undo y cierre. `actor.stdout.log` registra ambos resultados y la desinstalación D2. |

Los comandos y recibos de esta ejecución están en
`D = notes/agent-runs/2026-11-23`. La cuenta estándar y su configuración
fueron desechables. La limpieza se verificó con el inventario de Windows
Sandbox vacío. Los fallos del primer invitado se conservan como
evidencia de entorno. El resultado de R6 corresponde a los mismos
artefactos probados bajo el token de usuario estándar.

**Recomendación al autor.** Revisar la aceptación técnica del candidato
local de A1 con los límites de atribución y confidencialidad
documentados. La evidencia combina el piloto autenticado R4 con
ejecución instalada R6 del app-server real y proveedor simulado.
Una ruta productiva autenticada para workspaces privados requiere
su propia política de proveedor y protección del proceso servidor.
La decisión posterior figura en el [cierre de A1 local](#a1--cierre-del-alcance-local).

#### A1 RC1 — Conformidad técnica condicionada al smoke manual

El 23-11-2026 el autor manifestó conformidad con la aceptación técnica
del alcance local de A1, condicionada a un smoke manual satisfactorio.
**A1 — LOCAL AGENTIC INTEGRATION: TECHNICAL PASS / MANUAL SMOKE PENDING.**
Este estado histórico se cerró con el
[resultado manual y la aceptación del autor](#a1--cierre-del-alcance-local).

Se cotejaron los manifiestos con los dos artefactos calificados en R6,
incluidos tamaños, SHA-256 y la fuente `9552f8e2dc370a01c5b265d728705c941419a8a4`.
Los archivos originales permanecieron intactos. El verificador canónico
confirmó los 17 976 miembros del portátil y su extracción byte a byte.
`P run_monitored.py --label a1_author_verify_candidate --hard-timeout 360
-- pwsh -NoProfile -File D/a1-manual-smoke/verify-candidate.ps1`
salió 0 en `a1_author_verify_candidate_121128.log`.

El kit local está en `D/a1-manual-smoke/`. `Abrir smoke A1.cmd` ofrece
D2 en su ubicación de instalación predeterminada o la extracción
verificada de D1. Comprueba el binario del candidato y abre un proyecto
desechable con el archivo del ejercicio. El app-server fijado y sus
herramientas son reales. El proveedor determinista está en
`127.0.0.1` y no requiere autenticación. El modo `--verify` del
kit se ejecutó con el Python incluido en D1, en Qt nativo, y verificó
edición, `SMOKE_OK`, diff, Undo, desconexión y ventana operativa.
Salida 0 en `a1_author_smoke_fixture_02_121447.log`. El primer intento
automatizado, `a1_author_smoke_fixture_121302.log` (1), conserva la
espera agotada por visibilidad del archivo en el árbol. El lanzador
abre ahora el archivo del ejercicio directamente.

El autor debe verificar el flujo desde D1 o D2 y comunicar el resultado
y el formato probado. Un resultado satisfactorio permite registrar
`A1 — LOCAL AGENTIC INTEGRATION: PASS / AUTHOR ACCEPTED`.
Quedan pendientes la inferencia autenticada desde el producto instalado,
la protección del servidor y credenciales para proyectos privados, la
calificación productiva del proveedor y las ampliaciones científicas
A2–A4. `RDX3-RESULT-PROVENANCE-01` sigue abierto. Se conservan las
evidencias R0–R6 y L7 RC13.

#### A1 — Cierre del alcance local

El 23-11-2026 el autor comunicó un smoke manual satisfactorio de
`PyxCybSim-1.2.0-a1-rc1`, aceptó el alcance local y autorizó la
promoción por avance rápido a `main` y `origin/main` privado conforme
a la política Git. El resultado manual corresponde al app-server real
y a las herramientas locales con un proveedor determinista simulado.
El piloto R4 previo aporta evidencia autenticada únicamente para datos
sintéticos y bajo las condiciones de ese piloto.

**A1 LOCAL AGENTIC INTEGRATION — PASS / AUTHOR ACCEPTED.** El alcance
comprende Codex local, herramientas, edición directa en el workspace
autorizado, Workbench, diff, recuperación Undo cuando las revisiones
permiten verificarla, Git y los candidatos D1/D2 de R6. Los conflictos
de atribución o revisión se mantienen como conflictos y conservan los
datos actuales. La revisión independiente de `b49db2d` y `9552f8e`
está registrada en R6. Desde la fuente calificada `9552f8e` hasta
`4bd00d8` el delta es exclusivamente documental.

Observaciones UX no bloqueantes, sin correcciones en este cierre:

- El aviso de caducidad de `Context Preview` puede parecer un requisito
  para `Run conversation draft` dentro de Workspace Agent.
- El selector `Task` del Assistant sigue visible en Workspace Agent y
  solo gobierna los flujos del Assistant convencional.
- El acceso `Workspace agent…` vuelve a la misma vista cuando esta ya
  está abierta.
- El editor puede mostrar archivos como `.py` en `read-only preview`.
  Ese estado del editor es distinto de los permisos del agente sobre
  el workspace.
- El lanzador de smoke ejecuta una edición por apertura. Es una
  limitación del proveedor simulado del ejercicio.

D1 y D2 conservan las huellas publicadas en el registro R6 y la fuente
`9552f8e2dc370a01c5b265d728705c941419a8a4`. Se verificaron de nuevo los
manifiestos, los dos artefactos y la equivalencia D1 con la entrada del
instalador mediante `P run_monitored.py --label a1_accept_candidate_identity
--review-after 60 --hard-timeout 360 -- pwsh -NoProfile -File
D/a1-manual-smoke/verify-candidate.ps1`, salida 0 en
`a1_accept_candidate_identity_125510.log`. Se retienen los recibos
R0–R6, R4 sintético, D1/D2 y L7 RC13 como evidencia operativa o
histórica según su origen.

Antes de promover, se repitieron en `om_env` las regresiones focales
de agente, Apply, UX3/C3, editor y empaquetado con `P run_tests.py --scope
sandbox --paths …`. Pasaron 225 pruebas, salida 0. El comando completo
consta en
`pytest_sandbox_tests_test_codex_agent.py_tests_test_a1_authenticated_pilot.py_tests_test_a1_windows_profile_pr_125511.log`.
La proyección de prompts pasó `manage_prompt_projection.py --check`,
salida 0, en `a1_accept_prompt_projection_125706.log`.
La prueba Qt nativa del app-server real con inferencia local simulada
pasó con el runtime fijado, salida 0, en
`pytest_sandbox_tests_gui_test_workbench_codex_native.py_125736.log`.

La siguiente línea, **Codex Authenticated Product Integration**, tiene
autorización de planificación. Quedan pendientes la inferencia
autenticada desde D1/D2, la protección del servidor y sus credenciales
para proyectos privados, el consentimiento para transmitir datos y
la calificación productiva del proveedor. A2–A4 conservan sus puertas
propias. `RDX3-RESULT-PROVENANCE-01` permanece abierto, sin implementar
y sin dispensa.

#### Prompts históricos de continuación R5 y R6

```text
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
MAX_PHASES_PER_RUN = 2
Continúa A1/R5 PARTIAL tras R4 PASS. Lee AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y A1/R4–R6 de
doc/design/assistant_agentic_roadmap_p0.md. Usa el worktree A1 y om_env.
Califica un launcher de producto en Assistant con datos sintéticos,
identidad, proyecto, perfil y versión comprobables. Conserva la
retención y reapertura verificadas. Resuelve la atribución de cambios
concurrentes para Undo y verifica la limpieza del proceso. Conserva
L7/UX3/C3 y autoría LINEAR.
Verifica con run_tests.py, smoke Qt Windows y sonda offline permitida.
Usa la evidencia del turno R4 calificado. Reserva inferencia adicional
para una comprobación sintética necesaria con autorización aplicable.
Registra cierre, límites, logs y commit.
Continúa con R6 solo si pasa la puerta de R5.
```

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1
Ejecuta A1/R6 tras R5 PASS. Lee las fuentes de A1/R4–R6 y
doc/operations/release_candidate_windows.md. Repite la revisión
independiente del commit candidato, cierra hallazgos y conserva recibos.
Construye un D1/D2 nuevo con build_release_candidate.py, base RC13
verificada y delta aprobado por el flujo local. Prueba en Windows limpio
sin checkout ni Conda, con y sin instalación opcional de Codex.
Verifica perfiles, inicio, asociación, herramientas, Qt, recursos,
desinstalación y retención. Instrumenta solo datos sintéticos y reutiliza
R4 para inferencia. Registra PASS, PARTIAL o BLOCKED, sin publicación,
bump de versión, cierre de RDX3 ni aceptación automática del autor.
```

## Base, autoridad y alcance de la evidencia

`git ls-remote --exit-code origin refs/heads/main` verificó en
`mpradovelasco/PyxCybSim` el SHA `2be5ed79d68c5006c229b7e7c74414e8a580dbb5`,
igual a la base esperada y a `origin/main` local. El intervalo posterior era
vacío. Se inspeccionó la base desde un árbol aislado en esa revisión.

La capa primaria es la asistencia compartida y su presentación en Workbench.
Las fronteras son las fuentes autorizadas, su edición y las acciones sobre los
servicios científicos propietarios.
Rigen [AGENTS](../../AGENTS.md), las [instrucciones](../../.github/copilot-instructions.md),
la [guía operativa](../guia_operativa_agentes_pyxcybsim.md), la [guía de prompt files](../guia_prompt_files_copilot_codex.md),
el [ciclo documental](../documentation_lifecycle.md), la [acción de planificación](../../.github/prompts/action-plan-roadmap.prompt.md),
el [flujo de datasets](../../.github/prompts/flow-datasets.prompt.md) y la [guía de presentación de resultados](../../.github/prompts/overlay-results.prompt.md).
Se leyó la [acción de ejecución de fases](../../.github/prompts/action-execute-roadmap-phases.prompt.md)
para redactar el traspaso. La reconciliación documental parte de
`8a8b4c0ffd6cf5ab69b318d1e77188700fc131cb` y modifica este diseño y las
referencias directas del roadmap LLM.

El inventario se apoya en código y aserciones guardadas. **IMPLEMENTED AND VERIFIED**
se acota al contrato inspeccionado con evidencia previa identificada, cuando se
indica. **IMPLEMENTED WITH LIMITATIONS** señala límites de cobertura, superficie
o calificación. **DESIGN ONLY**, **OPTIONAL / EXPERIMENTAL**, **NOT IMPLEMENTED**
y **DEFERRED** conservan sus significados literales. Toda evidencia nueva de
A-P0 es estática. [Aceptación UX3](../validation/l6_ux3_final.md),
[C3-P0 y calificación](c3_p0_procedencia_resultados.md), [Sources RDX3](rdx3_traceable_scientific_source_context.md)
y [S4](../validation/rdx3_s4_integrated_qualification.md) delimitan la evidencia previa.

## Capacidades y brechas en la base publicada

| Capacidad y estado | Contrato implementado | Evidencia concreta | Entrada | Capa científica | Permiso actual | Brecha | Fase |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Preparación y composición · IMPLEMENTED AND VERIFIED | `AssistanceService` separa preparar, autorizar y enviar. `Composition`, manifiesto, `MessagePlan`, payload por ruta, presupuestos y omisiones. | [assistance.py](../../core/llm/assistance.py), `context.py`, `messages.py`, `test_llm_assistance.py`, `test_llm_message_budget.py`; UX3. | Workbench, Python, IPython | Asistencia compartida | Preparar y ver son actos locales; envío deliberado, frescura y permiso por ruta. | Registro de la captura transmitida por ruta agéntica. | A1 |
| Proveedor, modelo, persona y perfil · IMPLEMENTED WITH LIMITATIONS | Configuración por petición/proyecto/usuario/defaults; LOCAL/HYBRID/CLOUD, adaptadores HTTP local, OpenAI, Gemini, Groq y capacidades por ruta/modelo/transporte. Persona subordinada a política. | `core/llm/profiles.py`, `state.py`, `providers/`, `test_llm_providers.py`, [UX3-2](../validation/l6_ux3_2_provider_qualification.md). | Workbench y APIs compartidas según ruta | Asistencia/egress | Credenciales por referencia, consentimiento remoto; comprobar conexión no certifica un método científico. | Matriz instalada y calificación de rutas de L7. | L7/A1 |
| Catálogo de prompts · IMPLEMENTED WITH LIMITATIONS | Familias de artefacto/intent, recursos verificados y composición determinista. | [prompts.py](../../core/llm/prompts.py), [prompt_manifest.py](../../core/llm/prompt_manifest.py), `test_llm_prompts.py`. | Shared y Workbench | Orientación | Precedencia de producto; contexto y respuestas carecen de autoridad. | Familia científica, prueba del recurso real instalado. | L7/A1 |
| Conversation, Sources y vistas · IMPLEMENTED AND VERIFIED | Borrador/continuidad, selección de fuentes, Context Preview de admisión, Exact Preview del payload en Review / Audit, evidencia de intento y resultado. Sources distingue referido, consultado y transmitido. | `widgets/{llm_assist,assistant_dock,assistant_context,assistant_prepared_context}.py`, `llm_assist_service.py`, `source_context.py`, `source_relationships.py`, `test_workbench_llm_context_preview.py`; UX3/S4. | Workbench | Contexto y presentación | Lectura acotada de selección guardada; relaciones informativas; sin incorporación recursiva ni envío al abrir una vista. | Mostrar la guía y sus condiciones en las vistas existentes. | A1/A2 |
| Resultados científicos · IMPLEMENTED AND VERIFIED | Monitor añade explícitamente tablas de dataset, métrica o resumen del resultado nativo. Captura acotada (hasta 500 filas inspeccionadas y límite de caracteres), identificada y con declaración opcional. Sources admite archivos seleccionados CSV/TSV y JSON externo reconocido. | `scientific_result_context.py`, `scientific_file_context.py`, `monitor_workspace.py`, `test_workbench_scientific_results.py`; C3 incluye reelección y retirada, y evidencia externa fake-first. | Monitor → Sources → preparación | Dataset, métrica, procedencia | Selección y presupuesto; nunca se abren rutas mencionadas en el resultado. | Captura parcial y metadatos de lectura no identifican todas las filas ni la ejecución histórica; A3 necesita un perfil completo verificable. | A1–A3 |
| Memoria, historia, recuperación · IMPLEMENTED WITH LIMITATIONS | Memoria científica seleccionada y revisada, History local explícito, continuidad y compactación derivada con admisión y presupuesto. | `scientific_memory.py`, `continuity.py`, `compaction*.py`, `test_llm_scientific_memory.py`, `test_llm_history.py`; UX3. | Workbench y servicios compartidos | Contexto | Selección, vigencia, retirada y permiso de envío; persistencia explícita. | No promueve afirmaciones a hechos ni garantiza paridad entre entradas. | A1 reutiliza |
| Investigación y documentos · IMPLEMENTED WITH LIMITATIONS | Capturas de texto/rangos/PDF, investigación por rutas configuradas, selección de evidencia y citas; embeddings y búsqueda con permisos propios. | `document_context.py`, `rag.py`, `ResearchSession`, `test_llm_research_pdf.py`, `test_llm_rag.py`; UX3-WEB y UX3-FINAL. | Workbench; servicios compartidos | Evidencia documental | Buscar, descargar, extraer, adjuntar y enviar tienen límites propios. Web general desactivada por defecto. | La autoría A1 no requiere búsqueda o descarga de fuentes web. | UX3 |
| Formato y candidatos · IMPLEMENTED WITH LIMITATIONS | `WorkflowService` produce texto/diff e informes con validación estática de Python AST, notebook, model spec y experiment spec sin binding. Salidas estructuradas sujetas a ruta y contrato; `QUESTION` es texto. | [workflows.py](../../core/llm/workflows.py), `test_llm_workflows.py`, `test_llm_structured_outputs.py`. | Workbench y Python | Declaraciones y revisión | Validación inerte y revisión humana. | Aplicación supervisada y contratos de acciones. | A1–A4 |
| Consentimiento, cancelación y auditoría operativa · IMPLEMENTED WITH LIMITATIONS | Acciones Send/listado/índice/consulta y controles separados de investigación/compactación. Preview, frescura y ruta real; `CancellationToken`, guardas de vida y entrega tardía. | `contracts.py`, `generation_consent.py`, `client.py`, `llm_execution_worker.py`, `test_workbench_llm_generation_consent.py`. | Shared/Workbench | Operación | `INVOKE_TOOL`, `EXECUTE_CODE`, `MUTATE_SOURCE` denegados por política actual. Permiso de sesión pública limitado a `question` elegible. | Cancelación/recibo científico y autorización por operación aún ausentes. | A3/A4 |
| Python e IPython nativos · IMPLEMENTED WITH LIMITATIONS | `AssistanceService`, `NativeAssistant`, `%pyxllm` y `%%pyxllm`; texto/contexto explícitos, preparación y confirmación de envío; sin cosecha automática del kernel. | `core/llm/{assistance,ipython}.py`, `test_llm_ipython_kernel.py`, [UX3-1/1R](../validation/l6_ux3_1_native_ipython.md). | API Python, IPython/Jupyter | Asistencia | Callbacks confiables y permisos de la ruta; acceso a los datos explícitos que entrega el llamante. | Sin selección Monitor ni paridad de ventanas; mantener compatibilidad, probar interfaces obligatorias L7. | L7/A1 |
| Frontend externo · OPTIONAL / EXPERIMENTAL | Extra `jupyter-ai==3.2.0` y evidencia previa de instalación/descubrimiento. Legacy `ai_helper.py` tiene su propio alcance. | `pyproject.toml`, roadmap §37 y código de IPython. | JupyterLab opcional | Integración | Permisos de cada frontend; falta adaptador del host PyxCybSim. | Compatibilidad funcional, seguridad y auditoría extremo a extremo. | AX |
| Simulación LTI · IMPLEMENTED WITH LIMITATIONS | `LinModel`/`LinSystem`, `SimSpec`/`SimulationManager`; `odeint`, ZOH uniforme, híbrido de malla o constante por tramos según contrato. | `core/models_py/linmodels.py`, `core/scenarios/engines/simulation_manager.py`, `test_decimal_time_grid.py`, `test_experiment_spec_iov_lti_execution.py`. | Python/experimento; ejecución nativa Workbench | Modelo y motor LTI | Ejecución explícita de su entrada normal. | Sin adaptador ni permiso Assistant; acotar malla/solver/eventos. | A4 |
| Simulación no lineal e híbrida · IMPLEMENTED WITH LIMITATIONS | `NonLinModel`/`NonLinSystem`, `SimulationManagerNL` con `odeint`; `HybridLinNLModel` y `SimulationManagerSplit` separan avance lineal ZOH y corrección no lineal. | `nolinmodels.py`, `hybridmodels.py`, `test_split_engine.py`, `test_experiment_spec_nonlinear_hybrid.py`. | Python/experimento nativo | Modelos y motores NL/híbridos | Ejecución explícita; cancelación de proveedor no aplica. | Aislamiento y calificación por familia. | A4 |
| `.modelspec` · IMPLEMENTED WITH LIMITATIONS | Parser/IR, validadores lineal y no lineal/híbrido, lowering/codegen y módulo derivado. Generadores de texto en memoria y escritor diferenciado. | [core/models_py/specs](../../core/models_py/specs/), `test_model_spec_*.py`, `generate_model_from_spec.py`. | Python, Workbench, wrapper | Declaración/modelo | Texto e inspección inertes. Generar/escribir y ejecutar son acciones distintas. | Autoría de la declaración, inspección y generación controlada. | A1–A4 |
| `.experimentspec`, escenarios y dosis · IMPLEMENTED WITH LIMITATIONS | Parser/IR y validación inertes; binding/lowering y `run_experiment_spec[_file]` para LTI, IOV, NL/híbrido y ramas `metrics_only`. `DoseEvent`, `InputOptions`, `compile_from_events`, `run_study`; ADDL/II, tasas, pulsos/saltos y malla explícitos. | [experiment_specs](../../core/scenarios/experiment_specs/), `input_compiler.py`, `test_input_compiler_and_state_jumps.py`, `test_experiment_spec_*.py`. | Python/Workbench nativo | Declaración, entradas, ejecución | Binding puede importar código e instanciar fábricas. Lowering/preparación con binding se trata como ejecución. El compilador no resuelve `ss`. | A2 valida y edita la declaración. A4 requiere permiso de ejecución para binding y sus efectos. | A2–A4 |
| Datasets y exportación · IMPLEMENTED WITH LIMITATIONS | Tablas long/observables, NONMEM, tablas PKNCA y artefactos declarativos; exportaciones CSV/XLSX/MAT en sus rutas aplicables. | `core/scenarios/datasets.py`, `experiment_specs/datasets.py`, pruebas de datasets y C3. | Python/ejecución/Monitor/export | Dataset/export | Construcción en memoria es cálculo; guardar o exportar escribe. | Inspección de selección y contrato de identidad; export suelta puede carecer de vínculo histórico. | A1–A4 |
| Métricas · IMPLEMENTED WITH LIMITATIONS | Perfiles AUC/AUMC/Cmax/Tmax/Clast, métricas LTI y momentos con supuestos distintos. C3 registra insumos efectivos. Las métricas de series externas tienen contrato propio. | `experiment_specs/metrics.py`, `core/metrics/{moments,ltimetrics}.py`, `external_timeseries_metrics.py`, `test_experiment_spec_metrics.py`, `test_ltimetrics_observable.py`, `test_external_timeseries_metrics.py`. | Python/experimentos/Monitor | Métricas PK/PD y LTI | Cálculo determinista en la ruta científica; Assistant explica lo seleccionado. | A3 empieza por un Cmax nativo, sin sustituir PKNCA ni equiparar AUC externas/nativas. | A1/A3 |
| OpenModelica y FMU · IMPLEMENTED WITH LIMITATIONS | Petición → `OMRunner`/`FMURunner` → `ExternalSimulationOutcome` → puente/export. `.experimentspec` externo v1.1 ejecuta un caso en su API; servicio Workbench interno tiene otro alcance. | `external_execution.py`, `core/models_mo/{external_runner,om_external_runner,external_dataset_bridge,external_exports}.py`, `test_experiment_spec_external_execution.py`, `test_external_exports.py`. | Python/wrappers y superficies de resultado compatibles | Runtime externo | Configuración y ejecución explícitas; preflight; export separada. | Interpretación de resultados existentes. Adaptación ejecutable por backend y con evidencia propia. | Runtime diferido |
| R/PKNCA · OPTIONAL / EXPERIMENTAL | `NCARequest`/`PKNCAClient.run_tables`; ruta externa usa fake por defecto y `allow_real_execution=True` para real con R/rpy2/PKNCA. | `pknca_wrapper.py`, `external_pknca_execution.py`, `test_external_pknca_execution.py` y `test_external_pknca_execution_real_smoke.py`. | Python y wrappers | NCA/runtime externo | Preparar tablas no invoca R; instalación o descarga requiere permiso externo. | Calificación propia de una futura ruta real. | Runtime diferido |
| Notebook y wrappers · IMPLEMENTED WITH LIMITATIONS | `NotebookKernelSession.execute/interrupt`, captura seleccionada y escritura separada de manifiesto. `inspect_notebook.py` lee guardado; `run_notebook.py` ejecuta desde disco. `preflight_runtime.py`, `run_external_tutorials.py`, `run_tests.py`, `run_monitored.py` son herramientas de ingeniería. | `notebook_kernel_service.py`, `monitor_capture_service.py`, `test_workbench_notebook_kernel_service.py`, [wrappers](../../tools/agent/README.md). | Workbench/Jupyter/CLI desarrollador | Operación y captura | Kernel/ejecución y escritura explícitos; outputs guardados son evidencia de alcance limitado. | Autoría mediante el editor. Ejecución agéntica y wrappers fuera de A2. | A2 |
| Autoría y backend agéntico · DESIGN ONLY | Propuesta tipada, aplicación supervisada y adaptador Codex con cuenta ChatGPT. | Contratos conceptuales de este diseño. | Workbench | Asistencia y edición | `PRODUCT_POLICY` vigente de texto revisable. | Calidad del diff, aplicación, aislamiento y ruta real pendientes. | A1/A2 |
| Herramientas científicas del Asistente · NOT IMPLEMENTED | Falta catálogo tipado y despacho científico autorizado. | `contracts.py` y `PRODUCT_POLICY` deniegan la invocación. | Ninguna | Frontera host/ciencia | Denegación actual. | Inspección, cálculo y ejecución por incrementos. | A3/A4 |
| Procedencia residual de productores · WITHDRAWN BY AUTHOR / NOT REQUIRED | C3 consume lo disponible. El autor retiró el contrato adicional de identidad del productor. | [Cierre C3 y decisión](../pyxcybsim_llm_v1_roadmap.md#rdx3-result-provenance-01--obligación-residual-de-productores). | Productores/exportaciones | Procedencia científica | Preservar los contratos vigentes. | Revisión histórica y relación exacta ejecución/observaciones sin acreditar cuando faltan registros. | Fuera de la aceptación 1.3.0 |

## Autoría y selección de los prompts

**Desarrollo.** `.github/prompts/*.prompt.md` delimita la tarea de ingeniería y
se compone con el contrato de `.github/copilot-instructions.md`. La receta de
`prompt_manifest.py` selecciona secciones o fragmentos revisados de ciertas
fuentes. [El generador](../../core/llm/generate_prompt_projection.py) comprueba
hashes de fuente con LF y emite `prompt_projection.json` y `_prompt_projection_pin.py`.
`PromptCatalog` usa `importlib.resources`, verifica inventario, versión e
integridad y rechaza recursos ausentes o manipulados. La prueba de carga sin
checkout usa una copia sintética del recurso. La inspección de `pyproject.toml`
y `packaging/` no acredita su inclusión en la rueda ni en D1/D2.

**Producto.** A1 reutiliza la familia instalada `modelspec_linear`. Las guías
especializadas futuras reutilizan fuentes de autoría y selecciones revisadas de
la receta. Si una guía nueva necesita otra ubicación, su revisión deberá acordar
la fuente, su alta explícita y su distribución por el mismo generador y
catálogo. Una familia explícita se selecciona
por el usuario o se sugiere a partir de la clase de selección; el host comprueba
compatibilidad y muestra la guía efectiva antes de enviar. El recurso instalado
conserva identidad, versión, revisión y hashes. La política del producto tiene
precedencia. No hay lectura de `.github` en runtime, edición directa de
proyecciones ni carga de prompts de usuario con autoridad de herramienta.

La política Git queda fuera de las secciones proyectadas. Como la receta fija
el hash del contrato completo, la comprobación inicial del candidato de cuatro
documentos devolvió `authoring_source_changed:project_contract`. El
[mantenimiento canónico de la proyección](../guia_operativa_agentes_pyxcybsim.md#81-mantener-la-proyección-de-prompts-instalados)
reconcilió ese hash y los recursos derivados. Los cuerpos y la selección de
familias coinciden con la base. La publicación sigue sujeta a la aceptación y
autorización del autor. Las puertas de distribución e instalación de L7
siguen pendientes.

| Familia | Primera entrega y límites |
| --- | --- |
| Crear y modificar fuentes | A1 usa `modelspec_linear`. A2 amplía por familia e intención explícitas, con instrucciones de modelo y experimento aplicables. |
| Interpretar perfil concentración-tiempo | Caso de asistencia compatible con UX3/C3 y candidato a guía específica. Describir una selección, valores visibles, tendencias y límites de muestreo. Distinguir máximo observado, exposición e inferencia. La guía puede calificarse con A3 sin retrasar la autoría. |
| Explicar una métrica existente o sugerir un método | Capacidad secundaria en el mismo texto cuando las premisas constan. Una familia separada requiere casos distintos. A3 considera Cmax como operación propia. |
| Comparar brazos/casos e interpretar tejido/plasma | Guía posterior. Requiere identidad de grupos, variable, unidades, malla, referencia y condiciones comparables. |
| Revisar una declaración | Validación inerte de candidatos en A1/A2 e inspección explícita de una fuente guardada en A3. El binding tiene su propia puerta. |
| Interpretar series externas | Candidato posterior a A1. Expresar identidad de backend y mapeos solo cuando constan. Una guía de lectura no necesita lanzar un runtime. |

Cada Markdown declara ID, versión, propósito, modelos/datos aplicables,
contexto obligatorio y opcional, supuestos, razonamiento permitido, métodos
existentes que se pueden proponer y acciones que requieren autorización.
Incluye salida/evidencia esperadas, unidades y restricciones dimensionales,
respuesta ante datos ausentes, límites, casos negativos e incertidumbre, y
referencia al contrato científico de origen. La interpretación mantiene
`QUESTION` como texto revisable, con observaciones, fuentes, premisas e
incógnitas. La autoría identifica guía, versión, revisión y hashes de fuente y
cuerpo en la propuesta y en Audit.

## Límites del host, permisos y evidencia

1. **Orientación.** `PromptCatalog` y composición preparan la guía compatible
   con la pregunta. Un prompt puede sugerir un método. El host decide las acciones
   disponibles mediante código y política confiables.
2. **Contexto.** Sources/Monitor entregan la selección autorizada, revisiones,
   extractos, omisiones, evidencia y citas. `AssistanceService` prepara la
   solicitud y reutiliza perfiles, rutas, presupuesto y vigencia. Un extracto
   permite interpretar sus observaciones, mientras que una operación sobre el
   perfil completo requiere acceso explícito y comprobado a ese perfil.
3. **Propuesta y catálogo futuro.** Adaptadores limitados de A3/A4 referencian
   métodos de su capa propietaria. Cada contrato conceptual declara ID estable
   y versión, dueño/capa, entradas tipadas con unidades y dominio, validaciones,
   precondiciones, clase de efectos y entorno/runtime aplicable. Declara límites
   de tamaño/tiempo/recursos, salida y errores, cancelación, permiso, datos de
   auditoría y pruebas deterministas, negativas y de producto requeridas.
4. **Autorización y ejecución.** El host construye una operación válida a partir
   de opciones permitidas y parámetros verificados. La aprobación queda ligada a
   identidad de selección y revisión, unidades, argumentos, método/versión,
   destino y estado de permisos. Revalidar antes de iniciar y al entregar un
   resultado. Una propuesta no ejecutada puede editarse o rechazarse sin perder
   el borrador. La autorización de proveedor se mantiene independiente.
5. **Resultado y auditoría.** El productor del método devuelve salida o
   diagnóstico. Registrar propuesta, autorización, intento y estado terminal
   (completado, fallido, cancelado, obsoleto o resultado inconsistente), con
   entradas efectivas, unidades, método/versión, límites, runtime cuando aplica
   y artefactos/evidencia producidos. Conservar estados de cancelación solicitada
   y efectiva. Suprimir la incorporación automática de resultados tardíos o
   parciales. Ante efectos ya materializados, registrar cuáles ocurrieron y
   qué limpieza realizó el ejecutor. Un nuevo envío remoto con el resultado
   exige revisar su alcance y aplicar el permiso correspondiente.

| Acción | Alcance comprensible y control previsto |
| --- | --- |
| Leer e inspeccionar | Reusar la selección explícita, los límites de lectura y la vista previa. A3 limita la inspección a texto/tabla seleccionados y a validadores inertes. Una referencia a otro archivo no concede acceso. |
| Calcular | A3. Confirmar una vez el método, perfil, variable, unidades, supuestos y salida esperada. Sin escritura ni red. Aprobación para esa operación y revisión; ante cambios se prepara de nuevo. |
| Ejecutar | A4. Confirmar generación derivada, binding o ejecución nativa con parámetros, recursos, salida y efectos. Ejecutar notebooks o runtimes externos requiere una decisión posterior y calificación de su runtime. |
| Crear o modificar | A1/A2. Mostrar el diff completo de un único destino y sus efectos. Aplicar solo el candidato exacto aprobado, tras comprobar propiedad, estado del editor y revisión o ausencia del destino. |
| Conectar cuenta ChatGPT | A1. Inicio deliberado de sesión y autorización de uso del plan en el flujo oficial. La conexión de la cuenta y el consentimiento de envío de una petición son actos distintos. |
| Operación externa | Permiso independiente de generación/embeddings, búsqueda, descarga o tercero según destino, datos y alcance. Un trabajo con ejecución y red debe cumplir ambos permisos. Sin fallback remoto implícito. |

Reusar el patrón de preparación, vigencia, confirmación y auditoría de UX3.
El permiso acotado de conversación pública no se extiende a la familia
científica. La revisión y confirmación de la acción científica se muestran en
Conversation; el detalle técnico queda en Review / Audit. Cada autorización
material se presenta en lenguaje natural, sin un asistente de pasos. Tratar
texto recuperado, ficheros, especificaciones, salidas de herramientas y del LLM
como datos sin autoridad. Una instrucción incrustada no amplía rutas, archivos,
egress ni permisos. Quedan excluidos shell libre, ejecución arbitraria de Python
y acceso general a APIs o filesystem. Los recibos y diagnósticos evitan copiar
secretos y contenidos innecesarios a logs o a memoria persistente.

### Contratos conceptuales antes de L7

Estas interfaces fijan responsabilidades y datos. Sus firmas, módulos y
dependencias concretas se deciden tras el handoff de L7. Partir de
`ArtifactTarget`, `WorkflowService`, el estado de fuente/editor y los recibos de
UX3/C3. El adaptador recibe una captura admitida por el host y devuelve
propuestas. Solo el host resuelve referencias, autoriza y aplica operaciones.

| Contrato | Datos y responsabilidad |
| --- | --- |
| Referencia de artefacto | Identidad de proyecto/raíz autorizada y ruta relativa canónica, familia e intención, rol modelo/experimento, propiedad y autoridad verificadas, vínculo al origen si es derivado, revisión/hash de los bytes guardados o ausencia exigida para alta, formato y estado del editor. Resolver bajo la raíz y comprobar identidad efectiva, enlaces y junctions de Windows. Una extensión, nombre o afirmación del agente no basta para acreditar propiedad. |
| Propuesta de cambio y resultado de aplicación | ID, operación crear/reemplazar, referencia y precondición, candidato completo y su hash, diff exacto, diagnósticos y nivel de validación, efectos y procedencia de guía, contexto y backend. El recibo de un solo uso liga permiso, propuesta y destino. Resultado con estado, hash previo/posterior o ausencia, validación, efectos, estado de sincronización y respaldo o conflicto. Solo el host prepara y escribe los bytes revisados. |
| Solicitud de herramienta científica | Operación registrada y versión, propietario, referencias y hashes de insumos, parámetros tipados y unidades, validación/preflight, runtime y política efectivos, efectos previstos y destino, cotas y plazo, identidad de cancelación y esquema de salida. Revisar datos y permisos de nuevo antes del despacho. |
| Resultado de herramienta científica | ID del intento y recibo, estado terminal y etapa fallida, insumos, parámetros, versión y backend efectivos, referencias a datasets/métricas/derivados y sus hashes/unidades, evidencia y limitaciones, efectos reales y limpieza. Distinguir cancelación solicitada/efectiva, resultado parcial, obsoleto y entrega tardía. Revisar aparte cualquier envío remoto del resultado. |
| Adaptador de backend agéntico | Consultar capacidades y estado de conexión sin exponer secretos, abrir/reanudar una sesión del perfil y proyecto autorizados, iniciar turno con revisión de política, contexto y prompts congelados, emitir eventos tipados de progreso/propuesta/resultado asociados a sesión y turno, tramitar solicitudes de autorización vía host, cancelar y cerrar. Registrar ruta, modelo, estado, errores y procedencia. Reanudación y reintento verifican identidad, vigencia y permisos, sin repetir efectos. Aplicar cambios y ejecutar métodos son responsabilidades del host. |

La propuesta de cambio y el resultado de una herramienta son datos. El host
construye el permiso desde sus propios contratos. Un adaptador fake debe
ejercitar el mismo flujo sin dependencias remotas. Las rutas de L0–L7 mantienen
su política vigente de texto revisable. Después de L7 harán falta el catálogo
instalado, validadores existentes, servicio de aplicación/editor, workers
acotados y, para Codex, un runtime opcional con versión y aislamiento
calificados. La implementación de esas piezas tiene puertas propias.

### Aplicación supervisada de fuentes

1. El usuario inicia creación o modificación y elige destino. El host admite
   únicamente fuentes propias del usuario en un proyecto autorizado.
   Las declaraciones mantienen autoridad declarativa en Standard.
   Python y notebooks propios usan Advanced. Si el destino es generado o la
   autoridad es dudosa, se rechaza la aplicación y, si consta, se señala la
   declaración de origen. El código interno de PyxCybSim queda fuera de alcance.
2. Capturar revisión guardada y estado del editor. Validar el candidato de
   forma inerte con los servicios actuales. Mostrar el diff exacto y completo
   de los bytes que se aplicarían, más una vista por celda para notebooks.
   Indicar validación realizada, fallos y verificaciones pendientes. Una
   validación fallida impide aplicar. Un chequeo estático aprobado conserva
   explícitamente sus límites científicos y de ejecución.
3. **Crear** exige permiso de alta para esa ruta y creación exclusiva que
   falle si apareció el archivo. **Modificar** exige aprobar el reemplazo
   exacto, con coincidencia de revisión al escribir y respaldo recuperable.
   En ambos casos, revalidar raíz, identidad, propiedad, ruta y sesión de
   edición. Bloquear al detectar cambios en disco, buffer sucio, sesión
   activa incompatible o cambio de permisos. Preparar y verificar en
   almacenamiento temporal del destino y publicar de forma atómica para un
   solo archivo. Rechazar o cancelar antes de aplicar conserva los originales.
4. Actualizar árbol y editor desde disco. Si falla el guardado o la
   sincronización, registrar el estado real y ofrecer recuperación. Restaurar
   la revisión previa o retirar una creación solo si coincide la identidad
   aplicada y el editor sigue compatible. Un cambio posterior se conserva
   junto al respaldo y se presenta como conflicto. Aplicar o revertir no
   ejecuta código, lanza regeneraciones ni fabrica resultados de ejecución.

### Autoridad científica y procedencia

- `.modelspec` → parser/IR → validación → lowering/codegen → módulo derivado →
  simulación. `.experimentspec` → parser/IR → validación/binding → lowering →
  ejecución → datasets → métricas. Petición externa → OpenModelica/FMU →
  outcome → puente/exportación. Reusar las fronteras y sus diagnósticos.
- Preservar unidades/dimensiones, estados/entradas, observables y convenciones
  `K[destino, origen]`, dosis e infusiones, saltos y ZOH, mallas y tiempos,
  configuración del solver, definiciones/agrupación de métricas, propiedad de
  declaraciones, artefactos derivados e identidad de backend. Un Cmax de perfil
  es máximo **muestreado**; AUC de series externas, AUC nativa y PKNCA tienen
  contratos distintos. La guía no autoriza conversiones o interpolaciones
  implícitas ni invención de metadatos.
- Mantener hechos registrados/verificados, declaraciones explícitas,
  inferencias justificadas e incógnitas, incluso en conflicto. Distinguir valor
  observado, cálculo determinista, interpretación LLM, hipótesis, simulación
  validada, fake-first, ejecución real y afirmación sin sustento. Un hash
  acredita la captura que identifica. Atribuirla al productor requiere
  evidencia de ejecución. El autor retiró la ampliación sistemática
  `RDX3-RESULT-PROVENANCE-01` el 30-11-2026. La falta de procedencia
  histórica limita afirmaciones concretas; permite análisis justificado con
  datos utilizables y premisas suficientes. [Política C3](c3_p0_procedencia_resultados.md#política-c3-policy-01).

## Incrementos y aceptación

Registro histórico anterior a la reorientación de A1. Los alcances vigentes
se definen en [Reorientación autorizada de A1](#reorientación-autorizada-de-a1).

El orden es **A-P0 → L7 → aprobación LLM Code-Readiness → A1 → A2 → A3 → A4**.
AX queda diferida. La aceptación global UX2 (G0 del prompt original) consta
en el [roadmap LLM, §37.44](../pyxcybsim_llm_v1_roadmap.md#3744-global-l6-ux2-author-acceptance-and-publication-authorization-2026-11-07)
y precede a UX3 y C3. A-P0 entrega los contratos conceptuales (G1). L7
califica el producto vigente (G2) y sus evidencias sustentan la
[aprobación de readiness (G3)](../pyxcybsim_llm_v1_roadmap.md#11-validation-strategy-and-exact-llm-code-readiness-gate).
Solo con ambos cierres y autorización por campaña se inicia G4. En el
programa original, A era autoría, B ejecución científica y E el backend
Codex. A1/A2 entregan A y A3/A4 entregan B. E se adelanta a A1 para que la
primera experiencia de autoría sea utilizable con cuenta ChatGPT sin API
key. L7 mantiene el producto preagéntico y sus propias dependencias.

### A1 — Autoría declarativa supervisada con Codex

Primera entrega vertical en Workbench. Crear y modificar un único destino
`.modelspec` LINEAR de propiedad del usuario con la familia instalada
`modelspec_linear`. Reusar las propuestas de L5, la validación declarativa
inerte y las superficies UX3/C3. Acotar futuros editables al servicio de
asistencia y aplicación, fronteras de editor/árbol, adaptador, UI, ayuda y
pruebas. Parsers, motores, métricas y productores se consultan desde sus
interfaces existentes.

Tras el cierre de L7/readiness y la autorización de A1, calificar primero
el límite de conectividad y la sesión mediante un adaptador fake. Dentro
de A1, calificar tempranamente un turno remoto mínimo con la ruta oficial
ChatGPT en un entorno aislado, tras autorización propia de autenticación,
instalación opcional cuando corresponda y envío de prueba. Completar después
el recorrido de propuesta, validación, diff, Apply, sincronización y recibo.
Codex propone contenido estructurado inerte. El usuario revisa un único
destino y el host aplica. La primera entrega no invoca herramientas
científicas ni ejecuta/importa código de usuario.

**Aceptación.** Alta y modificación correctas con fake y recorrido
representativo con una cuenta elegible en Windows, sin clave API heredada.
Probar declinación, destino ocupado, revisión cambiada, buffer sucio,
destino ajeno/derivado o fuera de raíz, cancelación, fallo y recuperación,
propuesta hostil y ausencia de cambios colaterales. Mantener pregunta libre,
perfiles previos e interfaces nativas. Exigir revisión independiente de
seguridad, científica y técnica, smoke nativo y calificación del delta
instalado en las formas D1/D2 admitidas. Fake y ruta con clave tienen
evidencia propia. Si falla la ruta ChatGPT o su aislamiento, A1 queda
pendiente de aceptación. Los casos y límites de autenticación se detallan en
la sección Codex.

**A1 — IN PROGRESS / FIRST FAKE-FIRST INCREMENT VALIDATED.**
Campaña iniciada en `codex/a1-supervised-linear`
desde `450725eabded9506ef96955c6386563901ec89ff`. Se verificó el mismo
SHA en el `main` local, `origin/main` y GitHub. El editable compartido
`om_env` apunta deliberadamente al worktree `notes/worktrees/a1-supervised-linear`.

El incremento fake presenta una única declaración LINEAR, su guía instalada,
el input, el diff completo y la validación estática en Workbench. El backend
simulado devuelve la especificación completa que el usuario proporciona.
El host mantiene la autoridad sobre la selección, valida y vuelve a comprobar
la identidad y la revisión al aplicar. El editor y el árbol usan los servicios
existentes. El recibo en Review / Audit documenta el resultado de la operación.
La publicación en Windows usa renombrado exclusivo para el candidato. En una
modificación, el renombrado previo del original deja una ventana de ausencia.
El respaldo conserva esa revisión. Si el nombre vuelve a ocuparse, el host
preserva el archivo concurrente y comunica la ubicación del respaldo. La
calificación adversarial de Windows sigue siendo una puerta de aceptación.

La base focal obtuvo 128 pruebas PASS. La calificación del incremento obtuvo
209 PASS, incluidas 23 pruebas A1 de archivos Windows y Workbench Qt offscreen.
Los casos cubren alta, modificación, declinación, cancelación, cambios de
revisión e identidad, editor sucio, competición por el destino, enlaces,
fuente inválida, respuesta incoherente, fallo y recuperación. El alcance
incluye regresión de L5, previews, consentimiento, editor y árbol. La
proyección instalada y el ciclo documental pasaron. Los comandos y sus
salidas constan en los logs del worktree bajo `notes/agent-runs/2026-11-22/`.
El recibo focal final es
`pytest_sandbox_tests_test_a1_source_authoring.py_tests_gui_test_workbench_a1_source_authoring.py_tests_test_ll_011824.log`
(salida 0). Esta evidencia corresponde a desarrollo con fake y Qt offscreen.

#### Próxima decisión dentro de A1

Ruta candidata: Codex app-server nativo por stdio, `codex-cli 0.167.1`,
[release oficial `rust-v0.167.1`](https://github.com/openai/codex/releases/tag/rust-v0.167.1).
El binario local WinGet consultado tiene SHA-256
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`.
Su esquema v2 se exportó con un entorno dedicado y sin arrancar el servidor.
El SHA-256 del esquema es
`b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d`.
El esquema acredita las formas de `initialize`, `thread/start`,
`turn/start`, `turn/interrupt` y las notificaciones terminales.
El flujo oficial usa OAuth con PKCE y consentimiento de uso del plan.
El proceso dedicado recibe solo el token de acceso, con proveedor Responses
en `https://api.openai.com/v1`. El catálogo de modelos no acredita
elegibilidad para inferencia.
[Flujo oficial de cuenta ChatGPT](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server) ·
[Condiciones de preview](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations).

##### Calificación offline autorizada el 22-11-2026

**A1 — IN PROGRESS / OFFLINE QUALIFICATION BLOCKED AT NETWORK EVIDENCE.**
Las huellas del ejecutable y del esquema coinciden con el pin. La sonda de
ingeniería local está en `tools/agent/a1_codex_offline.py` y sus auxiliares.
El contrato de autoría y Apply de Workbench conserva el flujo fake calificado.

- **Transporte simulado.** 20 casos verificaron stdio, correlación de IDs,
  cancelación, exclusión de eventos tardíos, mensajes inválidos, plazos y
  desconexión. El controlador delimita los métodos admisibles en la sonda
  real y rechaza peticiones de herramientas o aprobación del servidor.
  La regresión de autoría añadió 23 casos PASS.
- **Windows con ejecutables señuelo.** Windows 10.0.26300 confirmó, antes de
  reanudar los procesos, un AppContainer efímero con SID esperado, cero
  capacidades, la política de hijos activa y un Job Object con límite de un
  proceso y terminación al cerrar. El arranque desacoplado resolvió el
  `0xC0000142` del arranque inicial. Dentro de la cápsula se verificó escritura
  permitida en estado temporal, lectura y escritura denegadas para las
  fuentes examinadas y el señuelo externo, y escritura denegada para el
  ejecutable copiado. La credencial
  sintética y las variables observadas quedaron fuera del proceso. Windows
  rechazó el hijo con 367. Un señuelo en espera agotó su plazo, se terminó
  con 125 y dejó el job sin procesos. Se retiraron la cápsula y el perfil.
- **Red y binario real.** El control positivo nativo conectó a los listeners
  locales IPv4 e IPv6. Dentro del AppContainer, `WSAStartup` devolvió 10107 y
  ambas familias devolvieron 10093 antes de `connect`. Los listeners quedaron
  vacíos. Eso acredita el fallo de inicialización de Winsock en esta cápsula.
  La denegación efectiva de una conexión por la política de red sigue sin
  demostrarse. La sonda se cerró antes de arrancar Codex. La evidencia nueva
  sobre el binario real es la identidad de bytes y del esquema, sin sesión,
  handshake, turnos ni autenticación.

En las filas siguientes, `P` representa el prefijo
`conda run --no-capture-output -n om_env python tools/agent/`. Los logs
están en `notes/agent-runs/2026-11-22/` del worktree A1.

| Comando | Código y log |
| --- | --- |
| `P run_tests.py --scope sandbox --paths tests/test_a1_codex_offline_transport.py tests/test_a1_source_authoring.py tests/gui/test_workbench_a1_source_authoring.py` | 0, 43 PASS, `pytest_sandbox_tests_test_a1_codex_offline_transport.py_tests_test_a1_source_authoring.py_tests_gui_test_workb_095504.log`. |
| `P run_monitored.py --label a1_codex_offline --hard-timeout 150 -- python -m tools.agent.a1_codex_offline --binary $a1Binary --schema notes/agent-runs/2026-11-22/a1-codex-0.167.1/schema/codex_app_server_protocol.v2.schemas.json --msvc $a1Compiler --sdk $a1Sdk --sdk-version 10.0.22621.0` | 1 en la puerta de red, `a1_codex_offline_095334.log`. El log conserva las rutas expandidas de WinGet, MSVC 14.40.33807 y Windows Kits. |
| `P run_monitored.py --label a1_offline_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py` | 0, `a1_offline_lifecycle_095504.log`. |
| `git diff --check` | 0. |

Para continuar A1, el autor puede elegir un host Windows limpio para
repetir el pin y la sonda con evidencia independiente del bloqueo de red,
o una VM Windows aislada sin NIC, carpetas compartidas ni credenciales del
host con un canal stdio de control. Cualquier acceso posterior del proceso
al proveedor requiere verificar el mecanismo de egreso autorizado con un
transporte simulado antes de tratarlo como apto para el turno real. Mantener
el runtime opcional y sin descargas automáticas. La instalación de nuevas
dependencias y la autenticación requieren su propia decisión.

##### Diagnóstico de Winsock y segunda calificación offline

**A1 — IN PROGRESS / PARTIALLY QUALIFIED.** La puerta de red efectiva y el
arranque del app-server siguen bloqueados. Esta iteración conserva
`codex-cli 0.167.1`, las dos huellas fijadas y el flujo fake de Workbench.
Los cambios se limitan al lanzador y la sonda de ingeniería, sus regresiones
y este registro.

En Windows `10.0.26300.0` x64, el señuelo usa la `ws2_32.dll` de System32,
`WSADATA` de 408 bytes y `WSAStartup(MAKEWORD(2, 2), &data)`. El código
proviene del retorno directo de `WSAStartup`. El lanzador crea un perfil
efímero, concede RX al ejecutable y al área de trabajo del perfil, y
modificación solo al estado de baja integridad. Inicia con
`STARTUPINFOEX`, tres handles de stdio, proceso suspendido y desacoplado de
la consola, opt-out de All Application Packages y entorno por allowlist.
Antes de reanudar verifica SID del perfil, capacidades, integridad
`S-1-16-4096` y política de hijos. El Job Object mantiene límite de un
proceso y terminación al cerrar. Ninguna variante usó una exención de
loopback.

| Contexto nativo | Catálogo Winsock | WSAStartup | Socket IPv4/IPv6 | Connect y listener |
| --- | --- | --- | --- | --- |
| Control ordinario del host, sin rol administrador efectivo | 14 protocolos, claves legibles | 0, versión 2.2 | 0 / 0 | 0 / 0, ambas conexiones locales aceptadas |
| LPAC de A1, 0 capacidades | Enumeración -1 con error 8, cuatro claves y dos consultas mínimas denegadas con 5 | 10107 | 10093 / 10093 | Sin llamada a connect, listeners vacíos |
| LPAC diagnóstico, solo `privateNetworkClientServer` (`S-1-15-3-3`) | Mismo resultado que LPAC de A1 | 10107 | 10093 / 10093 | Sin llamada a connect, listeners vacíos |

**Causa probable.** Winsock falla al inicializar con acceso insuficiente a
sus catálogos de protocolo y espacio de nombres en este LPAC. La denegación
se reproduce incluso con `KEY_QUERY_VALUE`. En las cuatro DACL examinadas,
la única ACE encontrada entre All Application Packages, All Restricted
Application Packages y la capacidad privada fue una concesión heredada
`ReadKey` a All Application Packages (`S-1-15-2-1`). Este es el grupo del
que excluye al proceso el opt-out de LPAC. La capacidad privada por sí sola
no cambió el acceso. Falta una traza de la llamada interna que origina
`10107`. Se confirmó el fallo antes de `connect`; esa evidencia no
atribuye una denegación a WFP ni establece el estado de una ruta
no-loopback. Los servicios BFE y Windows Firewall estaban activos.
[Inicio de Winsock](https://learn.microsoft.com/en-us/windows/win32/api/winsock/nf-winsock-wsastartup) ·
[Códigos Winsock](https://learn.microsoft.com/en-us/windows/win32/winsock/windows-sockets-error-codes-2) ·
[LPAC](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer) ·
[Separación de loopback y no-loopback](https://learn.microsoft.com/en-us/windows/security/operating-system-security/network-security/windows-firewall/troubleshooting-uwp-firewall).

La repetición estricta confirmó los señuelos de archivos, credenciales e
hijos, la terminación 125 con cero procesos y la limpieza del perfil y la
cápsula. El lanzador diagnóstico reserva la capacidad privada al señuelo
sintético. La puerta de Codex queda cerrada también si pasa solo loopback.
No se inició el ejecutable real ni se modificaron el catálogo, ACL del
host ni reglas de firewall.

En los comandos siguientes, `P` representa
`conda run --no-capture-output -n om_env python tools/agent/`.
`ARGS` expande a
`--binary $a1Binary --schema notes/agent-runs/2026-11-22/a1-codex-0.167.1/schema/codex_app_server_protocol.v2.schemas.json --msvc $a1Compiler --sdk $a1Sdk --sdk-version 10.0.22621.0`.
Los logs del worktree en `notes/agent-runs/2026-11-22/` conservan las
rutas expandidas de WinGet, MSVC 14.40.33807 y Windows Kits.

| Comando | Código y evidencia |
| --- | --- |
| `P run_monitored.py --label a1_winsock_env --hard-timeout 120 -- python tools/agent/env_check.py` | 0, PASS, `a1_winsock_env_102118.log`. |
| `P run_monitored.py --cwd notes --label a1_winsock_import_origin --hard-timeout 120 -- python -c "import sys,core,importlib.metadata as m; print(sys.executable); print(core.__file__); print(m.distribution('PyxCybSim').read_text('direct_url.json'))"` | 0, editable A1 verificado desde `notes/`, `a1_winsock_import_origin_103141.log`. |
| `P run_monitored.py --label a1_winsock_matrix --hard-timeout 150 -- python -m tools.agent.a1_codex_offline ARGS --diagnose-winsock` | 0, matriz nativa completa, `a1_winsock_matrix_102813.log`. La pasada inicial sin consultas mínimas queda en `a1_winsock_matrix_102507.log`. |
| `P run_monitored.py --label a1_winsock_strict --hard-timeout 150 -- python -m tools.agent.a1_codex_offline ARGS` | 1, puerta nativa de red bloqueada, `a1_winsock_strict_102814.log`. |
| `P run_monitored.py --label a1_winsock_host_readonly_pwsh --hard-timeout 100 -- $a1Pwsh -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-22/a1-winsock-host-readonly.ps1` | 2, DACL locales corroboradas e inventario Hyper-V bloqueado, `a1_winsock_host_readonly_pwsh_102949.log`. Se conserva `a1_winsock_host_readonly_102814.log` del intento con Windows PowerShell. |
| `P run_tests.py --scope sandbox --paths tests/test_a1_codex_offline_transport.py tests/test_a1_source_authoring.py tests/gui/test_workbench_a1_source_authoring.py` | 0, 54 PASS, `pytest_sandbox_tests_test_a1_codex_offline_transport.py_tests_test_a1_source_authoring.py_tests_gui_test_workb_102813.log`. |
| `P run_monitored.py --label a1_winsock_doc_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py` | 0, `a1_winsock_doc_lifecycle_103142.log`. |
| `git diff --check` | 0. |

**Siguiente autorización.** El contexto efectivo no tiene permisos para
inventariar Hyper-V. La VM queda sin arrancar y sin cambios. Facilitar un
contexto de administración de Hyper-V ya autorizado para la VM existente,
sin entregar ni reutilizar credenciales. Con ese acceso, identificar el
guest limpio, confirmar la ausencia de estado de autenticación e integración
del host, crear un checkpoint y preparar un enlace privado temporal sin
ruta externa. Repetir la matriz frente a un listener de otra máquina,
capturar la decisión de red por el proceso de prueba y restaurar la
configuración. Una eventual modificación de permisos de catálogo o del
perfil de producción exige revisión separada. Realizar el preflight de
Codex offline solo después de acreditar esa frontera.

##### Diagnóstico de registryRead y acceso administrado a Hyper-V

**A1 — IN PROGRESS / PARTIALLY QUALIFIED.** El experimento diferencial
confirma que `registryRead` resuelve `WSAStartup=10107` en el LPAC
ensayado de Windows `10.0.26300.0` x64. La prueba cambia únicamente la
capacidad en el token del señuelo entre los dos casos LPAC. Windows derivó
el SID mediante `DeriveCapabilitySidsFromName` y se verificó que el token
contenía solo ese SID de capacidad, sin capacidades de red.
[Capacidades LPAC](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer) ·
[Derivación del SID](https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-derivecapabilitysidsfromname).

| Contexto nativo | Catálogo y WSAStartup | Sockets IPv4/IPv6 | Conexión a listeners locales |
| --- | --- | --- | --- |
| Host ordinario | Lectura permitida, 14 protocolos, startup 0 | 0 / 0 | Ambas aceptadas |
| LPAC estricto, cero capacidades | Lectura denegada con 5, startup 10107 | 10093 / 10093 | Sin `connect` |
| LPAC diagnóstico, solo `registryRead` | Lectura permitida, 14 protocolos, startup 0 | 10013 / 10013 (`WSAEACCES`) | Sin `connect` |
| AppContainer ordinario, cero capacidades | Lectura permitida, 14 protocolos, startup 0 | 0 / 0 | Plazo de la sonda de dos segundos por familia, sin conexión aceptada |

El acceso observado bajo `HKLM\SYSTEM\CurrentControlSet\Services\WinSock2\Parameters`
incluye `KEY_READ` y `KEY_QUERY_VALUE` en `Protocol_Catalog9` y
`NameSpace_Catalog5`, y `KEY_READ` en sus dos `Catalog_Entries64`.
Las cuatro DACL ya concedían `ReadKey` al SID derivado de `registryRead`
y a All Application Packages. Los tres contenedores rechazaron abrir
los catálogos con `KEY_SET_VALUE` (5). Estos son los derechos y claves
comprobados, con la granularidad real de la capacidad todavía sujeta a
revisión de mínimo privilegio. `registryRead` otorga acceso de lectura a
HKLM según sus DACL. Se limitó al señuelo de diagnóstico y no se cambió
la política de producción, ninguna DACL del registro ni el firewall.
[Alcance documentado de `registryRead`](https://learn.microsoft.com/en-us/windows/win32/secauthz/createprocessinsandbox).

El `10013` del LPAC diagnóstico acredita una denegación nativa al crear
los sockets TCP ensayados, tras una inicialización válida. El AppContainer
ordinario sí llamó a `connect`. El plazo local de la sonda es una
observación del ensayo. La consulta estrictamente filtrada por PID y
puerto a eventos WFP 5157 de ese caso devolvió
`UnauthorizedAccessException`. No se activó auditoría. La atribución
de la decisión a WFP y la denegación frente a otro endpoint siguen
pendientes. No hubo excepciones de loopback.
[Diagnóstico de eventos WFP](https://learn.microsoft.com/en-us/windows/security/operating-system-security/network-security/windows-firewall/filter-origin-documentation).

Los señuelos de los tres contenedores conservaron los contenidos protegidos,
denegaron la lectura de la credencial sintética y la escritura del ejecutable
copiado, observaron cero claves de credenciales heredadas, rechazaron
procesos hijos con 367 y escribieron solo el señuelo previsto en estado
temporal. El AppContainer
ordinario leyó el archivo de prueba concedido a All Application Packages.
Los LPAC recibieron 5 en esa misma lectura. Se verificó terminación 125
por plazo con cero procesos activos, retirada de perfiles y cápsulas, y
regresión de la sonda estricta sobre las fuentes examinadas.

Hyper-V volvió a rechazar `Get-VM` con el contexto de elevación administrada.
El rol administrador efectivo seguía deshabilitado. No se inició ni modificó
la VM, no se creó checkpoint, switch ni adaptador y no hubo configuración
que restaurar. Las dos huellas de `codex-cli 0.167.1` y el esquema v2
coincidieron. El preflight real sigue bloqueado antes de iniciar Codex.

`P` y `ARGS` conservan las expansiones anteriores. Los logs del worktree
recogen los argumentos completos y están en `notes/agent-runs/2026-11-22/`.

| Comando | Código y resultado |
| --- | --- |
| `P run_monitored.py --label a1_registry_env --hard-timeout 120 -- python tools/agent/env_check.py` | 0, PASS, `a1_registry_env_104408.log`. |
| `P run_monitored.py --cwd notes --label a1_registry_import_origin --hard-timeout 120 -- python -c "import sys,core,importlib.metadata as m; print(sys.executable); print(core.__file__); print(m.distribution('PyxCybSim').read_text('direct_url.json'))"` | 0, editable A1, `a1_registry_import_origin_105341.log`. |
| `P run_monitored.py --label a1_registry_matrix --hard-timeout 150 -- python -m tools.agent.a1_codex_offline ARGS --diagnose-winsock` | 0, cuatro casos nativos, `a1_registry_matrix_104954.log`. Se conserva `a1_registry_matrix_104751.log`, salida 1 por plazo del proceso ordinario con el connect anterior. |
| `P run_monitored.py --label a1_registry_strict --hard-timeout 150 -- python -m tools.agent.a1_codex_offline ARGS` | 1, protecciones nativas PASS, puerta de red estricta bloqueada, `a1_registry_strict_104954.log`. |
| `P run_monitored.py --label a1_registry_policy_readonly --hard-timeout 100 -- $a1Shell -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-22/a1-registry-policy-readonly.ps1 -MatrixLog notes/agent-runs/2026-11-22/a1_registry_matrix_104954.log` | 2, DACL corroboradas y auditoría filtrada bloqueada, `a1_registry_policy_readonly_105146.log`. |
| `P run_monitored.py --label a1_registry_hyperv_inventory --hard-timeout 100 -- $a1Pwsh -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-22/a1-winsock-host-readonly.ps1` | 2, Hyper-V bloqueado, `a1_registry_hyperv_inventory_104407.log`. |
| `P run_tests.py --scope sandbox --paths tests/test_a1_codex_offline_transport.py tests/test_a1_source_authoring.py tests/gui/test_workbench_a1_source_authoring.py` | 0, 59 PASS, `pytest_sandbox_tests_test_a1_codex_offline_transport.py_tests_test_a1_source_authoring.py_tests_gui_test_workb_104953.log`. |
| `P run_monitored.py --label a1_registry_doc_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py` | 0, `a1_registry_doc_lifecycle_105341.log`. |
| `git diff --check` | 0. |

**Próxima puerta.** Disponer de un contexto con permisos efectivos para
administrar la VM existente y consultar la evidencia de red filtrada.
Repetir los controles con un checkpoint y un enlace privado temporal sin
NAT ni ruta externa, con restauración posterior. La eventual habilitación
de `registryRead` para el perfil que aloje Codex requiere decisión
explícita sobre su alcance y evidencia independiente de aislamiento. Las
reglas de autorización de Apply siguen en PyxCybSim. El app-server offline
se califica solo después de esa puerta.

Con aislamiento documentado y después de aprobación específica, proponer un
solo turno remoto sin Apply. El material de prueba consiste en la guía
efectiva, instrucciones de salida y un modelo sintético de un estado `x` y
una entrada `u` en ambas variantes. Usar `h`, `mg`, `mg/h`,
`k = 0.5 1/h`, `K[x,x] = -k`, `B[x,u] = 1` y el observable
`Amount = x`. El preview y la captura de transporte deben acreditar los
datos efectivos antes de autorizar ese envío. Excluir fuentes reales,
historial, adjuntos y rutas. La elegibilidad, el consumo y la disponibilidad
se verifican por separado. La campaña permanece en A1 hasta revisar el flujo
real, el aislamiento, la revisión independiente, el smoke nativo y el delta
D1/D2 con su dictamen de distribución y aceptación expresa del autor.

##### Calificación offline autónoma | Incremento 1

**A1 — IN PROGRESS / PARTIALLY QUALIFIED. Puerta 1 — BLOCKED.** En
Windows `10.0.26300.0` x64, la ejecución con elevación administrada
conservó `TokenElevationTypeLimited` (3). Los roles Administrators y
Hyper-V Administrators estaban inactivos en ese token. `vmms` estaba en
ejecución. `Get-VM` y `Get-VMSwitch` fallaron por separado con
`VirtualizationException`. La consulta CIM local a
`root/virtualization/v2:Msvm_VirtualSystemManagementService` devolvió cero
instancias y tampoco aportó inventario. La política UAC de solo lectura
mostró `EnableLUA=1` y `ConsentPromptBehaviorAdmin=5`. Hace falta una
sesión con permisos efectivos de Hyper-V. No hubo acceso a la VM, cambios
de adaptadores, switches o rutas, checkpoint ni acciones de restauración.

Se conserva la evidencia nativa del apartado anterior. `registryRead`
permitió al LPAC diagnóstico inicializar Winsock 2.2 y enumerar 14
protocolos. Su alcance de lectura en HKLM depende de las DACL. La apertura
con permiso de escritura en los catálogos ensayados siguió denegada.
`WSAEACCES` (10013) en `socket()` acredita la denegación de ambos sockets
TCP ensayados, IPv4 e IPv6. En ese caso no se alcanzó `connect()`. La
evidencia de archivos, credenciales sintéticas, procesos hijos, plazo y
limpieza proviene del mismo diagnóstico anterior. Quedan sin acreditar la
frontera independiente sin ruta externa y el comportamiento ante otro
endpoint. El perfil de producción sigue con cero capacidades.

Las huellas SHA-256 del ejecutable fijado `codex-cli 0.167.1` y del esquema
v2 coincidieron. Se verificaron leyendo ambos archivos. El arranque real,
el handshake y la integración local quedan pendientes de sus puertas.
Solo se modificó este registro. `om_env` sigue enlazado al worktree A1.

Los comandos se ejecutaron en `codex/a1-supervised-linear`, con base
`8ff430f0fcaf1490fa0ef88de11e3b45bd7adc33`. `P` conserva la expansión
anterior y `$a1Pwsh = (Get-Process -Id $PID).Path` resuelve el PowerShell
7.6.9 nativo. Evidencia bajo `notes/agent-runs/2026-11-22/`.

| Comando | Código, evidencia y resultado |
| --- | --- |
| `P run_monitored.py --label a1_hyperv_effective_token --hard-timeout 100 -- $a1Pwsh -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-22/a1-hyperv-effective-token.ps1` | 2, Windows nativo, inventario BLOCKED. Se conserva `a1_hyperv_effective_token_110559.log`. |
| `P run_monitored.py --label a1_hyperv_effective_cim --hard-timeout 100 -- $a1Pwsh -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-22/a1-hyperv-effective-token.ps1` | 2, Windows nativo, inventario BLOCKED con consulta CIM y política UAC. `a1_hyperv_effective_cim_110700.log`. |
| `P run_monitored.py --label a1_offline_identities --hard-timeout 120 -- $a1Pwsh -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-22/a1-offline-identities.ps1` | 0, PASS estático de identidad. `a1_offline_identities_110700.log`. |
| `P run_monitored.py --cwd notes --label a1_autonomy_import_origin --hard-timeout 120 -- python -c "import sys,core,importlib.metadata as m; print(sys.executable); print(core.__file__); print(m.distribution('PyxCybSim').read_text('direct_url.json'))"` | 0, PASS de procedencia del editable. `a1_autonomy_import_origin_110700.log`. |
| `P run_tests.py --scope sandbox --paths tests/test_a1_codex_offline_transport.py tests/test_a1_source_authoring.py tests/gui/test_workbench_a1_source_authoring.py` | 0, 59 PASS de regresión simulada y GUI offscreen. `pytest_sandbox_tests_test_a1_codex_offline_transport.py_tests_test_a1_source_authoring.py_tests_gui_test_workb_110750.log`. |
| `P run_monitored.py --label a1_autonomy_doc_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py` | 0, PASS documental. `a1_autonomy_doc_lifecycle_110923.log`. |
| `git diff --check` | 0, PASS estático del parche. |

**Reanudación.** El autor debe habilitar una sesión Windows con permisos
Hyper-V que ya posea, mediante el consentimiento UAC normal cuando
corresponda. Repetir primero el inventario de solo lectura desde esa
sesión. Con la VM identificada y su configuración preservada, calificar
el LPAC diagnóstico frente a un endpoint sintético alcanzable en una
red aislada y verificar que la VM carece de ruta externa. Restaurar la
configuración original. Un rechazo nativo en `socket()` no exige un
evento de bloqueo WFP posterior a `connect()`. La calificación real
offline y el adaptador local siguen condicionados a sus respectivas
puertas. La autenticación y el turno remoto requieren autorización aparte.

##### VM preparada | Verificación del host y sonda TCP del invitado

**A1 — IN PROGRESS / PARTIALLY QUALIFIED. Puerta 1 — BLOCKED.** El autor
preparó `PyxCybSim-D2-P1` con un adaptador en el switch Internal
`PyxCybSim-A1-Isolated` e informó de ICMP entre `192.168.250.2/30` y
`192.168.250.1/30`, sin ruta por defecto en el invitado. La ejecución
administrada observó en el host la dirección `192.168.250.1/30`, forwarding
y weak-host deshabilitados en IPv4 e IPv6 en esa interfaz y cero instancias
WinNAT. La lectura de ICS no identificó la interfaz y no corrobora por sí
sola su estado. La consulta de bindings no devolvió `ms_bridge` para ella.
El token seguía sin roles efectivos de administración. `Get-VM` y
`Get-VMSwitch` devolvieron `VirtualizationException`. Se identificó la
consola VMConnect existente por su título. Computer Use solo pudo leer
el título por la diferencia de integridad de Windows.

El listener temporal `192.168.250.1:49177` aceptó el autocontrol desde
el host. En el ensayo con origen esperado `192.168.250.2`, agotó sus
240 segundos sin aceptar una conexión. No se obtuvo salida de ejecución
del invitado. El listener cerró y se comprobó que ya no escuchaba. El
resultado no atribuye el fallo al firewall ni acredita denegación LPAC.
No se tocaron el firewall, la VM, los checkpoints ni el producto D2.

La sonda de desarrollo dispone de `--diagnose-winsock --vm-listener-port
PORT` para la topología privada preparada. Desde el invitado fija el origen
IPv4 en `192.168.250.2` y el destino en `192.168.250.1`. Exige un control
TCP ordinario positivo, registra por separado errores de inicialización,
socket, preparación y conexión, y compara dos perfiles LPAC desechables.
Para el perfil `registryRead`, requiere Winsock 2.2 y `WSAEACCES` al crear
el socket. El modo solo ejecuta señuelos sintéticos. Aún falta cruzar las
trazas del invitado con el listener del host y verificar rutas, proxies e
integración del invitado.

La regresión nativa en loopback con dos SID LPAC distintos confirmó
`10107` con cero capacidades y, con solo `registryRead`, startup 0,
14 protocolos y `10013` en ambos sockets. Los señuelos confirmaron la
protección de archivos y credenciales sintéticas, el bloqueo de procesos
hijos (367), la terminación por plazo (125, cero activos) y limpieza.
El alcance de `registryRead` sigue condicionado a DACL y limitado al
diagnóstico. Las huellas de `codex-cli 0.167.1` y del esquema v2 volvieron a
coincidir. El arranque, el handshake real y el adaptador quedan pendientes.

Worktree `codex/a1-supervised-linear`, base
`1fab2f8f02a9307ed597dc7bdaf6602cb092e2c0`. `P` y `ARGS` conservan las
expansiones previas. Logs y scripts operativos en `notes/agent-runs/2026-11-22/`.

| Comando | Código, evidencia y resultado |
| --- | --- |
| `P run_monitored.py --label a1_prepared_host --hard-timeout 90 -- $a1Pwsh -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-22/a1-prepared-vm-host.ps1` | 2, Windows nativo, host observado e inventario Hyper-V BLOCKED. `a1_prepared_host_120459.log`. |
| `P run_monitored.py --label a1_prepared_identities --hard-timeout 90 -- $a1Pwsh -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-22/a1-offline-identities.ps1` | 0, identidad estática PASS. `a1_prepared_identities_120458.log`. |
| `P run_monitored.py --cwd notes --label a1_prepared_origin --hard-timeout 90 -- python -c "import sys,core,importlib.metadata as m; print(sys.executable); print(core.__file__); print(m.distribution('PyxCybSim').read_text('direct_url.json'))"` | 0, origen editable A1 PASS. `a1_prepared_origin_120458.log`. |
| `P run_monitored.py --label a1_prepared_tcp_selftest --hard-timeout 40 -- powershell.exe -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-22/a1-vm-tcp-control.ps1 -Mode ListenerSelfTest -Port 49177 -TimeoutSeconds 5` | 0, control TCP nativo del host PASS. `a1_prepared_tcp_selftest_121537.log`. |
| `P run_monitored.py --label a1_prepared_tcp_guest --hard-timeout 255 -- powershell.exe -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-22/a1-vm-tcp-control.ps1 -Mode Listener -Port 49177 -TimeoutSeconds 240` | 1, se cerró sin conexión. Control del invitado BLOCKED. `a1_prepared_tcp_guest_121612.log`. |
| `P run_monitored.py --label a1_prepared_native_loopback --hard-timeout 150 -- python -m tools.agent.a1_codex_offline ARGS --diagnose-winsock` | 0, compilación y regresión nativa host PASS. `a1_prepared_native_loopback_121916.log`. |
| `P run_monitored.py --label a1_prepared_native_profiles --hard-timeout 150 -- python -m tools.agent.a1_codex_offline ARGS --diagnose-winsock` | 0, regresión nativa con perfiles distintos PASS. `a1_prepared_native_profiles_122044.log`. |
| `P run_tests.py --scope sandbox --paths tests/test_a1_codex_offline_transport.py tests/test_a1_source_authoring.py tests/gui/test_workbench_a1_source_authoring.py` | 1 inicial por carrera de cierre en fixture Windows, `pytest_sandbox_tests_test_a1_codex_offline_transport.py_tests_test_a1_source_authoring.py_tests_gui_test_workb_121916.log`. Tras consumir la solicitud antes del cierre, 0 y 67 PASS, simulación y GUI offscreen, `pytest_sandbox_tests_test_a1_codex_offline_transport.py_tests_test_a1_source_authoring.py_tests_gui_test_workb_122043.log`. |

**Reanudación.** Obtener acceso operativo a la consola del invitado o
ejecutar allí `powershell.exe -NoProfile -File .\a1-vm-tcp-control.ps1 -Mode GuestInventory`
para obtener adaptadores, rutas, proxies, servicios de integración y
disponibilidad de runtimes. Usar `-Mode Guest` al reabrir el listener del
host para el control TCP ordinario. El inventario Hyper-V de solo lectura debe ejecutarse en una
sesión ya autorizada para verificar la VM, el switch y la integración.
Después, con un listener activo para todo el intervalo, ejecutar la sonda
nativa privada, conservar ambas trazas y cerrar la puerta 1 antes de
considerar el arranque real. Se preservan `D2-clean-windows` y
`Pre-A1-offline-20261122`. La autenticación requiere una puerta posterior.

##### Calificación alternativa en Windows Sandbox y replay del protocolo v2

**A1 — IN PROGRESS / PARTIALLY QUALIFIED.** La sesión de trabajo carecía de
los roles efectivos Administrators y Hyper-V Administrators y de PSSessions
reutilizables. Windows PowerShell 5.1 expuso `Invoke-Command -VMName` y
`Copy-VMFile`. PowerShell Direct exige acceso de administrador de Hyper-V y
autenticación del invitado. `Copy-VMFile` es un canal de transferencia. Las
cuatro pruebas TCP sin autenticación de WinRM, SSH y RDP, ligadas a
`192.168.250.1` con destino `192.168.250.2`, agotaron el plazo. Esto no
identifica qué servicios están activos. Computer Use volvió a confirmar
la diferencia de integridad de VMConnect. El inventario y el control TCP
independientes de `PyxCybSim-D2-P1` quedan pendientes. Sus checkpoints y
configuración se preservaron. [PowerShell Direct](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/powershell-direct).

**Puerta 1, alternativa offline — PASS.** Se reutilizó el patrón de
[Windows Sandbox sin red documentado en UX2](../validation/assistant_ux2_m_r_mathjax_integration.md).
El invitado desechable Windows 11 `10.0.26100.0` mostró cero adaptadores
activos y cero rutas por defecto. Las siete entradas observadas pertenecían
al loopback (índice 200). El primer recuento supuso erróneamente índice 1;
se conservó esa salida y se verificaron interfaz, estado y rutas completas.
El control de lectura del montaje de entrada pasó y su escritura fue
denegada. La configuración deshabilitó red, GPU y redirecciones de
portapapeles, impresoras, audio y vídeo. La entrada se montó en solo lectura
y se acotó la salida a un directorio nuevo de recibos. El subconjunto
verificado del intérprete existente de `om_env` se copió como payload, sin
instalación. El primer arranque de Python devolvió `0xC0000135`. Su tabla
PE identificó `zlib.dll`, que se añadió desde el mismo entorno.

La matriz nativa del Sandbox reprodujo el control TCP en loopback, el
`10107` del LPAC sin capacidades y la denegación `10013` en ambos sockets
TCP del LPAC con solo `registryRead`, con Winsock 2.2 y 14 protocolos. Los
señuelos confirmaron ACL, ausencia de claves de credenciales heredadas,
bloqueo de hijos, fin por plazo y limpieza. La frontera exterior sin ruta
complementa la denegación LPAC. El ensayo en Windows Sandbox no acredita
la ruta privada de la VM persistente ni todas las vías de comunicación
de un AppContainer en un sistema conectado. [Configuración Windows Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file).

**LPAC y binario real — arranque parcial.** El ejecutable y esquema v2
coincidieron con los SHA-256 fijados. `codex --version` devolvió `0.167.1`
dentro del LPAC desechable con `registryRead`. `app-server --listen stdio://
--strict-config` terminó con 101 y 0 procesos activos antes de responder
a `initialize`. La traza acotada identifica el `panic` de `gethostname`
1.1.0. La llamada nativa `GetComputerNameExW(ComputerNamePhysicalDnsHostname,
NULL, &size)` obtuvo tamaño 0 y `ERROR_ACCESS_DENIED` (5) en ambos LPAC.
El proceso ordinario y el AppContainer ordinario devolvieron `ERROR_MORE_DATA`
(234) y tamaño positivo, como corresponde a la consulta de tamaño. Ninguna
sonda conservó el valor del hostname. Desactivar explícitamente todos los
exportadores OTEL no eliminó el `panic`. [Código de gethostname 1.1.0](https://docs.rs/gethostname/1.1.0/src/gethostname/lib.rs.html).

**Protocolo real — PASS en el comparador desechable.** En Windows Sandbox
sin red, el AppContainer ordinario con cero capacidades respondió a
`initialize` y aceptó `initialized`. Conservó el Job de un proceso y
el bloqueo de hijos. El primer intento llegó a la respuesta de inicio y
se detuvo al recibir una notificación con un campo adicional. Se comparó
su forma con el `JSONRPCNotification.json` del esquema v2 verificado.
El decodificador descarta extensiones inertes y conserva el rechazo de
solicitudes del servidor y sobres ambiguos con campos de respuesta. La
repetición recibió errores correlacionados `-32600` para un método
inexistente y un interrupt de turno inexistente, observó el plazo inactivo,
terminó con 125 y dejó cero procesos activos. Otra ejecución envió una
línea JSON truncada y registró su rechazo en stderr. Los controles de
handshake y cierre volvieron a pasar. La cancelación de un turno activo
solo se comprobó en simulación. El comparador puede crear
sockets y leer el señuelo AAP que ambos LPAC protegen. La ausencia de
un adaptador externo es una garantía del invitado Windows Sandbox. Este
perfil de diagnóstico no se incorpora a producción. La puerta LPAC sigue
bloqueada antes de `initialize`.

**Replay local — PASS simulado.** `core/llm/codex_replay.py` decodifica
notificaciones JSONL de fixture usando el mismo decodificador que la sonda
stdio. Se vincula a la solicitud congelada y a los identificadores de hilo
y turno. Entrega una sola propuesta inerte tras el mensaje final y el
cierre del turno. Se verificó el rechazo de eventos ajenos o tardíos,
solicitudes de herramientas, estados incompletos y candidatos inválidos,
y la cancelación. Workbench conserva el backend fake. El flujo existente
valida la fuente y exige Apply del host. El replay no abre procesos,
sockets ni archivos. No se probó un turno alimentado por proveedor.

El worktree parte de `173fc7541e65266fb038cc23edfef3c209a98925` y conserva
el editable `om_env`. Las trazas están bajo `notes/agent-runs/2026-11-22/`.

`D` representa `notes/agent-runs/2026-11-22`. `STAGE(label,payload)` se
expande a `P run_monitored.py --label label --hard-timeout 110 -- python -m notes.agent-runs.2026-11-22.a1-stage-wsb --output D/payload --guest D/a1-wsb-guest.py --binary $a1Binary --schema D/a1-codex-0.167.1/schema/codex_app_server_protocol.v2.schemas.json --compiler $a1Compiler --sdk $a1SDK`.
`WSB(label,output,mode,payload)` se expande a `P run_monitored.py --label label --hard-timeout 125 -- powershell.exe -NoLogo -NoProfile -NonInteractive -File D/a1-sandbox-witness.ps1 -Output D/output -Workload mode -Payload D/payload`.
Las rutas absolutas y las huellas de cada payload constan en los logs.

| Comando o grupo de intentos | Salida y evidencia |
| --- | --- |
| `P run_monitored.py --label a1_guest_channel_inventory --hard-timeout 45 -- powershell.exe -NoLogo -NoProfile -NonInteractive -File D/a1-guest-channel-inventory.ps1` | 0, diagnóstico host, acceso a VM BLOCKED, `a1_guest_channel_inventory_122847.log`. |
| `P run_monitored.py --cwd notes --label a1_channel_import_origin --hard-timeout 80 -- python -c "import sys,core,importlib.metadata as m; print(sys.executable); print(core.__file__); print(m.distribution('PyxCybSim').read_text('direct_url.json'))"` | 0, editable A1 PASS, `a1_channel_import_origin_122847.log`. |
| `P run_monitored.py --label a1_sandbox_witness --hard-timeout 120 -- powershell.exe -NoLogo -NoProfile -NonInteractive -File D/a1-sandbox-witness.ps1 -Output D/a1-sandbox-witness-01` | 2, filtro por índice de loopback incorrecto, `a1_sandbox_witness_123211.log`. |
| Mismo comando con `--label a1_sandbox_routes` y `-Output D/a1-sandbox-witness-02` | 0, fronteras de red y montaje PASS, `a1_sandbox_routes_123455.log`. |
| `STAGE(a1_wsb_stage,a1-wsb-payload)` y `WSB(a1_wsb_native,a1-wsb-native-01,native,a1-wsb-payload)` | 0 y `-1073741515` (`0xC0000135`), `a1_wsb_stage_123744.log`, `a1_wsb_native_123832.log`. |
| `STAGE(a1_wsb_stage_zlib,a1-wsb-payload-02)` y `WSB(a1_wsb_native_zlib,a1-wsb-native-02,native,a1-wsb-payload-02)` | 0 y 0, matriz nativa PASS, `a1_wsb_stage_zlib_123939.log`, `a1_wsb_native_zlib_123945.log`. |
| `WSB(a1_wsb_real_offline,a1-wsb-real-01,codex,a1-wsb-payload-02)` | 1, LPAC, app-server 101 antes del handshake, `a1_wsb_real_offline_124049.log`. |
| `STAGE(a1_wsb_stage_stderr,a1-wsb-payload-03)` y `WSB(a1_wsb_real_stderr,a1-wsb-real-02,codex,a1-wsb-payload-03)` | 0 y 1, LPAC, stderr acotado identifica `gethostname`, `a1_wsb_stage_stderr_124210.log`, `a1_wsb_real_stderr_124217.log`. |
| `STAGE(a1_wsb_stage_hostname,a1-wsb-payload-04)` y `WSB(a1_wsb_hostname_matrix,a1-wsb-hostname-01,native,a1-wsb-payload-04)` | 0 y 0, comparación nativa de `GetComputerNameExW` PASS, `a1_wsb_stage_hostname_124351.log`, `a1_wsb_hostname_matrix_124358.log`. |
| `STAGE(a1_wsb_stage_no_otel,a1-wsb-payload-05)` y `WSB(a1_wsb_real_no_otel,a1-wsb-real-03,codex,a1-wsb-payload-05)` | 0 y 1, mismo panic con OTEL explícitamente desactivado, `a1_wsb_stage_no_otel_124507.log`, `a1_wsb_real_no_otel_124545.log`. |
| `STAGE(a1_wsb_stage_comparator,a1-wsb-payload-06)` y `WSB(a1_wsb_real_comparator,a1-wsb-real-04,codex_compare,a1-wsb-payload-06)` | 0 y 1, rechazo de notificación después de respuesta a `initialize`, `a1_wsb_stage_comparator_124730.log`, `a1_wsb_real_comparator_124737.log`. |
| `STAGE(a1_wsb_stage_notification,a1-wsb-payload-07)` y `WSB(a1_wsb_real_notification,a1-wsb-real-05,codex_compare,a1-wsb-payload-07)` | 0 y 1, diagnóstico de campo extra con `params` objeto, `a1_wsb_stage_notification_124939.log`, `a1_wsb_real_notification_124945.log`. |
| `STAGE(a1_wsb_stage_v2_metadata,a1-wsb-payload-08)` y `WSB(a1_wsb_real_v2_metadata,a1-wsb-real-06,codex_compare,a1-wsb-payload-08)` | 0 y 0, handshake y controles reales PASS en comparador, `a1_wsb_stage_v2_metadata_125154.log`, `a1_wsb_real_v2_metadata_125200.log`. |
| `STAGE(a1_wsb_stage_malformed,a1-wsb-payload-09)` y `WSB(a1_wsb_real_malformed,a1-wsb-real-07,codex_compare_malformed,a1-wsb-payload-09)` | 0 y 0, rechazo de JSON truncado y recuperación PASS en comparador, `a1_wsb_stage_malformed_125351.log`, `a1_wsb_real_malformed_125358.log`. |
| `P run_tests.py --scope sandbox --paths tests/test_a1_codex_offline_transport.py tests/test_a1_source_authoring.py tests/gui/test_workbench_a1_source_authoring.py` | 0, 80 PASS, replay, transporte simulado, autoría y GUI offscreen, `pytest_sandbox_tests_test_a1_codex_offline_transport.py_tests_test_a1_source_authoring.py_tests_gui_test_workb_125646.log`. Se conservan los pases previos de 78 y 80 en los logs `123832` y `125350`. |
| `P run_monitored.py --label a1_wsb_cleanup --hard-timeout 90 -- powershell.exe -NoLogo -NoProfile -NonInteractive -File D/a1-wsb-cleanup.ps1` | 0, se verificó el cierre y se retiraron nueve copias de payload, conservando recibos, `a1_wsb_cleanup_125532.log`. |
| `P run_monitored.py --label a1_guest_changed_ruff_final --hard-timeout 90 -- $a1LintPython tools/agent/check_changed_ruff.py --base 173fc7541e65266fb038cc23edfef3c209a98925 core/llm/_codex_frames.py core/llm/codex_replay.py tools/agent/_a1_codex_stdio.py tools/agent/a1_codex_offline.py tests/test_a1_codex_offline_transport.py tests/test_a1_source_authoring.py` | 0 con el Python base de Anaconda y su Ruff existente, cero diagnósticos nuevos, `a1_guest_changed_ruff_final_125646.log`. Se conservan `a1_guest_changed_ruff_125349.log` (1, Ruff ausente en `om_env`) y `a1_guest_changed_ruff_existing_125507.log` (1, orden de imports corregido). |
| `P run_monitored.py --label a1_guest_doc_lifecycle --hard-timeout 90 -- python tools/agent/check_notes_lifecycle.py` y `git diff --check` | 0, comprobaciones documentales y de parche PASS, `a1_guest_doc_lifecycle_125645.log`. |

**Reanudación.** Mantener el replay y la calificación alternativa como
evidencia reproducible. Antes de activar una ruta real en producción,
recalificar una corrección soportada que permita inicializar con el LPAC
previsto y conserve su alcance de permisos. Cualquier cambio del binario
fijado o de la política de producción requiere decisión explícita. La
autenticación y el turno real siguen sujetos a autorización aparte.

##### Inventario de D2 por PowerShell Direct

El PowerShell autorizado del autor en el host devolvió `Running` y
`Operating normally` para `PyxCybSim-D2-P1`. En esa consola ejecutó
`Invoke-Command -VMName 'PyxCybSim-D2-P1' -FilePath D/a1-vm-tcp-control.ps1 -ArgumentList GuestInventory`
y conservó `a1-d2-direct-20261122-133614-131.log`. El recibo del invitado
`PYXCYBS-KJEDJTN`, Windows `10.0.26200.0`, confirma un único adaptador
activo, `Ethernet 3` (16), `192.168.250.2/30` e IPv6 link-local. La tabla
observada tiene cero rutas por defecto. Los controles de proxy devolvieron
deshabilitado o ausente, con WinHTTP directo. El inventario del invitado
pasa para la sesión autenticada del autor. Esta sesión de Codex sigue sin
el rol de administración del host. La prueba no modifica firewall, VM ni
checkpoints.

El comando `& D/a1-d2-tcp-direct.ps1` coordina una sesión PowerShell
Direct, una conexión ordinaria desde el invitado y la aceptación en el
listener acotado a `192.168.250.1:49177`. El script comprueba ambos extremos
de la conexión y cierra recursos. Primero se verificó el autocontrol del
host con `P run_monitored.py --label a1_d2_tcp_direct_selftest_fixed --hard-timeout 40 -- powershell.exe -NoLogo -NoProfile -NonInteractive -File D/a1-d2-tcp-direct.ps1 -SelfTest`,
salida 0 y `a1_d2_tcp_direct_selftest_fixed_134046.log`. Se conserva el
intento `a1_d2_tcp_direct_selftest_134012.log`, salida 1 por una combinación
de parámetros de `Tee-Object` incompatible con Windows PowerShell 5.1.
El primer ensayo remoto, `a1-d2-tcp-guest-20261122-134124-781.jsonl`, también
verificó en el host `A1-Test-NIC` conectado a `PyxCybSim-A1-Isolated`
(`Internal`) y la interfaz de copia de archivos de invitado deshabilitada.
Registró el inventario y el cierre del listener, pero el lector falló al
acceder a propiedades de JSON ausentes bajo `StrictMode`. Se corrigió la
distinción de registros de inventario y TCP y se reprodujo el caso con
`-SelfTest` en Windows PowerShell 5.1 y PowerShell 7, ambas salidas 0
(`a1_d2_tcp_strict_winps_134305.log`, `a1_d2_tcp_strict_pwsh_134308.log`).
**TCP ordinario D2 — PASS.** En la repetición del mismo comando, el
invitado y el host registraron el mismo origen `192.168.250.2:49675` en
la conexión a `192.168.250.1:49177`. Se verificó el cierre del listener
en `a1-d2-tcp-guest-20261122-134447-702.jsonl`.

**Preparación de la sonda LPAC en D2.** `a1_d2_native_probe.py` reutiliza
los señuelos y sus perfiles desechables con un archivo protegido
sintético. El paquete excluye el ejecutable Codex y su esquema. Se
preparó con `P run_monitored.py --label a1_d2_stage_native --hard-timeout 110 -- python -m notes.agent-runs.2026-11-22.a1-stage-wsb --native-only --output D/a1-d2-native-payload --archive D/a1-d2-native-payload.zip --guest tools/agent/a1_d2_native_probe.py --compiler $a1Compiler --sdk $a1SDK`,
salida 0 en `a1_d2_stage_native_134753.log`. En el host, el comando
`P run_monitored.py --label a1_d2_native_fixture_local --hard-timeout 70 -- D/a1-d2-native-payload/python/python.exe -I -B D/a1-d2-native-payload/probe/guest.py --loopback-selftest`
pasó con salida 0 (`a1_d2_native_fixture_local_134803.log`). La regresión
focal de A1 dio 80 PASS y salida 0 en
`pytest_sandbox_tests_test_a1_codex_offline_transport.py_tests_test_a1_source_authoring.py_tests_gui_test_workb_134753.log`.

El comando del autor `& D/a1-d2-tcp-direct.ps1 -NativeProbe` transfiere
el paquete temporal por la sesión PowerShell Direct, verifica SHA-256
en el invitado y ejecuta solo los señuelos contra el listener privado.
El autocontrol del orquestador con `-SelfTest` pasó en el host con salida
0 (`a1_d2_native_direct_controller_135000.log`). La ejecución de la sonda
LPAC dentro de D2 queda pendiente del recibo de esa operación.

### A2 — Completar autoría de modelos y experimentos

Tras aceptar A1 y con autorización propia, completar creación **y**
modificación supervisadas de todas las filas. A2 se cierra al calificar
también el incremento de notebooks. Cada fila admite un destino por
propuesta. El alcance científico inicial por familia se acuerda con su
responsable y conserva los formatos soportados por el producto.

| Fuente de usuario | Incremento | Validación previa a Apply |
| --- | --- | --- |
| Modelo `.modelspec` | A1 LINEAR y extensión A2 a familias admitidas | Parser/IR y validador de la familia |
| Experimento `.experimentspec` | A2 fuentes declarativas | Parser/IR y reglas inertes. Binding y ejecución requieren autorización científica de A4 |
| Modelo Python `.py` | A2 fuentes Python | AST, reglas de estructura del artefacto y declaración de comprobaciones pendientes |
| Experimento Python `.py` | A2 fuentes Python | AST y revisión de capa, sin importar ni ejecutar el módulo |
| Notebook de modelo `.ipynb` | A2 incremento de notebooks | Estructura y diff por celdas y bytes. Creación de notebook completo y edición acotada de celdas autorizadas |
| Notebook de experimento `.ipynb` | A2 incremento de notebooks | Misma puerta de celdas y formato, con semántica de experimento |

Reusar editor y [sesiones de notebook](../../gui/pyxcybsim_workbench/services/notebook_session_service.py).
Conservar IDs, orden, metadatos y outputs de celdas ajenas al cambio.
Para celdas de código nuevas o modificadas, mostrar en el diff los cambios
de estado de salida exigidos por el editor, sin fabricar resultados ni
ejecutar el kernel. Probar edición y alta, conflicto, recuperación y
refresco del árbol y sesión para cada rol. Validación focal futura mediante
`run_tests.py --scope sandbox --paths` con pruebas de workflows, parser de
familia y editor afectado, y recorridos de GUI/nativos e instalados.

### A3 — Inspección y cálculo científico autorizados

Tras A2, exponer el primer catálogo tipado. Empezar con inspección de una
declaración guardada seleccionada usando parsers y validadores inertes
existentes. Mostrar diagnóstico y ubicación, revisión y alcance. Limitar
lectura a la selección y probar que el adaptador estático no importa módulos
del usuario ni abre dependencias. Añadir inspección estructurada de datasets,
métricas, resúmenes y diagnósticos admitidos. Calcular **Cmax nativo
muestreado** para un solo perfil completo como primer cálculo. Reusar
la lógica de perfil de `experiment_specs/metrics.py` y conservar el contrato de
agrupación, entradas finitas, tiempo, unidad y método. Revisar su interfaz antes
de definir la adaptación; si exige una spec ficticia o duplicar la fórmula,
solicitar al dueño de métricas una frontera estrecha sobre la misma lógica.
No alimentar el método con extractos de C3. Editables candidatos: adaptador,
validación de selección completa, autorización del host, ejecución acotada y
recibo/presentación; la modificación de la capa de métricas requiere alcance
expreso. Confirmación comprensible en Conversation, con cálculo y supuestos
visibles; Audit registra método, perfil efectivo y resultado. Límite de filas y
tiempo, cancelación y descarte tardío; cero red, escritura o recálculo implícito.
Puerta: autoriza A3 tras A2, acepta contrato y fixtures con el propietario
científico, y la calificación de su worker y de la UX en D1/D2. Pruebas de
equivalencia numérica, unidades, datos inválidos, desfase entre propuesta y
entrada, fallos y cancelación. Foco futuro: `run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py`
más el test focal del adaptador/permiso y el smoke GUI de aceptación.

### A4 — Generación derivada y ejecución científica nativa supervisadas

Tras A3, calificar por separado el lowering/codegen de un modelo y, para
un flujo inicial `.experimentspec` nativo, binding, lowering y ejecución
por los servicios propietarios. El binding puede importar código del
usuario y exige la frontera de ejecución. Declarar los derivados y
destinos autorizados, con confirmación explícita para materializar o
exportar. Conservar la declaración y sus hashes. El agente propone
operaciones de catálogo y el worker del host ejecuta con permisos acotados.
Cada propuesta fija entradas, runtime, límites, efectos y política de
limpieza. Los wrappers de desarrollo y el shell quedan fuera del producto.
Conversation muestra efectos y límites; Audit identifica revisión, destino,
runtime y fallos. Probar límites, cancelación del árbol de procesos, salida
parcial, revocación y conflictos; comprobar ausencia de cambios fuera del
alcance. La aceptación compara con la ruta científica existente, separa
preflight, resultado, validación científica y salida parcial, y prueba
denegación y cancelación en D1/D2. El autor fija el caso, sus módulos y
evidencia. Ejecución de notebooks y backends R/PKNCA, Modelica y FMU quedan
para decisiones propias. Cada ruta externa exige preflight, fake-first y
evidencia real separada antes de declarar soporte.

### AX — Integraciones opcionales y capacidades diferidas

Solo ante un flujo y frontend aceptados y un contrato nativo que el adaptador
pueda preservar. Acotar los editables a la frontera de integración y pruebas;
los servicios de permisos, evidencias, prompts y métodos siguen siendo los del
host. El autor elige tecnología, versiones, distribución y presupuesto. Gate
propio de compatibilidad, licencias, prueba de denegación e inyección, cierre de
proceso, cancelación, trazabilidad, revisión visual y funcionamiento de la base
instalada sin el adaptador. Los comandos exactos para A4/AX se fijarán en el
handoff del caso autorizado. Todos los focos de pruebas usan el prefijo
`conda run --no-capture-output -n om_env python tools/agent/` en desarrollo.
La evaluación científica avanzada (C histórico) y la iteración autónoma
(D histórico) quedan diferidas más allá del programa inicial. Solo la
experiencia con autoría, herramientas y backend justifica definir esos
casos. La revisión estática y los métodos existentes siguen formando parte
de la calificación ordinaria de cada incremento.

### Casos GUI y evidencia mínima

| Fase | Recorrido en las superficies existentes | Resultado exigido |
| --- | --- | --- |
| A1 | Conectar ChatGPT, pedir alta y luego modificación de una declaración, inspeccionar diff, declinar envío o Apply y después probar aceptación. | Ruta y guía visibles en preview/Audit, decisión por operación, borrador conservado al declinar, editor y árbol coherentes tras Apply. Pregunta libre y lectura de perfil UX3/C3 conservadas. |
| A2 | Repetir alta y modificación por rol, con archivo y notebook abiertos, editar en paralelo e inducir fallo de guardado. | Diff exacto, validación visible, conflicto sin sobrescritura, recuperación verificable y sincronización de editor. Ninguna ejecución o modificación incidental. |
| A3 | Revisar propuesta de Cmax, declinar y continuar. Aceptar una propuesta vigente; repetir con cambio de datos, unidades o argumentos; cancelar, provocar error o salida inconsistente. | Un permiso comprensible por cálculo válido. Borrador intacto al declinar; propuesta obsoleta se rehace; fallo, cancelación y salida inconsistente son visibles, con entrega tardía descartada y sin dato numérico presentado como válido. |
| A4 | Revisar código derivado o ejecución de experimento, comprobar destinos, provocar fallo parcial y cancelar. | Recibo de efectos reales y linaje de salida. La continuación requiere una nueva decisión, sin descarga, fallback, reintento ni escritura implícitos. |
| Cada incremento de interfaz | Nombres largos, ventana estrecha, Light/Dark, dock y flotante, teclado/foco, scroll y DPI 100/125 %. | Texto y acciones esenciales accesibles, navegación que conserva borrador y selección, detalle técnico bajo demanda. Smoke nativo con evidencia de vista y comportamiento, además de pruebas focales. |

## L7 — Traspaso del producto instalado

Rigen [L7](../pyxcybsim_llm_v1_roadmap.md#l7--packaging-end-to-end-qualification-and-code-readiness),
la [matriz D1/D2](../pyxcybsim_llm_v1_roadmap.md#d1d2-installed-product-acceptance--mandatory-l7-evidence),
[licencias y distribución](../pyxcybsim_licensing_and_distribution.md) y las
[puertas de binarios UX2-M-R](../validation/assistant_ux2_m_r_mathjax_integration.md#l7-binary-distribution-gates).
D1 prepara el producto portátil desde artefactos exactos. D2 copia el payload
D1 aceptado byte a byte, sin regenerar recursos ni resolver dependencias.
L7 califica el producto preagéntico. El SDK, app-server y los contratos
ejecutables futuros se califican, si se autorizan, en su propio incremento.
Antes de A1, el handoff de L7 debe entregar:

- SHA de fuente y artefactos D1/D2 aceptados, manifiestos, equivalencia y
  resultados en host limpio sin checkout ni Conda, incluido lanzamiento desde
  Start Menu y otro directorio. Rueda/payload con recursos de prompts y ayuda
  resueltos por el producto, integridad comprobada y fallo cerrado ante
  ausencia/manipulación. Identificar exactamente qué comandos y servicios están
  instalados y sus prerrequisitos.
- Procedimiento reproducible desde una revisión aprobada. Documentar en
  `README.md` instrucciones breves para revisar, regenerar y comprobar la
  proyección con `manage_prompt_projection.py`, y enlazar los comandos exactos
  de build/validación mantenidos. Fijar entradas de build y huellas de la rueda,
  JSON, pin, payload D1 y artefactos D1/D2. Comprobar la carga real del catálogo
  y el fallo cerrado ante recurso ausente/manipulado. Añadir la ruta breve de
  inicio para el usuario portátil/instalado y el enlace a la ayuda entregada.
  El README complementa la aceptación de la ayuda instalada.
- Matriz A–E de dependencias y capacidades, Workbench/Python/IPython nativo
  obligatorios, proveedor fake determinista en ambas formas y rutas reales
  exigidas por L7 (generación y embedding LOCAL/CLOUD y recorrido HYBRID).
  Evidencia real por ruta; ausencia de opcionales visible. A1 recalifica el
  delta de guía, ayuda y UX en ambos artefactos. No añadir frameworks AX a L7.
- Ubicación y permisos del estado de usuario/proyecto fuera de la instalación,
  migración, actualización, desinstalación, borrado explícito, credenciales y
  privacidad. Workers responsivos y aislamiento/cancelación con evidencia,
  incluida contención V8 posterior a compromiso según UX2-M-R. Los límites de
  proceso/heap/plazo verificados en UX2-M-R no acreditan contención de acceso
  a archivos o red. Los workers científicos requieren su propia calificación.
- Inventario y auditoría de versiones, licencias, binarios, sustitución y
  servicing de la distribución exacta (Qt/PySide6, MathJax, V8, ICU, STIX Two y
  dependencias activas), avisos y ayuda instalada aceptada. Usar en L7 las
  herramientas de freeze, auditoría, equivalencia y clean host de `packaging/`
  y `tools/agent/`. El producto no depende de esas herramientas de desarrollo.

## Codex con cuenta ChatGPT

**Propuesta de diseño a 2026-11-14.** Codex es el backend agéntico concreto
prioritario. La opción a calificar primero es app-server local por stdio con
la integración oficial **Sign in with ChatGPT** para aplicaciones elegibles.
Aborda temprano la ruta sin clave dentro de A1. El SDK Python oficial
`openai-codex` es candidato si su versión fijada permite el mismo control de
transporte, credenciales y permisos. El SDK documenta cliente síncrono/asíncrono,
estado de cuenta, login con navegador/código de dispositivo, logout, sesiones,
sandbox, streaming e interrupción. Su login gestionado y el modo experimental
`chatgptAuthTokens` de app-server son contratos distintos del proveedor
Responses para Sign in with ChatGPT. Mantener los proveedores LLM existentes
y una ruta con clave elegible de forma explícita.
[SDK oficial](https://learn.chatgpt.com/docs/codex-sdk) ·
[Referencia Python](https://github.com/openai/codex/blob/main/sdk/python/docs/api-reference.md) ·
[Ruta oficial para app-server](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server)

- **Cuenta y plan.** El flujo oficial OSS usa registro de la aplicación,
  navegador y OAuth con PKCE. Obtener el permiso de uso del plan además de
  identidad y verificar el alcance efectivamente concedido. Plus y Pro son
  ejemplos de planes actualmente documentados para cuentas elegibles.
  Verificar elegibilidad de aplicación, cuenta/workspace, modelo y límites,
  así como términos vigentes antes de cada calificación. Confirmar acceso con
  un turno completado. `model/list` puede indicar un catálogo incluido, por
  lo que no constituye prueba de acceso. Tratar expiración, revocación,
  cuota/créditos y ruta no disponible como estados visibles. La conexión no
  otorga permiso de envío, aplicación ni ejecución.
  [Integración OSS](https://developers.openai.com/siwc/token-sharing-open-source) ·
  [Límites de preview](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) ·
  [Términos](https://openai.com/policies/sign-in-with-chatgpt-terms/)
- **Sesión y cancelación.** Fijar esquema y binario. Negociar
  `initialize`/`initialized`, abrir o reanudar hilo, iniciar turno y recibir
  deltas y resultado terminal. Correlacionar eventos por sesión/turno y
  descartar los ajenos o tardíos. `turn/interrupt` solicita cancelación.
  Confirmar el estado terminal y distinguirlo de desconexión y limpieza del
  proceso. Conservar sesión aislada por perfil, workspace y proyecto.
  Reanudar solo con persistencia autorizada y comprobación de vigencia.
  Una fuente retirada o un perfil/proyecto cambiado exige preparar otro
  contexto y aislar el hilo previo. Exact Preview identifica la entrada
  efectiva del host, la ruta y la historia autorizada. Calificar el límite
  de la inferencia con un transporte de prueba que permita detectar contexto
  añadido o leído fuera del alcance antes de permitir una ruta real.
  El estado local de Codex requiere su propia política de retención, incluso
  con `store:false` en Responses. Una reversión del historial no modifica archivos.
  [Protocolo app-server](https://learn.chatgpt.com/docs/app-server)
- **Credenciales y sandbox.** Usar almacenamiento protegido del perfil y
  el proveedor Responses de la integración oficial en
  `https://api.openai.com/v1`. Pasar solo el token de acceso al entorno
  dedicado del hijo. Al renovar, reiniciar el servidor y
  aplicar la política de reanudación. Al desconectar, cerrar sesiones y
  limpiar credenciales conforme al flujo oficial. Evitar heredarlas o
  registrarlas en prompts, auditoría, archivos de proyecto o descendientes.
  Usar área de trabajo aislada con solo la captura aprobada y configuración
  propia. Bloquear herramientas, shell, red incidental, configuración
  del proyecto heredada y accesos fuera del área. Las solicitudes de
  aprobación de Codex llegan al host como propuestas y se deniegan por
  defecto. La aprobación automática del SDK y las aprobaciones del sandbox
  carecen de autoridad científica. A1 usa propuestas inertes. Las herramientas
  dinámicas experimentales no son un prerequisito del contrato del host.
  [Renovación](https://developers.openai.com/siwc/token-sharing-open-source/profiles-and-sessions) ·
  [Configuración](https://learn.chatgpt.com/docs/config-file/config-reference) ·
  [Sandbox Windows](https://learn.chatgpt.com/docs/windows/windows-sandbox)
- **Distribución Windows.** Hay artefactos upstream y ruedas oficiales
  `openai-codex-cli-bin` para Windows x64 y ARM64. A1 decidirá si detectar una
  instalación opcional autorizada o distribuir un runtime separado con
  versión y origen fijados. Verificar licencias/avisos transitivos, términos
  aplicables y redistribución, tamaño, firma o hashes, actualizaciones,
  arquitectura, helpers y contención efectiva en host limpio. Probar que
  la ruta base funciona sin Codex y sin descargas automáticas. Un modo nominal
  de solo lectura no demuestra aislamiento de lectura, red ni secretos.
  [Ruedas oficiales](https://pypi.org/project/openai-codex-cli-bin/0.169.0/) ·
  [Despliegue oficial](https://learn.chatgpt.com/docs/enterprise/windows-deployment)

**Puerta de aceptación A1 para Codex.** Tras autorización de calificación,
probar en perfil limpio con una cuenta elegible un turno y la propuesta
representativa sin API key. Probar consentimiento rechazado, cuenta o
workspace no elegibles, modelo no disponible, límites de plan, renovación,
cambio de perfil, revocación y logout. Calificar cancelación, caída y
reanudación, denegación de escalada, intento de lectura/escritura o red
incidental e inyección de contenido. Revisar los recibos y la ausencia de
secretos. Un fallo mantiene deshabilitada la ruta afectada, conserva el
borrador y explica su causa. Cualquier ruta alternativa exige elección y
permiso propios. La página de cuenta muestra ruta y estado de uso del plan,
con acceso a la gestión de consumo. Esta evidencia se obtiene tras L7.

## Opciones tecnológicas y decisiones del autor

Evaluación documental a 2026-11-14. La recomendación es **orquestación nativa
mínima**. Conserva composición, perfiles, preview, estado, permisos y recibos,
evita otra capa de rutas o persistencia y mantiene unidades, semántica y
validación dentro de los métodos científicos existentes.

| Opción | Valor y compatibilidad | Condiciones para considerar AX |
| --- | --- | --- |
| ACP (Agent Client Protocol) | JSON-RPC cliente/agente, turnos, capacidades y petición de permiso; v1 actual y v2 en borrador. El proceso conserva sus permisos OS y la cancelación general es opcional. SDK Python Apache-2.0. | Un frontend concreto que delegue decisiones en el host, sin acceso general a terminal/FS. Fijar versiones y cualificar subproceso, permisos, cancelación y recibo científico. [Protocolo y seguridad](https://agentclientprotocol.com/protocol/v1/security), [cancelación](https://agentclientprotocol.com/protocol/v1/cancellation), [SDK](https://github.com/agentclientprotocol/python-sdk) |
| MCP | Recursos, prompts y herramientas con esquemas de entrada/salida; revisión consultada 2026-07-28. Autorización HTTP protege transporte, y stdio usa un proceso. El protocolo deja unidades, aplicabilidad, consentimiento de producto y auditoría científica al host. SDK Python MIT. | Interoperabilidad útil en un caso aceptado. Fijar revisión por extremo, probar aislamiento, denegación e instrucciones hostiles, y cancelación cooperativa o tardía. [Especificación](https://modelcontextprotocol.io/specification/2026-07-28), [autorización](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization), [SDK](https://github.com/modelcontextprotocol/python-sdk) |
| Jupyter AI | Extra 3.2.0 del repo. JupyterLab, chat/adjuntos y agente; algunas rutas requieren Node y puente ACP. El chat compartible y herramientas de celdas/archivos amplían el ámbito de datos. Proyecto BSD-3-Clause. | Frontend delgado que conserva preview, scope, egress, cancelación y recibos del host. Compatibilidad independiente del IPython nativo obligatorio. [Chat](https://jupyter-ai.readthedocs.io/en/latest/users/chat/index.html), [3.2.0](https://jupyter-ai.readthedocs.io/en/stable/releases/v3.2.0.html), [repositorio](https://github.com/jupyterlab/jupyter-ai) |

Las licencias indicadas corresponden a proyectos directos. La clausura
transitiva/binaria y el mantenimiento son decisiones de distribución por
adaptador. No se identificó otro framework con valor demostrado en este alcance.
Quedan diferidos la ejecución autónoma, la evaluación avanzada, los runtimes
externos y la optimización. La deuda del productor mantiene su puerta propia.

El autor decide la aceptación del candidato A-P0 y su eventual publicación por
separado. L7 requiere autorización propia y evidencia instalada aceptada.
Tras G2/G3, el autor decide A1, su prueba autenticada y su vía de
distribución. Los incrementos siguientes, otras rutas y las remediaciones
de productores requieren autorizaciones y calificaciones separadas.

## Reconciliación con el prompt original

Fuente comparada: «PyxCybSim — Post-L6 Agentic Modeling and Simulation
Roadmap», §§2–12, adjuntado por el autor. SHA-256 del adjunto
`c70b9b20a9580a2bdecd5ddb094a3cd142e2518408c5830ec507250e51d9501c`.
La matriz recoge los requisitos recuperados y las diferencias respecto del
primer candidato A-P0.

| Requisito original | Estado documental | Resolución |
| --- | --- | --- |
| §§2–3 A y §9 A. Crear y modificar fuentes de usuario | Faltaba como compromiso de entrega. La escritura figuraba como opción tardía. | A1/A2 se comprometen con `.modelspec`, `.experimentspec`, `.py` de modelo/experimento y el tramo acotado obligatorio de `.ipynb` para ambos roles. Puertas separadas de creación exclusiva y reemplazo, diff, frescura, validación, aprobación, sincronización, recuperación y procedencia. |
| §3 B y §9 B. Acciones científicas existentes, tipadas y autorizadas | Retenido y precisado. | A3 califica inspección y cálculo. A4 califica generación derivada, binding y ejecución nativa. Cada solicitud conserva unidades, alcance, preflight, cancelación y recibo. Externos y ejecución de notebooks diferidos a autorizaciones específicas. |
| §3 E y §§8–9 E. Backend Codex y credenciales | Revisado. Faltaba una ruta concreta y temprana. | E se adelanta a A1 tras L7/readiness. Codex es prioritario y el inicio con ChatGPT sin API key es criterio de aceptación. Proveedores existentes y alternativa con clave se preservan. SDK/runtime y distribución quedan por calificar. |
| §3 C/D. Evaluación avanzada e iteración autónoma | Diferidos. | Fuera de A1–A4. AX conserva las opciones, sin activar ejecución autónoma. |
| §§4 y 6. Prompts, capas científicas y autoridad | Retenidos. | Autoría revisada → receta → proyección/pin → catálogo. El permiso reside en el host. Reusar servicios y respetar fuentes generadas, unidades, eventos y procedencia. |
| §§5 y 7. Diseño previo a L7 y orden G0–G4 | Faltaban los cinco contratos completos y la puerta G3 explícita. | A-P0 entrega el diseño conceptual. L7 sigue como siguiente campaña. La aprobación de LLM Code-Readiness y la autorización de A1 son decisiones separadas. Se revisa el orden histórico A → B → E. |
| §§7–8. Distribución instalada y licencias | Retenido y precisado por el autor. | L7 califica rueda y D1/D2 sobre la misma proyección revisada; documenta mantenimiento, reconstrucción y arranque en README. Codex queda fuera del payload que califica L7. |
| §10. Pausa editorial PyxCybSim hasta A/B/E | Propuesta histórica sin ratificación como regla nueva. | Rige el estado editorial vigente descrito abajo. |
| §§11–12. Documentación, revisión, aceptación y procedencia C3 | Retenido. | Candidato local. UX3, C3 y su historial quedan como base. El autor retiró la extensión residual el 30-11-2026. |

**Estado editorial vigente.** La Fase 9 del libro PyxCybSim, P9-R1, SF-PK-01 y
Metrics Code-Readiness cuentan con aceptación del autor. La Fase 10 está
planificada y figura como **BLOCKED / NOT STARTED**, pendiente de confirmar
LLM Code-Readiness y obtener autorización editorial separada. La condición
A/B/E propuesta en el §10 del prompt histórico carece de ratificación separada
en el registro vigente.
El libro CybSim conserva su propio programa.
[Cierre editorial Fase 9](../docsource_extension_external_layer.md#book-phase-9--p9-r1-author-approval-and-publication--2026-10-05) ·
[Puerta editorial Fase 10](../docsource_extension_external_layer.md#phase-10-llm-assisted-workflows-v1-completion)

## Validación de A-P0

**Evidencia histórica del candidato original.** Validación documental y
estática. La base de comparación fue el árbol limpio
de C3 en `2be5ed79d68c5006c229b7e7c74414e8a580dbb5`. Se comprobó la existencia
de los enlaces y anclas locales nuevos y el alcance de los cuatro documentos.
Los recibos operativos se conservan bajo `notes/agent-runs/2026-11-14/` del
árbol A-P0. En estos comandos, `P` equivale al prefijo de ingeniería
`conda run --no-capture-output -n om_env python tools/agent/`.

| Comprobación | Comando | Código y recibo |
| --- | --- | --- |
| Rama publicada | `git ls-remote --exit-code origin refs/heads/main` | 0 con escalación administrada. SHA indicado en la base. |
| Ciclo documental | `P run_monitored.py --label a_p0_documentation_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py` | 0, `a_p0_documentation_lifecycle_005909.log`. |
| Proyección en la base | `P run_monitored.py --label a_p0_projection_baseline --hard-timeout 120 -- python -m core.llm.generate_prompt_projection --source-root ../c3-p0 --check` | 0, `a_p0_projection_baseline_005909.log`. |
| Proyección con política Git | `P run_monitored.py --label a_p0_projection_source --hard-timeout 120 -- python -m core.llm.generate_prompt_projection --source-root . --check` | 1, `a_p0_projection_source_005356.log`. Deriva de fuente registrada arriba. |

La revisión independiente de GPT-6 Astra (`ultra`) fue favorable para el
compromiso local y confirmó el bloqueo de publicación. Se verificaron las dos
precisiones de revisión sobre la receta de proyección y la frontera de imports
en A2. Quedó cerrada sin hallazgos adicionales.

Se omitieron pruebas de ejecución, simulaciones, notebooks científicos, llamadas
a proveedores, R/PKNCA, OpenModelica, FMU, pruebas de distribución e instalación
de frameworks opcionales. Los resultados de A-P0 no califican un runtime.

La reconciliación de prompts en `8a8b4c0` conserva su evidencia focal e
independiente. La presente revisión es documental y comprueba el alcance
respecto de ese commit, con verificación de solo lectura de su proyección.
Las notas sobre Codex reflejan contratos públicos, sin calificación de
instalación, autenticación ni inferencia.

## Cierre de PyxCybSim 1.3.0

**Decisión de alcance del autor · 30-11-2026.** La entrega incluye Codex
general y ordinario con autenticación, sesiones, modelos, aprobaciones,
edición, Git, interrupción y uso. Incluye las capacidades científicas como
herramientas adicionales, UX integral de Workbench y notebook, y calificación
funcional, científica e instalada en D1 portátil y D2 por usuario. La versión
efectiva permanece en **1.2.0** hasta su puerta de incremento. El objetivo
de la campaña es **1.3.0**.

| Evidencia y capacidad | Estado vigente | Puerta de 1.3.0 |
| --- | --- | --- |
| L7, UX3, C3 inicial y A1 local | Aceptados en sus alcances documentados. Conservan precedentes de credenciales, fuentes, edición supervisada y distribución. | Regresión del alcance incluido. |
| Autenticación D1 | P1 D1 autenticada y aceptada para el perfil y turno SIWC de su piloto. RC2 aporta evidencia offline ordinaria de D1. | Calificar D1 de la entrega y explicitar la cobertura de autenticación de la ruta ordinaria. Decidir si hace falta otro turno autenticado D1 según el delta de ruta y candidato. |
| D2 instalado y Codex-managed | F4R histórico aceptó SIWC autenticado con fixture instalado D1/D2 en RC7. D2-A y D2-R aceptados en sus alcances offline/Rehearsal. RC2 conserva esa evidencia offline y D2-L Live queda cerrado para ese candidato por C2.3. | Evaluar la cobertura de los candidatos finales según el delta respecto del candidato y la ruta acreditados. |
| Herramientas generales, ciencia y render | O-I1–O-I4 aceptadas en su alcance. RC2 conserva evidencia offline de herramientas nativas, seis herramientas científicas, LTI/TMDD, paridad de cinco CSV y render instalado. C2.3 acreditó Bind/Lower dentro del turno autenticado en RC2. | Regresión de Worker, Bind/Lower/Run, Monitor, datasets, métricas, exportación y MathJax. |
| Cuenta, uso e interrupción | PASS offline aceptado. Uso primario observado en D2 Live. Sin muestra durante Live y sin control Live de interrupción. | Preservar las pruebas sintéticas y realizar la UX aprobada. Resolver explícitamente cobertura Live adicional según alcance anunciado. |
| UX global | [Auditoría y diseño aprobados por el autor](workbench_global_ux_1_3.md) en `1c91197`, incluidos Codex Agent y notebook. | Autorizar cada lote y cerrar la aceptación visual por separado en el [backlog UX](../pyxcybsim_workbench_ux_stabilization_backlog.md#ux-global-de-workbench-para-130). |
| Distribución | RC2 demuestra alcance interno instalado 1.2.0. Ningún candidato 1.3.0 construido. | Calificar artefactos finales, transición desde 1.2.0 y condiciones de distribución. |
| Obligación residual RDX3 | Retirada expresa del autor. | Procedencia y reproducibilidad ya implementadas siguen en regresión. |

A2–A4 son ampliaciones de autoría y razonamiento científico con puertas
propias. MB-1/2/3 mantienen la [ADR](../decisions/adr_agent_backends.md) y su
secuencia de interfaz, adaptador y distribución. Ambos grupos quedan fuera
de la ruta crítica de 1.3.0. También quedan fuera nuevos motores, líneas de
investigación, soporte externo adicional y proyectos editoriales de libros
con sus propias dependencias. La ayuda, el manual, los ejemplos y los avisos
del producto incluido sí forman parte de la entrega.

### Clasificación de defectos

- **Bloqueante.** Impide una entrega segura, funcional, distribuible o
  científicamente correcta de una capacidad incluida. Cero abiertos al
  aceptar 1.3.0. C2.3 cerró D2-L Live para RC2; la calificación instalada
  de la entrega sigue pendiente. La transición D2 y la exactitud de la versión son
  bloqueantes si fallan las condiciones de actualización y distribución acordadas.
- **Relevante no bloqueante.** Priorizar la mayor parte razonablemente
  resoluble, con regresión y revisión. Ejemplos para confirmar en UX son
  estado del agente ambiguo y fricción de tamaño o navegación en notebooks.
- **Menor o futuro.** Aplazamiento escrito con justificación, dueño, alcance
  afectado y evidencia disponible. Usar PARTIAL cuando falte cobertura y
  BLOCKED cuando falle un requisito obligatorio o una precondición.

### Secuencia mínima de puertas

La puerta de defectos de 1.3.0 evaluó la posible escritura
externa entre comprobar y guardar Source, delimitada en el
[cierre UX del lote 4](../validation/workbench_ux_1_3_lot4_layout_workflows.md).
La aceptación del lote cubrió la detección previa acreditada. El triage
reprodujo y clasificó la concurrencia residual.

**Puerta A · AUTHOR APPROVED.** El autor aceptó el PASS técnico del
triage sobre `bddf4ad8f073c8df2561287293f7c78c9b2f0dc8`, rama
`codex/authenticated-product-integration`. La decisión conserva los
oráculos y dictámenes históricos. La pérdida silenciosa reproducida en
Source bloqueó 1.3.0. El primer lote de corrección autorizado es
[B1 · Integridad de Source](../validation/workbench_source_integrity_b1.md).
La revisión independiente de A se integró en la revisión de B1.

**B1 · AUTHOR APPROVED · 30-11-2026.** El autor aceptó el PASS técnico,
la revisión independiente favorable y la evidencia del commit
`b39179c87acc8d0cc31eb432052de933961b570c`. Queda **cerrado el
bloqueante de integridad de Source de la Puerta A** para archivos
ordinarios en NTFS fijo local de Windows. El
[informe B1](../validation/workbench_source_integrity_b1.md)
conserva los recibos y distingue pruebas ejecutadas, omitidas y
deseleccionadas. Siguen vigentes la recuperación documentada, la
ventana temporal entre renombres y los límites de evidencia ante
pérdida de alimentación y en otros sistemas de archivos. Las demás
puertas de 1.3.0 conservan sus propios criterios y autorizaciones.

Los comandos Python siguientes se ejecutan con
`conda run --no-capture-output -n om_env python`. Cada fila indica su
decisión independiente. La recuperación offline y la planificación actuales
no abren ninguna de las puertas restantes.

| Puerta y dependencia | Entregables, áreas editables y validación | Dictamen y autorización |
| --- | --- | --- |
| D2-L Live corregido, después de recuperación y Rehearsal offline | Medio y fixture congelados, expediente de consentimiento y recibo real. Editables informe, roadmap y recibos. Ejecutar verificación de fixture, cotejo del instalado y Rehearsal antes del único turno. Usar los criterios del [informe Live](../validation/p1_d2l_live.md). | PASS con secuencia real completa, correlación, logout y limpieza. PARTIAL con ejecución útil incompleta. BLOCKED si faltan identidad, compatibilidad, consentimiento, integridad o limpieza. Aprobación de candidato, cuenta, modelo, tarea, presupuesto y confirmación de envío. |
| Diseño UX global, tras entradas y baseline offline | Inventario, matriz de prioridad, estilo, capturas/prototipos, accesibilidad y pruebas acordadas. Solo backlog UX, evidencia y enlace de cierre. `tools/agent/env_check.py`, `tools/agent/check_notes_lifecycle.py`, `git diff --check`. | PASS con cobertura de superficies y oráculos, PARTIAL con mediciones por completar, BLOCKED con baseline o contrato sin resolver. Autorizar diseño y aprobar sus lotes. |
| Implementación UX aprobada y posterior aceptación visual | Lotes acotados de Qt y pruebas previstas en el [backlog](../pyxcybsim_workbench_ux_stabilization_backlog.md#ux-global-de-workbench-para-130). Validar con `tools/agent/run_tests.py --scope sandbox --paths`, Qt nativa y capturas. El acta visual usa el candidato exacto. | PASS de cada lote y aceptación visual expresa. PARTIAL ante ajustes no bloqueantes abiertos. BLOCKED ante regresiones de seguridad, ciencia, estado o persistencia. Aprobaciones separadas por lote y aceptación. |
| Cierre de defectos, tras triage UX y funcional | Registro clasificado, corrección y regresión de cada bloqueo. Editables solo capa propietaria, prueba focal y recibo. `tools/agent/env_check.py`, `tools/agent/run_tests.py --scope sandbox --paths`, pruebas propias de instalación si procede. | PASS con cero bloqueantes y aplazamientos justificados. PARTIAL con pendientes relevantes no bloqueantes. BLOCKED con bloqueante abierto. Autorizar alcance de corrección y aplazamientos. |
| Regresión integrada, tras aceptación UX y remediación | Informe de Workbench sin agente y agente opcional, cuentas y permisos sintéticos, persistencia/notebook, transporte, Worker, ciencia y renderer. Editables pruebas/recibos acotados. Ejecutar `run_tests.py --scope sandbox --paths`, suites generales aplicables y comprobaciones nativas D1/D2. Los ensayos autenticados requieren aprobación propia. | PASS con oráculos y cobertura acordados, PARTIAL con cobertura incompleta identificada, BLOCKED ante regresión material. Autorizar matriz y scope de candidatos intermedios. |
| E · Incremento normativo a 1.3.0, tras la aceptación de D | Fuente de versión, consumidores de metadata y About/CLI, contrato de entrada de Inno, pruebas focales y notas de versión. | Aceptar coherencia de versión en fuente y sus consumidores comprobados. Requiere autorización de E. |
| F · Candidatos instalados, tras la aceptación de E | Build reproducible, manifiestos, huellas, calificación D1/D2 y transición desde 1.2.0 genuino. `tools/agent/build_release_candidate.py`, `packaging/windows_sandbox_acceptance.ps1` y `packaging/verify_payload_equivalence.py`. | Aceptar identidad, integridad, compatibilidad y calificación instalada. Requiere autorización de construcción y de la vía de transición. |
| Aceptación final y eventual entrega, tras candidatos calificados | Dossier, manual, ayuda, notas, ejemplos, revisión independiente y acta. Editables documentación, recibos y publicación solo mediante autorización. `tools/agent/check_notes_lifecycle.py`, `git diff --check`, verificaciones de SHA y smoke exacto de medios. | PASS con cero bloqueantes, oráculos y aceptación visual/funcional. PARTIAL con condiciones no bloqueantes explícitas. BLOCKED si falla una puerta de seguridad, integridad, ciencia o distribución. Autorizar aceptación y, por separado, promoción y publicación. |

### Fuente de versión y compatibilidad

| Origen o consumidor | Evidencia y controles pendientes |
| --- | --- |
| `pyproject.toml`, rueda y `app/pyxcybsim-*.dist-info` | E fija la versión 1.3.0 y la fecha 2026-12-01, y verifica una única identidad de distribución y su RECORD en la rueda temporal. F comprueba la misma identidad en los payloads finales. |
| `core/__init__.py` y `gui/pyxcybsim_workbench/app.py --version` | E alinea Core y CLI con el TOML del producto en fuente y su proyección en la rueda. |
| About, `main_window.py` y `services/workbench_info_service.py` | La ventana usa metadata del producto. Conservar el oráculo aprobado de un proyecto externo con otra versión. En E verificar coherencia con CLI y metadata; en F repetir sobre candidatos instalados. |
| `tools/agent/build_release_candidate.py`, `packaging/build_portable.py` y manifiestos | Contrastar fuente Git limpia, metadata, nombre D1/D2, `BUILD-PROVENANCE.json`, `portable-manifest.json`, `release-candidate.json`, rutas de inventario y SHA. Preferir build desde rueda limpia y locks conservados. |
| `packaging/pyxcybsim_workbench.iss` | E exige `AppVersion` explícito, con rechazo comprobado si se omite, y conserva el AppId por usuario. F coteja versión PE, Apps, desinstalación, nombre e identidad del instalador real. |
| Actualización, preferencias, sesiones e historial, ayuda y pruebas | La distribución actual usa el instalador. Probar con artefacto 1.2.0 representativo y datos de usuario reales en estructura y sintéticos en contenido. Inventariar ejemplos, manual, README, About, ayuda instalada y expectativas de `test_release_candidate.py`, `test_d2_installer_contract.py` y `test_release_compliance.py`. Versiones históricas en recibos se conservan. |

El inventario aceptado por Inno se deriva hoy del payload entrante. Una
instalación 1.2.0 genuina puede contener `pyxcybsim-1.2.0.dist-info` que el
inventario 1.3.0 no admite. Un fixture con versión baja y payload entrante
igual no detecta esa diferencia. El autor debe elegir entre calificar una
migración in-place acotada que reconozca archivos de propiedad verificada,
o la transición documentada de desinstalar 1.2.0 e instalar 1.3.0 con
retención explícita. En ambos casos comprobar proyecto externo, personalización,
configuración de cuentas, ubicación de sesiones y preservación de archivos ajenos
al instalador. Mantener AppId y calificadores actuales hasta aprobar el cambio.

### Lista de aceptación final

- Fuente exacta, worktree limpio, manifiestos SHA y artefactos firmados o
  con condición de firma documentada y aceptada.
- Pruebas focales y generales, reproducibilidad y procedencia efectiva,
  Workbench autónomo y con agente opcional, contratos de seguridad y límites.
- D1 portátil y D2 por usuario, instalación limpia, transición 1.2.0,
  reinstalación, desinstalación, permisos y retención de archivos, configuración
  e históricos. Ningún dato de cuenta o proyecto privado en recibos.
- Dependencias nativas fijadas, integridad de payload, licencias, avisos
  y canal de distribución. Manual, ayuda, notas de versión y ejemplos.
- Revisión independiente, aceptación visual y funcional del autor, cero
  bloqueantes y aplazamientos explícitos. Promoción y publicación se deciden
  por separado.

El [lote 1 de estado visual de Codex Agent](../pyxcybsim_workbench_ux_stabilization_backlog.md#lote-1--estado-visual-de-codex-agent)
queda **AUTHOR APPROVED · 30-11-2026**, con la posible repetición audible de
«Running» registrada como limitación de observación no bloqueante.
El [lote 2 de uso, conexión y revisión](../pyxcybsim_workbench_ux_stabilization_backlog.md#lote-2--uso-conexión-y-revisión)
queda **AUTHOR APPROVED · 30-11-2026** sobre `18aa402`.
D2-L Live corregido y las decisiones
sobre cobertura autenticada final y transición D2 conservan puertas propias.

#### B2 · Precisión de Help de Workbench

**B2 — AUTHOR APPROVED · 30-11-2026.** El autor aceptó el PASS técnico del
commit local `576414373ff37f89e5c172acae8da9a189d860f4`, las 42 pruebas
focales, la verificación de Help desde un proyecto externo y la revisión
independiente favorable. La aceptación cubre los cuatro recorridos de la
tabla y mantiene la distinción entre capacidades implementadas,
condicionadas, diferidas y ensayos sintéticos. D2-L Live sigue PARTIAL y
la calificación de los recursos de Help en los candidatos finales D1/D2
corresponde a la Puerta F. B3 queda pendiente de autorización expresa.

B2 se ejecutó sobre `7e90b7a5cbae23f20db60c24fc82cbe321a37b8e`, en
`codex/authenticated-product-integration`, con versión efectiva 1.2.0 y
objetivo 1.3.0. El [traspaso de UX integrada](../validation/workbench_ux_1_3_integrated.md#traspaso-a-las-puertas-de-defectos-y-release)
identifica la corrección editorial. Se actualizaron seis temas en inglés
y los oráculos focales de recursos y navegación Qt.

| Recorrido | Evidencia y autoridad |
| --- | --- |
| Proyectos | `launch.md` y `project-layout.md` describen la ventana independiente de **File › Open Project**, `--project-root`, el proyecto activo y la restauración de presentación del mismo proyecto. Cotejo con `app.py`, `actions.py` y `main_window.py` de Workbench. |
| Tools y diagnósticos | `advanced-workflow.md` y `diagnostics-logs.md` distinguen acciones operativas, Builder JSON condicionado, superficies diferidas y las vistas de mensajes, diagnóstico y ejecución. Cotejo con `actions.py` y `main_window.py`. |
| Codex Agent | `assistant-workflows.md` distingue Assistant, Codex-managed, SIWC y pruebas simuladas. Registra interrupción pendiente, resultado terminal, uso por ventana, permisos, revisión y Undo. Cotejo con `widgets/assistant_workspace_agent.py`, `widgets/codex_connection_dialogs.py` y `widgets/codex_usage.py`. El [ensayo histórico D2-L Live](../validation/p1_d2l_live.md) sigue PARTIAL y el consumo de resets sigue diferido. |
| Notebooks | `notebooks-scripts.md` describe propiedad, foco, navegación, presentación, controles, kernel y captura/exportación mediante Monitor. Cotejo con `actions.py`, `widgets/source_editor.py`, `widgets/notebook_cell_view.py`, `services/notebook_kernel_service.py` y `widgets/monitor_workspace.py`. La ejecución requiere una acción del usuario. |

Se verificaron el índice, los enlaces y el inventario de recursos que usa
`packaging/build_portable.py`. El oráculo Qt abrió Help desde un proyecto
externo con un directorio de trabajo distinto del checkout y del proyecto,
siguió un enlace interno y conservó selección y contexto del proyecto.
La revisión independiente estática fue favorable. La calificación de los
recursos en los candidatos finales D1/D2 corresponde a la Puerta F.

Recibos locales en `notes/agent-runs/2026-11-30/b2-workbench-help/`.
`conda run --no-capture-output -n om_env python tools/agent/env_check.py`
terminó con código 0 (`env.log`). `imports.log` acredita el entorno
aislado y la procedencia de Core y Workbench. El comando focal que figura
en el prompt histórico terminó con código 0 y 42 pruebas aprobadas,
sin omisiones ni deselecciones (`focal.log` y el log hijo indicado por
el wrapper). `focal-first.log` conserva el código 1 del primer intento,
tras una discrepancia literal en una aserción nueva que se corrigió.
El guard de QSettings informó `UNCHANGED`. Pytest registró un aviso de
deprecación del plugin de Dash. `conda run --no-capture-output -n om_env
python tools/agent/check_notes_lifecycle.py` y `git diff --check`
terminaron con código 0 (`documentation.log`). Quedaron fuera las suites
extensas de B1, la campaña UX global y la validación instalada.

##### Prompt histórico de ejecución B2

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Consta la aceptación expresa de B1. Ejecuta solo B2 una vez autorizado
por el autor. Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y
doc/design/assistant_agentic_roadmap_p0.md, sección Secuencia mínima de
puertas. Usa doc/validation/workbench_ux_1_3_integrated.md, sección
Traspaso a las puertas de defectos y release, como inventario. Verifica
la rama codex/authenticated-product-integration, el estado del worktree
y la versión efectiva 1.2.0 antes de editar.

Coteja los recorridos y etiquetas con la UI de Workbench y sus pruebas
actuales. Edita solo los temas afectados bajo
gui/pyxcybsim_workbench/resources/help/:
- launch.md y project-layout.md para File › Open Project y --project-root.
- advanced-workflow.md y diagnostics-logs.md para la función actual y
  la disponibilidad de Tools.
- assistant-workflows.md para las rutas Codex-managed, SIWC/piloto y
  simulación, los estados de inicio e interrupción, Usage Details por
  ventana, Review, diff y condiciones de Undo. Mantén diferido el
  consumo de reset.
- notebooks-scripts.md para foco, índice plegable, navegación,
  desplazamiento, Tabs/MDI y ejecución explícita.

Edita las aserciones focales existentes solo si hace falta proteger la
corrección. Conserva el idioma vigente de los temas. Mantén fuera del
lote la política global de idioma, About, avisos, instaladores, versiones,
runtime, producto científico y los ensayos Live. OAuth, inferencia
remota y resets reales a cero.

En om_env, usa tools/agent/run_tests.py --scope sandbox --paths
tests/gui/test_workbench_info_service.py tests/gui/test_workbench_auxiliary_ux.py,
tools/agent/check_notes_lifecycle.py y git diff --check. Oráculos:
acciones y etiquetas reales, ayuda empaquetada accesible con un
proyecto externo, índice y enlaces válidos, navegación sin perder el
contexto, capacidades y prerrequisitos descritos según su alcance.
PASS técnico exige que los cuatro recorridos sean coherentes con la UI
y que los oráculos focales pasen. Registra comandos, códigos y logs en
el recibo de fase y actualiza este roadmap. Detente tras el dictamen y
solicita aceptación.
```

#### B3 · Coherencia focal de idioma de Workbench

**B3 — AUTHOR APPROVED · 01-12-2026.** El autor aceptó el PASS técnico del
commit local `108375a5640777af2ef87635527a601ab443d079`, las 86 pruebas
en Qt Windows, la revisión independiente favorable y los recibos.
La aceptación cubre el tema, índice y enlaces «Using the Assistant», el
acceso a avisos en inglés con los documentos legales intactos, los
diálogos Codex en `en_US` y `es_ES`, el fallback inglés, los nombres
accesibles de cancelación y la preservación de permisos, consentimiento,
acciones, identificadores y cancelación. B1, B2 y B3 quedan aceptados
dentro de sus alcances. Una nueva corrección editorial o UX requiere
un defecto material reproducible.

B3 partió del cierre aprobado de B2, `d1d378ff4f4db8173df91bc904cd09ce05ed2cde`,
en `codex/authenticated-product-integration`. Versión efectiva 1.2.0 y
objetivo 1.3.0. La política aprobada fija inglés para Help y el acceso a
avisos, y conserva inglés y español en los recorridos localizados de Codex.

| Superficie | Inconsistencia inicial | Matriz verificada |
| --- | --- | --- |
| Help de Assistant | Tema español, título español en índice inglés y tres enlaces con ese título. | Base inglesa. «Using the Assistant» coincide en tema, índice y enlaces. Se conservaron todos los destinos y los comandos. Qt abrió Help desde un proyecto y un directorio de trabajo externos al checkout. |
| Acceso a avisos en About | Identidad y cierre en inglés con botón, tooltip, título y diagnóstico de lectura en español. | Base inglesa. Se comprobó el nombre accesible y la apertura del mismo archivo real en modo de solo lectura, con contenido exacto y bytes intactos. Se conservaron el origen de metadatos y el contenido normativo. |
| Conexión Codex | Acciones de cuenta y desconexión, confirmación y resultados en inglés junto a controles españoles. Reintentos y estado de hilo se mostraban en inglés o como valor de protocolo dentro de un diálogo localizado. | `en_US` y `es_ES`. Se cotejaron rótulos, reintentos, estado de hilo, error y cancelación, modelo y esfuerzo, botones habilitados y deshabilitados, consentimiento, acción afirmativa, Cancel predeterminado, Escape y nombres accesibles. Se preservaron IDs, argumentos, condiciones, permisos y señales internas. |

El selector existente usa primero la traducción Qt del contexto
`CodexConnection`. Si no existe, usa la variante española explícita cuando
corresponde y cae al inglés cuando falta una traducción. La interfaz general
de Session, las rutas de simulación ajenas a estos diálogos y los datos
técnicos opacos conservan su tratamiento previo. Las pruebas usaron ventanas
Qt reales y fixtures de conexión sin autenticación real. D2-L Live sigue
PARTIAL. La calificación de los recursos instalados corresponde a F.

Recibos locales en `notes/agent-runs/2026-12-01/b3-workbench-language/`.

| Control | Resultado |
| --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` y sonda de imports aislada | 0 ambos, `env.log` e `imports.log`. Core y Workbench proceden del worktree, con Python 3.12.16 y PySide6 6.11.3. |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_auxiliary_ux.py tests/gui/test_workbench_info_service.py tests/gui/test_workbench_third_party_notices.py tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_workspace_agent.py` | 0, 86 aprobadas en Qt Windows a DPR 1, con locales inglés y español donde aplica. Cero omitidas o deseleccionadas, QSettings `UNCHANGED`, un aviso de deprecación del plugin de Dash. `qt-windows-validated.log` identifica el log hijo. |
| `check_changed_ruff.py --base d1d378ff4f4db8173df91bc904cd09ce05ed2cde` sobre los ocho Python modificados | 0, cero diagnósticos nuevos. Ruff 0.16.8 preexistente en base, ausente de `om_env`. Comando exacto en `ruff-validated.log`. |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` y `git diff --check` | 0 ambos, `documentation.log`. |

Se conservó la pasada inicial de 66 aprobadas. La primera pasada ampliada
detectó el nombre accesible antiguo de Interrupt al cancelar una operación
de cuenta. La versión final sincroniza texto visible, nombre accesible y
tooltip. Se conservaron los dos intentos de Ruff con código 1 por
diagnósticos de importación en pruebas, resueltos mediante la reexposición
de los mismos fixtures y el orden de imports. La revisión independiente
estática fue favorable, incluido el último ajuste accesible.

El cambio comprende cinco recursos de Help, cuatro archivos de
presentación, cuatro suites focales y este roadmap. `git-final.log`
registra su inventario exacto, el commit y el estado del worktree.

##### Prompt histórico de ejecución B3

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo B3 cuando el autor apruebe B2, la política focal de idioma y
el alcance de la corrección. Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y la Secuencia
mínima de puertas en doc/design/assistant_agentic_roadmap_p0.md. Contrasta
el hallazgo de mezcla de idioma en doc/validation/workbench_ux_1_3_integrated.md.
Verifica el HEAD aprobado, rama, limpieza, versión 1.2.0 y origen de imports.

Acota los cambios al tema y título de Assistant en Help, su entrada en
resources/help/index.json y los enlaces entrantes que muestran el título.
En gui/pyxcybsim_workbench/main_window.py, limita el ajuste de About a las
etiquetas visibles de su acceso a avisos. Revisa las cadenas de conexión
Codex en widgets/codex_connection_dialogs.py y las etiquetas del recorrido
en widgets/assistant_workspace_agent.py solo si se reproduce la mezcla
dentro de una acción. Conserva el texto y las decisiones de consentimiento,
los destinos de enlaces, la identidad de About y los avisos legales.
Si para hacerlo coherente hiciera falta ampliar el recorrido o introducir
infraestructura de traducción, detente y presenta el delta al autor.

Oráculos focales en Qt Windows con locale inglés y español. Acredita
título, índice y enlaces de Help, acceso a avisos desde About y diálogos
de conexión con acciones y cancelación intactas. Usa env_check.py,
run_tests.py --scope sandbox --paths con las suites de Help/UX y
tests/gui/test_workbench_codex_connection.py, check_notes_lifecycle.py y
git diff --check. Registra los locales, códigos y logs. PASS exige
coherencia según la política aprobada y revisión independiente favorable.
Detente tras el dictamen. OAuth, inferencia, resets, cambios de versión,
builds, instalaciones y publicación quedan fuera de esta autorización.
```

#### C1 · Admisión offline de la repetición D2-L Live

**C1 — AUTHOR APPROVED · 01-12-2026.** El autor aceptó el PASS técnico de
admisión del commit local `58076fa75dc28bc4df0e4f67336ddd5746274767`,
sus resultados y la revisión independiente favorable. Se cotejaron RC2,
los manifiestos, los 18 004 archivos del
payload local, los cuatro archivos del proyecto, la tarea corregida,
Codex oficial 0.167.1 con sus auxiliares y el esquema v2. Los recibos
instalados acreditaron Rehearsal sin cuenta ni despacho y el recorrido
sintético corregido. Seis oráculos focales pasaron y la revisión
independiente fue favorable. Se conservan las comprobaciones ejecutadas
en C1, los recibos instalados reutilizados y las pruebas deseleccionadas.
Véase el
[informe C1](../validation/p1_d2l_c1_offline_admission.md).

**D2-L Live histórico sigue PARTIAL.** El informe recoge el expediente
propuesto y los controles pendientes para C2 y F. El código 0 de
unittest procede de la sonda directa. Su ejecución satisfactoria dentro
del turno autenticado sigue pendiente. La preparación de C2 requiere
autorización expresa. Cuenta, despacho y cobertura autenticada adicional
conservan sus propias decisiones.

| Insumo congelado | Identidad esperada |
| --- | --- |
| D2-L RC2 `PyxCybSim-1.2.0-p1-d2l-offline-rc2` | Fuente `726ab902b041d9bf09b1e22f47775a9411c7ca75`. Instalador D2 de 143 729 434 bytes, SHA-256 `a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd`. |
| Manifiestos RC2 | `portable-manifest.json` SHA-256 `0a00ac58b14219065b22f72f1355a5b31e5f6747f6144134150dfe1cdf718832`. `release-candidate.json` SHA-256 `d58d76ef3ad7c7154b6decf8a67f09b5535ad12066ba197f0b005ce83c5634b1`. |
| Codex oficial 0.167.1 | Ejecutable SHA-256 `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`. |
| Proyecto corregido `d2l-recovery-project.zip` | SHA-256 `4f9d2b69598607c3bf73f853d53cb969f4d7eec4b92358650c694060cb0d9f93`. Los cuatro archivos internos se cotejan con el manifiesto y las huellas históricas. |
| Instrucción `tests/fixtures/d2l_recovery/task.txt` | UTF-8, LF y salto final. SHA-256 `71d2857e6a14884acf6636af65e0e843a8372142442ea2fe6ee139ecb5645441`. |

##### Prompt histórico de ejecución C1

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo la admisión offline de C con autorización expresa para este
alcance. Verifica el cierre aprobado de B3, la rama, HEAD, limpieza,
versión efectiva 1.2.0 y om_env. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md, la Secuencia
mínima de puertas en doc/design/assistant_agentic_roadmap_p0.md y
doc/validation/p1_d2l_live.md, p1_d2l_preflight.md y
p1_d2l_usage_interrupt.md en doc/validation. Usa la adenda de recuperación
como autoridad para la tarea corregida.

1. Identidad. Con Get-FileHash en modo lectura, coteja instalador RC2,
   manifiestos, Codex oficial 0.167.1, ZIP y tarea con la tabla de este
   apartado. Verifica los cuatro miembros y las huellas según el fixture
   congelado. Confirma la invocación con Python embebido:
   python.exe -B -m unittest discover -s . -p test_pilot.py -v
   Distingue coincidencia medida, dato de recibo y artefacto ausente.
   No sustituyas RC2, el runtime ni los insumos corregidos.
2. Runtime y seguridad. Coteja el origen y versión del binario oficial, sus
   auxiliares y dependencias Windows disponibles, la compatibilidad de
   app-server por stdio y el esquema v2 local. Si el binario coincide,
   comprueba versión y esquema en aislamiento sin red externa, según
   los comandos ya documentados. Delimita el entorno D2 por usuario
   estándar, payload y Python embebido, Git sin remotos, perfil nuevo
   sin cuenta ni datos privados, MXC pyxcybsim-managed con exclusión de
   CODEX_HOME, keyring gestionado por Codex, workspace-write, on-request,
   review en README.md y herramientas científicas admitidas. Distingue
   los controles observados de los cotejados en el recibo instalado.
3. Cuenta y modelo, sin turnos. En Rehearsal sin red externa, registra
   initialize, config/read y account/read(refreshToken:false). Acredita
   cuenta ausente y que login, logout, uso y despacho quedan bloqueados.
   Usa un catálogo de fixture para comprobar selección de modelo y
   esfuerzo por separado. El histórico propuso y seleccionó openai,
   gpt-6.1-sol, low y reintentos native. Eso no acredita disponibilidad
   actual en una cuenta real ni el modelo efectivo. Deja para una
   autorización posterior la verificación predespacho de cuenta y
   model/list sin iniciar turno, con identidad por alias y sin renovar
   credenciales en esta admisión. Si faltara la cuenta o la combinación
   exacta en esa verificación posterior, detén el despacho.
4. Evidencia offline. Conserva separados Rehearsal Codex-managed sin
   despacho y el ensayo de la tarea exacta con proveedor sintético en
   loopback. Coteja ambos contra los recibos aprobados de recuperación.
   Si se necesita repetir un oráculo, reutiliza un entorno local ya
   disponible y verificado, con red externa deshabilitada y perfil
   desechable. Límite de una pasada sintética para el delta, sin instalar.
   Acredita edición exacta del README, Python con código 0, Git diff,
   Bind/Lower sobre la misma fuente, terminal correlacionado y limpieza.
   Si no existe un entorno utilizable y falta un control indispensable,
   informa el bloqueo sin crear ni instalar un candidato.
5. Expediente para decisión posterior. Fija por huella el candidato,
   proyecto y tarea, y prepara el alcance de cuenta, modelo, esfuerzo,
   contenido transmisible, aprobaciones, tiempo y presupuesto.
   Propón un único turn/start, con continuaciones y reintentos nativos
   identificados por separado. Exige evidencia correlacionada de Codex,
   Workbench y efectos de herramientas, código de Python, Git diff,
   Bind/Lower, uso por ventana cuando esté disponible, logout y limpieza.
   Distingue modelo solicitado, de sesión y efectivo. Preserva recibos
   sin credenciales, URL de OAuth ni datos personales. Deja explícitas
   las autorizaciones separadas de cuenta y despacho.
6. Cobertura 1.3.0. Propón para F la evidencia D1/D2 sobre candidatos
   exactos, atendiendo a diferencias de runtime, perfil de seguridad,
   instalación y conexión. Señala qué validar offline y qué cobertura
   autenticada adicional recomendarías según riesgo y evidencia. El
   resultado de RC2 conserva su alcance histórico.

Presupuesto de admisión: cero OAuth, inferencia remota, resets reales y
turnos autenticados. Detente ante huella distinta, incompatibilidad,
red externa, credenciales inesperadas, alcance de seguridad incierto o
limpieza fallida. Registra comandos exactos, códigos, límites y logs en
recibos locales. Valida check_notes_lifecycle.py y git diff --check.
PASS de admisión exige identidad, controles offline y un expediente
completo. Marca PARTIAL si falta evidencia secundaria y BLOCKED si falla
un control crítico. D2-L Live histórico sigue PARTIAL. Detente para
decisión expresa. Quedan fuera los cambios de producto, versión, perfil
real, instalaciones, builds, promoción y publicación.
```

#### Próximo prompt propuesto · C2, repetición autenticada de D2-L Live

**C2.1 — AUTHOR APPROVED · 01-12-2026.** El autor aceptó el PASS técnico
del commit local `889b03efdb5c46f865ebf70bfe2bca716f914806`, el informe
y la revisión independiente. El payload congelado RC2 reubicado y
Codex oficial 0.167.1 contra un proveedor sintético local acreditaron
tres códigos por comando, Bind/Lower y un terminal correlacionado con
`Local turn receipt`, en Windows Sandbox sin red externa. Pasaron
ocho pruebas focales y la revisión independiente fue favorable.
Consumo real de autenticación, inferencia y resets: cero. Véase el
[informe C2.1](../validation/p1_d2l_c2_1_local_capture.md).

**C2.2 — Recuperación offline: AUTHOR APPROVED.** El bloqueo de
infraestructura quedó resuelto. **C2.2 — AUTHOR APPROVED.** La
[comprobación de cuenta y catálogo](#próximo-prompt-definitivo--c22-cuenta-y-catálogo-sin-turno)
quedó aceptada. D2-L Live histórico sigue PARTIAL.

**C2.3 — D2-L Live · TECHNICAL PASS / AUTHOR APPROVED · 2026-12-01.**
Un único turno adicional completó la secuencia íntegra en RC2 instalado.
El hilo confirmó `gpt-6.1-sol` y el despacho solicitó `low`. Se
acreditaron Python/unittest y Git con código 0, Bind/Lower con cero
diagnósticos, README exacto, revisión Qt, terminal `completed` y
logout con inventario vacío. Modelo efectivo sin evidencia directa y
Undo deshabilitado. Revisión independiente favorable. El autor aceptó
el PASS de `f7773e5bf96f748d2832cd83b7f4d71c337ceb92` y cerró D2-L
Live para el candidato histórico D2-L RC2.
[Informe C2.3](../validation/p1_d2l_c2_3_live.md#continuación-de-c23--ejecución-completa--1-de-diciembre-de-2026).

**Puerta D — Regresión integrada · BLOCKED original / AUTHOR ACCEPTED · 2026-12-01.**
La fuente de admisión fue `1c795300278f0a3d17ba6d43d33e163d08d13ada`.
Se acreditaron la paridad LTI de cuatro casos y cinco CSV, el caso TMDD,
Qt Windows, Codex y SIWC sintéticos, la integridad de Source y el ciclo
de notebook. OpenModelica y FMU completaron fake-first y sus rutas
reales representativas, directas e integradas.

Monitor sustituye un resultado válido de cinco artefactos por el fracaso
de un Run posterior y deja cero artefactos accesibles. Se reprodujo dos
veces en Qt Windows, incluida la repetición con aislamiento de QSettings
verificado. La revisión independiente confirmó el bloqueo.
El autor aceptó el dictamen original de
`704704454703c3ba0ac1f8972332eda28d08760b` y autorizó D-FIX-01.
[Informe y matriz de D](../validation/pyxcybsim_1_3_gate_d.md).

**D-FIX-01 — Retención de resultados de Monitor · TECHNICAL PASS / AUTHOR APPROVED.**
La publicación común de Workbench conserva el último resultado válido
tras fallos o cancelación. Experiment conserva el estado y diagnóstico
del intento. Export usa los artefactos visibles y un éxito posterior
publica el resultado nuevo en su proyecto. La regresión Qt Windows
conservó cinco artefactos tras el fallo y pudo exportarlos. Pasaron
los carriles sintéticos Codex/SIWC, Worker y Workbench. Cinco CSV
reproducen P1-C byte a byte. Revisión independiente favorable.
[Validación de D-FIX-01](../validation/pyxcybsim_1_3_gate_d.md#d-fix-01--retención-de-resultados-válidos-en-monitor).
El autor aceptó el parche, las pruebas y la revisión independiente de
`6d56db95414571b9cd446523add21b45596afac2`.

**Puerta D — Regresión funcional y científica integrada · AUTHOR APPROVED.**
El autor cerró el bloqueante de Monitor y aceptó D dentro de los alcances
acreditados. Se conservan el BLOCKED original y sus recibos, los resultados
LTI y TMDD, la calificación OpenModelica/FMU y los límites de rutas
profundas de OpenModelica y del carril paralelo.

**Puerta E — TECHNICAL PASS / AUTHOR APPROVED · 2026-12-01.**
El autor acepta el PASS técnico de `2a168b0fb32507cf9fb0b5577f0e19f314e4a8fc`,
las pruebas focales, la rueda temporal y la revisión independiente favorable.
El autor autorizó E sobre el cierre de D
`32386c23f97b7ef6996eebe0d67fa16cbf1dcd0b` y fijó la versión 1.3.0
y la fecha de versión 2026-12-01 en `pyproject.toml`. Core, CLI y
About usan la misma autoridad del producto. El compilador Inno
exige `AppVersion` explícito y mantiene el AppId por usuario.
La rueda temporal y las pruebas focales verifican la identidad de
paquete y su independencia de los proyectos externos. La revisión
independiente fue favorable.
Se adjuntan el [informe de E](../validation/pyxcybsim_1_3_gate_e.md)
y las [notas de versión](../operations/release_notes_1_3_0.md).
F conserva la calificación instalada, los manifiestos definitivos
y la transición desde un D2 genuino de 1.2.0.

#### Puerta F · Construcción y calificación instalada

**Puerta F — IN PROGRESS, pendiente de calificación final.**
F-OM-01 está resuelto. RC4 se conserva como candidato histórico de
diagnóstico y RC5 como par congelado de verificación.

**Dictamen histórico de F — BLOCKED técnico · 2026-12-01.**
Las decisiones del autor se aplicaron en el worktree autorizado. `om_env`
registró una sola distribución editable efectiva 1.3.0. Codex quedó fuera
de D1/D2 y ambos comparten la comprobación de runtime Windows externo,
con selección posterior desde Workbench. RC2 y RC3 rechazaron de forma
controlada la actualización directa del RC13 genuino. La desinstalación
y la instalación limpia conservaron el canario ajeno y obtuvieron salida 0.
Queda pendiente la verificación de todo el estado de usuario tras arrancar
el candidato 1.3.0 definitivo.

El par RC4 se construyó desde `396daec484b5e63a471988bad3eeb2a238d9a509`.
Su D1 reubicado pasó FMU real. En él se reprodujo F-OM-01. El parser exige
la versión 1.2 para trayectorias externas y el generador del scaffold
rechaza las declaraciones externas distintas de 1.1. La ruta integrada
por defecto también prioriza el wrapper de pruebas sobre el paquete
Modelica del proyecto. La revisión independiente confirmó el defecto.
Se preservan los resultados de D, los candidatos y los recibos de F.

La corrección del contrato se ejecutó como F-OM-01. La reanudación de la
calificación instalada requiere decisión del autor. El Live del D2 final
conserva su autorización independiente.
Véase el [informe de la Puerta F](../validation/pyxcybsim_1_3_gate_f.md).

**F-OM-01 — TECHNICAL PASS / AUTHOR APPROVED.**
El autor acepta la corrección `ea0acc0e`, el cierre documental `078002fb`,
las 177 pruebas focales y la revisión independiente favorable. Declara
resuelto el bloqueante. La fuente `ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`
genera scaffolds externos 1.2 y conserva los scaffolds 1.1 byte a
byte. El driver carga el scaffold contiguo con Python aislado. La
ruta directa usa el paquete Modelica del proyecto y mantiene el binding
de las trayectorias. La calificación real sobre el D1 RC5 reubicado
reprodujo las 25 muestras de W7 y las tres de 1.1. El árbol conservó
sus 18.007 archivos. Pasaron 177 focales, el W7 histórico y la revisión
independiente. El [expediente F-OM-01](../validation/pyxcybsim_1_3_gate_f.md#f-om-01--generación-y-ejecución-modelica-12)
identifica ambos medios RC5 y documenta sus resultados y límites.

**F · Tramo offline — TECHNICAL PASS · 2026-12-02.**
Se calificó el par RC5 congelado de `ea0acc0e` con usuario estándar en
Windows Sandbox sin red. D1 reubicado y D2 instalado conservaron los
18.007 archivos de producto. Con RC13 genuino, la actualización directa
se rechazó con código 7 sin alterar el predecesor. Se calificó la vía de
desinstalación e instalación limpia con retención de preferencias,
perfiles, historial, proyectos y archivos ajenos en los casos probados.
Pasaron la detección opcional de Codex, los recorridos sintéticos de
ambos medios, los notebooks y OpenModelica y FMU reales e integrados.
El dossier local vincula RC5 con los 656 archivos nativos idénticos de
RC13 y registra el D2 sin firma. Véase el
[informe y matriz de evidencia](../validation/pyxcybsim_1_3_gate_f.md#continuación-offline-de-f--rc5--2026-12-02).

**F-LIVE-RC5 — TECHNICAL PASS · 2026-12-02.**
El D2 RC5 de `ea0acc0e` conservó los 18.007 archivos de producto
y acreditó el turno único de Codex-managed con el runtime oficial
externo 0.167.1 y selección del servidor `gpt-6.1-sol / low`.
El README exacto, Python y Git con salida 0, Bind/Lower con cero
diagnósticos y Review quedaron correlacionados con el terminal.
Se verificaron MXC, logout y cierre con inventario vacío. Se conserva
el alcance histórico de C2.3 y la distinción entre el modelo de sesión
y el motor efectivo no observable.

**Puerta F — TECHNICAL PASS / AUTHOR APPROVED.**
El autor aceptó D1/D2 RC5, incluidos el PASS offline y F-LIVE-RC5, sobre el cierre
técnico `885eaf5a536dea21cf904ab9f114e864c4d0a36a`. Véase el
[registro de consolidación y traspaso editorial](../operations/pyxcybsim_1_3_consolidation.md).
El autor aceptó el tramo offline de `d626452`. Se mantienen las
identidades de RC5 y los antecedentes RC1–RC4. La firma de D2 y las
condiciones definitivas de distribución corresponden a G. Véase el
[informe del ensayo autenticado](../validation/pyxcybsim_1_3_gate_f.md#f-live-rc5--calificación-autenticada-final--2026-12-02).

**Propuesta de continuación de F, anterior a esta calificación.**
Cuando el autor autorice la continuación, reanuda exclusivamente la
Puerta F con la matriz y el prompt original de abajo, las decisiones del
autor y el RC5 exacto del expediente. Comprueba fuente, huellas y entradas vigentes
antes de ejecutar. Reutiliza el build si conserva su identidad.
Califica D1/D2 y la transición desde el RC13 genuino en Windows limpio,
incluido el estado de usuario tras arrancar el nuevo D2, la detección de
Codex, la ciencia instalada y la auditoría de distribución. Las pruebas
de F ya acreditadas mantienen el alcance de sus medios. El ensayo
autenticado D2 requiere consentimiento personal y autorización propia
de despacho tras el cierre offline. Detente para aceptación y conserva
G, promoción y publicación para su autorización correspondiente.

Matriz original de calificación

| Bloque | Evidencia y criterio de aceptación propuestos |
| --- | --- |
| F.1 · Admisión y metadata | Fijar el HEAD limpio y la rama del worktree `notes/worktrees/a1-supervised-linear`. Registrar intérprete, origen de imports Core/Workbench y metadata editable en `om_env`. El registro editable 1.2.0 es un antecedente del entorno de desarrollo. Comprobar que el staging parte de fuentes versionadas y que rueda, D1 y D2 contienen un solo `pyxcybsim-1.3.0.dist-info`, sin PEP 610 ni rutas de desarrollo, con `METADATA`, `RECORD`, `core/_product.json`, CLI y About coherentes. Usar un proyecto externo con TOML señuelo. La fecha normativa sigue siendo 2026-12-01. |
| F.2 · Build, congelación y equivalencia | Fijar locks, exports V8/ICU y lxml, compilador, Python embebido y política de aprovisionamiento Codex. Generar el D1 desde un staging nuevo y compilar D2 desde su ZIP verificado. Emitir `BUILD-PROVENANCE.json`, `portable-manifest.json`, `release-candidate.json`, inventario de dependencias y SHA-256. Comparar hashes y tamaños del árbol D2 instalado con D1, con excepciones exactas del desinstalador. Conservar medios históricos y dar un nombre nuevo a cada candidato. Distinguir repetición con insumos fijados de identidad binaria entre builds independientes. |
| F.3 · D1 portátil y D2 limpio | En Windows desechable y con usuario estándar, ejecutar D1 antes y después de reubicarlo y desde un directorio de trabajo ajeno. Instalar el Inno real por usuario, verificar AppId y versión PE y del registro, primer arranque, acceso directo, Help/About, reinstalación de la misma versión y desinstalación. Medir preservación de proyecto externo, ajustes, sesiones y archivos ajenos, junto con limpieza de procesos, temporales e inventario. |
| F.4 · Transición D2 genuina | Usar el RC13 1.2.0 original. Guardar inventario y canarios de datos antes del intento directo. Si Inno rechaza el inventario anterior, comprobar que el rechazo deja operativos la instalación y sus datos. Para la vía recomendada de desinstalación e instalación limpia, conservar explícitamente las adiciones ajenas dentro del árbol y calificar la retención del estado de usuario. Registrar por separado actualización, transición documentada, reinstalación y nueva instalación. |
| F.5 · Workbench y agente instalado | En ambos formatos, acreditar Workbench autónomo y Codex opcional según la política de aprovisionamiento aprobada. Probar apertura de proyecto externo, Help, MathJax, notebooks con kernel y cierre, Monitor/Export y controles focales de Source/Review. Usar el runtime oficial Codex 0.167.1 y auxiliares cotejados con C1 en los recorridos con agente. Probar arranque, seis herramientas científicas, permisos, sesión y cierre con proveedor sintético local. Distinguir SIWC de Codex-managed. C2.3 conserva su alcance autenticado histórico. Una nueva prueba autenticada exige autorización expresa con candidato, datos, cuenta y presupuesto. |
| F.6 · Runtimes científicos y distribución | Ejecutar controles focales reales OpenModelica/FMU con el producto exacto y los runtimes compatibles declarados. Probar descubrimiento y arranque con rutas Windows representativas, incluyendo espacios y el límite de profundidad documentado. Registrar versión, ruta, modalidad y diferencias frente a D. Verificar avisos, licencias, redistribución, procedencia de nativos, materiales asociados y estado de firma del medio exacto. Registrar requisitos efectivos e impedimentos. |
| F.7 · Dictamen y evidencia | Consolidar por medio y entorno los comandos, códigos, recibos, omisiones, identidades, inventarios y evidencias de limpieza. Solicitar revisión independiente. PASS exige calificación instalada de ambos medios, transición genuina calificada conforme a la vía elegida y cero bloqueantes abiertos. PARTIAL se limita a lagunas secundarias. Identidad, integridad, ciencia obligatoria, seguridad, transición o redistribución material sin acreditar requieren BLOCKED. |

El predecesor preferido es `PyxCybSim-1.2.0-l7-rc13-installer-win64.exe`,
143556926 bytes, SHA-256
`91d366f46f8ee3faab635f6a3b74a7d6fb511ea3bed57b484783873d92b8acaa`.
Las rutas canónicas de candidatos local y del checkout principal, y el
staging histórico `dist/rc13-input` del checkout principal, no contenían
el binario al cerrar E. El [recibo de preservación privada](../validation/l7_rc13_private_publication.md)
identifica el activo D2 original `776450842`. En F obtener una copia
autorizada y rehashearla. Si no está accesible, documentar otro D2 genuino
1.2.0 con procedencia y huella verificables y obtener la decisión del autor
sobre su equivalencia. El fixture de versión inferior cubre únicamente
la prueba mecánica con el mismo payload.

**Decisiones del autor para F.** Autorizar el build y los invitados de
calificación. Elegir la vía de transición, recomendada desinstalación más
instalación limpia con retención verificada si el guard rechaza el
predecesor. Una migración in-place que requiera cambiar el instalador
necesita alcance explícito y una calificación propia de inventario,
colisiones, fallo parcial y recuperación. Decidir si Codex se
aprovisionará por separado o irá incluido y verificar las condiciones
de redistribución de esa modalidad. Acordar si la cobertura del candidato
final requiere un Live y, de ser así, autorizarlo por separado. F prepara
la evidencia de firma y canal para la decisión de distribución.

**Prompt propuesto para ejecución autorizada de F.**

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta únicamente la Puerta F con las decisiones expresas del autor.
Lee AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
doc/operations/release_candidate_windows.md y esta matriz del roadmap.
Coteja los informes E, D, C1, C2.3 y L7 RC13 enlazados en el roadmap.

1. Admite el worktree limpio con env_check.py y sondas de procedencia.
   Comprueba manage_prompt_projection.py --check, los insumos fijados,
   el predecesor exacto y la modalidad Codex autorizada antes del build.
2. Construye en un nombre libre usando tools/agent/build_release_candidate.py
   con --candidate, --math-native, --lxml-native, --iscc y el --runtime-lock
   compatible verificado. Si falta un input material, informa su identidad
   y bloqueo. Usa staging nuevo para la rueda normativa de 1.3.0. El overlay
   actual copia miembros sobre el árbol base y no retira el dist-info anterior.
3. Congela los dos medios. En invitados Windows nuevos, reutiliza
   packaging/windows_sandbox_acceptance.ps1 para los casos compatibles y
   packaging/verify_payload_equivalence.py para verificar el árbol instalado.
   El arnés existente espera un upgrade exitoso con fixture compatible.
   Para el RC13 genuino registra el resultado del intento directo y la vía
   aprobada con un recorrido independiente si ese oráculo no aplica. El arnés
   exige reunir D1, D2 y su predecesor en un directorio. Usa copias verificadas
   por SHA-256 en un staging separado del candidato.
4. Completa F.3 a F.6 con los scripts canónicos y el Python del medio.
   Usa preflight_runtime.py modelica fmu como referencia del preflight y
   documenta por separado los runtimes y las rutas del usuario instalado.
   Conserva la distinción entre evidencias sintéticas y autenticadas.
5. Escribe el informe de validación de F y actualiza este roadmap. Guarda
   logs y arnés auxiliar bajo notes/agent-runs y salidas congeladas bajo
   dist/candidates. Mantén en sólo lectura el código de producto y los
   medios históricos salvo cambios expresamente autorizados. Revisa de
   forma independiente. Ejecuta check_notes_lifecycle.py con om_env y
   git diff --check. Registra el dictamen PASS, PARTIAL o BLOCKED y detente
   para aceptación. Quedan fuera instalación en host, promoción, publicación
   y cualquier Live autenticado sin su autorización propia.
```

**C2.3 — Primer turno · PARTIAL técnico / AUTHOR ACCEPTED · 2026-12-01.**
El autor aceptó el dictamen de `616b2328e47c6f6444556a08991c672d0983f589`.
Un único `turn/start` real en RC2 instalado produjo terminal
`completed` y recibo Qt correlacionados, README exacto, Git con código
0 y Bind/Lower satisfactorio. El observador no atribuyó ningún ítem al
Python/unittest exigido. La configuración predeterminada ignorada del
proyecto se creó antes del despacho. Logout, cuenta ausente y cierre con
inventario vacío verificados. Revisión independiente favorable a PARTIAL.
El primer expediente se conserva en el
[informe C2.3](../validation/p1_d2l_c2_3_live.md).

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Activa solo el punto de C2 expresamente autorizado. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md, la sección
C1/C2 de doc/design/assistant_agentic_roadmap_p0.md y los informes
doc/validation/p1_d2l_c1_offline_admission.md, p1_d2l_live.md,
p1_d2l_preflight.md y p1_d2l_usage_interrupt.md en doc/validation.

1. Preparación sin inferencia. Tras autorización de preparación,
   comprueba rama, HEAD, limpieza y versión efectiva. Coteja por huella
   RC2, manifiestos, Codex oficial 0.167.1 y auxiliares, ZIP de los
   cuatro archivos sintéticos y task.txt corregida de C1. Usa solo un
   entorno disponible y autorizado de usuario estándar y perfil nuevo.
   Verifica payload, Python embebido, Git limpio y sin remotos, red
   externa cerrada durante el ensayo offline, CODEX_HOME excluido por
   MXC pyxcybsim-managed, keyring de Codex, workspace-write,
   on-request, revisión de README.md y herramientas científicas.
   Una instalación, si hiciera falta, requiere autorización propia.
   Identifica y prueba con eventos sintéticos una vía de captura local
   en RC2. Debe conservar códigos de salida exactos y correlación con
   el turno, y pasar un control de redacción con datos de prueba.
   Si no se acredita la captura con el candidato congelado y dentro
   del alcance, registra BLOCKED y detente antes de solicitar despacho.
   Presupuesto de esta preparación: cero login, inferencia y resets.
2. Cuenta y catálogo real sin turno. Solo con autorización específica,
   el titular puede realizar un único login interactivo en el perfil
   aprobado. Registra el alias, cuenta y ámbito confirmados por el
   titular, y el resultado de account/read(refreshToken:false) y
   model/list. Verifica proveedor integrado openai y disponibilidad de
   gpt-6.1-sol con esfuerzo low, propuesta basada en el antecedente.
   Cualquier cambio exige una nueva decisión. Mantén un único perfil
   y registra su política de reintentos, propuesta native. Detente tras
   la comprobación en espera de una autorización separada de despacho.
   Si se deniega, expira o cambia la identidad, procede al cierre
   autorizado y registra la limpieza. Cero inferencia y resets.
3. Despacho solo tras confirmación expresa. Pide aprobación de las
   identidades exactas, cuenta y ámbito, modelo y esfuerzo, política
   de reintentos, huella y contenido transmisible del fixture y tarea,
   aprobaciones nativas y presupuesto. Revalida los prerrequisitos
   justo antes del envío. Un único turn/start en conversación nueva
   efímera. Se proponen 15 minutos hasta solicitar Interrupt y pasar
   a cierre controlado. Las continuaciones y los reintentos nativos
   pertenecen al mismo turno. Cero reenvíos del operador y cero resets.
   Ante error, denegación, interrupción o pérdida de correlación,
   conserva evidencia y cierra sin otro inicio.
4. Evidencia y limpieza. Correlaciona threadId, turnId y el identificador
   de cada ítem con Local turn receipt y terminal de Qt. Captura los
   eventos de fin de comando, incluido commandExecution.exitCode y
   salida comprobable, para Python embebido con unittest discover y
   git diff -- README.md. Verifica el README esperado, integridad de
   los demás archivos, resultado y procedencia de Bind/Lower, texto
   final, terminal oficial y ausencia de trabajo pendiente. Registra
   modelo solicitado, de sesión y efectivo cuando conste, aprobaciones
   y uso por ventana si está disponible. Conserva campos permitidos
   en recibos locales y excluye credenciales, URL de OAuth y datos
   personales. Verifica logout, account/read posterior sin cuenta,
   cierre de procesos e inventario final del invitado.
5. Dictamen. PASS exige autorizaciones e identidades exactas, un único
   inicio, terminal completed correlacionado, Python y Git con código
   0 y salida esperada, Bind/Lower acreditado, efectos dentro del
   alcance y limpieza verificada. Si el modelo efectivo no es
   observable, registra el límite y aplica el criterio de evidencia
   que el autor haya autorizado antes de enviar. PARTIAL corresponde
   a un despacho autorizado con evidencia útil y un resultado o
   terminal incompleto, incluida cancelación, con integridad y cierre
   seguros. BLOCKED corresponde a una condición de admisión ausente,
   autorización o identidad divergente, efecto fuera de alcance,
   captura no acreditada antes del despacho o integridad, exposición
   o limpieza sin resolver. Registra los comandos y códigos, recibos
   y revisión independiente, y cierra con check_notes_lifecycle.py y
   git diff --check. El D2-L Live histórico conserva su PARTIAL.
6. Transferencia a F. Exige evidencia offline propia en D1 reubicado y
   D2 por usuario estándar sobre medios finales exactos. Incluye
   transición D2 desde 1.2.0 genuino, estado y limpieza. Para acreditar
   Codex-managed autenticado en 1.3.0, propón al menos un ensayo focal
   separado sobre D2 final. Extiende esa evidencia a D1 solo si se
   demuestra equivalencia de runtime, perfil, permisos y estado, y
   pasan sus recorridos propios. Si hay un delta material, somete
   cobertura autenticada D1 a otra decisión. RC2 y SIWC conservan sus
   respectivos alcances históricos.

Detente en cada punto de decisión para autorización expresa. Los
candidatos, fuentes científicas y código de producto quedan en lectura.
```

#### Próximo prompt definitivo · C2.2, cuenta y catálogo sin turno

**C2.2 — AUTHOR APPROVED · 2026-12-01.** El autor aceptó el PASS
técnico de `70180d2b73f3b04d2b0903967f7232a21fa53dbd`, sus
recibos y la revisión independiente. El modelo efectivo de inferencia
sigue pendiente de comprobación.

**Cuenta y catálogo real sin turno · PASS técnico · 2026-12-01.**
El autor aceptó el bloqueo de `29b2a770591520ca663ba3cb19eb53d6b4963746`
y autorizó una excepción de conectividad estándar de Windows Sandbox
para esta sesión desechable. Se instaló el RC2 genuino, se verificaron
18 004 archivos byte a byte y se obtuvo el consentimiento personal y
la confirmación de cuenta y ámbito. Con el alias `titular-c22`, el
catálogo oficial mostró `gpt-6.1-sol` con `low`. La configuración
acreditó `openai` y reintentos `native` sin override `finite`.
Un login y un logout verificado. Cero hilos, turnos, inferencia y
resets. Invitado cerrado e inventario vacío. Revisión independiente
favorable. [Informe final C2.2](../validation/p1_d2l_c2_2_account_catalog.md#cuenta-y-catálogo-real-con-excepción-autorizada--1-de-diciembre-de-2026).

**Intento anterior · BLOCKED por egreso / AUTHOR ACCEPTED · 2026-12-01.**
Coincidieron las 29 identidades congeladas. La receta offline conserva
su AUTHOR APPROVED. La red conectada de Windows Sandbox no acreditó
una frontera previamente activa para limitar la salida a autenticación
y consultas oficiales de Codex y mantener sin red a las herramientas.
Se detuvo la admisión antes de iniciar el invitado o solicitar el
consentimiento. La revisión independiente confirmó el dictamen.
[Informe de la continuación](../validation/p1_d2l_c2_2_account_catalog.md#continuación-autorizada--1-de-diciembre-de-2026).

En esa admisión, la comprobación de cuenta y catálogo real quedó
pendiente. La recuperación offline resolvió el bloqueo de disponibilidad
del entorno exacto. Se conserva el dictamen de admisión original, **BLOCKED / AUTHOR
ACCEPTED**, del commit `0e627a21531b5a169b9ab0cfc94df42592f8452b`. La
comprobación de cuenta se detuvo antes del consentimiento personal y sin
login ni consultas reales. [Informe del intento original](../validation/p1_d2l_c2_2_account_catalog.md).

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo la continuación de C2.2 cuando el autor autorice
expresamente la comprobación de cuenta y catálogo y el entorno
necesario para ella. Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, el prompt operativo de roadmap
y los informes registrados de recuperación offline, C2.1 y preflight.

1. Entorno antes de acceder a la cuenta. Confirma rama, HEAD, limpieza,
   versión 1.2.0 y om_env. El invitado de la recuperación fue destruido.
   En un Windows Sandbox desechable nuevo, usa las partes validadas de
   la receta run-guest.ps1, guest.ps1 y sus insumos bajo
   notes/agent-runs/2026-12-01/c2-2-offline-recovery/ para instalar
   el Inno original RC2 como usuario estándar con perfil nuevo.
   SHA-256 del instalador:
   a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd.
   Conserva el portapapeles deshabilitado y los mapas
   en lectura. El runner offline cerrado no sirve como sesión en vivo.
   Aplica únicamente la autorización de red de la sesión. En la
   pasada conectada del 2026-12-01 el autor dispensó el filtro por
   destino solo para ese invitado y sus fixtures. La excepción
   no se transfiere automáticamente a ensayos posteriores.
   Conserva sin cambios el perfil de herramientas y la red del host.
   Revalida solo los controles ligados a esta instancia: huellas de
   insumos y observador, instalación y orígenes de Python/Codex 0.167.1,
   proyecto limpio sin remotos, cuenta ausente, stdio y perfil MXC
   pyxcybsim-managed con keyring, exclusión de CODEX_HOME,
   workspace-write, on-request y revisión de README.md. Confirma la
   carga de capture.py con SHA-256
   6bd022f1ae30c22a3a877880127c3f63e8383bc2381f7b168def2d1a6c950006.
   Reutiliza los recibos de equivalencia,
   Rehearsal y captura. Reabre un control offline solo si cambia un
   insumo o falla una precondición. Detente ante discrepancias.
2. Consentimiento y consulta. Con el consentimiento personal y explícito
   del titular para la cuenta designada, permite un único login
   interactivo oficial. El titular confirma cuenta y ámbito. Registra
   solo un alias. Consulta account/read(refreshToken:false), model/list
   y config/read mediante los controles soportados. Coteja openai
   integrado, gpt-6.1-sol con low, y reintentos native sin override
   finite. Distingue disponibilidad en catálogo de configuración de
   sesión y de modelo efectivo de inferencia. Ante una cuenta inesperada
   o divergencias, detente y presenta el resultado sin sustituir el
   modelo ni cambiar la política de reintentos. Sin consentimiento,
   detente antes del login y cierra el invitado.
3. Evidencia y cierre. Cero refresh deliberado, thread/start, turn/start,
   inferencia, reenvíos y resets. Guarda identidad y seguridad del
   entorno, alias, resultados mínimos, comandos y códigos, sin secretos,
   URL o códigos de OAuth, datos personales ni frames crudos. Salvo
   continuidad autorizada expresamente, ejecuta logout cuando proceda,
   comprueba cuenta ausente en account/read sin refresco, cierra
   app-server, descendientes e invitado y verifica inventario vacío.
   PASS requiere todos los controles materiales y cierre seguro.
   PARTIAL se limita a lagunas secundarias. BLOCKED ante falta de
   consentimiento o control material, divergencia, exposición o fallo
   de limpieza. Actualiza el informe C2.2 y el roadmap, y verifica
   check_notes_lifecycle.py y git diff --check.
4. Entrega el dictamen y detente. C2.3 y cualquier turn/start requieren
   autorización independiente. D2-L Live histórico sigue PARTIAL.
   Conserva código, versión, candidatos y artefactos congelados.
   Quedan fuera instalaciones en el host, builds, promoción y publicación.
```

#### Próximo prompt propuesto · Recuperación de admisión de C2.2

**Cierre instrumental de la recuperación offline · PASS técnico · 2026-12-01.**
La primera pasada autorizada en el nuevo incremento verificó el Inno
D2-L RC2 genuino como usuario estándar, 18 004 archivos byte a byte,
el Rehearsal sin cuenta, y el observador sintético con Python embebido.
Los ocho campos anteriormente nulos se exportaron, se verificó el
checksum y el invitado terminó con inventario vacío. La revisión
independiente fue favorable. Véase el
[cierre instrumental](../validation/p1_d2l_c2_2_offline_recovery.md#cierre-instrumental--1-de-diciembre-de-2026).

**C2.2 — Recuperación offline: AUTHOR APPROVED.** El autor aceptó el
PASS de `bcd281d7589611c6847112a9aa8a4feffc69910c`. El bloqueo previo
de infraestructura queda **RESUELTO**. Reutilizar la receta y los
recibos validados. Repetir la recuperación offline solo si cambia un
insumo o falla una precondición posterior.

**Reejecución anterior · PARTIAL / AUTHOR ACCEPTED · 2026-12-01.**
El autor aceptó el dictamen del commit `6479ec67020ab506fce5345b781a9cdd42c064c3`.
Inno y las comprobaciones offline concluyeron en un invitado nuevo.
Se acreditaron 18 004 archivos byte a byte, dos excepciones del
desinstalador y códigos 0 de Inno, equivalencia, Python y actor. El
coordinador devolvió 1 al intentar leer un log vacío antes de exportar
ocho campos de calificación. El invitado se cerró con inventario vacío.
La revisión independiente confirmó el dictamen. La corrección de la
exportación pasó una prueba focal local. En ese momento la admisión
C2.2 seguía bloqueada por la evidencia pendiente de exportar.

**Primer intento de recuperación · BLOCKED técnico · 2026-12-01.**
Se ejecutó una vez el Inno original de D2-L RC2 como usuario estándar
en un invitado con red externa y portapapeles deshabilitados y mapas
de solo lectura. Se confirmaron los marcadores de instalación por
usuario satisfactoria y la presencia de Python embebido. El arnés
terminó antes de cotejar el payload y de validar Rehearsal y captura
desde el producto instalado. El invitado se cerró con inventario vacío.
La revisión independiente confirmó el dictamen. Véase el
[informe de recuperación offline](../validation/p1_d2l_c2_2_offline_recovery.md).

La receta verificada queda conservada. La cuenta y el catálogo real de
C2.2 requieren autorización separada y consentimiento personal.
D2-L Live histórico sigue PARTIAL y C2.3 sigue sin autorización.
La versión efectiva permanece en 1.2.0 con objetivo 1.3.0.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo la recuperación offline de admisión de C2.2, tras recibir
autorización explícita para preparar el invitado e instalar D2 RC2
en él. Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md, los registros
C1 y C2 del roadmap y los informes p1_d2l_c1_offline_admission.md,
p1_d2l_c2_1_local_capture.md, p1_d2l_c2_2_account_catalog.md y
p1_d2l_live.md en doc/validation. Confirma rama, HEAD, limpieza,
versión efectiva 1.2.0 y om_env.

1. Identidad y aislamiento. Coteja por lectura el instalador D2 original
   PyxCybSim-1.2.0-p1-d2l-offline-rc2-installer-win64.exe con SHA-256
   a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd.
   Coteja D1 de referencia, manifiestos, Codex oficial 0.167.1 y sus
   seis binarios, esquemas, ZIP del proyecto, cuatro miembros, tarea
   corregida y capture.py contra las identidades de C1 y C2.1.
   Usa un invitado Windows desechable, sin red externa ni portapapeles
   compartido y con usuario estándar y perfil nuevo. Monta los medios
   congelados en lectura y limita la salida al directorio de recibos.
   Usa la infraestructura de invitado ya disponible. Si no está
   disponible, detente. Conserva las instalaciones y configuración del host.
2. Instalación. Ejecuta el instalador congelado una sola vez, por
   usuario, siguiendo la invocación /CURRENTUSER del informe Live.
   Registra comando, código y log. Coteja los 18 004 archivos de
   payload instalado con el D1 congelado mediante
   packaging/verify_payload_equivalence.py. Conserva únicamente las
   excepciones documentadas del desinstalador, si aparecen. No uses
   el portátil reubicado como instalación D2.
3. Comprobación offline. Acredita los orígenes en Python embebido,
   Git sintético limpio y sin remotos, perfil nuevo, stdio,
   pyxcybsim-managed con MXC y exclusión de CODEX_HOME, keyring,
   workspace-write, on-request, revisión de README.md y registro de
   herramientas científicas. En Rehearsal, verifica cuenta ausente
   por account/read(refreshToken:false) y cero despacho. Carga el
   observador externo exacto con Python embebido y verifica
   correlación y redacción con eventos sintéticos, sin iniciar hilos
   ni turnos. Registra huellas, comandos, códigos y recibos mínimos.
4. Criterios de parada y limpieza. Detente ante huella distinta,
   fallo de instalación, cuenta o credencial inesperada, red externa,
   discrepancia de perfil, captura no acreditada o limpieza fallida.
   Cierra los procesos del invitado y verifica inventario final vacío.
   Conserva evidencia de preparación reproducible. Si una fase
   posterior necesita otro invitado, se revalida el entorno exacto
   con su propia autorización. PASS de recuperación solo acredita
   instalación y comprobación offline. Ante un control material
   fallido, registra BLOCKED y la dependencia. Ejecuta
   check_notes_lifecycle.py y git diff --check.
5. Decisiones posteriores. Detente tras el dictamen. Solicita otra
   autorización para reanudar C2.2, con consentimiento personal y
   explícito del titular antes de autenticar. Solo entonces podrán
   acreditarse cuenta y catálogo real sin turno. C2.3 requiere otra
   autorización expresa para el único despacho.

Presupuesto de la recuperación: cero OAuth, autenticación, inferencia,
hilos, turnos y resets reales. Fuera de alcance: cambios del host o
candidatos congelados, builds, cambios de versión, promoción y publicación.
D2-L Live histórico sigue PARTIAL y C2.3 sigue sin autorización.
```

#### Puertas G1 y G2

**F — TECHNICAL PASS / AUTHOR APPROVED.** La referencia vigente es el
[expediente F](../validation/pyxcybsim_1_3_gate_f.md). Las entradas
anteriores conservan el estado observado en sus fechas.

**G1 — BLOCKED / AUTHOR ACCEPTED · 2026-12-02.** El
[dictamen inicial](../validation/pyxcybsim_1_3_gate_g1.md) y su aceptación
quedan registrados. [G1-R](../validation/pyxcybsim_1_3_gate_g1r.md) completó
SOURCE, sumas y revisión independiente para la fuente RC5
`ea0acc0e3a0767cd5c02a802cf72f9ed21d0ebfe`. D2 queda `NotSigned`
por decisión del autor. Los puntos de atribución Git y exposición de los
PDF históricos ya se habían resuelto. La admisión pública aún dependía de
la decisión sobre los cuatro adjuntos RC13 y de la vigencia de las verificaciones.
El estado anterior de G1-R queda como evidencia histórica.

**G1 — TECHNICAL PASS / AUTHOR APPROVED · 2026-12-02.** El
[dictamen G1-R2](../validation/pyxcybsim_1_3_gate_g1r2.md) registra los
tres puntos de exposición resueltos, los cuatro adjuntos originales de
RC13 verificados, el staging exacto de 1.3.0 y la revisión independiente.
El autor aceptó el dictamen y autorizó la apertura y la publicación en G2.

**G2 — PYXCYBSIM 1.3.0 PUBLIC RELEASE PUBLISHED / TECHNICAL PASS · 2026-12-02.**
El [acta de publicación](../validation/pyxcybsim_1_3_public_release.md)
registra la apertura, el tag `v1.3.0` en la fuente RC5 y las cuatro
descargas anónimas verificadas de la
[release estable](https://github.com/mpradovelasco/PyxCybSim/releases/tag/v1.3.0).
Se conserva el [prompt ejecutado](../operations/pyxcybsim_1_3_gate_g2.md#prompt).
El [traspaso editorial](../operations/pyxcybsim_1_3_consolidation.md#traspaso-editorial)
conserva su alcance propio.

## Roadmap execution handoff

Traspaso histórico de la autoría LINEAR. El
[prompt de R1](#prompt-ejecutable-r1) documenta la reorientación al agente
general y el [cierre de A1 local](#a1--cierre-del-alcance-local) registra el
resultado aceptado. La nueva línea de integración autenticada tiene su
propio handoff y requiere nueva autorización para ejecutarse.

Ejecutor futuro [action-execute-roadmap-phases](../../.github/prompts/action-execute-roadmap-phases.prompt.md).
Modo por defecto `ROADMAP_EXECUTION_MODE = stop_after_each_phase`. Esta
planificación no autoriza implementar. La continuación automática exige
invocar el ejecutor con `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`
explícito y respetar las puertas y autorizaciones de cada fase. Este documento
es la memoria canónica del programa agéntico. La próxima campaña usa el
[handoff L7](../pyxcybsim_llm_v1_roadmap.md#32-complete-next-l7-prompt--not-ready--not-authorized)
tras su autorización específica. Tras A1, registrar aquí la evidencia y el
prompt siguiente y esperar confirmación del autor.

### Prompt de ejecución A1 para uso posterior

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Esta petición solo se activa con L7 aceptado, LLM CODE-READINESS — AUTHOR
APPROVED y autorización explícita de A1. Verifica esas decisiones, el main
publicado y el alcance concreto antes de editar. Usa
.github/prompts/action-execute-roadmap-phases.prompt.md.

Lee AGENTS.md, las instrucciones y guías operativas,
.github/prompts/flow-model-lti.prompt.md y
.github/prompts/create-model-linear-spec.prompt.md. Contexto de solo lectura:
handoff L7, UX3/C3, contratos y validadores declarativos, runners y métricas.

Entrega en Workbench alta y modificación de una .modelspec LINEAR del usuario.
Usa los contratos y puertas de A1, primero fake y luego la ruta oficial
Codex/ChatGPT, solo con autorización de autenticación y envío de prueba.
Congela la selección, muestra diff/validación, espera Apply y aplica en el host.
Conserva los servicios de pregunta/revisión previos y la proyección instalada.
No habilites shell, ejecución científica ni otro tipo de artefacto.

Confirma con el handoff L7 el conjunto editable de asistencia/adaptador, editor,
árbol, UI, ayuda y pruebas, y cualquier delta opcional de distribución antes de
tocarlo. Reusa el catálogo y la familia modelspec_linear. Verifica import-origin,
añade las pruebas focales del delta a la validación y monitorea según la guía:
conda run --no-capture-output -n om_env python tools/agent/manage_prompt_projection.py --check
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_prompts.py tests/test_llm_workflows.py tests/test_model_spec_parser_linear.py tests/test_model_spec_validator_contract.py tests/gui/test_workbench_llm_context_preview.py tests/gui/test_workbench_llm_generation_consent.py
git diff --check

Califica el turno real, el aislamiento Windows, el smoke GUI y el delta
D1/D2 con sus comandos, evidencias y revisión independiente. Registra el cierre
y detente para aceptación y decisión sobre A2.
```
