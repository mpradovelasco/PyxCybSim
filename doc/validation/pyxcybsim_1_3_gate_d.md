# PyxCybSim 1.3.0 · Puerta D · Regresión funcional y científica integrada

**Dictamen técnico · BLOCKED · 1 de diciembre de 2026.**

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
y que el caso reproducido corresponde al botón Run. El expediente de
D queda pendiente de aceptación formal del autor.
