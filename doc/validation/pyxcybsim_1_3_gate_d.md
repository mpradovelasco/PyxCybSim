# PyxCybSim 1.3.0 · Puerta D · Regresión funcional y científica integrada

**Puerta D — AUTHOR APPROVED · 1 de diciembre de 2026.**
Tras aceptar D-FIX-01 sobre `6d56db95414571b9cd446523add21b45596afac2`,
el autor cerró el bloqueante de retención de Monitor y aprobó la regresión
funcional y científica dentro de los contratos y modalidades acreditados.
Se conservan el dictamen BLOCKED original, sus reproducciones, las
evidencias científicas, la revisión independiente y los recibos. La
sensibilidad de OpenModelica a rutas profundas y la calificación pendiente
del carril paralelo siguen documentadas.

**Dictamen técnico original · BLOCKED / AUTHOR ACCEPTED · 1 de diciembre de 2026.**

Monitor pierde el resultado válido que mantiene en memoria cuando un Run
posterior falla. En Qt Windows nativa, una ejecución LTI dejó cinco
artefactos disponibles. Al ejecutar una segunda fuente con un error de
parseo, Monitor sustituyó ese resultado por el fallido y dejó cero
artefactos accesibles. Se incumple un oráculo obligatorio de D.

## Admisión y alcance

- Rama `codex/authenticated-product-integration`, worktree
  `notes/worktrees/a1-supervised-linear`, inicialmente limpio.
- HEAD de todas las ejecuciones de producto
  `1c795300278f0a3d17ba6d43d33e163d08d13ada`.
- Fuente efectiva 1.2.0 y objetivo 1.3.0. Python 3.12.16 en `om_env`,
  PySide6 6.11.3. Core y Workbench se importaron desde este worktree
  con el intérprete aislado. Codex oficial 0.167.1 y sus cinco auxiliares
  coincidieron con las seis huellas congeladas.
- Fuentes de autoridad leídas. AGENTS, Copilot, ejecutor de roadmap,
  guía operativa, roadmap de integración, ADR de backends, informes
  UX integrada, B1, O-I4 y C2.3, más los tests, servicios Workbench,
  artefactos P1-C y runners externos citados en esta matriz.
- UX, B1–B3, O-I1–O-I4 y C2.3 son antecedentes aceptados. Los
  resultados de esta matriz proceden de ejecuciones nuevas sobre la
  fuente de D. C2.3 conserva su alcance histórico en D2-L RC2.
  Cero logins reales, OAuth, inferencia remota, turnos autenticados
  y resets. Calificación instalada y transición D1/D2 corresponden a F.

## Matriz de cobertura

Los logs abreviados se encuentran bajo
`notes/agent-runs/2026-12-01/gate-d/`. Cada recibo del wrapper
conserva el comando hijo expandido y su log canónico. Los recuentos se
dan por lote, pues varios recorridos comparten pruebas.

| ID, contrato y baseline | Prueba, entorno y oráculo | Resultado nuevo, código y recibo |
| --- | --- | --- |
| D.0 · Admisión · C2.3 y C1 | Identidad Git, versión, `env_check.py`, orígenes aislados, seis binarios de Codex y huellas P1-C | **PASS** 0. `env-check.log`, `imports.log`, `codex-identities.log`, `p1c-parity.json`. La primera sonda de import devolvió 1 al usar el nombre corto en lugar de la entrada de `pyproject.toml`. |
| D.1 · Proyecto, Help, About, persistencia y Qt · UX, B2, B3 | Suite focal Qt offscreen. Pasada Qt Windows nativa en oscuro a DPR efectivo 1,0, a 1024 y 1320 píxeles lógicos cuando aplica. Contexto externo, navegación de ayuda, recursos, About frente al `pyproject` de un proyecto externo con versión 9.9.9, foco y restauración | **PASS** 0. `01-focal.log`: 224 aprobadas y 7 deseleccionadas, incluye D.2 y parte de D.3. `02-qt-native.log`: 55 aprobadas. Sin recurrencia COM registrada ni efecto funcional observado. |
| D.2 · Source, Review y Undo · B1 | `test_source_persistence.py`, Source editor/layout y suites A1 workspace en NTFS fijo local. Guardados, conflicto concurrente, recuperación, buffer, UTF-8 inválido, BOM/finales admitidos y protecciones. Diff real, atribución, denegación y conflicto de Undo | **PASS** 0 en `01-focal.log` y `02-qt-native.log`. Se conservan el alcance y las limitaciones de B1 sobre recuperación, renombres, durabilidad y sistemas de archivos. |
| D.3 · Codex opcional y SIWC · O-I y C2.3 | Workbench local sin runtime elegido y binario oficial con proveedor en loopback. Ejecución general, Python/Git, aprobaciones, denegaciones, diff, cancelación, continuidad, reintentos, estado y uso por ventanas. SIWC por su transporte y fixtures propios, más límites Windows | **PASS** 0. `03-agent-native.log`: 12 aprobadas, incluye D.4a/D.5. `04c-agent-services.log`: 109. `05-siwc-native.log`: 42. El código de comando, el terminal del turno y el proceso anfitrión tienen contratos separados. |
| D.4a · Herramientas, Worker y render · O-I4 | Seis operaciones reales con Codex y proveedor sintético local. Validación y diagnósticos, rutas/revisiones inadmisibles, política untrusted, resultado y procedencia, cancelación durante trabajo y conservación del resultado previo al interrumpir. Qt y Worker con pruebas de mensajería, render MathJax y límites nativos | **PASS**. `03-agent-native.log` 0. `04-worker-render.log` 124 con 100 de 105 pruebas de render aprobadas antes del watchdog y evidencia por nodo de Worker, resultados y LLM. `04d-render-remainder.log` 0, cinco aprobadas y 100 deseleccionadas ya cubiertas. |
| D.4b · Monitor tras cancelación previa o error · oráculo obligatorio de D | `test_monitor_retention_gate.py`, Qt Windows. Rechazar un turno ya cancelado antes de ejecutar el Worker. Ejecutar un experimento LTI válido, ejecutar una segunda fuente inválida y exigir que Monitor conserve el resultado válido y sus artefactos | **FAIL** 1. `11b-monitor-retention-isolated.log`: una aprobada y una fallida, con QSettings estable. Antes 5 artefactos, después 0. Se registró el diagnóstico del segundo Run. La pérdida de acceso al resultado anterior bloquea D. |
| D.5 · DSL, ejecución y ciencia · P1-C y O-I4 | Core focal para `.modelspec` y `.experimentspec`, inputs, motores y métricas. Recorrido nativo de integración LTI/TMDD con Monitor. Verificación binaria independiente de las cinco exportaciones | **PASS** 0. `06-declarative-science.log`: 1.707 aprobadas y 6 deseleccionadas por alcance. `03-agent-native.log`, `p1c-parity.json` y `p1c-export/`. |
| D.6 · Notebook · UX integrada | Navegación, presentación, sesión, guardado y captura/exportación. Sonda con Jupyter real: abrir y reabrir sin arrancar, ejecutar explícitamente, conservar estado, interrumpir por evento de salida, reiniciar, limpiar y guardar outputs, preservar metadatos ajenos y cerrar el kernel | **PASS** 0. `02-qt-native.log`; `07-notebook-lifecycle.log`, una aprobada. El kernel de prueba local emitió el aviso estándar de transporte TCP sin cifrado. |
| D.7a · Fake-first y preflight · capa externa | Suites de DSL externo, runners OpenModelica y FMU, contratos de error y resultados incompletos, Outcome, mapeo, dataset y exportación. Dos tutoriales deterministas y preflight de ambos runtimes | **PASS** 0. `08-external-fake.log`: 177 aprobadas. `09-fake-first-tutorials.log`: 2 aprobados. `external-preflight.log`: OpenModelica v1.28.0-dev.955+g291c3dac50.cmake, OMPython importable, FMPy 0.3.20. |
| D.7b · OpenModelica real e integrado · W7 y demo directo | Wrapper versionado `CombiTimeTableSmoke.TableSignal`, tabla `u_in`, 25 muestras de 0 a 24 s, entrada mg/h. Contraste con fórmula y proyección ConstantSegments. Outcome, dataset, exportación y recarga. MAT y diagnóstico verificables. Runner directo secuencial con dos tablas y salidas distintas | **PASS** 0 en `10c-openmodelica-integrated.log` (1 aprobada, FMU deseleccionada y ya cubierta) y `10d-openmodelica-direct.log` (`RESULT=PASSED`). Sensibilidad a rutas profundas y carril paralelo registrados debajo. |
| D.7c · FMU real e integrado · Ryu2022 | `.experimentspec` de Ryu2022 más runner directo del mismo binario y solicitud. FMI 2.0 Model Exchange, 0 a 720 s, variable `Arterial.m[lvchems.ALFNIL]`, alias `arterial_alfnil_mass`, kg. Coincidencia exacta de tiempo y valores, Outcome, dataset, exportación y recarga | **PASS** del nodo FMU en `10-external-real.log`, wrapper mixto 1 por los otros dos nodos OpenModelica. Ocho filas reales, cuatro programadas y cuatro muestras de evento tempranas, con repeticiones de tiempo. Cero diagnósticos. |

## Resultado científico y recibos

Los cuatro casos IV/DEPOT × 30/100 mg reprodujeron la referencia P1-C
`notes/agent-runs/2026-11-25/p1c-D1-v4-fc89074b/evidence/case-I-export/`.
`p1c-parity.json` contiene las rutas completas, huellas por separado y
código 0 de `fc.exe /B` para cada archivo homónimo de `p1c-export/`.

| CSV | Filas | SHA-256 de referencia y resultado |
| --- | ---: | --- |
| `dataset__observations__data.csv` | 56 | `77038cf55ac9ae9795a25ad5d69c1d5a01e6e567ac0841fd32fa7cf7a147f7b8` |
| `dataset__doses__dose_events.csv` | 4 | `e5f73344db5305971c2812b2e7a5eadcbd5c31fbb4bc3e8454110c4185fbbfa5` |
| `metric__auc_cp__data.csv` | 4 | `1d2298fbfae6b3bc22a9254edfc03237b1274a866947203ff5c1167c099d2024` |
| `metric__cmax_cp__data.csv` | 4 | `79a8ddeeb0c61b0ac5fa67b38fb33f6dce2725d0ec9f3b7ecf7ffa48f751d31b` |
| `metric__tmax_cp__data.csv` | 4 | `bf65259aeeaf13dd768a9672bf02af90c5a336795f4c70174292a3346879bbc5` |

`DynamicNonlinearBaseline` usó `simple_tmdd_hybrid` y produjo un caso
con `auc_ac` y `cmax_ac`. El oráculo comprobó el archivo fuente que conserva Monitor y la igualdad de los
bytes de las fuentes científicas. El recorrido TMDD de Codex/Monitor cubre ese caso.
La suite de Core incluye otros escenarios de `simple_tmdd_hybrid`.

- **OpenModelica · FAKE PASS / REAL PASS / INTEGRATED PASS.**
  SHA-256 de la fuente W7
  `f40e8b0eca2321193057b7ed3f048fb065df8c47a439a139b2f0da5576f731b1`,
  del paquete `440f997040c2435899a6a4671e61d6b85843e87a39139c656701e39ede4fdb04`
  y del MAT `024e0510a46466068a4852597c254c8c918b944ed12f18cfa7fd3d040b2b7394`.
  La malla y los valores del runtime coincidieron con el oráculo W7.
  El error máximo contra la tabla proyectada fue 0. La comparación
  independiente de la fórmula de entrada produjo un error del orden de
  la precisión de coma flotante. La unidad de salida `y` no se declara
  en ese spec y se conservó como ausente. El runner directo secuencial
  terminó con tres puntos por tabla y finales 0,5 y 1.
- **FMU · FAKE PASS / REAL PASS / INTEGRATED PASS.**
  SHA-256 del spec `8c1a5b7d184c258d7ebe31fcfc42cbbab8b6038369585081633e27264d54f55f`
  y del binario `44e71e5728609e74be1f9df502d6ea4feab44e375496abddaafa2c11dd3a5a78`.
  Se acreditó paridad declarativa con el runner directo del mismo FMU.
  El oráculo de Ryu2022 cubre integración, malla, eventos y mapeo
  para ese artefacto. El exportador genérico recibió el dataset de cada
  resultado real y acreditó su recarga, columnas, valores, unidades,
  metadatos y manifiesto. El spec Ryu2022 carece de `EXTERNAL_EXPORTS`.

Los recibos, tablas, MAT y manifiestos seleccionados se conservaron en
`om-w7-receipt/`, `om-direct-receipt/` y `fmu-ryu-receipt/`.
`external-receipts.sha256` fija sus 16 huellas.

## Fallos, alcance e intervención siguiente

1. **Bloqueante · Monitor pierde el último resultado válido.** En Qt
   Windows nativa, abrir `first.experimentspec` con los bytes del fixture
   LTI existente, pulsar Run y conservar el resultado sin exportarlo.
   Abrir `second.experimentspec` con una declaración inválida y pulsar
   Run. Experiment informa `failed` de tipo `parse`. Monitor sustituye
   el resultado válido por el nuevo resultado fallido y actualiza sus
   tablas y exportación. Recibo
   `MONITOR_GATE before=5 after=0 previous_ok=True current_ok=False retained=False`.
   La repetición `11b-monitor-retention-isolated.log` dio el mismo
   resultado con el proveedor INI privado y `QT_SETTINGS_GUARD=UNCHANGED`.
   `experiment_workspace._show_execution_result` actualiza Monitor
   en ambos estados, y `monitor_workspace.populate_monitor_with_execution_result`
   reemplaza `_last_execution_result` y limpia las vistas. La entrega de
   resultados del Worker y los publicadores de Codex y SIWC usan esa
   misma función. La reproducción nueva acredita Run local. Las otras
   rutas quedan identificadas por código para la regresión posterior.
   El alcance propuesto para corrección es la publicación de resultados
   en Workbench. Conservar en Monitor el resultado válido, sus tablas y
   exportabilidad ante un fallo o parcial, y conservar el diagnóstico
   de la operación nueva en Experiment y su terminal. Probar éxito,
   fallo posterior de parseo y de Worker, resultado parcial, cancelación
   y reemplazo por el siguiente éxito en el mismo contexto.
2. **Relevante, con cobertura secuencial disponible · rutas profundas de
   OpenModelica.** El intento inicial dio error de extracción de `y`.
   El scratch de W7 llegó a 269 caracteres para la tabla. El control
   directo OMC/OMPython, con el mismo paquete y los mismos bytes de
   entrada, produjo MAT y `y(0)=10` con rutas de tabla/MAT de 110/103
   caracteres. Con 301/294 respondió `Failed to build model` y no
   produjo MAT. Esto evidencia sensibilidad en el runtime Windows
   utilizado. No fija un umbral general. Se conservan los resultados
   integrados y directos secuenciales con rutas cortas y se traslada
   la comprobación de rutas instaladas representativas a F.
3. **Cobertura secundaria · OpenModelica paralelo.** La variante
   adicional aislada por procesos falló primero al resolver el
   archivo de resultados y luego, con raíz corta, registró `cc1.exe:
   out of memory` durante la compilación. Queda sin PASS separado.
   Ambos fallos están en `10-external-real.log` y
   `10b-openmodelica-short-path.log`. El runner secuencial y el flujo
   declarativo real completaron la matriz representativa exigida.
4. **Instrumentación ·** El grupo Worker/render agotó el plazo 225 s
   mientras progresaba. Se conservaron los PASS por nodo. El primer
   selector focal devolvió 2 por el separador absorbido por `conda
   run`. El selector de entorno `PYTEST_ADDOPTS` cerró los cinco
   pendientes y el lote separado de servicios obtuvo 109 PASSED.
   En exportación W7, el primer comparador clasificó `None` y
   `NaN` como distintos al volver a leer celdas vacías. La corrección
   del arnés verifica las posiciones nulas y compara los otros valores.
   Los criterios científicos, la baseline y las fuentes de producto
   permanecen en la revisión de admisión.

## Reproducción y cierre

Se usó el prefijo `conda run --no-capture-output -n om_env python`.
`run-native.ps1`, `run-science.ps1` y `science-suite-paths.txt` en los
recibos fijan las listas de rutas, selección y tiempos. Cada `NN-*.log`
cita el comando hijo exacto, su código y el log canónico. El lote
`09-fake-first-tutorials.log` registra `run_external_tutorials.py --mode
fake-first --preflight never --json-to-stdout` y sus hijos. El preflight
previo se ejecutó como `tools/agent/preflight_runtime.py modelica fmu`.

El oráculo bloqueante se reproduce con
`tools/agent/run_tests.py --scope sandbox --paths notes/agent-runs/2026-12-01/gate-d/test_monitor_retention_gate.py --timeout 100 --maxfail 2`,
con `QT_QPA_PLATFORM=windows`. La ruta de auditoría de profundidad
está en `10e-om-depth-control.log` y `om-depth-probe.json`. Las
ejecuciones directas y las sondas usaron wrappers canónicos monitorizados.

El inventario de cierre quedó a cero para los procesos de D. La primera
consulta incluyó un pytest residual iniciado el 26 de noviembre, fuera
del alcance de esta campaña. El recibo conserva su exclusión por fecha
de creación. Las operaciones de cierre quedan registradas en
`process-cleanup.json`, `notes-lifecycle.log` y `git-closeout.log`.
La proyección de prompts instalados quedó fuera de esta validación de
fuentes, que conserva los prompts de admisión. La matriz registra los casos efectivamente deseleccionados
y la calificación pendiente del carril paralelo.

El primer oráculo de Monitor usó un proveedor de layout insuficientemente
aislado y cambió 25 entradas de QSettings y creó cuatro subclaves de
splitters en las vistas observadas. Se conservó su recibo 11. La
repetición 11b utilizó el proveedor INI privado canónico. La restitución
verificó el delta y la ausencia de cambios posteriores, recuperó los
valores anteriores y retiró las subclaves de prueba una vez vacías. Se
verificaron los valores y la estructura originales en ambas vistas.
`settings-restore-final.log` devolvió 0.

**Revisión independiente realizada · dictamen BLOCKED confirmado.**
Se cotejaron los cinco CSV P1-C, las 16 huellas externas, las muestras y
oráculos de OpenModelica y FMU y los dos recibos de Monitor. El revisor
confirmó que el resultado anterior pierde acceso desde Monitor y Export,
y que el caso reproducido corresponde al botón Run. El autor aceptó
este dictamen en `704704454703c3ba0ac1f8972332eda28d08760b` y autorizó D-FIX-01.

## D-FIX-01 · Retención de resultados válidos en Monitor

**D-FIX-01 — TECHNICAL PASS / AUTHOR APPROVED · 1 de diciembre de 2026.**
El autor aceptó el parche, las pruebas focales y la revisión independiente
de `6d56db95414571b9cd446523add21b45596afac2`.

### Causa y corrección

La admisión partió de `704704454703c3ba0ac1f8972332eda28d08760b`, rama
`codex/authenticated-product-integration`, worktree limpio, `om_env` e
imports de Core y Workbench verificados desde ese worktree. El oráculo
original reprodujo cinco artefactos antes del fallo y cero después,
con código 1 y QSettings estable. Se registró el diseño en
`notes/agent-runs/2026-12-01/d-fix-01/design-before-edit.md` antes de editar.

El servicio local y Scientific Worker producen el mismo DTO de ejecución.
Run, Codex y el publicador SIWC envían el resultado a Experiment, que
registra el último intento. Monitor era quien reemplazaba el resultado
retenido, el plan y las tablas para cualquier estado. Export tomaba el
resultado de esa misma instancia de Monitor.

- `widgets/monitor_workspace.py` conserva la vista y los artefactos
  hasta recibir un éxito con resultado materializado y resumen. Overview
  identifica la fuente del resultado visible y Export toma esa misma
  fuente de datos, incluso si hay capturas anteriores de notebook en
  sesión. El resultado previo permanece accesible tras un fallo aunque
  Experiment muestre el nuevo diagnóstico.
- `services/experiment_execution_service.py` detecta el `FailedCase`
  que puede devolver el runner de Core entre otros casos válidos. El
  adaptador devuelve el estado existente `FAILED/EXECUTION`, el recuento
  de casos fallidos y un diagnóstico acotado del primero. El protocolo
  existente del Worker transporta el fallo sin materialización. La
  ejecución de métricas sin casos simulados conserva su ruta de éxito.
- `widgets/experiment_workspace.py` comunica la cancelación del Run
  aislado en Execution. Se aplican los filtros existentes de cancelación,
  entrega obsoleta y pertenencia al proyecto y al turno. El cambio de
  proyecto crea otro Monitor. La restauración de la sesión vuelve a
  abrir el contexto; los resultados en memoria exigen un Run en la sesión.

### Matriz focal

Los recibos están bajo `notes/agent-runs/2026-12-01/d-fix-01/`. Los
wrappers guardan el comando hijo, su código de salida y la ruta completa
del log canónico. Los scripts `run-regressions.ps1` y
`run-final-regressions.ps1` fijan los comandos, rutas, selectores y entorno.

| Oráculo | Modalidad y prueba | Resultado y recibo |
| --- | --- | --- |
| Antes y después en el fixture de D | Qt Windows, oráculo histórico ejecutado desde su ruta original. Se preservó el archivo y sus recibos | Antes **FAIL** 1, una aprobada y una fallida, `5 → 0`, `baseline.log`. Después **PASS** 0, dos aprobadas, `5 → 5`, `historical-oracle-after.log`. |
| Monitor y Export | Prueba permanente A → fallos de parseo y binding → exportación real de A → éxito C. Fallo inicial con Monitor vacío, captura de notebook previa, 56 observaciones con unidades, estado, detalle en Execution, cambio de proyecto y reapertura | **PASS** 0 en `native-focal-final.log`. Se conservan las pestañas seleccionadas y se generan los cinco CSV de A. La captura de notebook queda exportable mientras es la vista activa. C reemplaza A. |
| Worker, parcial y entregas | Worker determinista sobre resultados reales de un fixture LTI: excepción, cancelación en vuelo, resultado listo antes de cancelar y entrega obsoleta tras cambiar la fuente. En el recorrido parcial se inyecta un `FailedCase` en la salida de Core de dos casos y se ejecutan el adaptador y el wire real | **PASS** 0 en `native-focal-final.log`. Seis pruebas de Monitor, Worker y adaptador, más la prueba del publicador SIWC. Total 7 aprobadas y 28 deseleccionadas por selección focal. |
| Rutas Codex y SIWC | Codex oficial 0.167.1 con proveedor de loopback y Scientific Worker real. Éxito más fallo de binding con diagnóstico y SHA de fuente. SIWC probado en su publicador con cola y consentimiento sintéticos, incluido rechazo de entrega obsoleta, y por los recorridos SIWC sintéticos de la suite nativa | **PASS** 0 en `native-codex-siwc.log`, 12 aprobadas. Publicación SIWC en `native-focal-final.log`, mismo resultado válido y Export operativo tras fallo. |
| Regresión de presentación y contratos | Suites Qt offscreen de Monitor, ejecución, Worker, resultados científicos, exportación, workspace agent, layout de Workbench y ciclo de Source | **PASS** 0, 68 aprobadas en `workbench-regression-final.log`. Los logros de Review y Undo se acreditan por sus pruebas existentes de workspace agent. |
| Higiene | QSettings privado, Ruff sobre ocho archivos Python, ciclo documental y comprobaciones Git | **PASS**. QSettings estable en todas las pasadas. Cero diagnósticos nuevos de Ruff en `ruff-final.log`. `notes-lifecycle.log` y `git-closeout.log`. |

Se usó `conda run --no-capture-output -n om_env python` para
`tools/agent/env_check.py`, las pruebas `tools/agent/run_tests.py --scope
sandbox --paths`, el monitor de ejecución y `check_notes_lifecycle.py`.
Ruff se cotejó con `tools/agent/check_changed_ruff.py --base
704704454703c3ba0ac1f8972332eda28d08760b <archivos Python del delta>`
en el entorno Conda base, donde ya estaba disponible. Las pasadas
instrumentales fallidas se conservaron. Se ajustaron la selección del
dataset frente a la tabla de dosis, las unidades renderizadas por Pint,
la carga bajo demanda del panel Assistant y la lectura del detalle del
intento en Execution. Las suites finales registraron cero pruebas
omitidas. Los 28 casos deseleccionados en el focal obedecen al selector.

### Continuidad de D

El delta de producto se limita a tres archivos de Workbench y las
regresiones permanentes a cinco archivos de `tests/gui/`. El carril
Codex volvió a exportar los cuatro casos LTI. `parity.json` registra
las cinco comparaciones binarias y sus SHA-256 contra P1-C, todas con
código 0. La misma pasada ejecutó TMDD con `auc_ac` y `cmax_ac`.
Las regresiones focales acreditan la publicación y la exportación
sobre la fuente corregida. Los recibos de D de OpenModelica, FMU y
Jupyter conservan su identidad y validez en sus alcances acreditados.
Las ejecuciones externas reales corresponden al HEAD original de D.
Siguen documentadas la sensibilidad de OpenModelica a rutas temporales
profundas en Windows y la calificación pendiente del modo paralelo.

**Revisión independiente favorable.** Se cotejaron el parche, los
oráculos y los recibos finales, incluido el cambio original
`5 → 0`, la repetición `5 → 5`, los cinco CSV y el límite de la
prueba SIWC sintética. Se recomienda aceptar el desbloqueo técnico de D.
La versión efectiva sigue siendo 1.2.0 y el objetivo 1.3.0.
La autorización de la Puerta E queda pendiente.
