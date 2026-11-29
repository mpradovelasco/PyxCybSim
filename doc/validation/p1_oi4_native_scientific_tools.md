# P1 O-I4 · Capacidades científicas adicionales de Codex

**DONE · AUTHOR APPROVED — 29-11-2026.** El autor aceptó el PASS
técnico offline del cierre `7762fa8`. La calificación positiva del
render matemático quedó abierta y recibió autorización focal separada.
[Registro de la incidencia de render](p1_math_development_recovery.md).

## Alcance y arquitectura

El autor aceptó P1 O-I3 sobre `e356dcd` y autorizó O-I4 el
29-11-2026. La decisión consta en `cc98e78`. Se verificaron la
ascendencia de D1, D2-A y O-I1 a O-I3, los orígenes de `om_env` y las
huellas de los candidatos aceptados. La calificación de O-I4 usa
Workbench desde el worktree en Windows con el binario oficial 0.167.1
y un proveedor Responses sintético en loopback IPv4.

El launcher activa las herramientas mediante `--codex-science` junto
con `--codex-offline`. El adaptador registra el espacio
`pyxcybsim_science` en `thread/start.dynamicTools` después de declarar
`experimentalApi`. El app-server entrega cada invocación en
`item/tool/call`. Workbench correlaciona hilo, turno y llamada y
devuelve `DynamicToolCallResponse` con `success` y un ítem
`inputText` JSON. Las operaciones son complementarias a los recursos
nativos del runtime. Los hilos conservados con y sin registro se
identifican mediante ámbitos diferentes. El runtime restaura su
registro por hilo y `thread/resume` sigue su esquema existente.
[Protocolo fijado de hilo](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/app-server-protocol/src/protocol/v2/thread.rs)
· [Pruebas oficiales de herramientas dinámicas](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/app-server/tests/suite/v2/dynamic_tools.rs)

Ejemplo para un fixture local en el puerto 8765.

```powershell
pyxcybsim-workbench --codex-offline --codex-science --project-root 'C:/proyectos/mi-proyecto' --codex-local-port 8765
```

| Operación | Entrada | Efecto y respuesta |
| --- | --- | --- |
| `discover` | `directory` y cursor `after` opcionales | Enumera archivos declarativos y subdirectorios inmediatos del proyecto. Devuelve una página y su siguiente cursor. |
| `inspect` | `path` | Parsea la declaración y devuelve resumen y SHA-256 del archivo guardado, con diagnósticos si falla el análisis. |
| `validate` | `path` | Ejecuta validación estática de `.modelspec` o `.experimentspec` y devuelve diagnósticos por etapa. |
| `bind_lower` | `path`, `sha256` opcional | El Worker valida, vincula y baja una especificación de experimento nativo. Devuelve diagnósticos. |
| `run` | `path`, `sha256` opcional | El Worker ejecuta el experimento nativo y entrega el resultado a Monitor. Devuelve estado, origen del modelo, backend, número de casos, artefactos y `result_id`. |
| `results` | `result_id`, `category`, `name`, `table`, `offset`, `limit` | Consulta los metadatos de la última ejecución exitosa de la sesión o una página de una tabla de dataset, métrica o resumen. Solo se exige `result_id`. |

Las rutas son relativas al proyecto. El servicio comprueba el grant,
fija los directorios y valida revisiones antes de leer. Bind/Lower y
Run vuelven a comprobar la huella y correlacionan la respuesta del
Worker con la solicitud. El proceso usa el mismo Scientific Worker,
servicio de ejecución y wire que Workbench, con Python aislado
`-I -B`. El binario verificado de Codex aplica MXC mediante su
subcomando local `sandbox` con el perfil elegido, desde un Job
cancelable y un entorno separado del proveedor. Con política
`untrusted` se registran únicamente las tres operaciones estáticas.
El RPC dinámico carece de la aprobación nativa de comandos que exige
esa política. Las herramientas generales conservan su aprobación
nativa y el usuario conserva las acciones científicas de Workbench.
Codex 0.167.1 rechaza `untrusted` en TOML y lo admite en v2.
Workbench verifica el valor de arranque por separado y exige
que el app-server acredite `untrusted` en el hilo antes de despachar.

El Worker procesa una operación a la vez. La cola y las páginas
acotan memoria y mantienen libre el controlador de transporte.
Se cancela el trabajo pendiente al interrumpir el turno o cerrar
la sesión. Qt verifica vigencia de la respuesta, hilo, turno y
contexto antes de mostrar diagnósticos o resultados. Monitor recibe
el resultado materializado y sus datasets, métricas y procedencia.
Su exportador conserva el contrato CSV. La interfaz del agente
proyecta páginas JSON con los tipos del wire, incluidas las marcas
de valores ausentes o no finitos cuando corresponda.

Este incremento conserva las fuentes declarativas, los módulos
generados y los contratos de unidades, dosis, tiempo, solver,
datasets y métricas. Modelica, FMU y R/PKNCA mantienen sus propios
flujos y dependencias. La negativa de FMU en el trayecto nativo es
un control de frontera. Ninguno de esos runtimes externos se
calificó aquí. OAuth e inferencia remota registraron consumo cero.

## Evidencia científica y funcional

La sesión sintética mixta recorrió descubrimiento, inspección,
validación, Bind/Lower, Run y consulta paginada de una métrica.
Compartió hilo y turno con shell, Python, Git, unittest y un parche
nativo de dos archivos. Diff y la atribución para Undo se
comprobaron desde Workbench. En un turno separado el mismo hilo
ejecutó el caso no lineal `DynamicNonlinearBaseline` con
`simple_tmdd_hybrid`, un caso y dos métricas. Se verificaron la
procedencia de los módulos y los bytes de los archivos científicos.

Los negativos cubrieron parse inválido, modelo ausente, ruta fuera
del proyecto, revisión obsoleta y FMU. Un modelo de fixture marcó
el inicio efectivo de su fábrica y esperó dentro del Worker.
Workbench interrumpió el turno, retiró el proceso y conservó
en Monitor el resultado anterior. El Worker no recibió la capacidad
del relay y el intento de escritura en un canario externo quedó
denegado. Una sesión sin registro conservó las herramientas generales.
El hilo `untrusted` anunció las tres operaciones estáticas, resolvió
una inspección y rechazó un Run solicitado fuera del registro.

Los cuatro casos IV/DEPOT × 30/100 mg reprodujeron estos cinco
archivos exportados desde Monitor. La comparación fue binaria
contra el original `p1c-D1-v4-fc89074b/evidence/case-I-export`,
conservado en el directorio de evidencias del 25-11-2026.

| CSV | Filas | SHA-256 |
| --- | ---: | --- |
| `dataset__observations__data.csv` | 56 | `77038cf55ac9ae9795a25ad5d69c1d5a01e6e567ac0841fd32fa7cf7a147f7b8` |
| `dataset__doses__dose_events.csv` | 4 | `e5f73344db5305971c2812b2e7a5eadcbd5c31fbb4bc3e8454110c4185fbbfa5` |
| `metric__auc_cp__data.csv` | 4 | `1d2298fbfae6b3bc22a9254edfc03237b1274a866947203ff5c1167c099d2024` |
| `metric__cmax_cp__data.csv` | 4 | `79a8ddeeb0c61b0ac5fa67b38fb33f6dce2725d0ec9f3b7ecf7ffa48f751d31b` |
| `metric__tmax_cp__data.csv` | 4 | `bf65259aeeaf13dd768a9672bf02af90c5a336795f4c70174292a3346879bbc5` |

## Comandos y recibos

Los logs, exportaciones y códigos de salida quedan en
`notes/agent-runs/2026-11-29/`. Las pruebas usaron el prefijo
`conda run --no-capture-output -n om_env python`. Las ejecuciones
nativas fijaron `PYXCYBSIM_A1_CODEX_EXE` al runtime 0.167.1 y el
control de paridad recibió `PYXCYBSIM_OI4_P1C_REFERENCE` con la ruta
del original. `PYXCYBSIM_OI4_RECEIPT` conservó los archivos exportados.

| Validación | Código, alcance y recibo |
| --- | --- |
| `tools/agent/env_check.py` bajo `run_monitored.py` | 0, `p1_oi4_env_173453.log`. |
| `run_tests.py`, protocolo, D1 y ciencia | 0, 612 aprobadas, 10 controles Windows separados, `pytest_sandbox_tests_test_codex_agent.py_tests_test_codex_jsonl_flow.py_tests_test_codex_d1_recovery.py_tests__175006.log`. |
| `run_tests.py`, frontera Windows con Codex 0.167.1 | 0, 10 aprobadas, `pytest_sandbox_tests_test_codex_windows_boundaries.py_175255.log`. |
| Ensayos iniciales de Workbench nativo | 0, `pytest_sandbox_tests_gui_test_workbench_codex_science.py_174533.log` y `pytest_sandbox_tests_gui_test_workbench_codex_science.py_tests_gui_test_workbench_codex_native.py_174808.log`. |
| Qt nativo con `PYXCYBSIM_OI1_LONG=1` | 0, 8 aprobadas, `pytest_sandbox_tests_gui_test_workbench_codex_science.py_tests_gui_test_workbench_codex_native.py_175005.log`. El turno general duró 219,17 s con 21 POST, 20 resultados y 44 ítems. |
| Qt nativo final con `untrusted` | 0, 8 aprobadas, `pytest_sandbox_tests_gui_test_workbench_codex_science.py_tests_gui_test_workbench_codex_native.py_175702.log`. Turno mixto de 15 POST. Exportación en `p1-oi4-export-175701/`. |
| Worker, Monitor, Workspace Agent, Assistant y A1 | 0, 136 aprobadas, `pytest_sandbox_tests_gui_test_workbench_scientific_worker.py_tests_gui_test_workbench_scientific_results.py_te_180000.log`. |
| `check_notes_lifecycle.py` bajo `run_monitored.py` | 0, `p1_oi4_lifecycle_180301.log`. |
| SHA-256 de los artefactos D1, D2-A y O-I3 | 0, las huellas de ZIP, instalador y fixture de actualización coinciden con los informes aceptados. |
| `git diff --check` | 0. |

El primer conjunto de regresión `*__174806.log` salió con 1
después de 137 aprobadas. La prueba de recuperación D1 construye
una sesión histórica sin invocar su inicializador. El nuevo camino
consultaba el atributo de registro antes de despachar. Se fijó el
valor predeterminado inactivo y se repitió el conjunto completo.
Se conservó el log fallido.

El ensayo Qt `*native.py_175507.log` salió con 1 en el
caso `untrusted`. El app-server cerró stdio antes del primer POST
de ese caso porque su configuración TOML rechaza la política.
Se conservó el log y se ajustó la compatibilidad del launcher
con la selección v2 de hilo.

La ampliación exploratoria de regresiones con el render matemático
salió con 1 tras 90 casos aprobados en `*results.py_te_175803.log`.
La sonda aislada del proceso nativo reprodujo el fallo en
`pytest_sandbox_tests_gui_test_assistant_scientific_rendering.py_180155.log`.
La instalación de MiniRacer 0.14.1 consta en
`p1_oi4_math_dependency_180002.log`, aunque el renderizador devolvió
`math_renderer_unavailable`. El diagnóstico ya aparece en el historial
de regresión y el código, bundle y suite de render son idénticos a
`e356dcd`. El render positivo queda sin acreditar en este entorno.
La repetición de las suites funcionales de Assistant y Workbench con
A1, sin el render matemático, cerró con 136 PASS.

Comandos de regresión con el prefijo de `om_env` indicado arriba.

```powershell
python tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_agent.py tests/test_codex_jsonl_flow.py tests/test_codex_d1_recovery.py tests/test_codex_responses_route.py tests/test_codex_protocol_conformance.py tests/test_codex_windows_boundaries.py tests/test_codex_installed_pilot.py tests/test_experiment_spec_nonlinear_hybrid.py tests/test_experiment_spec_metrics.py tests/test_experiment_spec_model_resolution.py tests/test_experiment_spec_execution.py --timeout 170
python tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_windows_boundaries.py --timeout 140
python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_science.py tests/gui/test_workbench_codex_native.py --timeout 410
python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_science.py tests/gui/test_workbench_codex_native.py --timeout 255
python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_scientific_worker.py tests/gui/test_workbench_scientific_results.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_llm_execution.py tests/gui/test_assistant_scientific_rendering.py tests/test_a1_codex_offline_transport.py --timeout 210
python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_assistant_scientific_rendering.py --timeout 65 -- -- -k native_worker_memory_limit_and_input_egress
python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_scientific_worker.py tests/gui/test_workbench_scientific_results.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_llm_execution.py tests/test_a1_codex_offline_transport.py --timeout 210
```

## Cambios y continuidad

La revisión independiente fue favorable para el trayecto sintético
desde el worktree. Cotejó los cinco CSV de la corrida final con
igualdad binaria, recuentos y SHA-256. Verificó los controles de
autoridad, cancelación, publicación tardía, configuración de hilo
y salida del Worker. Se conservaron los recibos fallidos y sus
controles corregidos.

Las capas afectadas son el protocolo app-server y la composición de
Workbench. Se revisaron la referencia v2 fijada, el ejecutor de fases,
el Worker, sus servicios de análisis y ejecución, Monitor, el wire,
las suites nativas y los informes D1, D2-A, P1-C y O-I1 a O-I3.
Se añadieron el registro `codex_scientific_tools.py` y el ensayo
`test_workbench_codex_science.py`. Se actualizaron `codex_agent.py`,
`app.py`, `codex_local_runtime.py`, `codex_windows_process.py`,
`scientific_worker.py`, `scientific_result_wire.py`,
`assistant_workspace_agent.py`, este informe y el roadmap.

La entrada científica se acreditó en Windows desde el worktree.
Los formatos instalados de O-I3 conservan su calificación anterior.
D2-R y D2-L requieren otras autorizaciones. El roadmap contiene
un prompt propuesto para D2-R sin despacho, sujeto a la elección
de ruta y alcance por el autor.
