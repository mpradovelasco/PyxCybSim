# UX global 1.3.0 · Lote 3 · Editor de notebooks

**PASS técnico · 30-11-2026.** Pendiente de aceptación visual y funcional
del autor. La rama `codex/authenticated-product-integration` partió limpia
de `18aa402`. El cierre documental del lote 2 se registró en `3c3d306`.
La versión efectiva sigue en 1.2.0 y el objetivo en 1.3.0.

## Presentación y contratos

- Las celdas ocupan el ancho del viewport. **More → Limit cell width**
  aplica el ancho por caracteres de la configuración existente. Un valor
  no predeterminado activa el tope al abrir la vista. El control se puede
  cambiar durante la sesión de la vista.
- Fuente y salida tienen altura inicial acotada por su contenido. Los
  tres tiradores conservan sus áreas y admiten ratón o flechas. Home y
  doble clic restauran el ajuste automático. El tirador de celda regula
  la altura mínima de todo el bloque y conserva los ajustes independientes.
  Se guarda la geometría en la vista activa. Reabrir o reconstruir la
  vista tras una operación estructural recupera los tamaños automáticos.
- Las salidas se pueden contraer y expandir. Se mantiene un scroll
  principal. Los editores largos y los resultados que superan su
  viewport conservan scroll interior. Se distinguen código, Markdown,
  modo de comando o edición, errores y salida de error estándar.
- Run All, Interrupt y Capture All usan iconos con nombres y tooltips.
  More reúne Run Cell, Run Selected, Run Below, Run Above, Split Cell,
  Clear Outputs y Restart Kernel. Run Below conserva exactamente su
  alcance de celdas posteriores. Capture All Outputs conserva todas las
  celdas como destino. Las acciones de menú se resuelven en el notebook
  enfocado o en el documento activo de Experiment. Inserción, eliminación,
  movimiento y cambio de tipo quedan fuera del conjunto de acciones
  cableadas del editor.
- La vista de enfoque reutiliza Max y Restore de Experiment. Gana altura
  y restaura el split anterior según el espacio disponible. Tabs y MDI
  reutilizan el widget y la sesión. Se conserva el foco del notebook y
  se recupera la geometría MDI en el viewport probado.
- Una comprobación visual no inicia el kernel ni altera el contenido,
  los IDs, los metadatos, los outputs, el contador, el estado dirty o
  los bytes. El editor compara los cambios con su texto base normalizado
  por Qt. Así se evita convertir una fuente almacenada como string con
  CRLF en una lista por el mero hecho de abrir o salir de edición. La
  edición intencional sigue requiriendo Save para escribir el archivo.

El alcance editable se limita a `gui/pyxcybsim_workbench/actions.py`,
`main_window.py` y los widgets `experiment_workspace.py`,
`notebook_cell_view.py`, `source_editor.py` y `workspace_documents.py`.
Se añadió `tests/gui/test_workbench_notebook_ux.py`. Los servicios de
documento, sesión y kernel, los contratos de notebooks generados,
Monitor y captura se conservaron. OAuth, inferencia remota y resets
reales, cero.

## Validación

Se verificaron la rama, la ascendencia y el árbol al inicio. `om_env`
resolvió Core y Workbench al worktree, con Python 3.12.16 y PySide6
6.11.3. `preflight.log` e `imports.log`, bajo
`notes/agent-runs/2026-11-30/p1-ux-lot3/`, registran salida 0.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_notebook_ux.py --timeout 180
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_source_editor_lifecycle.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_notebook_session_service.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_generation_service.py tests/gui/test_workbench_notebook_ux.py --timeout 900
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux3_notebook_paired --review-after 60 --hard-timeout 100 -- python notes/agent-runs/2026-11-30/p1-ux-lot3/paired/capture.py dark 1100 720
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
```

La matriz usó `QT_QPA_PLATFORM=windows` y `PYXCYBSIM_A1_NATIVE_GUI=1`.
Cada variante terminó con salida 0, una prueba aprobada y el guard de
QSettings intacto. Los logs de pytest del focal siguen el patrón
`pytest_sandbox_tests_gui_test_workbench_notebook_ux.py_<hora>.log`.

| DPR efectivo | Recibo claro | Recibo oscuro |
| --- | --- | --- |
| 1,0 | `134244` | `134253` |
| 1,25 | `134301` | `134236` |
| 1,5 | `134319` | `134310` |

Los fixtures verificaron código corto y largo, Markdown con fórmula
renderizada, tabla HTML, gráfico PNG, SVG guardado, stdout, stderr y
traceback. Cubrieron tres tiradores por teclado, arrastre de fuente,
salidas contraídas, dos notebooks, foco, navegación, tabs, MDI y
enfoque. Se compararon bytes antes de editar. Tras la edición se
comprobó Save y la reapertura desde disco, conservando las otras celdas
y sus IDs, salidas y contador de ejecución. La regresión general
`pytest_sandbox_tests_gui_test_workbench_import_smoke.py_tests_gui_test_source_editor_lifecycle.py_tests_gui_te_134420.log`
terminó con salida 0, 48 aprobadas y 7 deseleccionadas por el filtro
canónico. Incluye ejecución asíncrona y persistencia con kernel local,
protección de generados y captura. El wrapper está en
`p1-ux-lot3/validation-final.log`.

## Comparación y límites

La captura emparejada reutilizó el notebook de referencia, tema oscuro,
DPR 1,25 y ventana de 1100 × 720 lógicos solicitada. El ancho útil de
código pasó de 292 a 355 píxeles lógicos, un aumento del 21,6 %. En el
fixture de dos notebooks se observaron 491 píxeles lógicos de código
con un viewport de 507 en oscuro a DPR 1,25. El enfoque mejora la altura.
La comparación emparejada concluyó con bytes idénticos y salida 0 en
`ux3_notebook_paired_134327.log`. Su imagen está en
`p1-ux-lot3/comparativa-notebook.png`; las 36 capturas de la matriz
se guardaron en `p1-ux-lot3/verified/`.

Si Qt no dibuja el SVG en línea, la vista identifica y muestra el
código vectorial almacenado. Se verificó esta alternativa con el
fixture SVG. En MDI estrecho pueden abreviarse rótulos largos del
índice y envolverse los del modo de celda. Los controles compactos
y la selección siguen visibles. Los botones generales de Experiment
quedan en su alcance de layout. Se acreditaron nombres accesibles,
teclado y foco con Qt. La geometría MDI se comprobó en la matriz
indicada. En DPR 1,5 hubo una variación de altura disponible al
restaurar, de `[295, 196]` a `[281, 196]` píxeles lógicos para los
dos paneles, con ambos paneles visibles y la proporción conservada
dentro de la tolerancia comprobada.

La revisión independiente fue favorable para la presentación del
notebook y la integridad de documento, sesión y kernel. Se conservan
los intentos anteriores con salida 1. `133505` detectó el PNG inválido
del primer fixture, `133645` permitió corregir la restauración y el
oráculo de foco y `134054` mostró la variación de altura disponible
en DPR 1,5. Los controles documentales y de diff registran salida 0
en `p1-ux-lot3/documentation-check.log`.
