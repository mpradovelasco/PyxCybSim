# PyxCybSim 1.3.0 · Validación UX integrada de Workbench

**AUTHOR APPROVED · 30-11-2026.** El autor aceptó el PASS técnico
del cierre `0df29c0`, los cinco lotes y los recorridos integrados,
las 155 pruebas GUI, las 49 de servicios y las seis variantes Qt
Windows con 28 pruebas cada una. La aceptación incluye la revisión
independiente y las comprobaciones de teclado, foco, accesibilidad Qt
y Windows UI Automation. La salida hablada de Narrator/NVDA quedó
sin observar y se conserva como limitación no bloqueante. La evidencia
corresponde al producto `1cc3df03074283dea980218e397619e28d610cf9` en
`codex/authenticated-product-integration`. Worktree limpio al inicio.
El lote 5 quedó **AUTHOR APPROVED** en `6415239`, con sus 149 pruebas,
seis variantes Qt Windows, comparativas y revisión. Versión efectiva
**1.2.0**, objetivo **1.3.0**.

## Alcance y recorridos

Se cotejaron AGENTS, las instrucciones de Copilot y la guía operativa,
el ejecutor de fases, el diseño UX, el backlog, la secuencia de cierre
1.3.0 y los informes de los lotes 1–5. Los oráculos proceden de las
suites del backlog, de los servicios de generación, ejecución,
provenance y protección, y de dos recorridos de fixture en una misma
ventana cada uno. Se inspeccionaron `main_window.py`, los widgets de
Source, Model, Experiment, Monitor y Codex, la implementación de About,
los recursos de Help, `pyproject.toml`, `LICENSE`,
`THIRD_PARTY_NOTICES.md` y la composición portátil del paquete.

| Recorrido | Efectos comprobados |
| --- | --- |
| Proyecto y Source | Selección y apertura por teclado. Validación del archivo guardado y diagnóstico de fuente inválida. Save explícito. Ante cambios externos detectados o desaparición, el borrador sigue dirty y la escritura queda bloqueada. Protección de salida generada. |
| Layout y notebook | Tabs/MDI, enfoque, dock acoplado y flotante, índice plegable, foco y reapertura. Los cambios de layout, Help y tema conservan la misma vista/sesión, bytes, dirty state y kernel apagado en los cruces. Los kernels se prueban aparte con ejecución local explícita. |
| Model, Experiment y Monitor | En un proyecto temporal, se valida y genera un modelo de nombre único a partir de una declaración sintética. Run del experimento que lo referencia solo tras confirmar. Monitor recibe un dataset de ocho filas y procedencia `run_study`. Esc deja Monitor o la carpeta de exportación intactos. Export confirma el destino y escribe CSV a partir del mismo resultado, sin recalcularlo. |
| Assistant/Codex | El peer local por stdio conserva el turno al flotar el dock y pasar el notebook a MDI. Interrupt produce el terminal correspondiente, diff parcial y bloqueo mientras queda revisión. Undo devuelve los bytes y la conversación nueva cierra el peer. Pruebas separadas cubren catálogo y rutas, denegación de aprobaciones, uso actual/anterior, ámbito de cuenta, conexiones y conflictos de Undo. |
| Tools, Settings, Help y diálogos | Use Defaults prepara el formulario. Se visitaron y editaron Theme, Fonts y Layout y se verificó Cancel por Escape y los bytes intactos. Apply guarda los tres valores confirmados, conserva el resto del JSON y los restaura al reabrir. Ante un fallo simulado previo a la escritura, el diálogo y el borrador siguen abiertos. Teclado, foco, nombres accesibles, confirmaciones, versión y avisos se contrastaron con Qt. |

La apertura y los gestos de presentación conservaron los archivos y
el estado de los trabajos. Las pruebas de arranque cubrieron ausencia
de sondeo de runtimes externos. El turno de Codex fue un peer de prueba
local. La ciencia del cruce se limitó al experimento interno de fixture
y a sus artefactos temporales. Presupuesto consumido de OAuth, inferencia
remota y resets reales, **cero**.

## Metadatos efectivos y ayuda

El About del checkout muestra **1.2.0** y la fecha **2026-07-03** del
`pyproject.toml` de aplicación. Autor, contacto y BSD-3-Clause coinciden
con los metadatos y avisos efectivos. Los campos de autor, contacto y
resumen de licencia son literales en `workbench_info_service.py`. El
flujo vigente instala el contenido de la rueda bajo `app` y coloca
LICENSE y THIRD_PARTY_NOTICES en la raíz. La versión
instalada cae a los metadatos de distribución y, en ausencia del TOML,
la fecha cae a un literal. Este camino se inspeccionó estáticamente.
La puerta de versión verificará todos los campos en el producto
instalado. El proyecto de fixture declaraba 9.9.9, que About ignoró.

El correo `support@example.invalid` de la captura aprobada fue
introducido por el arnés. La búsqueda por ese dominio en código y
recursos de producto y empaquetado no encontró coincidencias y la
comparación del About efectivo con los metadatos pasó. El ejemplo
`search.example.org` del campo SearXNG es un placeholder visible
intencional. El campo comienza vacío y ese ejemplo no se usa como
destino. Las cuentas y datos de los fixtures permanecen dentro de la
evidencia de prueba.

### Traspaso a las puertas de defectos y release

En el traspaso original quedaron cinco hallazgos abiertos en sus
respectivas puertas. La aprobación de UX integrada conservó las
comprobaciones pendientes y dejó el triage sujeto a autorización expresa.

| Hallazgo | Clasificación y comprobación siguiente |
| --- | --- |
| Source tiene una carrera entre lectura/comprobación de revisión y escritura. | Riesgo relevante de integridad, impacto alto si coincide una escritura externa. Se reproduce el bloqueo previo, y el código deja una ventana después de la comprobación. No se observó pérdida de datos en estos recorridos. En la puerta de defectos reproducir el intercalado con fixture temporal y decidir si es bloqueante para los escenarios de concurrencia soportados. |
| Help contradice File › Open Project y describe Tools como reservado. Codex, uso y notebooks quedan parcialmente descritos. | Corrección editorial relevante para 1.3.0. Alinear `launch.md`, `project-layout.md`, `advanced-workflow.md` y `diagnostics-logs.md` con la UI. En `assistant-workflows.md` distinguir ruta gestionada por Codex, SIWC/piloto y simulación, inicio/interrupción solicitada/interrumpido, Usage Details por ventana y revisión/diff/Undo. Describir el consumo de reset como diferido. En `notebooks-scripts.md` documentar enfoque, índice plegable, navegación, desplazamiento según foco, Tabs/MDI y ejecución explícita. Mantener condicionados los prerrequisitos externos. |
| Mezcla inglés/español. | Ajuste editorial de release. About combina Close con «Licencias y avisos de terceros». Help combina un índice mayoritariamente inglés con «Usar el Assistant». Codex mezcla botones localizados por QLocale con nombres ingleses de acciones. Propuesta para decisión del autor, inglés base para UI y Help empaquetada, etiquetas exactas en pasos y tooltips y traducciones completas por recorrido cuando se ofrezca español. Mantener nombres técnicos y un glosario común. |
| Fuentes duplicadas de fecha, autor, contacto y licencia. | Tarea de la puerta de versión 1.3.0. Cotejar About y CLI en checkout e instalación, desde un proyecto externo con metadatos distintos, y el acuerdo entre distribución, fecha, identidad y avisos. No se observó una versión equivocada en el producto probado. |
| Diagnóstico COM intermitente de Qt Windows. | Regresión nativa de release. Conservar los recibos de `0x8001010d` y buscar un efecto reproducible. El control focal posterior completó sus cuatro pruebas sin que reapareciera el diagnóstico. |

**Adenda de cierre B3 · 01-12-2026.** El autor registró **B3 — AUTHOR APPROVED**
sobre el commit técnico `108375a5640777af2ef87635527a601ab443d079`.
Aceptó las 86 pruebas en Qt Windows y la revisión independiente. El cierre
resuelve el hallazgo de mezcla de idioma en los recorridos focales de
Assistant Help, acceso a avisos de About y conexión Codex. Se conservan
los avisos legales y la semántica de consentimiento y cancelación. B1, B2
y B3 quedan aceptados en sus respectivos alcances. Para estas superficies
no se requiere repetir la campaña UX. Véase la
[matriz y los recibos de B3](../design/assistant_agentic_roadmap_p0.md#b3--coherencia-focal-de-idioma-de-workbench).

Help también describe una actualización sobre instalación existente.
La ruta exacta de transición 1.2.0 a 1.3.0 sigue siendo decisión de la
puerta de distribución. El mantenimiento de la guía y del Help
empaquetado se limita a los recorridos afectados. Los libros quedan
fuera de este traspaso.

## Accesibilidad y evidencia visual

Qt acreditó nombres accesibles, navegación por teclado, confirmaciones
seguras y retorno de foco. Un cliente Windows UI Automation comprobó
texto, rol, estado de foco y descripción del indicador de Codex en
Running y Completed. En esta sesión no hubo observación de la salida
hablada. Se conservan
la limitación de Narrator/NVDA del lote 5, la posible repetición audible
no confirmada del lote 1 y el touchpad físico con solo deltas de píxel
pendiente del lote 3.

Se inspeccionaron capturas existentes de Codex/uso, reapertura visual
del notebook, paneles principales, Monitor estrecho, Help, About y
conexión. La comparación usa los cierres de cada lote, con la última
presentación contenida en `1cc3df0`. La matriz vuelve a comprobar
geometría y teclado en el producto integrado. Las capturas originales
se conservaron sin duplicarlas. Sus rutas están en los informes de los
lotes y en `visual-index.sha256`.

**Revisión independiente favorable.** Cotejó los recibos de las seis
variantes y los dos cruces, los controles de QSettings, el origen de los
metadatos, Help y el riesgo de Source. No encontró un bloqueo UX
en el alcance probado.

## Recibos

Rutas de esta fase bajo `notes/agent-runs/2026-11-30/ux-integrated-1-3/`.
Los logs de cada wrapper contienen el comando exacto de pytest, sus
argumentos, el log hijo, los snapshots de QSettings y el código de
salida. La selección de los wrappers se conserva junto a los recibos.

| Control | Salida y evidencia |
| --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` | 0, `preflight.log`. Python 3.12.16, dependencias requeridas presentes. Ruff opcional ausente. |
| Cotejo de imports en `om_env` | 0, `imports.log`. Core y Workbench desde el worktree, PySide6 6.11.3. |
| `tools/agent/run_tests.py --scope sandbox --paths`, matriz GUI offscreen | 0, `regression-offscreen.log`. 155 aprobadas, 7 deseleccionadas por el marcador canónico. |
| Mismo wrapper para servicios complementarios | 0, `regression-services.log`. 49 aprobadas. |
| Mismo wrapper para Qt Windows, fixture `test_cross_lot.py` y suites focales | 0 en las seis variantes. 28 aprobadas por variante y QSettings intacto. Logs `native-{light,dark}-{1,1.25,1.5}.log`. Se midieron 1024 y 1320 px lógicos efectivos con los tres DPR. |
| Mismo wrapper para layout y notebook, oscuro y DPR 1,0 | 0, `followup-com-dark-1.log`, cuatro aprobadas. El diagnóstico COM no reapareció en esta repetición focal. |
| `tools/agent/check_notes_lifecycle.py` y `git diff --check` | Ambos 0, `documentation-check.log`. |

Las dos regresiones usaron `conda run --no-capture-output -n om_env
python tools/agent/run_tests.py --scope sandbox --paths` y
`--timeout 210`, con las rutas completas en los dos logs. La matriz
nativa usó `--timeout 125 --maxfail 3` y estas rutas:

```text
tests/gui/test_workbench_layout_ux.py
tests/gui/test_workbench_notebook_ux.py
tests/gui/test_workbench_workspace_agent.py
tests/gui/test_workbench_codex_turn_status.py
tests/gui/test_workbench_codex_usage.py
tests/gui/test_workbench_auxiliary_ux.py
notes/agent-runs/2026-11-30/ux-integrated-1-3/test_cross_lot.py
```

Se usaron `QT_QPA_PLATFORM=windows`, `QT_SCREEN_SCALE_FACTORS=1`,
`PYXCYBSIM_A1_NATIVE_GUI=1` y `QT_SCALE_FACTOR` a 1, 1.25 y 1.5.
Los fixtures recibieron el tema por `PYXCYBSIM_UX_LOT{1..5}_THEME` y
el DPR esperado por `PYXCYBSIM_UX_LOT4_EXPECTED_DPR` y
`PYXCYBSIM_UX_LOT5_DPR`. Los logs canónicos conservaron avisos de
deprecación del plugin de pytest. Siete pruebas quedaron deseleccionadas
por los marcadores del wrapper offscreen.

Incidencias preservadas:

- `regression.log`, 2 por WinError 5 al leer QSettings antes de pytest.
  Se repitió con acceso gestionado al registro. El guard informó
  `UNCHANGED`.
- `native-pilot.log`, 2 porque el wrapper espera rutas de archivo y
  rechazó un selector de nodo de pytest. Se pasó el archivo completo.
- `native-pilot-files.log`, 1 con 26 casos aprobados. El helper local
  duplicaba el nombre del modelo distribuido. El producto detectó
  ambigüedad antes de ejecutar. El peer sintético inicial carecía de
  los métodos de una cuenta gestionada. El cruce se repitió con nombre
  único y con el peer de turno adecuado. Uso/catálogo siguieron en sus
  fixtures específicos.
- `native-pilot-reconciled.log`, 1 con 27 casos aprobados. El último
  oráculo del cruce Codex esperaba Ready tras crear conversación.
  La desconexión observada corresponde al contrato. El oráculo se
  corrigió para esperar liberación del worker y Disconnected. El log
  hijo conserva un diagnóstico de Windows `0x8001010d` durante la
  comprobación UIA. La prueba de UIA continuó, registró ambos estados y
  pasó. El diagnóstico COM reapareció durante el bombeo de eventos en
  notebook en `native-dark-1.log`. La variante completó sus 28 casos,
  la repetición focal salió 0 y no apareció un efecto funcional.
  Se conserva como observación nativa no bloqueante.

La [aceptación en el backlog](../pyxcybsim_workbench_ux_stabilization_backlog.md#aceptación-ux-integrada-130)
mantiene separadas esta decisión y la
[puerta de defectos y release](../design/assistant_agentic_roadmap_p0.md#secuencia-mínima-de-puertas).
