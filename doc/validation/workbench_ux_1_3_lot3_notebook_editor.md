# UX global 1.3.0 · Lote 3 · Editor de notebooks

**AUTHOR APPROVED · 30-11-2026.** El autor acepta el lote completo,
incluida la corrección del índice y el scroll de `2e666d3`. La aceptación
conserva el PASS técnico original y sus recibos. El touchpad físico con
eventos de solo píxel queda como limitación no bloqueante. La rama
`codex/authenticated-product-integration` partió limpia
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

## Corrección focal del índice y el scroll

**AUTHOR APPROVED · 30-11-2026.** El autor acepta el PASS técnico de esta
comprobación sobre `fa75ba8`, cerrada en `2e666d3`. El PASS original y
sus recibos se conservan. El worktree inició limpio en
`codex/authenticated-product-integration`. Se leyó el diseño UX global,
el backlog, el presente informe, la guía y el ejecutor canónico. Se
inspeccionaron los widgets del editor y de presentación Tabs/MDI y los
contratos de documento y sesión.

### Alcance y comportamiento

- `widgets/source_editor.py` añade un botón con flecha, tooltip y nombre
  accesible para Hide cell index y Show cell index. Oculta el panel
  completo, incluido el tirador horizontal, y restaura su anchura al
  volver a mostrarlo. Recupera la posición respecto al bloque visible
  y conserva selección y foco. Si el índice tiene foco al ocultarlo, el
  foco pasa al notebook. La preferencia pertenece a la vista abierta.
- Las flechas del teclado en modo comando navegan por celdas cuando el
  índice está plegado. Ctrl+Home, Ctrl+End y Enter se conservan. El índice
  visible conserva navegación con ratón y teclado y su barra de scroll.
  La rueda sobre él sigue la política de desplazamiento del notebook.
- `widgets/notebook_cell_view.py` enruta la rueda dentro de cada notebook.
  Por defecto la recibe el scroll principal. Un clic en código entra en
  edición y conserva el manejo nativo del cursor. Un clic en salida
  activa el área desplazable concreta, incluido un texto dentro del área
  de salida si dispone de scroll propio. La vista activada recibe solo
  la rueda sobre su área y en un eje con recorrido. Se preservan los
  deltas, los modificadores y la fase de Qt. Esc, la selección de otra
  celda, un cambio de documento o la pérdida de foco devuelven el control
  al notebook. La sincronización del índice con un clic en contenido
  conserva la posición del viewport.
- `tests/gui/test_workbench_notebook_ux.py` amplía las pruebas con rueda
  vertical, gesto sintético con deltas de píxel y de ángulo, rueda
  horizontal intencional, selección de texto, dos documentos, foco,
  plegado de salidas, Tabs, MDI y vista de enfoque. Se conservan los
  tres tiradores, el ajuste de altura, las salidas y el guardado explícito.
  Los gestos visuales dejaron intactos los bytes y el estado limpio
  de ambos notebooks, con kernel sin iniciar.

### Validación y recibos

Los recibos están en `notes/agent-runs/2026-11-30/p1-ux-lot3-scroll/`.
`preflight.log` y `imports-namespace.log` registran salida 0 para
`om_env`, Python 3.12.16, PySide6 6.11.3 y los imports de `core` y
`gui.pyxcybsim_workbench` en el worktree. `imports.log` conserva el
intento inicial con salida 1 por el nombre incompleto del módulo GUI.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_notebook_ux.py --timeout 150
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py tests/gui/test_source_editor_lifecycle.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_notebook_session_service.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_generation_service.py tests/gui/test_workbench_notebook_ux.py --timeout 180
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux3_index_comparison --review-after 60 --hard-timeout 100 -- python notes/agent-runs/2026-11-30/p1-ux-lot3-scroll/compare_index.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
```

Las seis variantes usaron el backend Qt Windows. Cada variante ejecutó
las dos pruebas focales con salida 0 y guard de QSettings intacto.
Las capturas guardadas en `qualified/` registran el DPR efectivo. Con el
índice plegado, el editor ganó 119 píxeles lógicos de ancho, de 459 a 578,
en el fixture en vista dividida.

| DPR | Tema claro | Tema oscuro |
| --- | --- | --- |
| 1,0 | `qualified-light-100.log` | `qualified-dark-100.log` |
| 1,25 | `qualified-light-125.log` | `qualified-dark-125.log` |
| 1,5 | `qualified-light-150.log` | `qualified-dark-150.log` |

La regresión `regression-qualified.log` terminó con salida 0, 49 pruebas
aprobadas y 7 deseleccionadas por el filtro canónico. Incluye ciclo de
vida GUI, documento, sesión, kernel local, protección, guardado y
captura. La comparación `comparativa-indice-notebook-final.png` muestra el
mismo documento en enfoque antes y después de plegar el índice. Su
generación quedó registrada en `comparison-qualified.log` con salida
0. `documentation-check.log` registra la comprobación documental y
del diff con salida 0.

Se conservaron los intentos previos. `initial.log` registra el fallo
de foco del fixture. `focus-retry.log` registra la recursión al redirigir
el evento interno que Qt enviaba a su barra. La corrección devuelve ese
evento a Qt. `native-window*.log` conserva los primeros oráculos
incorrectos de hit-testing de escritorio y de selección por teclado
en un resultado de solo lectura. `native-wheel-diagnostic.log` demuestra
que la inyección de Qt Test a DPR 1,5 llegaba a otro control. Se corrigió
la conversión a coordenadas nativas en el fixture y se añadió un oráculo
de recepción en el viewport de código. Los intentos de ese DPR en
`verified-*-150.log` mantienen sus salidas 1.

La revisión independiente fue favorable y comprobó el arreglo de la
sincronización del índice que evitó un salto de scroll al clicar la
salida visible de otra celda. La evidencia acredita la rueda inyectada
por coordenadas en Qt Windows y los eventos Qt sintéticos combinados.
Queda fuera de esta evidencia la observación de un touchpad físico
que produzca exclusivamente deltas de píxel. Qt conserva el tratamiento
nativo de esos eventos.

La versión efectiva continúa en 1.2.0 y el objetivo en 1.3.0. El lote 4
queda pendiente de autorización.
