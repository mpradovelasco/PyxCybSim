# C3-P0 — Caracterización y arquitectura mínima de procedencia científica

**2026-11-13 · Diseño y alcance aceptados por el autor.** El inventario
describe la base de C3-P0. El [cierre del roadmap](../pyxcybsim_llm_v1_roadmap.md#3771-calificación-y-aceptación-final-de-c3-2026-11-13)
registra el PASS del alcance inicial aceptado y publicado.

**RDX3-RESULT-PROVENANCE-01 — WITHDRAWN BY AUTHOR / NOT REQUIRED · 30-11-2026.**
El autor retiró la ampliación sistemática de procedencia de productores.
Se conserva el alcance de C3 ya aceptado, sus límites de atribución y
la evidencia histórica. [Decisión vigente](../pyxcybsim_llm_v1_roadmap.md#rdx3-result-provenance-01--obligación-residual-de-productores).

## Resumen ejecutivo

PyxCybSim ya conserva una cadena útil en el resultado nativo en memoria,
mapeos y evidencia de backend en las rutas externas, metadatos de exportación
en formatos externos y datos suficientes para ciertas métricas sin conocer la
simulación de origen. Las brechas están en los límites: una tabla nativa
separada del resultado pierde parte de su contexto, una métrica de perfil
no conserva todas las decisiones efectivas sobre su entrada, y una captura
de Sources sólo acredita el contenido que se leyó o preparó para enviar.

C3-1 registra qué tabla, variable, columnas, agrupación y método utilizó una
métrica nativa de perfil ya calculada. C3-3 incorpora en Assistant la evidencia
explícitamente seleccionada. Una asociación durable de exportación (C3-2) o
una extensión de metadatos externos (C3-X) requiere un caso que dependa de ella.

## Autoridad y alcance

Base de `mpradovelasco/PyxCybSim`: [commit publicado de UX3-FINAL](https://github.com/mpradovelasco/PyxCybSim/commit/925ff561eba7d10f6a7492df45e2100e572c10f9)
(`925ff561eba7d10f6a7492df45e2100e572c10f9`). Verificado en GitHub consultando
`main` y por `git ls-remote --exit-code origin refs/heads/main`; coincidió
con el `HEAD` inicial de la rama local `codex/c3-p0`. La base de
integración, verificada contra `refs/heads/main`, es
`aa940034147992e826a383ccfcd73959dbdb87c6`, que contiene la corrección de
metadatos del notebook y es ancestro de C3-P0 y C3-1. Worktree aislado
`notes/worktrees/c3-p0`; ni el checkout principal ni las referencias retenidas
de UX3 son destinos de edición.

Autoridad: [AGENTS](../../AGENTS.md), [instrucciones](../../.github/copilot-instructions.md),
[guía operativa](../guia_operativa_agentes_pyxcybsim.md),
[ciclo documental](../documentation_lifecycle.md),
[acción de planificación](../../.github/prompts/action-plan-roadmap.prompt.md)
y [flujo dominante de datasets](../../.github/prompts/flow-datasets.prompt.md),
con los flujos de cada ruta del inventario. Los registros
[§36.42.4, §36.43.1, §37.53 y §37.68 del roadmap](../pyxcybsim_llm_v1_roadmap.md)
y el [diseño RDX-3 Sources](rdx3_traceable_scientific_source_context.md)
establecen política, límites y propiedad. La [calificación S4](../validation/rdx3_s4_integrated_qualification.md)
cierra Sources, sin calificar productores C3; [UX3-FINAL](../validation/l6_ux3_final.md)
cierra la UX aceptada. El [diseño de contexto documental](assistant_document_context_and_recovery.md)
distingue explícitamente su procedencia operativa de la científica. Las notas
[W0/W6 de diseño activo](pyxcybsim_active_design_notes.md) explican las decisiones
sobre overrides, tablas y wrappers. Ninguno sustituye código, declaraciones
guardadas y pruebas como evidencia de comportamiento.

### Alcance normativo de C3

C3 proporciona procedencia y contexto científico de forma incremental.
Assistant recibe la selección explícita de resultados, sus variables y
observaciones, y la información científica y de ejecución sustentada por
las fuentes seleccionadas. Las incógnitas forman parte del contexto.

Quedan fuera los motores de análisis científico, los métodos deterministas
nuevos, PK/PD, PBPK y NCA, las interpretaciones mecanísticas automáticas,
la estadística, optimización, sensibilidad e incertidumbre automatizadas,
el análisis general de datasets y la ejecución autónoma. Los módulos
científicos existentes son la autoridad numérica. Un resultado numérico
requiere el método existente correspondiente o una ejecución autorizada
por separado. El programa agéntico posterior definirá los flujos orientados
por prompt files, el uso de herramientas y sus permisos explícitos.

### Política C3-POLICY-01

Aplicar [§37.53](../pyxcybsim_llm_v1_roadmap.md#3753-c3-policy-01--nonblocking-incremental-scientific-result-provenance):
la procedencia es incremental. Su ausencia no impide por sí sola el análisis.
La decisión se toma por operación o afirmación. Si faltan unidades esenciales,
semántica de observación, tiempos, dosis u otras premisas, indicar qué no se
puede sostener y continuar con lo independiente. Una hipótesis causal sigue
siendo hipótesis. Las declaraciones del autor pueden precisar la interpretación
y se conservan junto a los datos registrados si existe desacuerdo. Una
referencia de modelo, archivo o runtime acredita su alcance documentado.
Atribuirle observaciones concretas requiere evidencia de la ejecución.
Se conservan como desconocidos los hechos históricos que no se registraron.

| Estado | Qué permite afirmar |
| --- | --- |
| **EXISTS / VERIFIED** | En el inventario, el contrato está comprobado en código o pruebas; en uso, un registro identificado acredita únicamente el hecho observado que cubre. Que un registro contenga una declaración acredita su presencia, no su verdad científica. |
| **PARTIAL** | Parte de la cadena está documentada; nombrar cada tramo conocido y el que falta. |
| **DECLARED BY AUTHOR** | Afirmación explícita, con origen y alcance propios; no se convierte automáticamente en medición, ejecución o verificación. Incluye la premisa declarada aunque el documento que la contiene esté identificado. |
| **DERIVABLE WITH QUALIFICATIONS** | Inferencia explicable a partir de evidencia citada, con condiciones y límites; por ejemplo, unidad efectiva derivable de columnas homogéneas en una exportación cuyo contrato las define. |
| **UNKNOWN** | El valor o vínculo no se registró, no está disponible o no puede verificarse con la evidencia usada. |
| **NOT IMPLEMENTED** | Capacidad concreta ausente en la base inspeccionada; no es un juicio de defecto ni de validez del dataset. |

**Trazabilidad** vincula la afirmación con la evidencia que se usó.
**Reproducibilidad** requiere, según la pretensión, entradas, método y entorno
suficientes para repetir el cálculo o la ejecución. **Interpretabilidad** exige
entender qué representan valores, unidades y condiciones. **Validez científica**
depende de que las observaciones y el método justifiquen la conclusión. Se puede
recalcular una métrica de un CSV y citar sus bytes sin poder reproducir ni atribuir
la simulación original, y una cadena de registros completa no valida por sí sola
un modelo, una comparación o un mecanismo.

## Inventario de la base publicada

Los identificadores que siguen están acotados a su productor: igualdad de nombres,
rutas, `ID` o índices no identifica por sí sola la misma ejecución o tabla. La
evidencia de las pruebas citadas es inspección de sus aserciones; no ejecución
nueva de esas pruebas en P0.

### A. Experimentos nativos declarativos

| Transición y autoridad | Qué conserva y quién lo usa | Límite y consecuencia para C3 |
|---|---|---|
| **DECLARADO POR EL AUTOR.** El parser crea el IR inmutable `ExperimentSpec` con nombre y versión de gramática, modelo (módulo, fábrica, variante y tipo), unidades, malla, iniciales, regímenes, estudio, ejecución, salidas, datasets y métricas. `parse_experiment_spec_file` fija `source_path` absoluto y retiene el `source_name` de la llamada. El texto en memoria puede tener un nombre sin ruta. La validación usa el IR y emite diagnósticos con ubicación. | El IR sigue accesible en el plan y el resultado. El nombre y la versión identifican la declaración en contexto. | Un nombre de fuente, una ruta y una versión de gramática son referencias parciales para distinguir revisiones. Conservar la declaración como autoridad y usar la ruta solo cuando existe. [IR](../../core/scenarios/experiment_specs/ir.py), [parser](../../core/scenarios/experiment_specs/parser.py), [validación](../../core/scenarios/experiment_specs/validator.py), [diagnósticos](../../core/scenarios/experiment_specs/diagnostics.py). |
| **EXISTE / VERIFICADO.** El binding inspecciona la fábrica y produce `ResolvedModelContract` con tipo/nombre, estados, entradas, salidas, observables, parámetros y `meta`. `ModelResolution` distingue importable/proyecto y registra módulo declarado, ruta y, si aplica, raíz y marcador del proyecto. | `LoweredExperiment` reúne IR, contrato, modelo, especificaciones de simulación, runner, entradas, estudio y postprocesado. Su `provenance` conserva `source_name`, modelo/fábrica/variante declarados, resolución, modo/engine, política de compilación y agrupamiento, conjuntos de nombres y unidad de muestreo si se declaran datasets. `source_path` permanece en el IR. | La resolución registra el archivo resuelto. La identidad de sus bytes, sus dependencias y la revisión histórica quedan **DESCONOCIDAS** si solo se dispone de rutas. La cabecera de modelo generado vincula módulo y `.modelspec` con destino comprobado, dentro de su alcance de codegen. [Binding](../../core/scenarios/experiment_specs/model_binding.py), [resolución](../../core/scenarios/experiment_specs/model_resolution.py), [lowering](../../core/scenarios/experiment_specs/lowering.py), [cabecera](../../core/models_py/specs/provenance.py). |
| **EXISTE / VERIFICADO.** `materialize_experiment_cases` comparte la expansión/preprocesado del runner. Produce índice local, overrides, metadatos y procedencia de nombre/versión/modo. `run_experiment_spec` pasa la procedencia de lowering en `experimentspec_provenance` dentro de `base_meta`. | La ruta LTI ordinaria delega a `run_study` y la ruta LTI IOV consume casos de ocasión materializados. Las rutas dinámicas producen `DynamicRunOutcome` con tiempos, estados, salidas, unidades/etiquetas, discontinuidades, caso, overrides, resultado y parámetros disponibles. `ExperimentRunResult` conserva todos estos contratos y registra su rama de ejecución. `metrics_only` puede materializar y calcular métricas matriciales sin trayectorias. | El índice es local a la expansión, y en LTI ordinario la ejecución vuelve a generar los casos mediante el camino compartido. Atribuir el backend de la fachada y los parámetros como lo que son. Reconstrucción exacta del entorno y de las entradas ejecutadas requiere evidencia adicional cuando la afirmación la necesita. [Casos](../../core/scenarios/experiment_specs/cases.py), [ejecución](../../core/scenarios/experiment_specs/execution.py), [LTI IOV](../../core/scenarios/experiment_specs/lti_cases.py), [dinámicos](../../core/scenarios/experiment_specs/dynamic.py). |
| **PARCIAL al separar tablas.** `build_experiment_dataset_artifacts` crea artefactos en memoria con nombre de experimento/dataset, tipo, tablas, dependencias de observaciones y unidades de tiempo y dosis donde se declaran. La rama dinámica registra eventos y columna de valor además del tipo de runtime. Las métricas reciben los artefactos por nombre. | `LoweredDatasetSpec` conserva selección de fuente de variable, muestreo e interpolación. `ExperimentRunResult.datasets` y `.metrics` ofrecen directamente tablas. Un CSV que solo serializa filas conserva sus columnas, no los registros envolventes. | Reutilizar los registros completos cuando estén disponibles. Para un enlace que deba sobrevivir a un archivo separado, extender en su productor solo la referencia necesaria al insumo efectivamente usado. [Artefactos](../../core/scenarios/experiment_specs/datasets.py), [exportador](../../core/scenarios/datasets.py), [métricas de experimento](../../core/scenarios/experiment_specs/metrics.py). |

El tutorial `LTIFixedDoseDatasets` proporciona el caso de aceptación declarativo con malla y muestreo distintos, bolo como salto de estado, `Ac` como cantidad en mg y `Cp` como observable en mg/L. El código de prueba comprueba recorrido y metadatos de dosis, resolución del mismo modelo en validación/lowering/ejecución, orden de casos y construcción de artefactos después de la ejecución. Se inspeccionaron `test_canonical_v1_0_smoke_example_exercises_full_pipeline`, `test_validation_lowering_and_execution_bind_the_same_project_model`, `test_materialize_experiment_cases_matches_simulation_case_order_and_is_immutable`, `test_result_snapshots_outcomes_and_provenance` y `test_artifacts_are_built_only_after_run_study_returns`. [Tutorial](../../experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec), [smoke](../../tests/test_experiment_spec_v0_1_smoke.py), [resolución](../../tests/test_experiment_spec_model_resolution.py), [casos/métricas](../../tests/test_experiment_spec_metrics.py), [ejecución](../../tests/test_experiment_spec_execution.py), [datasets](../../tests/test_experiment_spec_datasets.py).

### B. Ejecución nativa desde Python

**EXISTE / VERIFICADO.** `LinModel`, `NonLinModel` y `HybridLinNLModel` contienen nombre, parámetros y constructor de la dinámica. Los sistemas instanciados pueden aportar matrices, nombres y metadatos de unidades y observables según el modelo. El llamador construye `SimSpec`, `SimSpecNL` o `SplitSpec` con tiempos, condiciones iniciales, entradas y controles de método. Un estudio Python puede usar `StudyPlan` y `run_study`; `run_plan` y `run_cases` también operan sobre planes y casos Python. Las entradas incluyen constantes, callables y, según la ruta, eventos compilados y saltos. [Lineal](../../core/models_py/linmodels.py), [no lineal](../../core/models_py/nolinmodels.py), [híbrido](../../core/models_py/hybridmodels.py), [estudios](../../core/scenarios/study_api.py), [compilación](../../core/scenarios/study_compile.py), [runner](../../core/scenarios/runners.py).

**PARCIAL.** El runner conserva el `Case` (overrides y meta del llamador/preprocesador) en `ResultCase` o `FailedCase` (tipo y mensaje). `SimResult`, `SimResultNL` y `SimResultSplit` retienen el job, `t`, `A` y, cuando proceda, parámetros efectivos o matrices bajo solicitud. Los resultados de manager carecen del `SimSpec` completo y el runner no empaqueta una declaración de experimento. Las opciones del llamador son configuración disponible mientras se conserve su objeto. La presencia de un callable, un nombre de modelo o una etiqueta de caso no identifica históricamente su revisión o trayectoria completa. El consumidor de datasets puede usar caso, trayectoria y unidades efectivamente disponibles, sin exigir `.experimentspec`. Los tests `test_run_plan_linear_ok`, `test_run_plan_nl_ok_if_available` y `test_run_plan_failure_isolated_when_fail_fast_false` cubren el contrato representativo. [LTI](../../core/scenarios/engines/simulation_manager.py), [NL](../../core/scenarios/engines/simulation_manager_nl.py), [split](../../core/scenarios/engines/simulation_manager_split.py), [pruebas](../../tests/test_runners.py).

### C. Notebooks Jupyter — procedencia parcial

| Transición | Qué se conserva, autoridad y límite |
|---|---|
| Runner → scaffold `.ipynb` → usuario | `generate_notebook_document` construye celdas y referencias al runner y a la especificación inferida cuando corresponde. El recibo Workbench de generación da rutas de entrada/salida, herramienta y indicador de previsualización (`dry_run`). Acredita generación, no una corrida. El [ejemplo declarativo 05](../../experiments/tutorial/specchap/05_dynamic_exports_pknca_nonmem.ipynb) llama a `runner.run()` desde una celda y está guardado con salidas vacías y contadores nulos. [Generador](../../core/scenarios/experiment_specs/scaffolds/notebook.py), [recibo de generación](../../gui/pyxcybsim_workbench/services/notebook_generation_service.py). |
| Archivo → documento; sesión → archivo por guardado | `NotebookDocument.raw` conserva el JSON con metadatos guardados. `NotebookCell` expone índice, tipo, código, contador y salidas. `NotebookKernelSession` mantiene estado interactivo entre celdas y produce `NotebookCellExecutionResult` con salidas, contador, estado, tiempos y diagnósticos. `NotebookKernelInfo` expone nombre, cwd y el `sys.executable` del proceso que informa. `update_notebook_cell_execution` guarda en el documento salidas y contador, sin serializar estado del kernel, árbol de imports, revisión ejecutada ni datos externos. Las unidades de tablas o gráficos son las que consten en el contenido o en evidencia separada. [Documento](../../gui/pyxcybsim_workbench/services/notebook_document_service.py), [sesión](../../gui/pyxcybsim_workbench/services/notebook_session_service.py), [kernel](../../gui/pyxcybsim_workbench/services/notebook_kernel_service.py). |
| Documento → captura Monitor → exportación explícita | `NotebookOutputCapture` y `notebook_outputs_manifest.json` enlazan las copias de inspección con ruta del notebook, índice de celda/salida, tipo/MIME, contador, fecha de captura y metadatos de salida. La fecha corresponde a la captura. El manifiesto carece de vínculo de productor con revisión exacta de la celda ejecutada, archivos leídos o definición de una métrica. [Captura y exportación](../../gui/pyxcybsim_workbench/services/monitor_capture_service.py). |
| Celdas → archivos externos o productores científicos | En [Vdis_BjornssonFull](../../experiments/VdStudy/Vdis_BjornssonFull.ipynb), la celda `ed8c2987` con contador 12 resuelve y abre libros XLSX y compara `ID`; el contador y la ruta escrita en código dejan desconocidos los bytes leídos y el estado efectivo al ejecutar. El [tutorial externo bicmpk](../../experiments/tutorial/bicmpk/external_om_bicmpk_real_demo.ipynb) consulta `run_report()` y muestra, si existe, evidencia como `result_file` desde el productor. El contenido guardado permite verificar que el código pide esa evidencia. |

Los tests `test_notebook_kernel_session_preserves_state_across_cells`, `test_notebook_document_service_persists_execution_outputs` y `test_notebook_output_capture_exports_text_and_manifest` especifican esos límites. `inspect_notebook.py` inspecciona las celdas y salidas del archivo guardado. `run_notebook.py` generaría evidencia separada de una ejecución instrumentada con salida y log, si se autorizara y ejecutara. C3 puede citar celdas y capturas como evidencia de sus respectivos artefactos y recibir metadatos de los productores cuando existan. Quedan desconocidos el entorno histórico, orden efectivo y dependencias que no consten en evidencia disponible. El alcance P0 fue estático. [Tests kernel/documento](../../tests/gui/test_workbench_notebook_kernel_service.py), [test Monitor](../../tests/gui/test_workbench_notebook_document_service.py), [inspección](../../tools/agent/inspect_notebook.py), [ejecución](../../tools/agent/run_notebook.py).

### D. OpenModelica directo y FMU

Flujos comprobados en código y pruebas, con el alcance de la evidencia indicado debajo.

| Tramo y propietario | Qué registra y quién lo consume | Qué se puede afirmar y qué se pierde |
|---|---|---|
| Declaración externa → `LoweredExternalExperiment` → `ExternalExperimentRunResult` (orquestación) | `prepare_external_experiment` y `run_external_experiment_spec` enlazan la declaración validada y el plan de una sola ejecución con el outcome, el bridge y los exports opcionales. Conservan nombre/versión de la especificación, referencia al modelo, backend solicitado, mapeos y opciones declaradas. La ruta desde fichero conserva el objeto parseado. [Ejecución externa](../../core/scenarios/experiment_specs/external_execution.py) | **DECLARADO POR EL AUTOR** en la especificación. El resultado mantiene los objetos juntos en memoria. El nombre de especificación o el backend en una columna del bridge por defecto no acreditan una revisión, la versión efectiva del runtime ni el contenido de los artefactos. |
| `OMSimulationRequest` → `OMDirectRuntimeBackend.simulate` → `OMSimulationResult` → `om_result_to_external_outcome` (runtime) | Clase Modelica (y ruta de paquete solicitada, cuando se indica), salidas con nombre externo y alias, malla de muestreo, overrides de parámetros y valores iniciales separados en el contrato. El backend emite `simulate` con `numberOfIntervals` y `-override`, registra el comando y obtiene la versión con `getVersion()` cuando está disponible. Extrae cada serie con `val()` en los tiempos de la solicitud. El resultado retiene la solicitud y diagnósticos. El adaptador conserva la clase en `ExternalModelRef.source_model_name`, el backend, los mapeos de variables, `t`, los overrides y procedencia parcial en `ExternalSimulationOutcome`. [Runtime OpenModelica](../../core/models_mo/om_runtime.py) | **EXISTE / VERIFICADO** el contrato. La malla de salida describe las muestras consultadas, no los pasos internos del solver. El runtime directo rechaza opciones arbitrarias en `simulation_options`. La procedencia normalizada no conserva todo el `OMSimulationRequest` ni acredita por sí sola el código exacto de la clase o sus dependencias. |
| Archivo de resultado y unidades OpenModelica (runtime) | `OMResultFileProvenance` recoge la ruta devuelta, formato inferido por extensión, fuente y propietario del directorio. El backend agrega el estado de limpieza. La consulta opcional por componente conserva unidad, unidad de presentación, cantidad y descripción cuando se obtienen. `_unit_for_variable` distingue solicitud, consulta, convención y desconocido. El tiempo conserva unidad solicitada, `s` por convención explícitamente habilitada, o desconocido. [Archivo de resultado](../../core/models_mo/_om_result_files.py), [Consulta de componentes](../../core/models_mo/_om_metadata.py), [Runtime OpenModelica](../../core/models_mo/om_runtime.py) | **PARCIAL**. La ruta devuelta es evidencia de la respuesta del backend, incluso si el directorio temporal se elimina. La extracción directa del archivo figura como diferida y la ruta carece de verificación de contenido. Una unidad solicitada puede prevalecer con aviso si discrepa de la consultada. El alias, la unidad de presentación y el valor numérico no prueban conversión ni equivalencia física. |
| Trayectorias y wrappers (orquestación y runtime OpenModelica) | `OMInputTrajectory` y `OMInputTrajectoryFile` registran variable objetivo, fichero, tabla/columna, unidades, interpolación, extrapolación y propiedad. `om_external_case_to_request` aplica overrides sin aceptar colisiones. La vía de expresión en `.experimentspec` materializa primero la tabla y enlaza un wrapper explícito. El resultado conserva clase original/simulada según binding, tabla, directorios y overrides cuando se registran. [Trayectoria](../../core/models_mo/om_input_trajectories.py), [Runner y política de binding](../../core/models_mo/om_external_runner.py), [Trayectorias declarativas](../../core/scenarios/experiment_specs/external_input_trajectories.py) | **PARCIAL**. Un CSV de auditoría puede quedar solo preparado. Tabla Modelica y overrides acreditan preparación/envío al wrapper, no consumo numérico observado. `external_input_trajectory_runtime_invoked` también aparece al invocar un runner inyectado. Las tablas de dosis de exportación tienen otro contrato. |
| `FMUSimulationRequest` → `FMPyRuntimeBackend.simulate` → `FMUSimulationResult` → `DefaultExternalResultAdapter` (runtime) | El runner resuelve la ruta de la FMU, las salidas solicitadas y combina overrides de parámetros/inicios en `start_values`, con rechazo de colisiones. El resultado bruto normalizado conserva tiempos devueltos, valores por nombre, solicitud, backend y XML. `inspect_fmu_xml` expone nombre, versión FMI, herramienta de generación, identificador, interfaces, valores por defecto y, para las variables que lee, unidades, causalidad y `value_reference`. El outcome conserva el backend, el modelo, los metadatos FMU cuando están presentes, series/alias y una `ExternalSimulationSpec` parcial. [Runner FMU](../../core/models_mo/external_runner.py), [Runtime FMU](../../core/models_mo/fmu_runtime.py), [Adaptador](../../core/models_mo/external_adapter.py) | **PARCIAL**. El XML verifica declaraciones del artefacto inspeccionado. Nombre de artefacto, versión FMI o herramienta de generación no determinan la clase fuente, revisión, versión efectiva de FMPy o solver empleado. El backend puede reducir `output_times` al primer intervalo para `step_size`, filtra opciones y puede reintentar sin varias de ellas. FMPy rechaza trayectorias en este contrato. Un `ExternalVariableRef` explícito prevalece sin reconciliar su unidad con el XML, que puede seguir en `outcome.metadata`. El outcome no conserva íntegro el request FMU ni existe en esta ruta un fichero de resultados equivalente al de OpenModelica. |

Ambas rutas ya convergen en `ExternalSimulationOutcome`. La capa de datasets puede consumir `ExternalBridgedDatasetArtifact` con mapeo explícito, tablas larga/ancha y diagnóstico, sin convertirlo en resultado nativo. Su procedencia es la del bridge y de su especificación o lote, con metadatos de caso seleccionados en las filas. La ruta distinta `export_external_outcomes` escribe manifiesto, tablas, metadatos de caso/modelo/variable/procedencia y diagnósticos. `ExternalLoadedExport` recupera tablas y acompañantes, sin reconstruir todos los campos del outcome. La tabla aislada no retiene el detalle de la procedencia. Los exports externos compatibles con PKNCA/NONMEM reciben mapeos y dosis explícitos, conservan contrato, diagnósticos y metadatos de tabla y son productos de exportación. Las ejecuciones posteriores tienen contratos separados con referencias/checksums de las tablas. PKNCA ofrece ruta `pknca_client` y fake-first, mientras el bridge de ejecución NONMEM actual solo ofrece fake-first. [Bridge](../../core/models_mo/external_dataset_bridge.py), [Tablas de outcomes](../../core/models_mo/external_datasets.py), [Exportación y recarga](../../core/models_mo/external_exports.py), [Exports PK](../../core/models_mo/external_pk_exports.py), [Ejecución PKNCA](../../core/models_mo/external_pknca_execution.py), [Ejecución NONMEM](../../core/models_mo/external_nonmem_execution.py)

Pruebas inspeccionadas. `test_fake_backend_forms_simulate_and_val_commands` demuestra mediante un controlador falso que pueden aparecer ruta, formato y backend aunque no haya habido OpenModelica. `test_request_unit_wins_over_conflicting_metadata_with_diagnostic` documenta el conflicto. `test_fmpy_backend_normalizes_fake_simulation_result` usa FMPy simulado y `test_xml_metadata_inspection_is_backend_independent` separa lectura XML de ejecución. `test_run_external_expression_input_spec_materializes_binds_and_runs_fake_om` prueba el enlace y la creación de la tabla con un runner falso. También se comprobaron las pruebas de conversión/unidades, exportación y recarga. Los smoke de OpenModelica y FMU condicionan la evidencia real a una ejecución efectiva y contemplan indisponibilidad. P0 aporta inspección estática de todos estos casos. [OpenModelica](../../tests/test_om_runtime.py), [FMU](../../tests/test_fmu_runtime.py), [Alias y procedencia](../../tests/test_external_adapter.py), [Especificación externa](../../tests/test_experiment_spec_external_execution.py), [Bridge](../../tests/test_external_dataset_bridge.py), [Exports](../../tests/test_external_exports.py), [Recarga](../../tests/test_external_reloads.py), [Smoke OM](../../tests/test_direct_om_bicmpk_real_smoke.py), [Smoke FMU](../../tests/test_fmu_run_smoke.py)

Para C3 se pueden reutilizar sin cambio los resultados y sus referencias de modelo/variable, los avisos de discrepancia y el manifiesto externo cuando exista. La brecha aparece si una afirmación necesita asociar una tabla seleccionada con un outcome concreto, conocer si el registro corresponde a una ejecución real o confrontar la unidad declarada con la observada. Preservar primero las pruebas que suministra el productor, con la distinción entre campos efectivos, solicitados y consultados. Tratar versión o revisión faltante como **DESCONOCIDA**. Posponer la captura aditiva de información hasta demostrar que una afirmación acordada necesita esos datos.


La API Python externa también conserva trazas de preparación. `external_study_to_cases` añade identificador de estudio y nombres de conjuntos de parámetros e inicios. `_trace_payload` conserva identidades de población/ensemble, sujeto, réplica y muestra cuando existen. `materialize_external_stochastic_population` registra semillas, versión de política, IDs, muestras, covariables y overrides antes del runtime. Sus casos se traducen a solicitudes FMU u OpenModelica. Son evidencia de la materialización, separada del resultado del solver. [Estudio](../../core/models_mo/external_study.py), [Población](../../core/models_mo/external_population.py), [Materialización estocástica](../../core/models_mo/external_stochastic_population.py), [Pruebas de precedencia](../../tests/test_external_study.py), [Pruebas de identidad y semilla](../../tests/test_external_stochastic_population.py)

Para calificación de tutoriales, `RealExternalRunReport` agrupa estado `passed`/`skipped`/`failed` con resultado, motivo y evidencia disponible. El driver real resuelve modelo/paquete en el proyecto propietario y comprueba dependencias y artefactos. El estado solo aporta evidencia real para la ejecución registrada y vinculada al resultado. [Driver real](../../core/models_mo/external_real_driver.py), [Wrapper de tutoriales](../../tools/agent/run_external_tutorials.py)

### E. Datasets, exportaciones y entrada independiente

| Productor → consumidor | Registro existente, autoridad y pérdida | Prueba inspeccionada y decisión |
| --- | --- | --- |
| `ResultCase` / `VarSpec` → `outcomes_to_long_dataframe` → usuario, métricas o exportador ([datasets nativos](../../core/scenarios/datasets.py)) | **EXISTS / VERIFIED:** `CASE_IDX`, `ID` de `case.meta` o índice local, `TIME`, `VAR`, `VALUE`, `UNIT` si el extractor devuelve una cantidad, `LABEL` y metadatos seleccionados. La tabla usa la malla de salida o muestreo solicitado (snap/interpolación lineal o ZOH de esta ruta); no lleva por defecto la unidad de `TIME`, la malla original, el método de muestreo ni el vínculo a la revisión productora. `export_dataset` escribe las tablas/columnas a CSV, XLSX o MAT; no serializa el artefacto ni su `provenance`. | [`test_declared_datasets_are_constructed_from_existing_outcomes`](../../tests/test_experiment_spec_execution.py) y [`test_advanced_artifacts_execute_through_existing_helpers`](../../tests/test_experiment_spec_datasets.py). Reusar la tabla y exportación; enlace opcional sólo para la ruta donde se necesite persistir la cadena. |
| `build_experiment_dataset_artifacts` → `ExperimentDatasetArtifact` → métricas y exportación nativa ([artefactos declarativos](../../core/scenarios/experiment_specs/datasets.py)) | **PARTIAL:** nombre, tipo, tablas, dependencia nominal de observaciones, unidades objetivo de muestreo y dosis, columnas de unidad y jerarquía LTI; en dinámicos también eventos, `value_column` y tipo de runtime. El largo dinámico conserva `TIME/VAR/VALUE/UNIT` e IDs; las filas de eventos dinámicos pueden incluir `SOURCE_REGIMEN`, `SOURCE_EVENT`, `SOURCE_ORDER`. Las opciones efectivas de muestreo quedan en el plan y en los valores exportados, no todas en el artefacto. El remuestreo dinámico tiene restricciones propias: no extrapola y exige interpolación lineal declarada cuando no coinciden los puntos. | [`test_multi_root_artifacts_preserve_user_cohorts_and_hide_synthetic_root`](../../tests/test_experiment_spec_datasets.py) y [pruebas de exports dinámicos](../../tests/test_experiment_spec_dynamic_exports.py). Reusar vínculos nominales dentro del resultado; distinguir limpio, con error residual y observación importada. |
| `to_nonmem_events` / `to_pknca_tables` y exportaciones dinámicas → tablas compatibles ([datasets](../../core/scenarios/datasets.py), [artefactos](../../core/scenarios/experiment_specs/datasets.py)) | **EXISTS / PARTIAL:** eventos y observaciones con IDs/tiempos, dosis, tasas y duraciones según la ruta; columnas de unidad de dosis opcionales. PKNCA concentra `ID/TIME/CONC` y metadatos solicitados, sin conservar `UNIT` del largo por defecto. En dinámicos la fuente de eventos, la selección del valor limpio o con error residual simulado y el mapeo NONMEM de compartimento son explícitos. Formato compatible no acredita ejecución de NONMEM o PKNCA. | [`test_dynamic_nonmem_rejects_missing_or_inferred_target_cmt`, `test_dynamic_export_observed_value_uses_residual_column_explicitly`](../../tests/test_experiment_spec_dynamic_exports.py). Reusar; no deducir unidades de concentración, compartimento o dosis del nombre de archivo. |
| Outcomes externos → tablas long/wide y puente → `ExternalExportManifest` / `ExternalLoadedExport` ([puente](../../core/models_mo/external_dataset_bridge.py), [exportación](../../core/models_mo/external_exports.py)) | **EXISTS / PARTIAL:** el exportador general permite CSV/Parquet y escribe metadatos y diagnósticos JSON, además del manifiesto con rutas, formato, columnas y conteos. `_metadata_payload_from_outcomes` guarda modelo, backend, IDs, variables/mapeos/unidades y diccionarios de procedencia. `load_external_export` valida estructura y no reconstruye outcomes; contar filas y columnas no verifica igualdad de bytes ni origen histórico. Los exports PK tienen especificaciones y registros propios en [`external_pk_exports.py`](../../core/models_mo/external_pk_exports.py). | [`test_export_external_outcomes_writes_wide_csv_metadata_and_diagnostics`](../../tests/test_external_exports.py), [`test_file_artifacts_are_deterministic_and_table_only`](../../tests/test_external_pk_exports.py). Reusar el manifiesto existente en su ámbito; no exigirlo para CSV independientes ni replicarlo como formato general de ejecuciones. |
| Datos aportados → `DataFrame` / `LoadedPKNCATables` → cálculo o inspección ([`core/models_r/utils.py`](../../core/models_r/utils.py), [métricas de perfil](../../core/scenarios/experiment_specs/metrics.py)) | **EXISTS / UNKNOWN:** la tabla y sus encabezados/valores se pueden examinar directamente. El cargador PKNCA específico guarda rutas `conc_source` y `dose_source` al leer el par de CSV; el cliente también admite una tabla de concentración sin dosis para operaciones compatibles. Una ruta localiza el archivo consultado y deja desconocido quién generó los datos. Una tabla aislada puede carecer de unidad, reloj de referencia o significado de una columna. La presencia de `TIME` y `CONC` es evidencia de encabezados, no de unidades ni de matriz biológica. | [`test_dataset_profile_metric_computation_from_in_memory_dataframe`](../../tests/test_experiment_spec_metrics.py), [pruebas de unidades PKNCA](../../tests/test_pknca_units_resolution.py). La operación puede usar mapeos y unidades explícitamente aportados, con su estado separado; no se necesita un importador universal. |

### F. Métricas y evidencia de sus entradas

| Contrato productor → consumidor | Evidencia y límites |
|---|---|
| `LoweredMetricSpec` y `ExperimentMetricArtifact` → informe/summary de experimento. | La declaración aporta tipo, fuente, opciones, agrupación y unidad. El artefacto de perfil conserva tabla con valor y metadatos de nombre, tipo, fuente nombrada, agrupación y unidad declarada. La ruta filtra puntos finitos, ordena tiempos, rechaza duplicados, y exige dos puntos para AUC/AUMC trapezoidales en el intervalo observado. El Cmax es máximo muestreado y Tmax el primero en empate. Una unidad escrita en la tabla de resultados no atestigua una conversión ni una procedencia histórica del perfil. [Lowering](../../core/scenarios/experiment_specs/lowering.py), [cálculo y artefactos](../../core/scenarios/experiment_specs/metrics.py), [pruebas de perfil y momentos](../../tests/test_experiment_spec_metrics.py). |
| `core.metrics.ltimetrics` y `core.metrics.moments` → adaptadores y usuarios Python. | Las métricas estructurales usan matrices, realización, observación y, cuando aplica, entrada o dosis. `MRT_observable_matrix` distingue impulso/observación de una respuesta muestreada. `MRT_moments` explicita método, horizonte, cola e hipótesis para corregir una entrada, con diagnóstico opcional. `Frel_from_auc`/`Fabs_from_auc` requieren exposición y dosis comparables, la aserción de disposición común y, para F absoluta, fracción de referencia. `return_info` distingue aserciones del llamador de resultados. Aprovechar estos diagnósticos según métrica. En el adaptador hay metadatos específicos para MRT matricial y momentos dinámicos, no un registro uniforme de toda métrica. [LTI](../../core/metrics/ltimetrics.py), [momentos](../../core/metrics/moments.py), [MRT](../../tests/test_metrics_mrt.py), [observables](../../tests/test_ltimetrics_observable.py), [biodisponibilidad](../../tests/test_metrics_bioavailability.py). |
| `compute_external_metric_table` / `ExternalMetricArtifact` → consumidor de serie independiente o puente. | Acepta el artefacto del puente o un DataFrame conforme (p. ej., `CASE_IDX, ID, VAR, TIME, VALUE, UNIT`), con reglas de tiempos, unidad homogénea y datos ausentes. Conserva especificación, tabla, estado y diagnósticos. Admite tiempos repetidos en orden estable y devuelve 0 para AUC trapezoidal de un punto. Ese 0 no basta para afirmar exposición sobre un intervalo. Las unidades parciales se reflejan en la salida, y un resultado numérico puede carecer de unidad física confirmada. La fusión de `data.provenance` y `spec.provenance` permite sobreescritura por clave. C3 debe conservar el origen de cada capa por separado para representar conflictos y evitar elevar un dato declarado a evidencia verificada. [Serie externa](../../core/models_mo/external_timeseries_metrics.py), [pruebas](../../tests/test_external_timeseries_metrics.py). |
| `NCARequest` / `NCAResult` y `ExternalPKNCAExecutionResult` → análisis y resultados NCA. | El cliente admite tablas/archivos independientes. Conserva solicitud, tablas preparadas, intervalos y unidades resueltas. Para las tablas PyxCybSim distingue unidades exportadas de pistas del usuario y detecta contradicciones. La ejecución PKNCA externa conserva referencias al manifiesto, huellas de tablas, supuestos de ruta/intervalos y flags de backend real o fake/custom. Estos prueban, si se observan, el tratamiento de NCA en ese flujo. El origen previo de una tabla importada puede seguir **DESCONOCIDO**. NONMEM-compatible describe el formato exportado. [Cliente](../../core/models_r/pknca_wrapper.py), [ejecución PKNCA](../../core/models_mo/external_pknca_execution.py), [unidades](../../tests/test_pknca_units_resolution.py), [fake/contrato](../../tests/test_external_pknca_execution.py). |

### G. Asistente UX3 — contexto y citas reutilizables

| Ruta y dueño | Evidencia disponible, uso y límite |
|---|---|
| Workbench Fuentes → `acquire_source` → `SourceFact` | Descubrimiento acotado de nombres. Consulta explícita de `.py`, `.modelspec`, `.experimentspec` y `.ipynb`; identidad lógica, autoridad, SHA-256 de bytes, representación y pérdidas. Para notebooks, los fragmentos contienen índice, id si existe, tipo y texto guardados con offsets de caracteres. Se omiten salidas, adjuntos y metadatos como contenido consultado. `analyze_relationships` identifica sintaxis Python y relaciones declarativas; un candidato o una referencia upstream no prueba qué se ejecutó. [Servicio Workbench](../../gui/pyxcybsim_workbench/services/llm_assist_service.py), [captura](../../core/llm/rag.py), [contratos](../../core/llm/source_context.py), [relaciones](../../core/llm/source_relationships.py). |
| Selección o adjunto → contexto → vista previa → Send | `SourceContextSelection` convierte el subconjunto explícito a `SuppliedContext`, con localizador de revisión, extensión y omisiones. `ContextManifest`, `MessagePlan` y `PreparedAssistance` fijan el contexto admitido y las proyecciones de ruta. Workbench revalida las capturas seleccionadas en la preparación y antes del uso; el mismo nombre, tamaño o fecha no acredita vigencia. `_source_dispatch` emite `TransmissionEvidence` con fragmentos, hashes, ruta y resultado cuando L1 acredita el alcance de despacho; un acierto de caché no es un envío nuevo. El localizador es auditable, pero la cita de Fuentes que redacte el modelo no certifica lectura ni validez científica. [Contratos comunes](../../core/llm/contracts.py), [plan de mensajes](../../core/llm/messages.py), [servicio de asistencia](../../core/llm/assistance.py), [pruebas de integración](../../tests/test_llm_source_integration.py). |
| Dataset explícito / IPython | Workbench puede admitir CSV/TSV como texto UTF-8 seleccionado o adjunto. `capture` conserva hash de bytes, extensión y rangos; no interpreta unidades ni identifica productores de las filas. `NativeAssistant` acepta contexto explícito del host. El magic `%pyxllm`/`%%pyxllm` usa pregunta y contexto literal sin recolectar objetos del kernel. [Workbench](../../gui/pyxcybsim_workbench/services/llm_assist_service.py), [captura documental](../../core/llm/document_context.py), [adaptador IPython](../../core/llm/ipython.py). |
| RAG explícito → fragmentos → citas | `collect` y la recuperación de RAG aportan fragmentos con hash y localizador al contexto acotado. `check_citations` resuelve marcadores `[evidence:ID]` de los fragmentos admitidos. Su verificación se limita a la atribución y no demuestra que la evidencia sustente la afirmación. C3 no necesita indexar ni vectorizar resultados para presentarlos. [RAG](../../core/llm/rag.py), [citas tipadas](../../core/llm/context.py). |
| Research → selección pública → citas | `ResearchSource` y `ResearchReceipt` conservan identidad bibliográfica/URL, extracto, alcance y omisiones, tiempos, recibo y, cuando aplica, hash del documento y páginas PDF. `ResearchSelection.citations` comprueba que los marcadores citados pertenecen a los extractos seleccionados. Esa comprobación acredita atribución a contexto público suministrado, no verdad de lo afirmado ni origen de una simulación local. [Contratos Research](../../core/llm/research.py), [tests de citas PDF](../../tests/test_llm_research_pdf.py), [cierre UX3](../validation/l6_ux3_final.md). |

La reutilización C3 consiste en entregar evidencia científica seleccionada a la preparación común, mantener el alcance visible en Preview y conservar los controles de envío existentes. El contrato `SourceFact` sólo admite fuentes Python, declarativas y notebooks guardados. Sus estados referido/consultado/transmitido describen adquisición y envío, independientes de registrado/declarado/inferido/desconocido para una afirmación científica. Extender el catálogo de Fuentes o usar citas web como prueba de ejecución no se necesita. Pruebas representativas de esta separación incluyen `test_s2_saved_notebook_cells_not_live_state_or_outputs`, `test_currentness_is_raw_bytes_not_filename_size_or_timestamp`, `test_exact_normalized_fragments_manifest_payload_and_dispatch` y `test_pdf_context_preview_uses_current_exact_preparation`. [Tests de fuentes](../../tests/test_llm_source_context.py), [vigencia en Workbench](../../tests/gui/test_workbench_source_context.py), [Preview](../../tests/gui/test_workbench_llm_context_preview.py), [separación RDX-3](rdx3_traceable_scientific_source_context.md).

## Matriz de brechas y decisión

| Enlace que interesa | Estado actual | Decisión para C3 |
| --- | --- | --- |
| Declaración → modelo resuelto → casos → outcomes → artefactos de una ejecución nativa | **EXISTS / VERIFIED** como relación en el resultado; **PARTIAL** para identidad durable y hechos efectivos no registrados | Reusar objetos, nombres y opciones en su ámbito. Una ruta o revisión del checkout actual no acredita el código usado por una ejecución anterior. |
| Tabla seleccionada → entrada y definición efectivas → métrica de perfil | **PARTIAL**: hay artefacto y relación nominal; falta una proyección suficiente para explicar qué se calculó sin volver a bajar el experimento | C3-1. Ampliación aditiva, a cargo de métricas, usando la misma resolución de opciones y datos que el cálculo. |
| Resultado nativo → archivo exportado → revisión concreta de sus datos | **NOT IMPLEMENTED** para el CSV genérico como vínculo durable; **EXISTS / PARTIAL** en exportaciones externas con metadatos | C3-2, sólo para una exportación explícita que necesite conservar el enlace. No exigirla ni completar hacia atrás exportaciones huérfanas. |
| Mapeos y runtime externo → tabla / sidecar | **EXISTS / PARTIAL**; hay registros distintos por backend y pérdida en tablas sueltas. Algunos nombres y flags también se producen con fakes | Reusar productores y manifests; ampliar de forma condicional sólo si la evidencia no permite distinguir implementación ejecutada o falta un hecho esencial. |
| Archivo sin historial, declaración del autor y contexto de Assistant | El contenido se puede consultar; productor histórico **UNKNOWN**; unidades pueden ser **DECLARED BY AUTHOR** o **DERIVABLE WITH QUALIFICATIONS** | Análisis justificado por la evidencia disponible. C3-3 proyecta sus estados y conflictos al contexto existente; la adquisición y el permiso de envío no cambian. |

## Arquitectura propuesta y límites de las afirmaciones

```text
 Productor de ejecución ─► outcome / artefacto de dataset ─► tabla o exportación explícita
                                      │                            │
                                      └────► métrica existente     │
                                                    │              │
 Archivo/datos seleccionados ──────────────────────┴──────────────┤
 Declaraciones explícitas del usuario ────────────────────────────┤
                                                                   ▼
      Interpretación acotada a lo seleccionado ─► contexto / Preview / Send existentes
```

El esquema representa flujo y responsabilidades, no interfaces nuevas. La
proyección trabaja sobre registros explícitamente entregados, disponibles y
autorizados. Cada afirmación conserva su asunto y alcance (archivo, caso,
columna, perfil, intervalo o métrica), su origen y el localizador que realmente
exista. Cuando haya interpretación, conserva el método y la razón de sus
límites. No se presupone un identificador global: dentro de una ejecución
basta el artefacto dueño y el nombre lógico acotado; entre archivos se exige
evidencia de asociación proporcional a lo que se afirme. Si se quiere enlazar una métrica con un CSV, se necesitan dos comprobaciones: qué observaciones se usaron al calcularla y qué archivo se escribió con los datos asociados. Una huella de exportación obtenida después de que cambiara el DataFrame no acredita el insumo anterior. Una huella de bytes
acredita identidad de una copia, no equivalencia de tablas distintas ni su
productor. No se calcula una huella de un resultado antiguo a partir del modelo
actual para atribuirle esa ejecución.

| Dueño | Produce y conserva | Consumidor y cambio propuesto |
| --- | --- | --- |
| Ejecución y preparación declarativa | Declaración, enlace de modelo, casos/outcomes y opciones disponibles. Identidad efectiva sólo si se observa en el límite productor. | Exportación y métricas reusan los registros actuales. Para el primer incremento no cambia el plan, solver ni backend. |
| Datasets/exportación | Identidad local de tabla, columnas y unidades registradas; transformación y archivo cuando efectivamente se exportan. | Exportación nativa optativa puede registrar enlace y huella de archivos concretos sin cambiar columnas ni formatos. Un registro separado no se asocia por nombre si no coincide su evidencia. |
| Métricas | Definición, opciones efectivas, variable, columnas, grupos, unidad declarada, reglas sobre puntos válidos y relación con la tabla que se usó. | Extender metadatos del artefacto existente. Un consumidor no rellena una definición ausente ni infiere que el valor salió de un modelo determinado. |
| Runtime externo | Backend implementado, solicitud, resultado, mapeos, diagnósticos, archivo y versión si realmente se obtienen. | Reusar contratos de outcomes, puentes y sidecars. Sólo su productor puede añadir un hecho de ejecución no observado por el consumidor. |
| Usuario | Declaración, fuente o alcance explícitos. | Añadir como evidencia separada; una corrección se aplica a una interpretación identificada y conserva el registro previo. |
| Assistant | Referencias al contenido consultado, incluidos sus límites, y evidencia de preparación/envío. | Presenta evidencia científica seleccionada por el usuario. Reusa captura, manifest, presupuesto, Preview, autorización y cliente; no ejecuta experimentos, busca dependencias automáticamente ni computa una segunda versión de la métrica. |

**Conflictos:** retener los valores y sus fuentes, incluso cuando procedan de
dos registros productores o de observaciones y un sidecar. Señalar ámbito,
diferencia e impacto. Unidades compatibles con escala distinta tampoco
permiten reinterpretar magnitudes sin saber cuál se aplicó. Una decisión
explícita puede justificar una interpretación condicional o una conversión
visible si hay base para ella; conserva ambas afirmaciones. Nunca tratar la
última escritura en un diccionario como resolución científica. Si el conflicto
afecta sólo a la identidad del modelo, todavía puede informarse un máximo
muestral con unidades independientes. Si afecta a la unidad del perfil, queda
sin justificar el AUC físico de ese perfil hasta aclararla.

**Datos incompletos:** pedir únicamente las premisas que falten para la operación
deseada. Por ejemplo, un AUC trapezoidal observado requiere pares tiempo–valor
compatibles, grupo/variable correctos, al menos dos tiempos finitos distintos
según el contrato nativo, intervalo y unidades para un resultado dimensional.
La revisión Git, el solver y el modelo histórico son informativos para esa
integral; serían esenciales, entre otros hechos, para atribuir su causa a un
cambio de modelo o reproducir la ejecución. Un máximo observado puede
informarse como máximo muestral (no pico continuo); el volumen y el
aclaramiento requieren su definición y las premisas de exposición, dosis,
vía o modelo de esa métrica. Se preservan la orientación de matrices,
observables, unidades, tiempo, ZOH/saltos, eventos y convenciones de exportación.
C3 no cambia qué acepta cada algoritmo ni sus reglas numéricas; la admisibilidad
de una afirmación se evalúa aparte. Los metadatos ausentes no crean un
preflight de análisis.

**Vigencia de una interpretación preparada:** invalida la interpretación
afectada si cambian el contenido seleccionado, la tabla/filas usadas, el
mapeo, los grupos, las unidades, el intervalo, la definición/opciones efectivas
de la métrica, una declaración aplicada, una resolución de conflicto o una
evidencia de runtime utilizada. También se invalida la preparación de envío
si cambian la selección, revisión capturada, ruta, presupuesto o permiso
relevantes según el contrato existente. Para objetos mutables, usar una
proyección acotada de la evidencia seleccionada en preparación y comprobarla
al consumirla, o conservar una captura explícitamente histórica si la actual
ya no es comprobable. No revalidar toda la instalación ni vincular la vigencia
a cambios en archivos ajenos al alcance. Una hipótesis nueva no modifica
retroactivamente la evidencia ni un envío anterior.

## Aceptación científica propuesta

Son pruebas para fases posteriores. Los valores de ejemplo son oráculos
diseñados para fixtures, no resultados obtenidos en C3-P0.

| Escenario | Entrada y resultado que debe poder verificarse | Prueba negativa |
| --- | --- | --- |
| 1. Completa dentro del alcance | Usar [el ejemplo nativo LTI](../../experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec), su [prueba de tutorial](../../tests/test_experimentspec_tutorial_examples.py) y el [caso de métricas de perfil](../../tests/test_experiment_spec_metrics.py). En un solo resultado enlazar la declaración y modelo resuelto, caso/entrada, malla y unidad, variable y tabla, y métrica con su definición y opciones. Con C3-2, escribir un CSV explícito y verificar su asociación con la tabla y el cálculo, incluida la selección de observaciones que usó. Si se modifica la tabla entre cálculo y exportación, la métrica anterior queda asociada sólo a su evidencia original. Distinguir revisión disponible de una revisión sin registrar. | Cambiar una fila sin cambiar nombre/columnas, o usar un dataset homónimo de otro resultado: no sostener identidad ni reutilizar la interpretación preparada. |
| 2. Parcial | Perfil con tiempos `0,1,2 h` y concentraciones `0,4,2 mg/L` de una única serie conocida. AUC observada por trapecios de `0–2 h`: `5 mg·h/L`; máximo muestral `4 mg/L`. Modelo y solver siguen desconocidos. | No bloquear esas operaciones por falta de solver; no emitir AUC extrapolada ni atribución a un modelo. |
| 3. Histórico sin productor | CSV independiente, con ID, tiempo, concentración y unidades/semántica suficientes (o declaradas con ese estado). Describir el perfil y poder recalcular un resumen muestral sobre la selección. La referencia al archivo leído acredita sólo el archivo. | Su nombre, fecha o similitud con otro perfil no puede crear una identidad de ejecución, modelo ni configuración. |
| 4. Externo | Un fixture de OM con alias→nombre externo, unidades, backend, malla y registro de ruta/formato/fuente del resultado. Preservar esos vínculos en el puente/export y distinguir datos de `val()` sobre la malla de lectura directa del archivo. Una calificación posterior con runtime disponible verifica el backend y un registro del archivo observado; para FMU usar su contrato de resultado, sin exigir que emita archivo. | Con runner inyectado y el mismo nombre de backend, sólo evidencia fake-first. Ruta presente no equivale a archivo inspeccionado o íntegro; falta de runtime se registra como omitido/no disponible. |
| 5. Conflicto | El artefacto registra concentración en `mg/L` y el usuario declara que esos valores están en `µg/L` para la misma columna y revisión. Mostrar ambos valores, alcance y consecuencias, mantener el recuento válido de puntos; una interpretación condicional identifica su premisa. | Sin sobrescritura, conversión implícita, ni presentación de AUC con unidad/escala resuelta sin evidencia. Una declaración de otra columna no es conflicto. |
| 6. Evidencia insuficiente | Un único punto finito con unidad conocida o tiempos sin unidad. Con un punto sigue disponible el máximo muestral para ese grupo; sin tiempo interpretable, puede describirse la concentración sin afirmar AUC dimensional, `Tmax` físico o clearance. | AUC nativa con un punto o tiempos repetidos es rechazada por su contrato; no transportar a ese caso una política de otra implementación, ni convertir ausencia en cero científico. No bloquear operaciones ajenas. |
| 7. Vigencia y consentimiento | Preparar una interpretación de una selección. Cambiar unidad declarada, valor usado o filtro de grupo invalida esa preparación. Un archivo ajeno no la invalida. Cambiar/revocar permiso afecta el envío según el mecanismo existente. | Una vista previa no es transmisión, una referencia sin lectura no es evidencia de contenido y una cita web no acredita la ejecución. No reutilizar en caché preparación con selección/permisos obsoletos. |

## Propuesta de implementación y calificación

El autor autorizó ejecutar y calificar la secuencia C3 dentro de este
perímetro. Los nombres de módulos indican límites candidatos. Se preservan consumidores
que ignoran campos aditivos y lecturas de artefactos anteriores sin esos
campos. Validación futura: usar el prefijo
`conda run --no-capture-output -n om_env python tools/agent/` para las órdenes
indicadas. La prueba de aceptación no obliga a reejecutar simulaciones antiguas.

| Incremento / dependencia | Alcance, entrada y salida | Validación, compatibilidad y riesgos |
| --- | --- | --- |
| **C3-1 — Explicar una métrica nativa de perfil**. Implementado y validado localmente en `8ebadaf7824616c17f58b3dd5f62fa6ae304be1a`. | `core/scenarios/experiment_specs/metrics.py` documenta los insumos efectivos de AUC, AUMC, Cmax, Tmax y Clast. El vínculo nominal resuelve una tabla dentro del resultado propietario. Las unidades de salida mantienen su estado declarado o desconocido. | `run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py`. La validación previa comparó valores, columnas y unidades y cubrió opciones, orden y filtros. La revisión independiente confirmó la compatibilidad de las cinco métricas. |
| **C3-2 — Conservar el enlace de una exportación CSV nativa**. Después de C3-1; autorización del límite de persistencia. | `core/scenarios/datasets.py` y, sólo si hace falta para transferir el contexto ya presente, `core/scenarios/experiment_specs/datasets.py` / `execution.py`. Entrada: tabla/artefacto y asociación explícita con el resultado; salida: CSV existente y acompañamiento optativo que identifique archivo, tabla, unidades/muestreo disponibles y enlace a registros productores o métricas seleccionadas. Para afirmar correspondencia con una métrica, comprobar la identidad de sus observaciones desde el límite de cómputo (captura o huella acotada) y el archivo escrito desde el límite de exportación. Si sólo está disponible un nombre, el vínculo exacto sigue desconocido. No escribir nuevos hechos en un CSV antiguo ni modificar el CSV por defecto. Sin catálogo ni auditoría universal. | `run_tests.py --scope sandbox --paths tests/test_experiment_spec_datasets.py tests/test_experiment_spec_metrics.py` más el caso focal de exportación/relectura. Casos 1 y 3: asociación correcta y copia alterada/homónima, ausencia o lectura separada del acompañamiento, integridad de columnas, tratamiento de errores/escritura parcial. Riesgos: coerción al exportar y rutas sensibles; ligar el archivo que se escribió, explicitar transformaciones y minimizar datos. Sin migración obligatoria. |
| **C3-3 — Presentar evidencia seleccionada en Assistant**. Después de C3-1; C3-2 sólo para calificar el caso de exportación enlazada; autorización de consumo y presentación. | Servicios de contexto y Preview ya existentes (ruta G); no abrir otro canal de envío. Entrada: registro o contenido seleccionado, estados de evidencia, declaraciones y conflictos; salida: interpretación preparada y delimitada, con referencias y omisiones visibles. Ningún solver, análisis paralelo, escáner o adquisición implícita. | `run_tests.py --scope sandbox --paths` con los archivos focales de Sources/Preview del inventario G y fixture de procedencia parcial/ausente. Casos 3, 5–7: selección, vigencia, permiso y continuidad; sin llamadas reales a proveedores en las pruebas de contrato. Riesgo: mezclar identidad de la solicitud con procedencia científica o enviar localizadores que no se seleccionaron. Mantener el contrato y presupuesto compartidos; no migrar historial. |
| **C3-X — Extensión externa sólo si una afirmación queda sin evidencia**. Puede calificarse con registros actuales en paralelo; cualquier cambio requiere autorización del propietario de runtime y prueba de la brecha. | `core/models_mo/` y puentes/export actuales del backend afectado. Entrada: solicitud y observación del productor; salida: extensión opcional de metadatos sólo si hace falta distinguir fake/real, hecho efectivo o identidad de archivo no propagados. No generalizar de OM a FMU, guardar binarios, añadir exportación obligatoria o reinterpretar aliases/unidades. | Caso 4; `run_tests.py --scope sandbox --paths tests/test_experiment_spec_external_execution.py tests/test_external_dataset_bridge.py tests/test_external_exports.py` y, si aplica, `run_external_tutorials.py --mode fake-first`. Evidencia real separada: `preflight_runtime.py modelica fmu` antes de `run_external_tutorials.py --mode real-runtime`, sólo con modelos/runtimes disponibles y alcance autorizado. Los exports previos siguen válidos con hechos desconocidos. |

### Decisión C3-2

**DEFERRED — NOT REQUIRED FOR INITIAL C3 ACCEPTANCE.** [Monitor](../../gui/pyxcybsim_workbench/widgets/monitor_workspace.py)
conserva el resultado nativo en memoria y permite seleccionar sus tablas.
El [exportador](../../gui/pyxcybsim_workbench/services/result_artifact_service.py)
ya escribe archivos para inspección. El CSV separado conserva observaciones
y columnas. El lector de adjuntos de Assistant permite seleccionar datos
históricos con origen y método desconocidos. Los casos iniciales se cubren
con la selección explícita y con declaraciones optativas. Una asociación
durable sólo se reconsidera si un flujo necesita demostrar que un archivo
separado contiene las observaciones efectivas de una corrida o métrica.

### Contrato de interfaz de C3-3

| Superficie | Control y comportamiento |
| --- | --- |
| Monitor → Sources | **Add to Assistant Sources** añade una captura de la tabla elegida en **Datasets**, **Metrics** o **Summaries**. Sources muestra su identidad y el estado de la evidencia. **Remove** excluye la selección. **Declare unit…** permite aportar una unidad para una captura de una sola variable. **Attach dataset…** usa el lector de adjuntos existente para CSV, TSV y registros productores externos. |
| Context Preview | Muestra las entradas admitidas por la preparación compartida, su alcance y las omisiones o límites. La captura permanece local hasta usar **Send** y, cuando corresponda, confirmar el destino. |
| Conversation | El borrador y **Send** siguen el flujo de UX3. El contexto aporta observaciones y sus límites a una pregunta normal. |
| Review/Audit | **Exact Preview** conserva la misma identidad y texto preparado, presupuesto, ruta y estado de envío. Las fuentes de archivo conservan la revisión de bytes y los permisos existentes. |
| Settings | Se aplican las políticas, permisos y presupuestos USER/PROJECT existentes. |

El adaptador Workbench toma sólo la tabla materializada que el usuario elige,
acota la captura y proyecta metadatos de su productor. `llm_assist` ofrece la
captura como contexto explícito a `WorkbenchAssistance`. El mismo conjunto de
entradas admitidas alimenta Preview, Exact Preview y Send. Selección,
declaraciones y reelección invalidan la preparación previa. Las capturas en
memoria representan el instante de selección. Para incluir otro resultado se
elige su tabla. El lector de adjuntos conserva los controles de vigencia y
permisos de archivos hasta el envío. Las pruebas cubren un resultado nativo,
un CSV histórico, declaraciones y discrepancias de unidad, evidencia externa
fake-first, límites y coherencia de preparación, consentimiento y recorrido
Windows con etiquetas largas.

### Decisión C3-X

El [exportador externo](../../core/models_mo/external_exports.py) escribe
`external_long.csv` y `external_metadata.json`. El usuario puede elegir ambos
en **Attach dataset…**. Assistant conserva el backend, el mapeo y las unidades
que figuran en el registro seleccionado. La marca de fake-first sólo se
muestra cuando consta explícitamente. El nombre del backend por sí solo deja
desconocida la verificación del runtime. La asociación entre un registro y
filas de otro archivo queda sin verificar. La captura no sigue rutas del JSON.
**Extensión C3-X innecesaria para la aceptación inicial.**

### Smoke de usuario

1. En Monitor, seleccione una tabla de un experimento ya ejecutado y pulse
   **Add to Assistant Sources**. Para un CSV/TSV histórico, use **Attach dataset…**.
2. En Sources, lea el resumen. Puede aportar una unidad para una captura de
   una sola variable. Si las etiquetas difieren, se muestran ambas y los
   valores conservan su escala.
3. Vuelva a Conversation y escriba una pregunta. Abra **Context Preview →
   Prepare / Review** y compruebe el contenido admitido y sus omisiones.
   **Exact Preview** permite inspeccionar el detalle técnico.
4. Use **Send** para consultar al modelo. Con un destino remoto, pruebe
   **Do not send** y compruebe que se conserva el borrador.

La calificación integrada de C3 se decide sobre los escenarios y el perímetro
aceptados, separando evidencia estática, fixtures/fake-first y runtime real.
Registrar pendientes y aceptación explícita en el roadmap. Para un incremento
que sólo exponga hechos ya disponibles, no rehacer integración de RDX-3 Sources,
UX3 ni métodos científicos.

## Decisiones del autor y exclusiones

- El autor acepta C3-P0 y autoriza los incrementos definidos y su publicación
  condicionada a calificación, revisión independiente y reglas del repositorio.
- Las declaraciones quedan en la selección de la conversación en memoria.
  Un cambio relevante caduca la preparación efectiva.
- Fuera del alcance adicional de C3: notebooks, artefactos generados, declaraciones
  científicas, modelos, nuevas dependencias, bases de datos, manifiestos
  universales, escaneo del repositorio, recuperación exhaustiva histórica,
  nuevos preflights obligatorios o ejecución de simulaciones para crear
  evidencia. Fuera también los cambios de libro, L7 y cualquier implementación
  agéntica. Después de C3: actualización separada del roadmap agéntico, L7
  portable/instalado y autorización independiente del programa posterior a L7;
  ACP/MCP y Jupyter AI quedan opcionales y diferidos.

## Validación y revisión de C3-P0

La caracterización compara las fuentes guardadas de las rutas A–G, sus
fixtures y aserciones, y las decisiones citadas del roadmap. Los enlaces del
inventario identifican los archivos inspeccionados. No se ejecutaron pytest,
simulaciones, kernels, proveedores ni runtimes OpenModelica/FMU/R/NONMEM en P0.
Fake-first y real-runtime describen pruebas o rutas existentes, no ejecuciones
nuevas ni disponibilidad comprobada en esta máquina.

| Comprobación efectuada | Resultado y evidencia |
| --- | --- |
| `git ls-remote --exit-code origin refs/heads/main` | 0 por escalación administrada después de un fallo de permisos del gestor de credenciales; el conector GitHub confirmó el mismo SHA. |
| `conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps` y comprobación canónica de origen de `core` | 0 y 0; el origen resolvió al worktree. Log local `notes/agent-runs/2026-11-13/install_editable_194909.log`; advertencia de pip sobre una distribución residual, sin fallo de importación. |
| `conda run --no-capture-output -n om_env python tools/agent/inspect_notebook.py experiments/tutorial/specchap/05_dynamic_exports_pknca_nonmem.ipynb --errors --large-outputs` | 0; 11 celdas, 8 de código, 0 bytes de salida. Comprobación del archivo guardado, sin ejecución ni log propio del wrapper. |
| `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label c3_p0_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py --today 2026-11-13` | 0; `notes/agent-runs/2026-11-13/c3_p0_lifecycle_195627.log`. |
| Enlaces y anclas locales, nombres de pruebas, rutas A–G y estado C3; diff de Git | 0 en la comprobación focal (149 enlaces/anclas locales y 28 funciones de prueba referidas, con `c3_p0_docs_195953.log` en el directorio local de ejecución); `git diff --cached --check`: 0, sólo los dos documentos. |

Revisión independiente estática con GPT-6 Astra, razonamiento `ultra`:
**favorable, sin correcciones obligatorias**. Contrastó el inventario con el
código, la política y la propiedad; confirmó el tratamiento por afirmación,
la separación entre hechos, declaraciones e inferencias, y la distinción
entre observaciones al calcular una métrica y bytes al exportar un CSV.
Este dictamen revisa la propuesta; no constituye aceptación del autor ni
calificación científica o de runtime.

## Ejecución autorizada

Aplicar el [ejecutor de fases](../../.github/prompts/action-execute-roadmap-phases.prompt.md)
con `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked` dentro de C3.
La calificación verifica el candidato, decide los incrementos opcionales,
prueba el recorrido en Windows nativo y obtiene revisión independiente.
La publicación sigue el flujo habitual del repositorio y depende de esas
comprobaciones.

## Calificación integrada

Base verificada `aa940034147992e826a383ccfcd73959dbdb87c6`. C3-P0 quedó
registrado en `cd938a7c467b280317f387d5704e9f2fe555acc0`, con aclaración
normativa en `8ca321bfc574617437907cf6ee52ae9e7cb500d1` y contrato de interfaz
en `b4dffb3bff8324c5540316bf523f2e8b40227da8`. C3-1 corresponde a
`8ebadaf7824616c17f58b3dd5f62fa6ae304be1a`, C3-3 a
`422be29312bf03a3884b988cb394877ae51168c3`. La corrección de metadatos del
notebook pertenece a la base. La verificación de orígenes cargó `core` y
Workbench del candidato.

| Caso | Evidencia |
| --- | --- |
| A — Resultado nativo | Se ejecutó el tutorial LTI guardado. Context Preview mostró un resultado y la métrica Cmax con experimento, modelo, variable, método, unidad, intervalo declarado y filas admitidas. La revisión histórica y el solver se mantuvieron como incógnitas. |
| B — Datos históricos | CSV/TSV con observaciones utilizables y metadatos incompletos. El contexto conserva el texto elegido y advierte si la selección es un extracto. Se comprobó la distinción de tablas homónimas por carpeta. |
| C y D — Declaración y conflicto | La unidad declarada en Sources conserva su propio estado. La discrepancia textual entre `mg/L` y `µg/L` se muestra junto al registro original. Cambiar la declaración caduca ambas vistas y deja intactas las observaciones. |
| E — Resultado externo | El fixture de FMU pasó por el exportador existente. El registro preparado conservó backend, alias, nombre externo, unidad y marca explícita fake-first. Los archivos se capturaron independientemente. El cambio posterior de un mapeo invalidó la preparación del registro. |
| F — Preparación y envío | Context Preview y Exact Preview verificaron el mismo contenido y huella. Se comprobó la invalidación por cambios de selección, declaración y archivo. El flujo existente exige autorización de envío y confirmación remota. |
| G — Recorrido de usuario | Se comprobó el recorrido desde Monitor y desde Sources en la aplicación Windows. La inspección y la pregunta se realizan en las superficies existentes. |

Los registros se conservan localmente en `notes/agent-runs/2026-11-13/`
del worktree. Los logs incluyen los comandos completos y sus códigos de salida.

| Validación | Resultado guardado |
| --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/install_editable.py --no-deps` | 0, `install_editable_205347.log`. |
| `run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py` | C3-1, 0, 109 pruebas en `pytest_sandbox_tests_test_experiment_spec_metrics.py_203350.log`; 103 en la base `203019`. El foco dinámico `-k dynamic_profile_metric` pasó 3 en `pytest_sandbox_tests_test_experiment_spec_nonlinear_hybrid.py_203438.log`. |
| `run_tests.py --scope sandbox --paths tests/gui/test_workbench_scientific_results.py` | 0, 5 pruebas en `pytest_sandbox_tests_gui_test_workbench_scientific_results.py_211010.log`. |
| `run_tests.py --scope sandbox --paths` en ocho módulos GUI de selección, preparación, ejecución y continuidad | 0, 147 pruebas y dos casos PDF omitidos por falta de `pypdf`, `pytest_sandbox_tests_gui_test_workbench_scientific_results.py_tests_gui_test_workbench_result_artifacts.py_tes_211205.log`. |
| `run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_context_preview.py` con el entorno aislado de UX3 | 0, 3 pruebas incluidos ambos casos PDF, `pytest_sandbox_tests_gui_test_workbench_llm_context_preview.py_211312.log`. |
| `run_monitored.py --label c3_closeout_lifecycle --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py --today 2026-11-13` | 0, `c3_closeout_lifecycle_211513.log`. |
| `run_monitored.py --label c3_native_windows_100 --review-after 120 --hard-timeout 900 -- <python de om_env> -I -B -X utf8 notes/c3_native_smoke.py --state-dir <directorio desechable>` | 0, `c3_native_windows_100_210420.log`. Qt `windows`, DPR 1,0. |
| El mismo lanzador con `QT_SCALE_FACTOR=1.25` y `--label c3_native_windows_125` | 0, `c3_native_windows_125_211040.log`. Qt `windows`, DPR 1,25. |

Computer Use verificó en Windows al 100 % el recorrido Light acoplado con el
tutorial nativo, CSV histórico y exportación FMU fake-first. Context Preview
y Exact Preview compartieron identidad. Una respuesta del proveedor simulado
local completó Conversation. **Do not send** conservó pregunta y respuesta
previa, con cero solicitudes remotas. Al 125 %, se comprobó Light acoplado y
Dark flotante a 601 píxeles físicos, invalidación de las dos vistas tras cambiar
la unidad o adjuntar un CSV, foco en el archivo recién añadido, etiquetas largas,
ajuste de línea, rueda, Page Down, Alt+Left, Escape, cierre flotante y regreso a
Workbench. Se conservaron el borrador y las selecciones durante la reapertura.
La lista compacta abrevia el nombre largo a ese ancho y su tooltip y Context
Preview muestran el nombre completo. El smoke lo ejecutó el agente con estado
aislado y cero llamadas externas.

La revisión independiente con GPT-6 Astra a esfuerzo `ultra` dio **PASS
estático**, sin P1/P2 abiertos. Corrigió la identidad visible de archivos
homónimos en Sources y Context Preview. La regresión corrigió además una
aserción UX1 que dependía de la posición de Sources en el menú, obsoleta en
la base publicada. Ruff y `git diff --check` pasaron. La guarda de pruebas
verificó que la configuración nativa de Qt permaneció intacta.

La calificación externa fue fake-first con proveedor de conversación local
simulado. El flujo normal utiliza las etiquetas de Sources y Context Preview.
Los registros técnicos quedan disponibles en Review/Audit. Las capturas
nativas son por selección y viven en la conversación, los CSV/TSV requieren
selección UTF-8 explícita y los registros externos separados no prueban por
sí mismos el vínculo con una simulación original. Las etiquetas de unidad que
difieren no se convierten de forma implícita. C3 conserva los cálculos, las
unidades, las mallas temporales, los saltos de estado, las convenciones de
observación y exportación y los límites de runtime y consentimiento.
