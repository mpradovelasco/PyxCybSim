# L6 UX3-FINAL — Aceptación integrada

## Punto de partida y autoridad

**AUTHOR SMOKE PASS WITH MINOR FINDING — CONTEXT PREVIEW IMPROVEMENT AUTHORIZED.**
El autor aceptó el smoke previo de UX3-GUI y señaló que para comprobar si se
incluye una página PDF tenía que abrir Review / Audit y localizar Exact Preview.
La autorización de UX3-FINAL incluye corregir ese recorrido y publicar tras
superar las puertas de aceptación. La evidencia de la corrección corresponde a
la campaña técnica de UX3-FINAL.

| Referencia inicial | SHA |
| --- | --- |
| `main` remoto, base UX3-WEB y ancestro común del candidato | `06126e5b3b3f393113f93e508735b8f7ba73785b` |
| `main` en el checkout principal, 32 commits detrás del remoto | `0530e647bfc3a8eeb471769573a333f0deb75f15` |
| UX3-GUI, implementación inicial | `bd8e50a8fbdc0d204493527643160aad709fa6ca` |
| UX3-GUI, código y pruebas del smoke | `2bf8d507c225c957c83755cc2df74d0082c00c4a` |
| UX3-GUI, HEAD limpio inicial de `codex/l6-ux3-gui-professional` | `c2afe4ddff57839b16e72ec2412ff9eaf00306c8` |

La campaña opera en `notes/worktrees/ux3-gui-professional` del repositorio
Windows `C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim`.
El worktree de WEB conserva la edición del autor en
`doc/validation/l6_ux3_web_general_research.md`. Su SHA-256 inicial es
`db7940619876dcd9ede65a309bccc635c080316c2257a2c4e6e615ab4bdf7bf3`.

Se consultaron `AGENTS.md`, `.github/copilot-instructions.md`, la
[guía operativa](../guia_operativa_agentes_pyxcybsim.md), los prompts de
ejecución de roadmap y revisión de módulos, el [roadmap](../pyxcybsim_llm_v1_roadmap.md)
y los informes de calificación. La campaña original *UX3-WEB Final Acceptance,
Publication and UX3-GUI Professional Finish*, secciones B0–B13, se recuperó
del adjunto del chat **Ejecutar aceptación UX3-WEB y UX3-GUI**
(`01a1d170-eb6b-71f3-b96d-f3e0d8cb452e`).
En ese chat, *Resume UX3-WEB qualification and complete UX3-GUI*, §4, y
*Autonomous Recovery of UX3-WEB and Completion of UX3-GUI*, §§5–7,
confirmaron el alcance, los contratos y las puertas originales. La autorización
de avance rápido de aquella campaña correspondía a UX3-WEB. Los requisitos
F1 y F2 de la instrucción de UX3-FINAL registran la aceptación del autor y
la corrección autorizada ahora.

## F1 — Conciliación de requisitos de UX3-GUI

**B** identifica la sección del encargo original. Los módulos de interfaz
están en `gui/pyxcybsim_workbench/widgets/`, el servicio en
`gui/pyxcybsim_workbench/services/llm_assist_service.py`, y las pruebas de
interfaz en `tests/gui/`. La evidencia previa corresponde a la
[calificación UX3-GUI](l6_ux3_gui_professional_finish.md) y al
[recibo UX3-WEB](l6_ux3_web_live_qualification.md). Los resultados de F3
corresponden a la campaña actual.

| Requisito y fuente aprobada | Implementación constatada | Pruebas y evidencia previa | Aceptación y brecha |
| --- | --- | --- | --- |
| Descubrimiento, descarga y apertura local del PDF · B2, F1 | `assistant_research.py` ofrece descarga exacta tras autorización y reapertura de capturas en memoria. `research_documents.py` y `ResearchSession.pdf_bytes` separan descarga, inspección y lectura. | `test_workbench_pdf_download_range_and_evidence_are_separate`, `test_pdf_reader_changes_range_before_explicit_add`. JOSS HTTP 200 histórico. Reapertura offline en Windows sin segunda descarga. | Aceptado. La apertura local corresponde al PDF descargado y retenido en la conversación. |
| Render PDF real, navegación y total físico · B2–B3 | `assistant_pdf_viewer.py`, `assistant_pdf_render.py`, `research_pdf.py::inspect_pdf`. El contador procede del documento validado. | Corpus científico offline, raster de páginas distintas y recorrido Windows al 125 %. El test Qt del flujo usa raster simulado. | Aceptado. Dependencia del extra `pdf-viewer`, instalación final en L7. |
| Documento completo, rango inclusivo 1-based y extracción restringida · B3 | `Viewer.selected_range` y `extract_pdf_range`. El visor controla orden y longitud. El worker procesa el intervalo solicitado. | `test_workbench_pdf_download_range_and_evidence_are_separate`, `test_pdf_reader_changes_range_before_explicit_add`. Recorrido nativo completo y 2–2. | Aceptado. |
| Invalidar evidencia al cambiar rango · B3, F2 | `Viewer.range_changed` → `invalidate_pdf_range` → `ResearchSession.invalidate_pdf_selection` y `ExecutionWidget.invalidate`. Sesión y revisión PDF comprueban la selección antes de preparar y enviar. | `test_workbench_pdf_download_range_and_evidence_are_separate`, `test_workbench_pdf_limits_report_omissions_and_block_evidence`, `test_input_changes_invalidate_preview_and_remote_confirmation`. | Aceptado en UX3-GUI. F2 exige probar la invalidación de ambas vistas en el mismo recorrido. |
| Identidad, URL, hash, origen y citas físicas · B5 | `ResearchSource.context`, `handle` y `stage_pdf_selection` conservan URL final, SHA-256, recibo, capa de texto y revisión de documento/selección. El visor muestra identidad y hash en información emergente. | `test_pdf_pages_are_current_exact_citations_and_consume_context_budget`, `test_indexed_workbench_pdf_retains_bibliographic_origin`, `test_search_result_license_is_not_inherited_by_downloaded_pdf`. JOSS reproducido con hash y cita de página 2. | Aceptado. F2 exige confirmar el mismo origen e identidad efectiva en ambas vistas. |
| Páginas extraídas, omitidas, parciales y sin texto · B3–B5 | `PDFExtraction` y `Viewer.show_review` conservan y explican páginas sin texto, límites y abreviación por página. | `test_workbench_pdf_limits_report_omissions_and_block_evidence`, `test_pdf_scanned_page_has_identity_and_no_admissible_evidence`, `test_pdf_embedded_unicode_map_in_fresh_worker`. Corpus con Unicode, tablas, ecuaciones y prueba de columnas. | Aceptado. La capa de texto incrustado carece de OCR y su orden debe contrastarse visualmente cuando importe. |
| Persistencia USER y techos de recursos · B4 | `PDFLimits`, `StateStore.pdf_configuration`, `assistant_pdf_settings.py` y workers acotados. PROJECT conserva la política de red. | `test_user_pdf_limits_persist_and_legacy_documents_keep_legacy_bounds`, `test_legacy_settings_and_project_policy_stay_separate`, `test_pdf_decompression_budget_is_enforced`. Reapertura nativa de USER aislado con límite de una página. | Aceptado. |
| Presupuestos separados de extracción y contexto · B4, F2 | `extract_pdf_range` aplica topes locales. `ResearchSession.stage_pdf_selection` y `select` aplican el tope PDF y el presupuesto de contexto. `WorkbenchAssistance.prepare` usa la composición y admisión del modelo. | `test_workbench_pdf_limits_report_omissions_and_block_evidence`, `test_pdf_pages_are_current_exact_citations_and_consume_context_budget` y `test_workbench_llm_budgeting.py`. | Aceptado. Si el presupuesto bloquea la preparación, la vista debe identificar la ausencia de una solicitud preparada. |
| Consentimientos independientes y revocación · B6, B9, F2 | `ResearchSession` y `RemoteGenerationConsent` mantienen identidades de permiso y vigencia separadas. Review / Audit muestra la autorización remota cuando corresponde. | `test_search_retrieve_and_answer_use_distinct_permissions`, `test_stale_binding_requires_new_remote_approval`, `test_pending_consent_navigation_does_not_invalidate_or_authorize`. Rechazo nativo al 125 % conserva el borrador. | Aceptado en UX3-GUI. F2 exige repetir el rechazo con Context Preview y cero generación externa. |
| Descubribilidad de Remote model confirmation · B6 | `llm_assist.py` y `assistant_settings.py` enlazan **Jump to section…** a **Privacy and permissions**. | `test_settings_privacy_navigation_reaches_remote_confirmation`; control inspeccionado en Windows al 125 %. | Aceptado. |
| Proveedores de investigación y procedencia · B6–B7 y UX3-WEB | `ResearchSettings` y `configured_backend` eligen proveedor. `assistant_research_settings.py` muestra la configuración y las divulgaciones. `ResearchSource` y `ResearchReceipt` conservan procedencia. | `test_general_conversation_search_document_and_settings`, `test_settings_discloses_mwmbl_upstream_and_saves_provider`, `test_llm_research_adapters.py`. Mwmbl HTTP 200 y captura JOSS previamente calificados. | Aceptado para las rutas calificadas. Los 429 de Marginalia y la falta de instancia SearXNG elegible siguen registrados. |
| Conversation, Sources, Context, History y Scientific Memory · B6–B9 | `llm_assist.py`, `assistant_history.py`, servicio y viewmodels de Assistant. Conversation activa en RAM y History local explícito conservan su ciclo propio. | `test_context_owns_local_inspection`, `test_history_four_turn_save_list_open_fidelity`, `test_secondary_page_and_back_preserve_draft`, `test_workbench_llm_memory_ux.py`. | Aceptado. Hallazgo menor del autor sobre la ubicación de la vista previa abordado en F2. |
| Salidas estructuradas y Reasoning Effort · B6–B7 y UX3-2S/2E | Selector de formato en `llm_assist.py` y preparación de workflow en el servicio. El control de esfuerzo refleja capacidad efectiva. | `test_workbench_format_selector_reprepares_native_workflow`, `test_evidenced_effort_preview_consent_and_profile_switch`, informes [2S](l6_ux3_2s_structured_outputs.md) y [2E](l6_ux3_2e_reasoning_effort.md). | Aceptado para los formatos y capacidades calificados por ruta. |
| Light/Dark, acoplado/flotante, teclado, scroll, DPI y X/Escape · B1, B7–B8, B12 | Navegación y foco de `llm_assist.py`, controles `safe_wheel.py`, estilos del transcript y ciclo de vida del dock. | `test_secondary_pages_native_theme_focus_and_constrained_layout`, `test_native_narrow_budget_settings_keep_navigation`, `test_request_details_close_restores_actual_trigger_focus`. Recorridos Windows al 125 % de UX3-GUI. | Aceptado con P3 documentados. Lectura con lector de pantalla externo y MathJax positivo pendientes. F2 requiere inspección nativa de la vista cambiada. |
| Recuperación ante errores y solicitudes obsoletas · B7, B9, F2 | `llm_assist.py` conserva borrador y explica bloqueos. `ensure_current` revalida selecciones y preparación antes de ejecutar. El visor informa errores de rango, límites y vigencia. | `test_saved_changes_reject_stale_send`, `test_blocked_provider_lifecycle_never_applies_late_result`, `test_r2_preparation_rejection_keeps_draft_and_visible_reason`, `test_normal_failure_recovery_preserves_draft_and_has_no_retry`. | Aceptado. F2 añade la comprobación visual de la vista obsoleta y su reemplazo. |

La calificación histórica de [UX3-1 / 1R](l6_ux3_1_native_ipython.md) y
[UX3-2](l6_ux3_2_provider_qualification.md) cubre integración IPython/Jupyter,
perfiles y las rutas Ollama y OpenAI en las condiciones allí registradas.
La prueba integrada de UX3-FINAL reutiliza esa evidencia y emplea proveedores
deterministas para la regresión de Assistant.

## F2 — Context Preview y frescura

El acceso directo en la cabecera de Assistant abre un panel de solo lectura.
**Prepare / Review** ejecuta la preparación existente por acción expresa.
La vista proyecta `PreparedQuestion.composition.entries` y las revisiones
PDF de la selección admitida, congeladas al preparar. Exact Preview conserva
los datos técnicos. Ambas vistas muestran el mismo identificador de solicitud
y hash. La vista normal presenta la evidencia en texto legible y con
desplazamiento, incluidas otras fuentes admitidas y las omisiones de contexto
que registra el presupuesto existente. El estado de transmisión permanece
visible al desplazar el contenido.

El PDF indica total físico, rango inclusivo, páginas con texto, páginas que
entraron y páginas extraídas excluidas. Identifica por separado las páginas
fuera del rango, sin texto o abreviadas y las que el extractor omitió por
límite. Cada extracto conserva su cita (página física), URL, SHA-256 y recibo.
La evidencia PDF explícita sigue sujeta a admisión íntegra o rechazo si supera
el presupuesto de evidencia o de contexto.

Se corrigió la reapertura de un PDF que ya contribuía al borrador. El lector
muestra el rango actual y permite inspeccionarlo durante una preparación
inactiva. Cambiar el rango o volver a extraer invalida tanto la revisión PDF
como ambas vistas. El lector conserva la guarda en ejecución o confirmación
remota pendiente. Después de ejecutar, ambas vistas dejan de mostrar el
contenido anterior como actual. Conversation mantiene las intervenciones y
Review / Audit mantiene su registro. Navegar a la vista previa conserva
identidad, presupuesto y permisos. La consulta no inicia descarga,
extracción, admisión, embeddings o generación.

### Archivos de UX3-FINAL

| Archivo | Cambio |
| --- | --- |
| `core/llm/research.py` | Obtiene las revisiones PDF bajo la guarda de la selección vigente. |
| `gui/pyxcybsim_workbench/services/llm_assist_service.py` | Adjunta las revisiones al resultado inmutable de preparación. |
| `gui/pyxcybsim_workbench/widgets/assistant_prepared_context.py` | Transforma los textos y la cobertura admitidos en una presentación legible. |
| `gui/pyxcybsim_workbench/widgets/llm_assist.py` | Integra navegación, estado, acceso a Exact Preview e invalidación. |
| `gui/pyxcybsim_workbench/widgets/assistant_continuity.py` | Retira Exact Preview al abandonar la preparación previa en la compactación automática. |
| `gui/pyxcybsim_workbench/widgets/assistant_research.py` | Habilita la reapertura local en reposo y protege los cambios de selección. |
| `gui/pyxcybsim_workbench/widgets/assistant_pdf_viewer.py` | Restituye el rango de una captura preparada al reabrir el lector. |
| `gui/pyxcybsim_workbench/resources/help/assistant-workflows.md` | Ayuda de Context Preview y procedimiento PDF. |
| `tests/gui/test_workbench_llm_context_preview.py` | Regresión de admisión, extractos, procedencia, invalidación, consentimiento y despacho. |
| `tests/gui/test_workbench_assistant_polish.py` | Actualiza la frase esperada por un test anterior al texto que ya mostraba el candidato base. |
| `tests/gui/test_workbench_llm_attachment_recovery.py` | Verifica la capacidad al abrir el apartado avanzado que ya la contiene, con los mismos casos de geometría y foco. |
| `tests/gui/test_workbench_llm_continuity.py` | Comprueba el modelo completo y su ajuste de línea dentro de los detalles de ruta. |
| `tests/gui/test_workbench_llm_r2.py` | Comprueba el diagnóstico acotado de tamaño y la vía de extracción explícita. |
| `tools/agent/ux3_gui_professional_smoke.py` | Opción de PDF real determinista de seis páginas. |
| `doc/validation/l6_ux3_final.md` | Conciliación, validación integrada y publicación. |
| `doc/pyxcybsim_llm_v1_roadmap.md` | Registro de aceptación y secuencia posterior. |

La capa afectada es Assistant en Core y Workbench. Se preservan propiedad
USER/PROJECT, identidad de citas, topes PDF y de contexto, vigencia de la
autorización y comprobaciones de transporte. Las pruebas usan estado temporal.
Se preservan las APIs científicas, unidades, tiempos, solvers, ZOH, saltos de
estado, observables, datos, exportación, métricas y runtimes externos.

## F3 — Validación integrada

Windows amd64, Python 3.12.16, Qt/PySide6 6.11.3, pypdf 6.21.4, pypdfium2
5.15.2 y pytest 9.2.0. Se utilizó el entorno desechable que hereda `om_env`
y ya estaba instalado en este worktree. Core y Workbench importaron de
`core/__init__.py` y `gui/pyxcybsim_workbench/__init__.py` del candidato.
El chequeo inicial en `om_env` usó un nombre de módulo equivocado. El
chequeo aislado de `gui.pyxcybsim_workbench` verificó la ruta correcta.
`env_check.py` salió 0, sin fallos requeridos. Ruff se ejecutó mediante
el binario disponible en Windows.

### Recorrido nativo y revisión

Computer Use operó Workbench con Qt `windows`. Al 100 % se comprobó el
estado vacío, búsqueda y descarga simuladas, seis páginas en el lector y
el render distinto de las dos primeras. El rango 2–2 extrajo 808 caracteres
con `getVersion()`. Context Preview mostró esa página y excluyó 1 y 3–6.
Se leyó el extracto con la rueda y se confirmó en Exact Preview el hash
`fe1a7633aa380985aa51590c73481dfd8fc1fc38db5ec847c24a1af8ff1c933c`
y la cita `research:39e689fc955795f9-S2`. Reabrir restableció 2–2.
El cambio a 1–1 retiró la vista anterior. Tras extraer, añadir y preparar
otra vez, las dos vistas compartieron el hash
`e960883b10a9dc8354f9749d6a541508580977cbaab5a77d07a1aba97bd8fb1b`
y la cita `research:39e689fc955795f9-S1`. **Send reviewed** pidió
confirmación para `fixture-remote`. Navegar conservó la espera. **Do not
send** conservó el borrador y retiró la preparación. El registro
`ux3_final_native_125_131750.log` salió 0 y cuenta una búsqueda y una
descarga simuladas, con cero generación. El nombre del log contiene
`125`, pero su recibo de inicio confirma DPR 1,0.

Una segunda sesión con `QT_SCALE_FACTOR=1.25` verificó DPR 1,25 en Qt
Windows, Light acoplado y Dark flotante en un ancho de 591 píxeles.
Un adjunto local de 3982 caracteres permitió comprobar ajuste de línea,
desplazamiento con rueda y Page Down, controles accesibles y cierres
flotantes Escape y X. Reabrir tras Escape conservó el borrador y pidió
nueva preparación. El registro `ux3_final_native_scale125_132456.log`
salió 0, con cero llamadas simuladas en esta sesión. Las capturas de
ambos recorridos constan en el historial de Computer Use. El flujo PDF
completo se ejecutó al 100 %. La verificación visual al 125 % se centró
en la vista y su geometría con ese adjunto. La regresión Qt cubrió PDF
y consentimiento al 125 %. El autor había aceptado el smoke anterior.
Esta remediación fue verificada por el agente.

La revisión independiente GPT-6 Astra (`ultra`) inspeccionó la matriz,
el código, los tests y los contratos de procedencia, selección, Qt y
consentimiento. Un ciclo focal corrigió un P2 de texto. El evento de
despacho indica que empezó la invocación, por lo que la interfaz dice
**Model request started**. El test con proveedor local bloqueado prueba
esa transición antes de completar la respuesta. La relectura final dio
**PASS estático, sin P1/P2 pendientes**. La revisión complementa la
evidencia nativa y las ejecuciones guardadas.

La regresión también mostró que un test de resumen compacto esperaba una
frase obsoleta. El texto efectivo ya estaba en `c2afe4dd`. Se actualizó
la aserción textual. Se conservan las comprobaciones de ausencia de
llamadas, identidad exacta y consentimiento explícito. La relectura del
test dio PASS y el módulo completo pasó las 15 pruebas.

Se reprodujeron seis fallos de una aserción de geometría y recuperación
en una exportación limpia de `c2afe4dd`. La geometría ya pasaba. El test
buscaba la capacidad cuando el diálogo mantenía contraído **Advanced
context and budget**. Se corrigió el test para comprobar los dos estados.
La revisión independiente dio PASS y el módulo completo pasó las 17
pruebas. El cambio se limita a la prueba.

Los seis casos de ruta larga comparten la prueba anterior. Una vez
corregido el asistente de prueba, el candidato base también reprodujo
su segunda aserción obsoleta, que buscaba el modelo completo en el
tooltip de presupuesto. Ahora la prueba abre los detalles y comprueba
el modelo completo, la visibilidad y el ajuste de línea donde ya reside.
Los seis casos pasaron con revisión independiente.

La base también reprodujo un test obsoleto que esperaba un total
de caracteres para un adjunto rechazado. El lector se detiene al superar
el límite. El test comprueba el archivo, la causa y **Excerpt**, y conserva
el bloqueo, el borrador, la ausencia de llamadas y la transmisión exacta
de los 80.000 caracteres elegidos en el caso que autoriza el envío.
Pasó el módulo de 20 pruebas con revisión independiente.

La relectura final confirmó la retirada de las dos vistas cuando la
compactación sustituye la preparación, y la exposición del estado vivo
de la nueva vista a las herramientas de accesibilidad de Qt.

### Ejecuciones guardadas

Los registros residen en `notes/agent-runs/2026-11-13/` del worktree.
Cada cabecera de pruebas contiene la selección expandida. Todos los
resultados exitosos de `run_tests.py` indicados aquí registran
`QT_SETTINGS_GUARD=UNCHANGED`. Los alcances de la tabla se solapan.
Workbench ejecutó la regresión principal en Qt offscreen. Los recibos
de Computer Use registran Qt Windows.

| Validación | Código y resultado | Registro |
| --- | --- | --- |
| `env_check.py` | 0, sin dependencias requeridas ausentes | Salida del chequeo canónico |
| `run_monitored.py`, Ruff `check --no-cache` en archivos modificados | 0 | `ux3_final_static_all_134549.log` |
| `git diff --check` | 0 | Salida de Git |
| Core Assistant, 38 módulos raíz `test_llm_*.py` sin IPython | 0, 1919 aprobadas | `pytest_sandbox_tests_test_llm_assistance.py_tests_test_llm_cache.py_tests_test_llm_capabilities.py_tests_test__132456.log` |
| Workbench integrado, 14 módulos de UX3, permiso, exactitud, configuración, presupuesto, History y Memory | 0, 371 aprobadas | `pytest_sandbox_tests_gui_test_workbench_llm_research.py_tests_gui_test_workbench_llm_research_configured.py_te_133706.log` |
| Context Preview, PDF, consentimiento y vistas secundarias con factor 1,25 | 0, 94 aprobadas | `pytest_sandbox_tests_gui_test_workbench_llm_context_preview.py_tests_gui_test_workbench_llm_research_configure_133303.log` |
| Regresión del resumen compacto | 0, 15 aprobadas | `pytest_sandbox_tests_gui_test_workbench_assistant_polish.py_133441.log` |
| Regresión de adjuntos y recuperación | 0, 17 aprobadas | `pytest_sandbox_tests_gui_test_workbench_llm_attachment_recovery.py_133835.log` |
| Ruta larga y geometría de continuidad | 0, 6 aprobadas y 29 deseleccionadas | `pytest_sandbox_tests_gui_test_workbench_llm_continuity.py_134243.log` |
| Rechazo de adjuntos y recuperación del envío | 0, 20 aprobadas | `pytest_sandbox_tests_gui_test_workbench_llm_r2.py_134403.log` |
| Context Preview, continuidad y foco tras el ajuste final de vigencia | 0, 78 aprobadas | `pytest_sandbox_tests_gui_test_workbench_llm_context_preview.py_tests_gui_test_workbench_assistant_polish.py_te_134129.log` |
| IPython | 0, 124 aprobadas | `pytest_sandbox_tests_test_llm_ipython.py_131645.log` |
| Kernel Jupyter real de loopback con proveedores simulados y celdas guardadas | 0, 1 aprobada | `pytest_notebook_tests_test_llm_ipython_kernel.py_131645.log` |
| Aviso de representación literal | 0, 1 aprobada y 10 deseleccionadas | `pytest_sandbox_tests_gui_test_assistant_progressive_rendering.py_133133.log` |
| PDF de seis páginas, parser y rasters reales, sin pantalla | 0, 6 páginas, cita de la página 2 | `ux3_final_six_page_launcher_131136.log` |
| Computer Use Windows, flujo PDF al 100 % | 0 | `ux3_final_native_125_131750.log` |
| Computer Use Windows, diseño al 125 % | 0 | `ux3_final_native_scale125_132456.log` |

Comandos desde el worktree. El prefijo `$pyx` es el descrito en el smoke.
El comando de Workbench usa los nombres de los módulos de la cabecera
guardada. `run_tests.py` aplica `sandbox and not slow` y, para el kernel,
el alcance `notebook`.

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
$corePaths = @(rg --files tests -g 'test_llm_*.py' |
    Where-Object { $_ -match '^tests[\\/]test_llm_' -and $_ -notmatch '(ipython|kernel)' } |
    ForEach-Object { $_.Replace('\','/') } | Sort-Object)
& $pyx -I -B -X utf8 tools/agent/env_check.py
& $pyx -I -B -X utf8 tools/agent/run_tests.py --scope sandbox --paths @corePaths --timeout 600 -- -p no:cacheprovider
$guiPaths = @(
    'research', 'research_configured', 'research_settings', 'generation_consent',
    'workflows', 'secondary_views', 'budgeting', 'sessions', 'details_focus',
    'memory_ux', 'profile_editor', 'context_preview' |
    ForEach-Object { "tests/gui/test_workbench_llm_$_.py" }
) + @('tests/gui/test_workbench_context_continuity.py', 'tests/gui/test_workbench_assistant_polish.py')
& $pyx -I -B -X utf8 tools/agent/run_tests.py --scope sandbox --paths @guiPaths --timeout 500 -- -p no:cacheprovider --maxfail=0
& $pyx -I -B -X utf8 tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_ipython.py --timeout 130 -- -p no:cacheprovider
& $pyx -I -B -X utf8 tools/agent/run_tests.py --scope notebook --paths tests/test_llm_ipython_kernel.py --timeout 130 -- -p no:cacheprovider
```

Para el recorrido nativo con registro, el comando usa el mismo lanzador
del smoke. La segunda sesión estableció `$env:QT_SCALE_FACTOR = '1.25'`.

```powershell
& $pyx -I -B -X utf8 tools/agent/run_monitored.py --label ux3_final_native_scale125 --review-after 300 --hard-timeout 1500 -- $pyx -I -B tools/agent/ux3_gui_professional_smoke.py --state-dir $state --six-page-pdf
```

El kernel comprobó la igualdad del contenido exacto y dos envíos explícitos
a proveedores simulados. IPython 9.18.1, ipykernel 7.4.0 y jupyter-client
8.10.0 corresponden a esa ejecución. La primera regresión Core falló
en la salida cp1252 de un test legado (`*_131750.log`, código 1).
La repetición pasó al fijar UTF-8 también en el proceso hijo.

La ampliación Workbench descubrió el runtime MathJax positivo ausente
(`*_131749.log`, código 1, 52 aprobadas; `*_132456.log`, código 1,
53 aprobadas) y el oráculo de resumen obsoleto
(`*_133133.log`, código 1, 59 aprobadas). Los resultados se
registran con sus alcances en las cabeceras, y se revalidó el aviso
de representación literal. No se contabilizó como PASS ninguna de
esas ejecuciones.

Las reproducciones de base se guardaron en
`ux3-final-geometry-baseline-c2afe4d/notes/agent-runs/2026-11-13/` dentro
del directorio de registros de la campaña. Los sufijos `133716`,
`133950`, `134136` y `134234` corresponden a adjuntos, las dos
aserciones de continuidad y el tamaño de adjunto, todos con código 1
antes de corregir las pruebas. Los casos de Chat dependientes de
MathJax también se reprodujeron en la base, en `*_133922.log` y
`*_134348.log`.

Una comprobación suplementaria al final de la selección ampliada
(`pytest_sandbox_tests_gui_test_workbench_llm_secondary_views.py_tests_gui_test_workbench_llm_semantic_history.p_134517.log`)
salió 1 con 262 aprobadas, 7 fallidas y 1 omitida por plataforma.
El candidato base reprodujo los siete fallos. Cinco corresponden a
oráculos antiguos de UX1/UX2 sobre el dueño del scroll, una frase de
rechazo y el tooltip de presupuesto (`*_134717.log`). Dos corresponden
al runtime positivo de MathJax (`*_134637.log`). Esos casos
suplementarios quedan registrados como pendientes fuera de la puerta
funcional de UX3. Las dos variantes del diálogo que dejó de informar
progreso en la prueba ampliada pasaron aisladas en
`pytest_sandbox_tests_gui_test_workbench_llm_secondary_views.py_134450.log`.
La ampliación original quedó detenida en ese diálogo. El supervisor
terminó el árbol al límite de 900 s con código 124
(`pytest_sandbox_tests_gui_test_assistant_context_recovery.py_tests_gui_test_assistant_document_workflow.py_test_133405.log`).
Las comprobaciones por módulo y el alcance integrado usaron procesos
nuevos y completaron la cobertura funcional de la puerta UX3.

### Alcance y limitaciones

Las rutas reales mantienen los recibos históricos de perfiles, Ollama y
OpenAI, y de la búsqueda Mwmbl y el PDF JOSS. Las regresiones actuales usan
fixtures, con cero nuevas solicitudes HTTP a proveedores o cargos OpenAI.
Se conservan las limitaciones del corpus PDF (orden del texto incrustado,
sin OCR), cuota de Marginalia, SearXNG sin instancia elegible, geometría
flotante y compactación P3 del informe GUI, y validación futura con lector
de pantalla externo. Las pruebas de MathJax positivo detectaron el
runtime ausente ya registrado (`math_renderer_unavailable` y cero imágenes
para el replay). Se probó el aviso de representación literal. La suite
científica completa, Modelica/FMU/R/PKNCA y el producto instalado quedaron
fuera del alcance. La licencia, contención y calificación instalada siguen
en L7.

### Smoke reproducible

Ejecutar desde el worktree indicado arriba, con el intérprete desechable
calificado y el extra `pdf-viewer` disponible.

```powershell
$pyx = (Resolve-Path .\notes\ux3-gui-venv\Scripts\python.exe).Path
$state = Join-Path (Resolve-Path notes).Path ('ux3-final-author-' + [guid]::NewGuid().ToString('N'))
& $pyx -I -B tools/agent/ux3_gui_professional_smoke.py --state-dir $state --six-page-pdf
```

1. En Conversation escribe `Search Mwmbl for OpenModelica Scripting API`.
   Revisa el destino simulado, pulsa **Allow Mwmbl and search** y abre
   **View sources**. Selecciona el manual y descarga el PDF simulado.
2. Abre **Open downloaded PDF**. Elige **Page range**, 2–2, extrae y pulsa
   **Add selected text to Conversation**. Elige `fixture-remote` y escribe
   `How do I inspect the version?`.
3. Abre **Context Preview** y pulsa **Prepare / Review**. Inspecciona página
   2, exclusión de 1 y 3–6, texto, URL y cita. Compara la identidad en
   **Exact Preview**.
4. Vuelve a Conversation y reabre el PDF. Cambia a 1–1, cierra para ver que la
   vista se vació, y extrae, añade y prepara la página 1. Compara las dos
   vistas otra vez.
5. Vuelve a Conversation, pulsa **Send reviewed** y elige **Do not send**.
   Comprueba el borrador. Al cerrar, revisa el contador de fixtures en la
   salida del lanzador.

## F4 — Publicación

La autorización de UX3-FINAL permite el avance rápido directo si la
gobernanza vigente mantiene la excepción administrativa. El precedente
de UX3-WEB registró la misma vía. La consulta actual confirmó `main`
predeterminada, permisos de administración y escritura, una revisión
de PR en la protección clásica sin aplicación a administradores, y
cero reglas adicionales para esa rama. El registro de protección es
`ux3_final_github_rules_134431.log` (código 0). El código, la ayuda y
las pruebas de UX3-FINAL están en
`756c911af7e8878ee9e7896acee77edb19d5ebed`, descendiente directo
del candidato inicial.

**UX3-FINAL — PASS / CERRADO Y PUBLICADO.** El avance rápido atómico
publicó el candidato integrado y sus documentos en
`67cf6cccd5faadd7df72b288d1a2d4f9c759090f`, desde la base
`06126e5b3b3f393113f93e508735b8f7ba73785b`. GitHub aplicó la excepción
administrativa existente. La consulta posterior confirmó ese SHA en
`HEAD`, `refs/heads/main` y `refs/heads/codex/l6-ux3-gui-professional`.
El registro de publicación es `ux3_final_publish_134959.log`, código 0.
Este recibo posterior añade el cierre documental. El commit que lo
contiene se identifica desde las referencias remotas, ya que un commit
no puede inscribir su propio SHA. El informe de entrega registra ese
SHA final explícitamente.

El checkout principal local sigue en `0530e647`, limpio. El hash
SHA-256 de la edición del autor en el worktree WEB conserva el valor
inicial. Las sesiones nativas usaron QSettings INI y USER temporales.
La huella de `settings.json` de USER coincidió en las dos comprobaciones
posteriores a las sesiones nativas.
