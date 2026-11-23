# Codex Authenticated Product Integration

**Estado.** Línea independiente planificada. Su ejecución requiere
autorización. Base `d44ac3d0c5211f6250ebac79bdbd7e444062b48f`, verificada
en `main` y `origin/main` tras el avance rápido de A1 el 23-11-2026.
El recibo local `a1_main_promotion_125900.log` conserva el push normal,
el aviso de la excepción vigente del propietario, los códigos de salida y
los SHA. La política Git se aplicará de nuevo a esta línea cuando corresponda.

## Objetivo y punto de partida

Permitir que el usuario trabaje ordinariamente con Codex autenticado
desde Workbench sobre su proyecto autorizado, con edición directa,
herramientas, diffs, Undo condicionado a revisiones y continuidad de sesión.
Se conservan L7, UX3, C3, A1 local y el modo Apply supervisado.
El [cierre local de A1](assistant_agentic_roadmap_p0.md#a1--cierre-del-alcance-local)
registra el alcance aceptado. R4 demuestra viabilidad autenticada con datos
sintéticos bajo las condiciones del piloto. R6 acredita D1/D2 con
app-server real e inferencia simulada. La inferencia autenticada instalada
y la aptitud para proyectos privados se califican en esta línea.

## Capas y contratos que se conservan

- **App-server y proveedor.** Usar interfaces oficiales y capacidades
  verificadas en el runtime admitido. Tratar la identidad, el directorio
  de estado y los permisos efectivos del servidor como una frontera propia.
  Registrar por separado el acceso a archivos, IPC, procesos hijos y quién
  puede abrir conexiones, incluidas las dependencias de inicio de sesión.
- **Comandos y herramientas.** Conservar MXC y comprobar que su perfil
  efectivo limita a los procesos que ejecutan herramientas, incluidos sus
  hijos. Proteger recursos sensibles y escrituras fuera del workspace.
  Verificar la separación entre la red autorizada del servidor y la red
  de las herramientas. Aplicar cancelación, plazo y limpieza al árbol
  de procesos pertinente.
- **Proyecto y usuario.** El host vincula sesión, cuenta, runtime, perfil y
  proyecto. La autoridad de editar el proyecto y el consentimiento para
  transmitir su contenido tienen alcances distintos. Antes de cada
  transmisión, la autorización vigente debe cubrir destinatario y datos
  que el agente pueda incorporar durante el turno, incluidos archivos
  leídos y salidas de herramientas. Conservar la revisión, los conflictos
  de Undo y las autorizaciones de Apply existentes.
- **Identidad y continuidad.** El mecanismo oficial conserva los secretos.
  Workbench guarda únicamente referencias y metadatos locales necesarios.
  El historial de Codex es la autoridad para reabrir su thread. Una
  reapertura requiere una asociación compatible de cuenta, proyecto,
  perfil y runtime. Desconectar, cerrar sesión y borrar historial tienen
  efectos distintos y explícitos.
- **Ciencia y distribución.** Preservar especificaciones, unidades,
  dimensiones, convenciones, ejecución y procedencia. Codex permanece
  opcional para el funcionamiento base. Los manifiestos y binarios
  proceden del empaquetado canónico y las pruebas conservan su
  procedencia. Los candidatos A1 y L7 RC13 se preservan.

## Fase 1 — Diseño de autenticación y fronteras de confianza

**Dependencia.** A1 local aceptada y promovida. Una autorización de esta
fase habilita el diseño y la inspección estática.

**Archivos editables.** Solo este roadmap. Contexto de solo lectura
en `core/llm/codex_agent.py`, `core/llm/_codex_workspace.py`,
`gui/pyxcybsim_workbench/services/codex_local_runtime.py`,
`gui/pyxcybsim_workbench/services/codex_windows_process.py`,
`gui/pyxcybsim_workbench/widgets/assistant_workspace_agent.py`,
`tools/agent/a1_authenticated_pilot.py`, los registros R3–R6 y la
[guía de candidatos Windows](../operations/release_candidate_windows.md).

**Trabajo.** Contrastar la documentación oficial vigente con el esquema
y las capacidades verificables del runtime fijado por A1. Identificar
la ruta de inicio de sesión con ChatGPT aplicable al producto, requisitos
de cuenta y aplicación, alta o aprobación requerida y ciclo de credenciales.
Definir un mapa de identidades, datos, accesos, IPC y egress para servidor,
MXC, host y proveedor. Diseñar el consentimiento para archivos y salidas de
herramientas, con criterios para rechazar proyectos privados cuando el
alcance efectivo no se pueda comprobar. Distinguir garantías de controles
de sistema, supuestos y límites técnicos. Definir recibos sin secretos y
controles positivos y negativos con recursos sintéticos.

**Puerta.** Revisión independiente del diseño y matriz de pruebas antes
de la implementación. Registrar decisiones, dependencias sin acreditar y
permisos de la siguiente fase. Si la elegibilidad requiere un trámite
externo o se necesita ejecutar una operación autenticada, dejar la
decisión pendiente de autorización. Validar con
`check_notes_lifecycle.py`, `git diff --check` y los enlaces de esta fase.

## Fase 2 — Sesión protegida, modelos y consentimiento

**Dependencia.** Diseño aprobado y autorización de implementación.
**Capa editable.** Adaptador y transporte Codex en `core/llm/`, servicios
y vista Workspace Agent del Workbench, ayuda y pruebas focales.
El piloto R4 y la capa científica son contexto de solo lectura.

**Trabajo.** Implementar la ruta oficial elegida con autenticación
interactiva, almacenamiento protegido, diagnóstico de elegibilidad,
caducidad, revocación, cierre de sesión y limpieza. Evitar copia de
credenciales y registro de secretos. Enumerar los modelos que admite
la ruta efectiva, presentar las opciones de esfuerzo de razonamiento
compatibles y aplicar el valor predeterminado documentado cuando
proceda. Comunicar selecciones no disponibles de forma explícita.
Vincular el consentimiento al alcance comprobado, incluida la
incorporación indirecta de contenido durante un turno. Mantener el
modo local y las rutas L7 como opciones disponibles.

**Puerta.** Fixtures de cuenta elegible y no elegible, errores de inicio
de sesión, matrices de modelos y esfuerzo, cambios de perfil y proyecto,
credenciales aisladas, cancelación y falta de consentimiento. Ejecutar
`run_tests.py --scope sandbox --paths` sobre las pruebas afectadas, las
regresiones Codex/A1 y la integración del Assistant. La prueba con cuenta
real requiere una autorización específica.

## Fase 3 — Seguridad efectiva, herramientas y recuperación

**Dependencia.** Sesión y consentimiento verificados con fixtures.
**Capa editable.** Servicios de proceso y permisos, transporte,
integración del Assistant, pruebas y sondas defensivas con datos sintéticos.
MXC calificado, semántica científica y artefactos aceptados son referencias
de regresión.

**Trabajo.** Probar por separado identidad y acceso efectivo del
app-server y de los comandos MXC a canarios de archivos sensibles,
credenciales, dispositivos de comunicación y destinos de red. Verificar
qué límites se pueden imponer al servidor, qué conexiones exige cada
flujo oficial y cómo se observa el egreso sin capturar secretos. Mantener
bloqueadas las herramientas sin autorización de red. Calificar ejecución
de herramientas, edición directa, diff, Git, Undo frente a revisiones
concurrentes, interrupción y recuperación. Comprobar reapertura,
desconexión y borrado por cuenta, proyecto, perfil y runtime.

**Puerta.** Ejecutar las sondas de Windows aprobadas, la prueba nativa
de Workbench y las regresiones A1/UX3/C3. Documentar los límites de la
restricción de egreso. Un recurso privado alcanzable fuera del alcance
autorizado, una credencial visible para herramientas o una exposición
de datos que el usuario no pueda autorizar mantienen deshabilitada la
ruta privada.

## Fase 4 — Calificación autenticada instalada y aceptación

**Dependencia.** Puertas anteriores satisfechas y autorización específica
de autenticación e inferencia para el conjunto de datos y los destinos
de la prueba. **Capa editable.** Empaquetado y documentación de una
candidatura distinta, pruebas instaladas y correcciones focales.
Conservar los candidatos A1 y L7 RC13.

**Trabajo.** Construir candidatos identificados por el flujo canónico
y calificar D1/D2 en Windows limpio, con y sin Codex opcional. Empezar
con un proyecto sintético. Verificar inicio de sesión, selección de
modelo y razonamiento, inferencia real, herramientas, edición, Undo,
continuidad, cancelación, limpieza y cierre o revocación. Repetir las
regresiones L7/UX3/C3 y A1 local, incluida la operación sin repo o Conda.
Cualquier validación con un proyecto privado usa un proyecto elegido
por el autor y consentimiento explícito para los datos y el egreso
verificados.

**Puerta.** Revisión independiente técnica, de seguridad, científica,
UX y de distribución. Conservar huellas, comandos, códigos de salida
y recibos de ambos formatos. Identificar por separado pruebas simuladas,
offline reales, autenticadas sintéticas y, si se autorizaron, privadas.
La habilitación productiva, la aceptación del autor y la publicación
son decisiones explícitas. `RDX3-RESULT-PROVENANCE-01` sigue abierto.
A2–A4 quedan fuera del alcance.

## UX-A — Workspace Agent en Workbench

**Estado.** Implementado y validado focalmente el 23-11-2026. Pendiente
de revisión visual y aceptación del autor.

**Dependencias.** A1 local aceptada y promovida. UX-A se puede ejecutar
independientemente de las fases de autenticación y conserva sus puertas.

**Alcance.** Diferenciar Assistant y Codex en el mismo panel. Reutilizar
el borrador, conversaciones, sesiones agénticas y recibos existentes.
Mostrar proyecto, sesión, backend y modelo cuando se conozcan, y separar
progreso, errores y denegaciones de la actividad técnica desplegable.
Dar prioridad a una acción de envío y a la revisión de cambios cuando
existan. Reunir gestión de sesión e historial en un menú. Mantener
visibles advertencias y confirmaciones relevantes. Restaurar opciones,
fuentes, Context Preview y Apply al volver al Assistant.

**Capa editable.** Los widgets `assistant_workspace_agent.py` y
`llm_assist.py` bajo `gui/pyxcybsim_workbench/widgets/`, el metadato
de presentación del runtime local, estilos, ayuda y pruebas GUI
focales según sea necesario. Mantener el contrato de transporte,
permisos, autenticación, ejecución científica y artefactos aceptados.

**Puertas.** Registrar capturas antes y después de Qt nativo con
dimensiones equivalentes y medir espacio de conversación. Verificar
temas claro y oscuro, escalado, panel estrecho, foco y navegación de
teclado, restauración del Assistant, errores y denegaciones, archivos,
diff y Undo. Usar `run_tests.py` para pruebas del agente, Assistant y
Apply, sonda nativa offline del app-server y
`check_notes_lifecycle.py` para el cierre documental. No se amplían los
permisos ni se inicia sesión. Registrar estado, logs y límites antes
de solicitar la revisión visual del autor.

### Resultado y evidencia de UX-A

La navegación distingue **Assistant** y **Codex Agent** y conserva la
misma conversación y el mismo borrador. La vista agéntica muestra el
proyecto, la conversación, el backend y el modelo configurado cuando
existe ese dato. Se ocultan Task, perfiles y presupuesto convencionales,
Context Preview y sus avisos, compactación, adjuntos y el envío
convencional. Una autorización convencional pendiente conserva su
decisión explícita. Al volver a Assistant, se recuperan sus controles,
incluidos Sources, Research y Apply supervisado.

**Session** agrupa nueva conversación, cambio de conversación, historial,
datos de ámbito, desconexión y gestión de threads cuando está disponible.
**Run instruction** acepta Ctrl+Enter. **Interrupt** aparece durante el
turno. La conversación separa respuestas de actividad técnica y mantiene
visibles errores y denegaciones. La lista de archivos y el diff se
despliegan cuando hay cambios y se pueden contraer. Undo mantiene las
comprobaciones de revisión y atribución. El perfil MXC, los permisos
y la configuración local efectiva conservan el comportamiento de A1.

En Qt nativo de Windows, a 125 % y 700 × 815 píxeles lógicos, el área
de conversación pasó de 89 a 569 px en espera y a 333 px con la
revisión abierta. Al contraerla tras un turno quedaron 536 px. El
borrador pasó de 95 a 70 px en Codex Agent. Se comprobó también el
tema oscuro con un panel estrecho de 499 px lógicos a 150 %. La
comparación usa Workbench real y el mismo proyecto sintético con
Codex CLI 0.167.1 y un proveedor determinista en loopback. La
edición del ejemplo queda en solo revisión por la atribución
disponible. La prueba nativa separada sí verificó Undo sobre
ediciones corroboradas, además de diff, sincronización e interrupción.

La evidencia operativa está en `notes/agent-runs/2026-11-23` del
worktree. Las capturas nativas completas y el script de comparación
están en su carpeta `ux-a`. En `om_env`, con
`P = conda run --no-capture-output -n om_env python tools/agent`:

| Evidencia | Comando y resultado |
| --- | --- |
| Capturas nativas antes y después | `P/run_monitored.py --label <etiqueta> --review-after 60 --hard-timeout 100 -- python notes/agent-runs/2026-11-23/ux-a/capture.py <before\|after\|after-narrow> <light\|dark> <ancho>`. Salida 0 en `ux_a_before_light_131910.log`, `ux_a_before_dark_131920.log`, `ux_a_final_light_144725.log`, `ux_a_final_dark_144736.log` y `ux_a_final_narrow_144744.log`. El antes reprodujo una excepción al entrar en el índice del agente, corregida en UX-A. |
| App-server real, Qt nativo y loopback | `P/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_native.py` con `PYXCYBSIM_A1_CODEX_EXE` apuntando al binario fijado. 1 prueba, salida 0, `pytest_sandbox_tests_gui_test_workbench_codex_native.py_144725.log`. |
| Teclado y cambio de modo en Qt nativo | `P/run_tests.py --scope sandbox --paths tests/gui/test_workbench_workspace_agent.py`, con `PYXCYBSIM_A1_NATIVE_GUI=1`, `QT_SCALE_FACTOR=1.5` y `PYTEST_ADDOPTS=-k test_agent_mode_preserves_assistant_controls_and_exposes_tool_denial`. 1 prueba, salida 0, `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_144937.log`. Incluye Tab, Ctrl+Enter, visibilidad de denegaciones y conservación del borrador. |
| Suite focal | `P/run_tests.py --scope sandbox --paths tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_a1_source_authoring.py tests/gui/test_workbench_llm_context_preview.py tests/gui/test_workbench_llm_generation_consent.py`. 35 pruebas, salida 0, `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_tests_gui_test_workbench_a1_source_authoring.py_tes_145216.log`. |
| Regresión de agente y Assistant | `P/run_tests.py --scope sandbox --maxfail 0 --paths …`, 234 pruebas aprobadas y 5 fallos del render de fórmulas, salida 1. El comando completo consta en `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_tests_gui_test_workbench_a1_source_authoring.py_tes_144737.log`. |
| Control del render de fórmulas | `P/run_tests.py --scope sandbox --maxfail 0 --paths tests/gui/test_workbench_llm_chat.py` desde la fuente base limpia `036181e`. Reprodujo los mismos cinco fallos, con 32 pruebas aprobadas y salida 1. Se conserva `ux-a/baseline-036181e-chat.log` y la primera reproducción aislada `ux-a/baseline-036181e-math.log`. El renderizador devolvió `math_renderer_unavailable` y mostró LaTeX en texto. El editable de `om_env` quedó de nuevo vinculado al worktree de UX-A. |
| Ciclo documental | `P/run_monitored.py --label ux_a_notes_lifecycle --review-after 60 --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py`, salida 0 en `ux_a_notes_lifecycle_144905.log`. |

Las fases de autenticación productiva mantienen sus puertas
independientes. La validación de UX-A usó datos sintéticos y no abrió
sesiones autenticadas ni transmitió datos a un proveedor remoto.

## Roadmap execution handoff

Ejecutor [action-execute-roadmap-phases](../../.github/prompts/action-execute-roadmap-phases.prompt.md).
Modo por defecto `stop_after_each_phase`. El prompt de planificación
no habilita implementación. La continuación automática requiere
invocar el ejecutor con `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`
y respetar las autorizaciones y puertas de cada fase.

### Próximo prompt ejecutable — Fase 1

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Autorizo la Fase 1 de Codex Authenticated Product Integration, solo
para diseño, inspección estática y validación documental. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y
doc/design/codex_authenticated_product_integration_roadmap.md.
Trabaja desde la rama local codex/authenticated-product-integration y
verifica la base A1 aceptada. Usa como contexto de solo lectura los
archivos enumerados en la Fase 1 y los registros R3–R6.

Coteja la documentación oficial vigente de autenticación y los
requisitos de cuenta y aplicación con el runtime y protocolo verificados.
Registra en ese roadmap, único archivo editable, la ruta candidata,
la matriz de identidades y accesos de app-server, MXC, host y proveedor,
el consentimiento de transmisión y el plan de verificación con
canarios sintéticos. Define almacenamiento y revocación de sesiones,
descubrimiento de modelos y razonamiento sin fijar un único modelo,
y las condiciones para autorizar el uso con proyectos privados.
Somete el diseño a revisión independiente y registra la próxima puerta.

Ejecuta conda run --no-capture-output -n om_env python
tools/agent/check_notes_lifecycle.py y git diff --check.
Entrega rutas, comandos, códigos de salida, decisiones pendientes y
el prompt de la fase siguiente. Detente antes de login, inferencia,
transmisión de datos de proyecto, cambios funcionales o publicación.
```
