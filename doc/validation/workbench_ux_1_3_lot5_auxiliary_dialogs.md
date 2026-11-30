# UX global 1.3.0 · Lote 5 · Tools, Settings, Help y diálogos

**AUTHOR APPROVED · 30-11-2026.** El autor aceptó visual y funcionalmente
el PASS técnico de `1cc3df0`, con 149 pruebas, seis variantes Qt Windows,
capturas y revisión independiente. La comprobación hablada en Narrator o
NVDA queda como limitación de observación no bloqueante. La evidencia
accesible de este lote corresponde a las comprobaciones de Qt.
Rama `codex/authenticated-product-integration`, partida limpia en
`4aee4064bbd073731a738d7dad9dd831843c6ae7`. La aceptación del lote 4
se registró en `4a4632d`. Sus 95 pruebas, seis variantes Qt Windows,
capturas y revisión se conservan en su [informe](workbench_ux_1_3_lot4_layout_workflows.md).
La carrera residual entre comprobar y escribir Source se evaluará en la
puerta de defectos. La versión efectiva es 1.2.0 y la objetivo 1.3.0.

## Cambios de presentación

| Superficie | Cambio y límite |
| --- | --- |
| Tools | El menú agrupa la apariencia del proyecto, con iconos y tooltips. El panel Tools comparte las mismas acciones para apariencia, ayuda y entorno. Reset Layout elimina solo los ajustes de geometría de Workbench. |
| Appearance | Pestañas Theme, Fonts y Layout. Use Defaults rellena el borrador. Apply escribe las preferencias del proyecto en `.pyxcybsim/config.json`. Cancel y Escape dejan el archivo y el aspecto en uso intactos. Si falla el guardado, el usuario conserva el diálogo y el borrador. Una configuración ausente, inválida, enlazada o protegida muestra el motivo y limita la escritura según el estado. |
| Help | Una ventana por Workbench que permite consultar el índice y la página sin interrumpir el trabajo. El filtro admite Enter para abrir la primera coincidencia y Escape devuelve el foco. Los enlaces internos se subrayan y usan el color de texto de la paleta. |
| About y Environment Info | About muestra la versión de la aplicación y el acceso a licencias. Environment Info resume el entorno efectivo y deja rutas locales y detalles bajo expansión deliberada. Abrirlo no ejecuta detectores ni programa acciones. |
| Creación, Source y archivos | La vista previa del borrador deja visible Save As y exige destino explícito. Save, Discard y Cancel explican su efecto. Borrar conserva la confirmación y el foco inicial seguro. |
| Model, Experiment y Monitor | Las confirmaciones identifican la fuente guardada y el efecto de generar o ejecutar. Export identifica la escritura a disco y conserva el selector nativo de carpeta, formatos y acción explícita. |
| Conexión y aprobación | La selección de cuenta, modelo y esfuerzo muestra etiquetas y motivos cuando la opción está deshabilitada. El cierre de sesión requiere una respuesta afirmativa. Una aprobación nativa mantiene su respuesta y alcance, con opción negativa como predeterminada. La revisión, diff, Undo y atribución usan los contratos vigentes. |

Se inspeccionaron `AGENTS.md`, las instrucciones de Copilot y la guía
operativa, el ejecutor de fases, el diseño UX global, el backlog,
el roadmap de Codex y el mapa de cierre 1.3.0. En el código se
inspeccionaron además los servicios de configuración y aplicación de
tema, la revisión de cambios, los diálogos de runtime externo, la
selección de modelos, uso y cuenta, y las pruebas de regresión citadas.

### Archivos modificados

- `gui/pyxcybsim_workbench/actions.py` y `main_window.py`.
- `gui/pyxcybsim_workbench/services/workbench_info_service.py`.
- Bajo `gui/pyxcybsim_workbench/widgets/`, `dialog_chrome.py`,
  `assistant_workspace_agent.py`, `codex_connection_dialogs.py`,
  `declarative_creation_dialogs.py`, `experiment_workspace.py`,
  `model_workspace.py`, `monitor_workspace.py` y `source_editor.py`.
- `tests/gui/test_workbench_auxiliary_ux.py` y
  `tests/gui/test_workbench_info_service.py`.
- El backlog UX y este informe.

## Validación

Los recibos de esta fase se guardan localmente en
`notes/agent-runs/2026-11-30/p1-ux-lot5/`. Los logs de los wrappers
contienen la ruta exacta de cada log hijo, la orden de pytest y los
recibos de comparación de QSettings.

| Prueba | Código y recibo |
| --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` | 0, `preflight.log`. Python 3.12.16 en `om_env`, dependencias requeridas presentes. Ruff opcional ausente. |
| Comprobación de imports con el intérprete anterior | 0, `imports.log`. `core` y `gui.pyxcybsim_workbench` desde el worktree, PySide6 6.11.3. |
| Foco, configuración, Help y diálogos, más regresiones de 18 suites de GUI | 0, `regression-final.log`. 149 aprobadas, 7 deseleccionadas por el marcador del wrapper y aviso de deprecación del plugin Dash. |
| Windows nativo, tema claro y oscuro, DPR 1,0, 1,25 y 1,5 | Las seis variantes salieron 0 en `native-final-*.log`, con cuatro casos focales por variante, DPR efectivo medido y QSettings intacto. |
| Captura Qt y composición comparativa | 0 en cada juego. Log de origen `ux5_before-dark_182551.log`. Secuencia final `ux5_final-dark_184746.log`, `ux5_final-light_184759.log` y `ux5_compare_final_184810.log`, en el directorio padre de los recibos del lote. |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` y `git diff --check` | Ambos 0, `documentation-check.log`. |

Comando de regresión, desde el worktree en PowerShell:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths `
  tests/gui/test_workbench_auxiliary_ux.py tests/gui/test_workbench_info_service.py `
  tests/gui/test_workbench_third_party_notices.py tests/gui/test_workbench_theme_service.py `
  tests/gui/test_workbench_settings_isolation.py tests/gui/test_workbench_import_smoke.py `
  tests/gui/test_workbench_layout_ux.py tests/gui/test_source_editor_lifecycle.py `
  tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_notebook_ux.py `
  tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_notebook_session_service.py `
  tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_workspace_agent.py `
  tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_codex_usage.py `
  tests/gui/test_workbench_codex_turn_status.py tests/gui/test_workbench_external_runtime_dialog.py --timeout 210
```

La matriz nativa usa `QT_QPA_PLATFORM=windows`,
`QT_SCREEN_SCALE_FACTORS=1`, `PYXCYBSIM_A1_NATIVE_GUI=1`, el factor
correspondiente en `QT_SCALE_FACTOR` y `PYXCYBSIM_UX_LOT5_DPR` y el
tema en `PYXCYBSIM_UX_LOT5_THEME`. Ejecuta
`conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_auxiliary_ux.py --timeout 90`.
El fixture abre una ventana de 1030 px lógicos y prueba el reflujo de
Help a 520 × 295 px. Los eventos de teclado comprueban Enter, Escape,
foco al volver y nombres mediante QAccessible.

### Incidencias preservadas

- `regression-first.log` y `regression-retry.log`, ambos salida 1.
  Los controles de foco de Help y Appearance revelaron que dependían de
  la restauración implícita de Qt. La solución conserva el widget de
  origen y restaura el foco cuando sigue válido, visible y habilitado.
  `regression-focus.log`, salida 0, verifica esa corrección inicial.
- Los seis `matrix-*.log`, salida 2, conservan el acceso denegado al
  registro de preferencias Qt antes de pytest. La repetición con
  escalación gestionada dejó intacto el registro. `focal-first.log`
  conserva la primera calificación focal en tema oscuro y DPR 1,25.

### Comparativas y privacidad

El juego `before-dark/` parte de `4aee406`. Las capturas finales
están en `final-dark/` y `final-light/`.
`final-comparativa-preferencias-ayuda.png` reúne Appearance, Help, About y
Environment Info. `final-comparativa-dialogos.png` reúne creación de Model,
exportación y conexión. Cada juego registra tamaño real de los widgets
y DPR en `captures.json`. La captura usa el backend Windows, DPR 1,25 y
96 DPI lógicos. Se usaron proyectos y cuenta ficticios, configuración Qt
aislada y versión del producto verificable. Las órdenes de captura
usan `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux5_final-dark --review-after 60 --hard-timeout 65 -- python notes/agent-runs/2026-11-30/p1-ux-lot5/capture.py final-dark dark`
y su equivalente `final-light light`. La composición usa el mismo
wrapper con etiqueta `ux5_compare_final` y argumentos
`-- python notes/agent-runs/2026-11-30/p1-ux-lot5/compare.py final`.
Se conservan las capturas y matrices previas al ajuste de contraste y
altura.

La prueba de guardado fallido comprueba conservación del borrador,
tema y bytes con un fallo simulado previo a la escritura. El servicio
de persistencia sigue con su contrato anterior. En Qt se verificaron
teclado, foco y nombre accesible. La salida hablada de Narrator o NVDA
queda sin observación en esta sesión. Algunos desplegables mantienen
un chevrón discreto del tema. No hubo OAuth, inferencia remota, consumo
de resets ni capturas de una cuenta real.

La **revisión independiente fue favorable**, sin bloqueantes. Verificó
la persistencia solo por Apply, la conservación del borrador cuando
falla, el aislamiento de Reset Layout, el retorno de foco sin cambiar
el resultado del diálogo y el mantenimiento de las decisiones nativas
de Codex. Revisó las seis salidas finales, los enlaces de Help y el
desplazamiento y cancelación de los diálogos compactados.

La [propuesta de aceptación integrada](../pyxcybsim_workbench_ux_stabilization_backlog.md#aceptación-ux-integrada-130--propuesta-pendiente)
reúne recorridos de los cinco lotes y deja la ejecución pendiente de
autorización separada.
