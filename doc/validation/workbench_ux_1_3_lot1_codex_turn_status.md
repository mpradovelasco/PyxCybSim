# UX global 1.3.0 · Lote 1 · Estado visual de Codex Agent

**AUTHOR APPROVED · 30-11-2026.** El autor aceptó definitivamente la
implementación `75f4984` con la validación de accesibilidad documentada en
`56c0679`. La posible repetición audible de «Running» queda registrada
como limitación de observación no bloqueante. La aprobación del diseño
global corresponde al cierre `1c91197`.

## Alcance y resultado

El panel Codex muestra un símbolo, texto breve, tooltip y nombre accesible para
Desconectado, Preparado, Preparando turno, Ejecutando, Esperando aprobación,
Interrupción solicitada, Completado, Fallido e Interrumpido. Conserva el detalle
de revisión, la salida parcial, el historial, el diff y Undo. La revisión
pendiente sigue bloqueando el envío cuando corresponde. El indicador comparte
la fila con el control de uso existente, que conserva su posición a la derecha.

El worker publica un único valor para presentación tras adquirir el turno y
al recibir su terminal correlacionado. El panel lo lee en el ciclo Qt existente
y conserva la propiedad de proyecto y conversación. La solicitud de
interrupción y la decisión de aprobación pendiente se proyectan desde los
controles actuales. Un fallo local tiene ayuda distinta del terminal fallido
de Codex. La cancelación local antes de iniciar el turno vuelve a preparado
o desconectado según el estado de cierre. Cuenta, catálogo y operaciones
auxiliares conservan sus propios controles.

El anillo usa un temporizador Qt local de 80 ms únicamente cuando un turno
está ejecutándose, el indicador es visible y Windows permite animaciones de
área cliente. Se lee `SPI_GETCLIENTAREAANIMATION` al cambiar de estado o volver
a mostrar el indicador. Un resultado desconocido conserva el anillo estático.
En Qt con `QAccessibleAnnouncementEvent`, el anuncio se envía al cambiar de
estado visible. La animación repinta solo el símbolo. El indicador no toma
foco y sigue visible con Activity plegado y con el dock acoplado o flotante.
Al cambiar de conversación, se oculta la salida del propietario anterior y
se mantiene la posición del encabezado.

El cambio se limita a la presentación de Workbench en
`gui/pyxcybsim_workbench/widgets/assistant_workspace_agent.py` y la prueba
`tests/gui/test_workbench_codex_turn_status.py`. Se inspeccionaron el contrato
de `core/llm/codex_agent.py`, la composición `main_window.py` y los servicios de
sesión y conexión. Los dos métodos de autenticación, la autoridad del
runtime, aprobaciones, ciencia y el transporte conservan sus contratos.

## Validación

Worktree `codex/authenticated-product-integration`, fuente inicial
`1c911972dc71218a1e93dfc9d89495e595829f37`, limpio con archivos sin seguimiento
comprobados. `main` y `origin/main` locales en `d44ac3d0c5211f6250ebac79bdbd7e444062b48f`.
`om_env` ejecutó Python 3.12.16 con PySide6 6.11.3 y resolvió `core` y
Workbench al worktree. La comprobación con `python -I` salió 0 y consta en
`p1-ux-lot1/import-origins.log`.
Codex oficial 0.167.1, SHA-256
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`.

Desde el worktree se ejecutó:

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_turn_status.py --timeout 150
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_agent.py tests/test_codex_managed.py tests/test_codex_usage.py --timeout 300 --maxfail 3
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_codex_native.py tests/gui/test_workbench_codex_science.py --timeout 720 --maxfail 3
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
```

Los archivos de log residen en `notes/agent-runs/2026-11-30/`. Los ensayos GUI
usaron `QT_QPA_PLATFORM=windows` y `PYXCYBSIM_A1_NATIVE_GUI=1`. La regresión
nativa usó `PYXCYBSIM_A1_CODEX_EXE` con el binario que se verificó por huella.
La matriz focal es un peer local JSON-RPC con terminales de otros hilos y
de un turno anterior del mismo hilo. Incluye una decisión nativa entregada
al panel como fixture. La regresión con el binario oficial ejercita el
origen protocolario de las aprobaciones y la ruta con proveedor sintético.
No hubo OAuth, inferencia remota, resets reales ni construcción de paquetes.

| Control | Salida y evidencia |
| --- | --- |
| Entorno | 0, `ux_lot1_env_112029.log`. Sin fallos obligatorios. |
| Qt focal | 0 en las seis variantes, dos pruebas por variante. |
| Contratos de agente, Codex-managed y uso | 0, 62 pruebas, `pytest_sandbox_tests_test_codex_agent.py_tests_test_codex_managed.py_tests_test_codex_usage.py_113348.log`. |
| Qt conexión, edición, aprobación, interrupción, historial, ciencia y runtime nativo | 0, 38 pruebas, `pytest_sandbox_tests_gui_test_workbench_codex_connection.py_tests_gui_test_workbench_workspace_agent.py_tests__113830.log`. Los POST del recibo corresponden al proveedor sintético local. El ajuste posterior de alineación se repitió en la matriz focal y la captura con uso. |
| Lifecycle y diff | 0 en ambos controles. `p1-ux-lot1/lifecycle.log`. |

### Apariencia y accesibilidad

Las 66 capturas de la matriz final están en
`notes/agent-runs/2026-11-30/p1-ux-lot1/verified/`. La comparativa
`antes-despues-y-estados.png` se encuentra en el directorio padre. La
referencia histórica aprobada es `p1-ux-global/actual-codex-dark-1.png`.
Para el antes y el después se repitió el mismo fixture histórico de uso
sintético, con dock de 499 × 720, tema oscuro y DPR 1,25. Se ejecutó
`conda run --no-capture-output -n om_env python notes/agent-runs/2026-11-30/p1-ux-lot1/paired/capture.py dark 1100 720`,
salida 0, log `p1-ux-lot1/paired/capture.log`. El botón mantuvo
`Usage · Primary 28%` y su posición. El fixture de la matriz ejercita
los estados de turno sin consultar el uso.

Los logs focales siguen el patrón
`pytest_sandbox_tests_gui_test_workbench_codex_turn_status.py_<hora>.log`.

| Temas | DPR efectivo | Ventana lógica solicitada | Anchos lógicos del dock | Logs claro y oscuro |
| --- | --- | --- | --- | --- |
| Claro y oscuro | 1,0 | 1160 × 850 | 495 acoplado, 530 flotante | `114351`, `114408` |
| Claro y oscuro | 1,25 | 1260 × 850 | 499 acoplado, 499 y 560 flotante | `114425`, `114340` |
| Claro y oscuro | 1,5 | 1460 × 850 | 499 acoplado, 610 flotante | `114400`, `114416` |

La prueba comprueba Tab desde el compositor, activación por teclado y Escape
para la opción negativa de aprobación. Confirma que las etiquetas caben y
registra el tamaño físico de las capturas. Las capturas del dock completo
permiten comprobar el contraste sobre su fondo real. La preferencia nativa
leída en esta sesión produjo señal estática. Los fixtures ejercitaron
animación permitida y movimiento reducido sin cambiar la configuración del
usuario.

Un cliente externo de Windows UI Automation encontró un único elemento
`ControlType.Text` para Running y Completed, con su nombre, ayuda y sin
capturar foco. Qt comprobó los nombres y tooltips de cada estado, los
anuncios por transición y la ausencia de anuncios al avanzar la animación.
La escucha de los anuncios en Narrator o NVDA queda pendiente. La
comprobación con el cliente UIA no acredita la salida de voz.

### Incidencias preservadas

- Un intento sin escalación terminó 2 por acceso a la instantánea de
  QSettings, antes de iniciar pytest. El intento gestionado
  `pytest_sandbox_tests_gui_test_workbench_codex_native.py_tests_gui_test_workbench_codex_science.py_112529.log`
  terminó 0 con 12 pruebas.
- El focal `112732` salió 1 por ausencia de mensaje final íntegro en el fixture.
  Se completó el ítem del turno correcto. El focal `112825` salió 1 porque el
  cliente UIA no recibía HelpText. El puente Qt pasó a publicar la ayuda
  contextual. El focal `112913` salió 1 porque el fixture intentaba cambiar
  de conversación con una acción bloqueada. La prueba ahora verifica el
  bloqueo y después simula un cambio de propietario para cubrir la defensa.
- Los sondeos UIA `113031`, `113613`, `114014` y `114340` terminaron 0 con un
  diagnóstico COM intermitente `0x8001010d` durante el bombeo del arnés.
  Las consultas Running y Completed y el cierre del proceso concluyeron.
  `113254` repitió ambas consultas con salida 0 y sin ese diagnóstico.
  Las capturas iniciales del widget aislado quedaron guardadas y la
  comparación usa el dock completo.

La revisión independiente comprobó la correlación, la precedencia de
interrupción, los controles y el bloqueo de revisión, las capturas del dock
y los recibos de Windows. Dictamen favorable para la implementación y su
cobertura técnica, con la comprobación de voz pendiente.

## Comprobación focal de cierre · 30-11-2026

El autor comunicó una valoración visual favorable de `75f4984` y mantuvo
pendiente la aceptación definitiva. La comprobación partió de ese commit
en `codex/authenticated-product-integration`, con el worktree limpio,
incluidos los archivos sin seguimiento. `main` y `origin/main` seguían en
`d44ac3d0c5211f6250ebac79bdbd7e444062b48f`. El cambio de esta fase se limita
al informe y al backlog. Se conservaron el código de producto, el fixture
y los recibos anteriores.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python -I -c 'import sys, core, PySide6, gui.pyxcybsim_workbench; print(sys.executable); print(core.__file__); print(gui.pyxcybsim_workbench.__file__); print(PySide6.__version__); print(PySide6.__file__)'
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_turn_status.py --timeout 150
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
```

El entorno y la comprobación de orígenes terminaron con salida 0.
Python 3.12.16 y PySide6 6.11.3 pertenecen a `om_env`. Los imports de
`core` y Workbench resuelven al worktree incluso con `python -I`. Los
recibos `environment.log` e `import-origins.log` están bajo
`notes/agent-runs/2026-11-30/p1-ux-lot1-accessibility-close/`.

Se repitió solo el focal con `QT_QPA_PLATFORM=windows` y
`PYXCYBSIM_A1_NATIVE_GUI=1`, usando el peer JSON-RPC offline y los
mismos anchos de la matriz original. Cada variante terminó con salida
0, dos pruebas aprobadas y el guard de QSettings intacto.
Los recibos `*.wrapper.log` enlazan los logs de pytest de cada variante.

| DPR efectivo | Log claro | Log oscuro |
| --- | --- | --- |
| 1,0 | `120024` | `120042` |
| 1,25 | `120100` | `120014` |
| 1,5 | `120033` | `120051` |

Las doce capturas de ejecución estática con Activity contraído y el dock
acoplado o flotante coincidieron por SHA-256 con las de `75f4984`. Se
revisaron visualmente los dos temas y la captura del terminal fallido. Se
guardaron 66 PNG nuevos y `visual-comparison.log` registra la comparación.

El fixture comprobó la alternativa estática con movimiento reducido y el
anillo animado cuando el movimiento está permitido, independientemente de
la preferencia leída de Windows y sin modificarla. Comprobó que los frames
no emiten anuncios Qt adicionales. Se verificó el foco en el compositor,
Tab hacia Run, su activación con Espacio y Escape para la decisión
negativa de aprobación. El cliente UIA comprobó nombre, rol, ayuda y que
el indicador no es enfocable para Running y Completed. En el sondeo
`120014` reapareció el diagnóstico COM `0x8001010d`. Ambas consultas
concluyeron y el focal terminó con salida 0.

El preflight confirmó que Narrator está instalado y que Windows dispone de
salidas de audio. La sesión de trabajo carecía de un canal disponible para
escuchar o capturar la salida del lector. Quedó pendiente observar la voz
durante el inicio, la aprobación, la interrupción y los tres terminales,
así como la ausencia de repeticiones habladas y el recorrido de foco con
el lector activo. Los recibos de UIA y los eventos de Qt acreditan sus
respectivas interfaces. La voz requiere una observación directa.
El preflight está en `audio-preflight-corrected.log`.

**Observación UX no bloqueante.** El fixture de terminal fallido sin causa
explícita muestra `Codex turn failed (none)`. Una futura revisión de
redacción puede indicar que Codex no proporcionó una causa y conservar el
estado Fallido. El comportamiento actual quedó registrado en
`dark-dpr100/failed.png`.

Los controles `check_notes_lifecycle.py` y `git diff --check` terminaron
con salida 0. La revisión independiente cotejó las seis ejecuciones, las
doce huellas, el alcance de la prueba de accesibilidad y el aviso de fallo.
Confirmó el dictamen **PARTIAL** por la comprobación de voz y la aceptación
definitiva pendientes.

## Comprobación con Narrator activo · 30-11-2026

El autor activó Narrator y Subtítulos en directo. Se repitió únicamente el
recorrido `test_visual_turn_lifecycle` de `test_workbench_codex_turn_status.py`
desde el cierre documental `cb327f8`, con Qt Windows y el peer JSON-RPC offline.
El auxiliar local `notes/agent-runs/2026-11-30/p1-ux-lot1-voice-witness/voice_pacing.py`
solo prolongó las ventanas de observación mediante `QTest.qWait`. El código
de producto y el fixture versionado conservaron su contenido.

Se usó el comando focal anterior con `PYTEST_PLUGINS=voice_pacing`,
`PYTEST_ADDOPTS=-k test_visual_turn_lifecycle` y `PYTHONPATH` apuntando al
directorio del auxiliar. Las tres ejecuciones en tema oscuro y DPR 1,25
terminaron con salida 0 y una prueba aprobada en cada una. Los logs siguen
el patrón `pytest_sandbox_tests_gui_test_workbench_codex_turn_status.py_<hora>.log`.

| Recibo | Comprobación |
| --- | --- |
| `121026` | Recorrido con Narrator activo mientras Windows preparaba el idioma de subtítulos. |
| `121148` | Recorrido con la barra de subtítulos lista. El autor confirmó que oyó Running, Awaiting approval, Interruption requested, Interrupted, Completed y Failed. Los sondeos de la barra no aportaron una transcripción de esos avisos. |
| `121352` | Tras cerrar el diálogo de aprobación, el anillo permaneció animado 12 s en Running. El oráculo Qt no detectó anuncios adicionales durante el estado estable. |

En la tercera ejecución el autor indicó inicialmente que oyó una repetición.
Después precisó que las numerosas locuciones de Narrator dificultaban
distinguir el aviso del indicador del resto de la lectura. La observación
humana acredita los seis avisos oídos. La repetición queda sin aislar.
La revisión independiente confirmó **PARTIAL** con esta precisión y sin
un defecto bloqueante confirmado. En esa comprobación la aceptación
definitiva aún estaba pendiente.

## Aceptación definitiva del autor · 30-11-2026

El autor aceptó el resultado visual, los nueve estados, la integración
con el ciclo real del turno, las pruebas de regresión y las comprobaciones
con Narrator. La atribución de la posible repetición audible de «Running»
y la ausencia absoluta de duplicados quedan fuera de lo acreditado.
La limitación se acepta como no bloqueante. Si se acredita un problema
de anuncios redundantes, se registrará como incidencia UX independiente.
El autor cierra el lote con los recibos existentes, sin requerir más
pruebas para este cierre.

El [backlog UX](../pyxcybsim_workbench_ux_stabilization_backlog.md#lote-1--estado-visual-de-codex-agent)
registra la aceptación. El lote 2 requiere autorización expresa.
1.2.0 sigue siendo la versión efectiva y 1.3.0 la versión objetivo.
D2-L Live conserva su PARTIAL histórico.
