# A-P0 — Hoja de ruta del Asistente científico guiado por prompts

**Candidato documental para revisión del autor.** UX3 y el alcance inicial de
C3 están aceptados y publicados. La siguiente puerta de programa es L7. Cada
incremento del Asistente requiere autorización propia después de superar las
puertas L7 aplicables. **A-P0 — PLANNING ONLY. NO AGENTIC IMPLEMENTATION AUTHORIZED OR EXECUTED.**

El primer incremento permitiría explicar un perfil concentración-tiempo
seleccionado por el usuario, con una guía científica instalada, referencias a
los datos admitidos y límites explícitos. Aprovecha la conversación, la
selección y las vistas de UX3/C3. Los métodos científicos existentes conservan
la autoridad numérica. Una explicación del modelo de lenguaje es una
interpretación revisable. A-P0 excluye código, herramientas ejecutables,
automatización científica, cambios a UX3/C3, generación de recursos y trabajo de
empaquetado L7. Quedan fuera del programa inicial los motores nuevos de PK/PD,
PBPK, QSP, simulación, métricas, optimización y análisis autónomo.

## Base, autoridad y alcance de la evidencia

`git ls-remote --exit-code origin refs/heads/main` verificó en
`mpradovelasco/PyxCybSim` el SHA `2be5ed79d68c5006c229b7e7c74414e8a580dbb5`,
igual a la base esperada y a `origin/main` local. El intervalo posterior era
vacío. Se inspeccionó la base desde un árbol aislado en esa revisión.

La capa primaria es la asistencia compartida y su presentación en Workbench.
Datasets/resultados son la frontera científica dominante de la planificación.
Rigen [AGENTS](../../AGENTS.md), las [instrucciones](../../.github/copilot-instructions.md),
la [guía operativa](../guia_operativa_agentes_pyxcybsim.md), la [guía de prompt files](../guia_prompt_files_copilot_codex.md),
el [ciclo documental](../documentation_lifecycle.md), la [acción de planificación](../../.github/prompts/action-plan-roadmap.prompt.md),
el [flujo de datasets](../../.github/prompts/flow-datasets.prompt.md) y la [guía de presentación de resultados](../../.github/prompts/overlay-results.prompt.md).
Se leyó la [acción de ejecución de fases](../../.github/prompts/action-execute-roadmap-phases.prompt.md)
para redactar el traspaso. El alcance editable consta de este diseño, su
referencia en el roadmap, la política Git canónica y su enlace en la guía operativa.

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
| Preparación y composición · IMPLEMENTED AND VERIFIED | `AssistanceService` separa preparar, autorizar y enviar. `Composition`, manifiesto, `MessagePlan`, payload por ruta, presupuestos y omisiones. | [assistance.py](../../core/llm/assistance.py), `context.py`, `messages.py`, `test_llm_assistance.py`, `test_llm_message_budget.py`; UX3. | Workbench, Python, IPython | Asistencia compartida | Preparar y ver son actos locales; envío deliberado, frescura y permiso por ruta. | Guía científica específica y evidencia de sus citas. | A1 |
| Proveedor, modelo, persona y perfil · IMPLEMENTED WITH LIMITATIONS | Configuración por petición/proyecto/usuario/defaults; LOCAL/HYBRID/CLOUD, adaptadores HTTP local, OpenAI, Gemini, Groq y capacidades por ruta/modelo/transporte. Persona subordinada a política. | `core/llm/profiles.py`, `state.py`, `providers/`, `test_llm_providers.py`, [UX3-2](../validation/l6_ux3_2_provider_qualification.md). | Workbench y APIs compartidas según ruta | Asistencia/egress | Credenciales por referencia, consentimiento remoto; comprobar conexión no certifica un método científico. | Matriz instalada y calificación de rutas de L7. | L7/A1 |
| Catálogo de prompts · IMPLEMENTED WITH LIMITATIONS | Familias de artefacto/intent, recursos verificados y composición determinista. | [prompts.py](../../core/llm/prompts.py), [prompt_manifest.py](../../core/llm/prompt_manifest.py), `test_llm_prompts.py`. | Shared y Workbench | Orientación | Precedencia de producto; contexto y respuestas carecen de autoridad. | Familia científica, prueba del recurso real instalado. | L7/A1 |
| Conversation, Sources y vistas · IMPLEMENTED AND VERIFIED | Borrador/continuidad, selección de fuentes, Context Preview de admisión, Exact Preview del payload en Review / Audit, evidencia de intento y resultado. Sources distingue referido, consultado y transmitido. | `widgets/{llm_assist,assistant_dock,assistant_context,assistant_prepared_context}.py`, `llm_assist_service.py`, `source_context.py`, `source_relationships.py`, `test_workbench_llm_context_preview.py`; UX3/S4. | Workbench | Contexto y presentación | Lectura acotada de selección guardada; relaciones informativas; sin incorporación recursiva ni envío al abrir una vista. | Mostrar la guía y sus condiciones en las vistas existentes. | A1/A2 |
| Resultados científicos · IMPLEMENTED AND VERIFIED | Monitor añade explícitamente tablas de dataset, métrica o resumen del resultado nativo. Captura acotada (hasta 500 filas inspeccionadas y límite de caracteres), identificada y con declaración opcional. Sources admite archivos seleccionados CSV/TSV y JSON externo reconocido. | `scientific_result_context.py`, `scientific_file_context.py`, `monitor_workspace.py`, `test_workbench_scientific_results.py`; C3 incluye reelección y retirada, y evidencia externa fake-first. | Monitor → Sources → preparación | Dataset, métrica, procedencia | Selección y presupuesto; nunca se abren rutas mencionadas en el resultado. | Captura parcial y metadatos de lectura no identifican todas las filas ni la ejecución histórica; A3 necesita un perfil completo verificable. | A1–A3 |
| Memoria, historia, recuperación · IMPLEMENTED WITH LIMITATIONS | Memoria científica seleccionada y revisada, History local explícito, continuidad y compactación derivada con admisión y presupuesto. | `scientific_memory.py`, `continuity.py`, `compaction*.py`, `test_llm_scientific_memory.py`, `test_llm_history.py`; UX3. | Workbench y servicios compartidos | Contexto | Selección, vigencia, retirada y permiso de envío; persistencia explícita. | No promueve afirmaciones a hechos ni garantiza paridad entre entradas. | A1 reutiliza |
| Investigación y documentos · IMPLEMENTED WITH LIMITATIONS | Capturas de texto/rangos/PDF, investigación por rutas configuradas, selección de evidencia y citas; embeddings y búsqueda con permisos propios. | `document_context.py`, `rag.py`, `ResearchSession`, `test_llm_research_pdf.py`, `test_llm_rag.py`; UX3-WEB y UX3-FINAL. | Workbench; servicios compartidos | Evidencia documental | Buscar, descargar, extraer, adjuntar y enviar tienen límites propios. Web general desactivada por defecto. | Cita admitida acredita referencia, con revisión científica del contenido aparte. Sin dependencia de red para A1. | A1 reutiliza |
| Formato y candidatos · IMPLEMENTED WITH LIMITATIONS | `WorkflowService` produce texto/diff e informes con validación estática de Python AST, notebook, model spec y experiment spec sin binding. Salidas estructuradas sujetas a ruta y contrato; `QUESTION` es texto. | [workflows.py](../../core/llm/workflows.py), `test_llm_workflows.py`, `test_llm_structured_outputs.py`. | Workbench y Python | Declaraciones y revisión | Validación inerte y revisión humana; aplicar, importar y ejecutar están fuera del workflow. | Propuesta tipada y permisos para acciones científicas. | A2–A4 |
| Consentimiento, cancelación y auditoría operativa · IMPLEMENTED WITH LIMITATIONS | Acciones Send/listado/índice/consulta y controles separados de investigación/compactación. Preview, frescura y ruta real; `CancellationToken`, guardas de vida y entrega tardía. | `contracts.py`, `generation_consent.py`, `client.py`, `llm_execution_worker.py`, `test_workbench_llm_generation_consent.py`. | Shared/Workbench | Operación | `INVOKE_TOOL`, `EXECUTE_CODE`, `MUTATE_SOURCE` denegados por política actual. Permiso de sesión pública limitado a `question` elegible. | Cancelación/recibo científico y autorización por operación aún ausentes. | A3/A4 |
| Python e IPython nativos · IMPLEMENTED WITH LIMITATIONS | `AssistanceService`, `NativeAssistant`, `%pyxllm` y `%%pyxllm`; texto/contexto explícitos, preparación y confirmación de envío; sin cosecha automática del kernel. | `core/llm/{assistance,ipython}.py`, `test_llm_ipython_kernel.py`, [UX3-1/1R](../validation/l6_ux3_1_native_ipython.md). | API Python, IPython/Jupyter | Asistencia | Callbacks confiables y permisos de la ruta; acceso a los datos explícitos que entrega el llamante. | Sin selección Monitor ni paridad de ventanas; mantener compatibilidad, probar interfaces obligatorias L7. | L7/A1 |
| Frontend externo · OPTIONAL / EXPERIMENTAL | Extra `jupyter-ai==3.2.0` y evidencia previa de instalación/descubrimiento. Legacy `ai_helper.py` tiene su propio alcance. | `pyproject.toml`, roadmap §37 y código de IPython. | JupyterLab opcional | Integración | Permisos de cada frontend; falta adaptador del host PyxCybSim. | Compatibilidad funcional, seguridad y auditoría extremo a extremo. | AX |
| Simulación LTI · IMPLEMENTED WITH LIMITATIONS | `LinModel`/`LinSystem`, `SimSpec`/`SimulationManager`; `odeint`, ZOH uniforme, híbrido de malla o constante por tramos según contrato. | `core/models_py/linmodels.py`, `core/scenarios/engines/simulation_manager.py`, `test_decimal_time_grid.py`, `test_experiment_spec_iov_lti_execution.py`. | Python/experimento; ejecución nativa Workbench | Modelo y motor LTI | Ejecución explícita de su entrada normal. | Sin adaptador ni permiso Assistant; acotar malla/solver/eventos. | A4 |
| Simulación no lineal e híbrida · IMPLEMENTED WITH LIMITATIONS | `NonLinModel`/`NonLinSystem`, `SimulationManagerNL` con `odeint`; `HybridLinNLModel` y `SimulationManagerSplit` separan avance lineal ZOH y corrección no lineal. | `nolinmodels.py`, `hybridmodels.py`, `test_split_engine.py`, `test_experiment_spec_nonlinear_hybrid.py`. | Python/experimento nativo | Modelos y motores NL/híbridos | Ejecución explícita; cancelación de proveedor no aplica. | Aislamiento y calificación por familia. | A4 |
| `.modelspec` · IMPLEMENTED WITH LIMITATIONS | Parser/IR, validadores lineal y no lineal/híbrido, lowering/codegen y módulo derivado. Generadores de texto en memoria y escritor diferenciado. | [core/models_py/specs](../../core/models_py/specs/), `test_model_spec_*.py`, `generate_model_from_spec.py`. | Python, Workbench, wrapper | Declaración/modelo | Texto e inspección inertes; generar/escribir y ejecutar son acciones distintas. | Exponer solo análisis estático acotado de selección; cambios en fuente autoritativa. | A2/A4 |
| `.experimentspec`, escenarios y dosis · IMPLEMENTED WITH LIMITATIONS | Parser/IR y validación inertes; binding/lowering y `run_experiment_spec[_file]` para LTI, IOV, NL/híbrido y ramas `metrics_only`. `DoseEvent`, `InputOptions`, `compile_from_events`, `run_study`; ADDL/II, tasas, pulsos/saltos y malla explícitos. | [experiment_specs](../../core/scenarios/experiment_specs/), `input_compiler.py`, `test_input_compiler_and_state_jumps.py`, `test_experiment_spec_*.py`. | Python/Workbench nativo | Declaración, entradas, ejecución | Binding puede importar código e instanciar fábricas. Lowering/preparación con binding se trata como ejecución. El compilador no resuelve `ss`. | A2 valida texto sin binding; ejecución y efectos requieren A4. | A2/A4 |
| Datasets y exportación · IMPLEMENTED WITH LIMITATIONS | Tablas long/observables, NONMEM, tablas PKNCA y artefactos declarativos; exportaciones CSV/XLSX/MAT en sus rutas aplicables. | `core/scenarios/datasets.py`, `experiment_specs/datasets.py`, pruebas de datasets y C3. | Python/ejecución/Monitor/export | Dataset/export | Construcción en memoria es cálculo; guardar o exportar escribe. | Inspección de selección y contrato de identidad; export suelta puede carecer de vínculo histórico. | A1–A4 |
| Métricas · IMPLEMENTED WITH LIMITATIONS | Perfiles AUC/AUMC/Cmax/Tmax/Clast, métricas LTI y momentos con supuestos distintos. C3 registra insumos efectivos. Las métricas de series externas tienen contrato propio. | `experiment_specs/metrics.py`, `core/metrics/{moments,ltimetrics}.py`, `external_timeseries_metrics.py`, `test_experiment_spec_metrics.py`, `test_ltimetrics_observable.py`, `test_external_timeseries_metrics.py`. | Python/experimentos/Monitor | Métricas PK/PD y LTI | Cálculo determinista en la ruta científica; Assistant explica lo seleccionado. | A3 empieza por un Cmax nativo, sin sustituir PKNCA ni equiparar AUC externas/nativas. | A1/A3 |
| OpenModelica y FMU · IMPLEMENTED WITH LIMITATIONS | Petición → `OMRunner`/`FMURunner` → `ExternalSimulationOutcome` → puente/export. `.experimentspec` externo v1.1 ejecuta un caso en su API; servicio Workbench interno tiene otro alcance. | `external_execution.py`, `core/models_mo/{external_runner,om_external_runner,external_dataset_bridge,external_exports}.py`, `test_experiment_spec_external_execution.py`, `test_external_exports.py`. | Python/wrappers y superficies de resultado compatibles | Runtime externo | Configuración y ejecución explícitas; preflight; export separada. | Interpretación parcial sin ejecutar; adaptación real por backend, nunca inferida de fixture. | A1 candidato/A4 |
| R/PKNCA · OPTIONAL / EXPERIMENTAL | `NCARequest`/`PKNCAClient.run_tables`; ruta externa usa fake por defecto y `allow_real_execution=True` para real con R/rpy2/PKNCA. | `pknca_wrapper.py`, `external_pknca_execution.py`, `test_external_pknca_execution.py` y `test_external_pknca_execution_real_smoke.py`. | Python y wrappers | NCA/runtime externo | Preparar tablas no invoca R; instalación o descarga requiere permiso externo. | Fuera del incremento inicial; puerta real separada. | A4 candidato |
| Notebook y wrappers · IMPLEMENTED WITH LIMITATIONS | `NotebookKernelSession.execute/interrupt`, captura seleccionada y escritura separada de manifiesto. `inspect_notebook.py` lee guardado; `run_notebook.py` ejecuta desde disco. `preflight_runtime.py`, `run_external_tutorials.py`, `run_tests.py`, `run_monitored.py` son herramientas de ingeniería. | `notebook_kernel_service.py`, `monitor_capture_service.py`, `test_workbench_notebook_kernel_service.py`, [wrappers](../../tools/agent/README.md). | Workbench/Jupyter/CLI desarrollador | Operación y captura | Kernel/ejecución y escritura explícitos; outputs guardados son evidencia de alcance limitado. | Sin acción de celdas del Assistant; wrappers de desarrollo fuera del producto. | A2/A4 candidato |
| Flujo científico instalado · DESIGN ONLY | Se propone guía sobre datos seleccionados y recomendaciones de métodos como texto. | Diseño A1; `PRODUCT_POLICY` vigente. | Workbench | Asistencia | Política vigente de solo texto revisable. | Familia, evidencia y experiencia A1 por calificar. | A1 |
| Herramientas científicas del Asistente · NOT IMPLEMENTED | No hay catálogo tipado ni despacho científico autorizado. | `contracts.py` y `PRODUCT_POLICY` deniegan la invocación. | Ninguna | Frontera host/ciencia | Denegación actual. | A2/A3 acotadas; A4 condicional. | A2–A4 |
| Procedencia residual de productores · DEFERRED | C3 consume lo disponible; queda pendiente el contrato completo de identidad del productor. | [Cierre C3 y obligación residual](../pyxcybsim_llm_v1_roadmap.md#rdx3-result-provenance-01--obligación-residual-de-productores). | Productores/exportaciones | Procedencia científica | Propiedad y autorización separadas. | Revisión histórica y relación exacta ejecución/observaciones sin acreditar cuando faltan registros. | Fuera de A1–AX |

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

**Producto.** Propuesta A1: un Markdown de autoría separado de los prompts de
ingeniería en `core/llm/scientific_prompts/`, incorporado por la misma receta,
generador y catálogo. La ubicación es una decisión de diseño pendiente de la
revisión del autor y del resultado de L7. Una familia explícita se selecciona
por el usuario o se sugiere a partir de la clase de selección; el host comprueba
compatibilidad y muestra la guía efectiva antes de enviar. El recurso instalado
conserva identidad, versión, revisión y hashes. La política del producto tiene
precedencia. No hay lectura de `.github` en runtime, edición directa de
proyecciones ni carga de prompts de usuario con autoridad de herramienta.

La política Git nueva queda fuera de las secciones proyectadas. Aun así, la
receta fija el hash de todo el contrato. La comprobación de A-P0 devuelve
`authoring_source_changed:project_contract`. El candidato conserva receta y
derivados dentro del alcance aprobado de cuatro documentos. Su publicación
queda bloqueada hasta revisar y actualizar el hash `project_contract` de
`prompt_manifest.py` con autorización específica, regenerar el JSON y su pin
por la vía canónica y verificar reproducibilidad. Puede resolverse
como corrección de publicación acotada o integrarse en el trabajo de recursos
L7 con autorización expresa. El recurso versionado existente sigue referenciado
por su pin original y el catálogo no consulta el Markdown del checkout.

| Familia | Primera entrega y límites |
| --- | --- |
| Interpretar perfil concentración-tiempo | **Única familia A1.** Un perfil seleccionado. Describir valores visibles, tendencias y limitaciones de muestreo. Diferenciar máximo observado de exposición, mecanismo o estimación. Si faltan unidades, semántica del observable o parte de la tabla, acotar la conclusión; no completar ni ajustar el perfil. |
| Explicar una métrica existente o sugerir un método | Capacidad secundaria en el mismo texto cuando las premisas constan. Una familia separada requiere casos distintos. A3 considera Cmax como operación propia. |
| Comparar brazos/casos e interpretar tejido/plasma | Posterior a A1. Identidad de grupos, variable, unidades, malla, referencia y condiciones comparables; sin alineación, inferencia mecanística o normalización implícitas. |
| Revisar una declaración | Candidato A2. Diagnósticos sobre la revisión seleccionada, binding separado. |
| Interpretar series externas | Candidato posterior a A1. Expresar identidad de backend y mapeos solo cuando constan. Una guía de lectura no necesita lanzar un runtime. |

Cada Markdown declara ID, versión, propósito, modelos/datos aplicables,
contexto obligatorio y opcional, supuestos, razonamiento permitido, métodos
existentes que se pueden proponer y acciones que requieren autorización.
Incluye salida/evidencia esperadas, unidades y restricciones dimensionales,
respuesta ante datos ausentes, límites, casos negativos e incertidumbre, y
referencia al contrato científico de origen. A1 pide texto estructurado por
observaciones, fuentes usadas, premisas e incógnitas. Mantiene el contrato
`QUESTION` de texto revisable. Campos declarativos mínimos y Markdown bastan
para A1. Una gramática propia queda fuera del programa inicial.

## Límites del host, permisos y evidencia

1. **Orientación.** `PromptCatalog` y composición preparan la guía compatible
   con la pregunta. Un prompt puede sugerir un método. El host decide las acciones
   disponibles mediante código y política confiables.
2. **Contexto.** Sources/Monitor entregan la selección autorizada, revisiones,
   extractos, omisiones, evidencia y citas. `AssistanceService` prepara la
   solicitud y reutiliza perfiles, rutas, presupuesto y vigencia. Un extracto
   permite interpretar sus observaciones, mientras que una operación sobre el
   perfil completo requiere acceso explícito y comprobado a ese perfil.
3. **Propuesta y catálogo futuro.** Adaptadores limitados de A2/A3 referencian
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
| Leer e inspeccionar | Reusar la selección explícita, los límites de lectura y la vista previa. A2 limita la inspección a texto/tabla seleccionados y a validadores inertes. Una referencia a otro archivo no concede acceso. |
| Calcular | A3. Confirmar una vez el método, perfil, variable, unidades, supuestos y salida esperada. Sin escritura ni red. Aprobación para esa operación y revisión; ante cambios se prepara de nuevo. |
| Ejecutar | A4. Confirmar simulación, notebook o runtime externo con parámetros, recursos, salida y efectos. Un worker aislado requiere un contrato propio de interrupción y limpieza. |
| Modificar | A4. Mostrar diff, archivos destino y efectos. Autorizar la aplicación sobre la revisión revisada; detener ante conflictos y conservar fuente declarativa, propiedad y cambios del usuario. El candidato de texto existente permanece revisable. |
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
  evidencia de ejecución. `RDX3-RESULT-PROVENANCE-01` sigue abierto, sin
  implementación ni dispensa y con propiedad separada. La falta de procedencia
  histórica limita afirmaciones concretas; permite análisis justificado con
  datos utilizables y premisas suficientes. [Política C3](c3_p0_procedencia_resultados.md#política-c3-policy-01).

## Incrementos y aceptación

Los identificadores A1–AX pertenecen al programa definido aquí. La fase A-P0
entrega este diseño y la política Git, con verificación de
referencias, Git, ciclo documental, proyección de prompts y revisión
independiente. El autor decide su aceptación. L7 es el siguiente programa de
ingeniería, fuera de A-P0. Las interfaces a continuación son candidatas hasta
revalidarlas contra la revisión aceptada de L7.

### A1 — Interpretación de un perfil seleccionado

**Primera implementación recomendada.** En Workbench, preguntar por un perfil
seleccionado en Monitor/Sources, ver la guía efectiva y recibir una explicación
con evidencia y límites. Usa selección C3, `PromptCatalog`, `AssistanceService`,
composición, consentimiento y worker existentes. Editables candidatos: fuente
Markdown y receta de proyección, selección/composición de pregunta, servicio y
vistas de contexto Workbench, ayuda y pruebas focales. Capa científica y
productores de solo lectura. Sin herramientas, métricas nuevas, ejecución,
persistencia adicional, ampliación de egress ni paridad GUI forzada en Python/IPython.

Context Preview muestra nombre de la guía, variables/rangos, omisiones y
fuentes; Exact Preview sigue representando la petición efectiva. Conversation
mantiene la pregunta libre y el borrador. Review / Audit conserva la ruta y la
identidad efectiva de la guía. Reusar límites de texto, solicitud y cancelación;
el usuario puede rechazar el envío remoto. Pruebas deterministas de selección,
presupuesto, guía, cita presente/ausente, contenido hostil y cero llamada a
herramientas. Revisión científica de interpretaciones y recorrido GUI nativo
Windows. Gate A1: decisión del autor, handoff L7 aceptado, comprobación del delta
en D1/D2 y ayuda instalada, compatibilidad de pregunta libre y entradas nativas,
sin nueva dependencia de runtime. El prompt final fija los comandos iniciales.

### A2 — Inspección estática acotada

Valor: explicar diagnósticos de **una declaración guardada seleccionada**.
Introducir un primer contrato de inspección tipado solo si la reutilización de
la revisión actual mejora la evidencia de esa tarea. Reusar `validate_candidate`
y parsers/validadores de declaración, con adaptador acotado junto a los servicios
de asistencia y presentación de diagnósticos. Contexto de solo lectura:
`core/models_py/specs/`, `core/scenarios/experiment_specs/`, `source_context.py`.
La guía exige revisión exacta, familia y límites de diagnóstico. Solo lectura
inerte; sin importar/bindear/bajar un experimento, explorar dependencias,
ejecutar o escribir. El usuario solicita la inspección de esa fuente; la
selección por sí sola conserva su significado. Presentar el diagnóstico y su
ubicación en Conversation, con revisión y alcance en Audit. Limitar tamaño,
tiempo y número de diagnósticos. Descartar entregas tardías. Los validadores
confiables del producto operan sobre texto sin importar código del proyecto.
Gate: autoriza A2 tras A1, aprueba una familia inicial y el beneficio del
contrato. Regresiones de parsers, selección obsoleta y fuente hostil, prueba de
cero import de código de usuario y cero egress, revisión científica y smoke
GUI/D1/D2 de la capacidad.
Foco futuro: wrapper `run_tests.py --scope sandbox --paths tests/test_llm_workflows.py`
y los `tests/test_model_spec_*` o `tests/test_experiment_spec_*` concretos de la
familia aceptada, además del test focal del adaptador.

### A3 — Cálculo determinista autorizado

Valor: calcular **Cmax nativo muestreado** para un solo perfil completo. Reusar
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
Gate: autoriza A3 tras A2, acepta contrato y fixtures con el propietario
científico, y la calificación de su worker y de la UX en D1/D2. Pruebas de
equivalencia numérica, unidades, datos inválidos, desfase entre propuesta y
entrada, fallos y cancelación. Foco futuro: `run_tests.py --scope sandbox --paths tests/test_experiment_spec_metrics.py`
más el test focal del adaptador/permiso y el smoke GUI de aceptación.

### A4 — Acciones científicas revisables, opcional

Valorar tras A3 un solo caso con demanda demostrada. Candidatos independientes:
simulación nativa por runner, runtime externo por backend, o aplicar un cambio
de declaración sobre diff aprobado. Notebook, R/PKNCA y Modelica/FMU requieren
contratos y calificación de su runtime. Cada propuesta limita interfaces,
permisos, artefactos, presupuesto, directorios y entorno. Reusar los servicios
operativos pertinentes, sin exponer wrappers de desarrollo ni shell genérica.
Conversation muestra efectos y límites; Audit identifica revisión, destino,
runtime y fallos. Probar límites, cancelación del árbol de procesos, salida
parcial, revocación y conflictos; comprobar ausencia de cambios fuera del
alcance. Para externos, preflight y fake-first primero, evidencia real separada
antes de afirmar soporte; para escritura, diffs y precondición de revisión.
Gate: el autor decide un caso, módulos y evidencia por separado. D1/D2 deben
probar dependencia opcional, modo sin runtime, aislamiento, servicing y ayuda.

### AX — Integraciones opcionales

Solo ante un flujo y frontend aceptados y un contrato nativo que el adaptador
pueda preservar. Acotar los editables a la frontera de integración y pruebas;
los servicios de permisos, evidencias, prompts y métodos siguen siendo los del
host. El autor elige tecnología, versiones, distribución y presupuesto. Gate
propio de compatibilidad, licencias, prueba de denegación e inyección, cierre de
proceso, cancelación, trazabilidad, revisión visual y funcionamiento de la base
instalada sin el adaptador. Los comandos exactos para A4/AX se fijarán en el
handoff del caso autorizado. Todos los focos de pruebas usan el prefijo
`conda run --no-capture-output -n om_env python tools/agent/` en desarrollo.

### Casos GUI y evidencia mínima

| Fase | Recorrido en las superficies existentes | Resultado exigido |
| --- | --- | --- |
| A1 | Pregunta ordinaria sin selección; perfil elegido desde Monitor o Sources; preparar en Context Preview; revisar Exact Preview y contestación. | Pregunta ordinaria intacta, guía y citas identificables, recorte visible, ningún método invocado. Una unidad desconocida o histórico incompleto limita solo la conclusión afectada. Rechazar envío conserva borrador y contexto. |
| A2 | Solicitar diagnóstico de la fuente seleccionada, luego cambiar revisión o retirar la fuente. | Se ve el alcance estático, ubicación y causa; el cambio invalida preparación y resultado anterior para la nueva revisión. Ninguna lectura/ejecución fuera de selección. |
| A3 | Revisar propuesta de Cmax, declinar y continuar. Aceptar una propuesta vigente; repetir con cambio de datos, unidades o argumentos; cancelar, provocar error o salida inconsistente. | Un permiso comprensible por cálculo válido. Borrador intacto al declinar; propuesta obsoleta se rehace; fallo, cancelación y salida inconsistente son visibles, con entrega tardía descartada y sin dato numérico presentado como válido. |
| A4/AX | Si se autoriza, runtime externo ausente, fallo parcial y cancelación; revisar un diff o estado externo en su caso. | Diagnóstico accionable, continuidad del análisis independiente y evidencia de los efectos reales; sin descarga, fallback, reintento o escritura implícitos. |
| Cada incremento de interfaz | Nombres largos, ventana estrecha, Light/Dark, dock y flotante, teclado/foco, scroll y DPI 100/125 %. | Texto y acciones esenciales accesibles, navegación que conserva borrador y selección, detalle técnico bajo demanda. Smoke nativo con evidencia de vista y comportamiento, además de pruebas focales. |

## L7 — Traspaso del producto instalado

Rigen [L7](../pyxcybsim_llm_v1_roadmap.md#l7--packaging-end-to-end-qualification-and-code-readiness),
la [matriz D1/D2](../pyxcybsim_llm_v1_roadmap.md#d1d2-installed-product-acceptance--mandatory-l7-evidence),
[licencias y distribución](../pyxcybsim_licensing_and_distribution.md) y las
[puertas de binarios UX2-M-R](../validation/assistant_ux2_m_r_mathjax_integration.md#l7-binary-distribution-gates).
D1 prepara el producto portátil desde artefactos exactos; D2 copia el payload
D1 aceptado byte a byte, sin resolución de dependencias durante la instalación.
`pyproject.toml` declara extras; su presencia no acredita el contenido instalado.
Antes de A1, el handoff de L7 debe entregar:

- SHA de fuente y artefactos D1/D2 aceptados, manifiestos, equivalencia y
  resultados en host limpio sin checkout ni Conda, incluido lanzamiento desde
  Start Menu y otro directorio. Rueda/payload con recursos de prompts y ayuda
  resueltos por el producto, integridad comprobada y fallo cerrado ante
  ausencia/manipulación. Identificar exactamente qué comandos y servicios están
  instalados y sus prerrequisitos.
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
Quedan diferidos ejecución autónoma, mutación, runtimes, optimización y
expansión de familias; la deuda del productor mantiene su puerta propia.

Decisiones del autor: aceptar A-P0 y su secuencia; acordar la reconciliación
de la proyección antes de una eventual publicación; autorizar L7 por separado
y aceptar sus artefactos/evidencia; tras ese handoff, confirmar A1 y su familia
única. A2–AX, eventual distribución opcional y remediaciones de productores
requieren decisiones posteriores. La planificación conserva la prioridad de L7.

## Validación de A-P0

Validación documental y estática. La base de comparación fue el árbol limpio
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

## Roadmap execution handoff

Ejecutor futuro [action-execute-roadmap-phases](../../.github/prompts/action-execute-roadmap-phases.prompt.md).
Modo por defecto `ROADMAP_EXECUTION_MODE = stop_after_each_phase`. Esta
planificación no autoriza implementar. La continuación automática exige
invocar el ejecutor con `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`
explícito y respetar las puertas y autorizaciones de cada fase. Este documento
es la memoria canónica de ejecución. Tras A1, registrar aquí la evidencia y
el prompt siguiente y esperar confirmación del autor.

### Prompt de ejecución A1 para uso posterior

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Usa .github/prompts/action-execute-roadmap-phases.prompt.md para la fase A1
de doc/design/assistant_agentic_roadmap_p0.md, sección «Prompt de ejecución
A1 para uso posterior». Esta petición solo se activa con autorización expresa
del autor para A1 y handoff L7 aceptado e identificado. Verifica ambos, el main
publicado y la coherencia de este prompt con las fuentes actuales antes de editar.

Lee AGENTS.md, .github/copilot-instructions.md, las guías operativa y de
prompt files, .github/prompts/action-execute-roadmap-phases.prompt.md,
.github/prompts/flow-datasets.prompt.md y .github/prompts/overlay-results.prompt.md.
Contexto de solo lectura: doc/design/c3_p0_procedencia_resultados.md,
doc/design/rdx3_traceable_scientific_source_context.md, las puertas L7 del roadmap
LLM, su handoff aceptado, core/llm/{contracts,context,messages,generation_consent}.py,
y los capturadores scientific_result_context.py y scientific_file_context.py
de Workbench. Capas de modelos, ejecución, datasets y métricas de solo lectura.

Editables acotados: añadir un Markdown de autoría en core/llm/scientific_prompts/;
core/llm/{prompt_manifest,generate_prompt_projection,prompts,assistance}.py;
gui/pyxcybsim_workbench/services/llm_assist_service.py y
gui/pyxcybsim_workbench/widgets/{llm_assist,assistant_prepared_context}.py;
resources/help/assistant-workflows.md de Workbench; pruebas focales citadas abajo
y esta hoja de ruta. Derivados prompt_projection.json y _prompt_projection_pin.py
solo por generador. Usa la vía de package-data aceptada por L7. Si la revisión
aceptada requiere otro conjunto editable, documenta y resuelve el cambio de
alcance antes de tocarlo.

Entrega una guía de interpretación concentración-tiempo para un perfil
seleccionado en Monitor/Sources. Conserva la pregunta libre y el borrador.
Selecciona la guía compatible y muéstrala con fuentes/omisiones en Context
Preview; prueba coherencia con Exact Preview y Audit. Limita las afirmaciones a
observaciones admitidas, unidades/condiciones disponibles y citas sustentadas.
Mantén las incógnitas visibles. Permite sugerir métodos solo como texto, sin
invocación, cálculo, ejecución, escritura, egress adicional, cambio numérico,
dependencias nuevas ni ampliación de permisos. Mantén Python/IPython compatibles.

Desde la raíz y con import-origin verificado, ejecuta:
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label a1_prompt_projection --hard-timeout 120 -- python -m core.llm.generate_prompt_projection --source-root . --check
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_prompts.py tests/test_llm_assistance.py tests/test_llm_ipython.py tests/gui/test_workbench_llm_prompt_assembly.py tests/gui/test_workbench_llm_context_preview.py tests/gui/test_workbench_llm_generation_consent.py tests/gui/test_workbench_scientific_results.py
git diff --check

Aporta revisión científica y técnica independiente y el smoke GUI de A1 del
roadmap (incluida pregunta libre, consentimiento/declinación, datos parciales,
contenido hostil, ventanas estrechas, Light/Dark y dock/flotante). Repite el
delta de recursos, ayuda y flujo fake de A1 en los artefactos D1/D2 mediante la
ruta y comandos del handoff L7. Identifica artefactos, logs y evidencia por forma
de producto. Si falta una puerta, informa el bloqueo y conserva el estado.
Registra aquí el cierre y, si procede, el prompt listo de A2. Detente al final
de A1 y espera confirmación del autor antes de otra fase o publicación.
```
