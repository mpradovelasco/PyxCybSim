# UX global 1.3.0 · Lote 4 · Layout y flujos frecuentes

**AUTHOR APPROVED · 30-11-2026.** El autor acepta el PASS técnico de
`4aee406`, sus 95 pruebas, las seis variantes Qt Windows, capturas y
revisión independiente. La carrera de guardado queda para evaluación en
la puerta de defectos de 1.3.0. Trabajo local en `codex/authenticated-product-integration`
sobre `2e666d3`. La aceptación del lote 3 quedó en el commit documental
`a755953`. Su ensayo con touchpad físico de solo píxeles sigue como
limitación no bloqueante. La versión efectiva es 1.2.0 y la objetivo 1.3.0.

## Alcance

- **Model y Experiment**. Una cabecera muestra contexto y More. La
  segunda fila conserva Validate, Generate para Model y Run para
  Experiment. Bind/Lower, generación secundaria, navegación y
  presentación usan botones existentes detrás de acciones Qt nativas.
  More toma la disponibilidad, selección de modo y explicación del
  control que representa. Los mensajes de validación, ejecución y
  errores mantienen las superficies Diagnostics, Execution y Messages.
- **Proyecto, Inspector y Source**. Intro abre el item seleccionado
  con el mismo flujo deliberado del doble clic. Seleccionar solo
  actualiza la inspección. El panel de selección agrupa ruta,
  clasificación y fuente autorizada en Details. Conserva la expansión
  de detalle y el tamaño del splitter al cambiar de item. Source
  presenta el nombre del archivo y su modo. El tooltip y Copy Full Path
  exponen la ruta. Open Authoritative Source entra por el enrutado
  existente. El Inspector conserva la condición de solo lectura.
- **Protección de Source**. Save en una fuente de texto comprueba la
  revisión leída al abrir. Si el archivo falta o se detecta un cambio
  ajeno al ámbito de Review, conserva el borrador y presenta el motivo.
  Los previews de texto truncados quedan de solo lectura. La consulta
  de alcance de Review reutiliza exactamente el filtro previo de
  `note_editor_save` para conservar los guardados explícitos y el
  bloqueo de Undo donde el contrato ya los contempla. La pertenencia
  a ese ámbito identifica la ruta de revisión, con independencia de
  quién escribió los bytes. Esta comprobación de guardado es optimista.
  Una escritura externa simultánea a la operación sigue siendo posible.
- **Monitor**. Export permanece visible. Reveal Export, Clear Notebook
  Captures y el selector completo Go to Result View van a More. Las
  pestañas conservan scroll y detalle del título. Overview reúne datos
  del resultado y su almacenamiento. La selección, el layout y la
  procedencia trabajan sobre los resultados materializados. Export
  conserva el alcance existente de resultado más reciente o de notebook
  seleccionado, incluidas las etiquetas de ayuda correspondientes.
- **Layout y sesión**. Los controles de panel recuperan sus proporciones
  y anchos, dentro de los mínimos Qt. Focus y Restore Split reutilizan
  instancias y guardan geometría anterior. Tabs y MDI conservan el
  documento, el foco y la geometría MDI. El traslado entre modos evita
  notificar selecciones intermedias. El cierre toma la geometría y las
  rutas por host antes de confirmar los cierres de documentos. Al
  reabrir un mismo proyecto se restaura la ubicación incluso de rutas
  abiertas deliberadamente en otro host. Los resultados en memoria
  se conservan al mover paneles durante la sesión. El reinicio sigue
  usando resultados ya exportados para recuperar datos fuera de sesión.

La capa editable fue únicamente la interfaz Qt y su prueba. Se
inspeccionaron las instrucciones operativas, el ejecutor de fases,
el diseño UX, los roadmaps GUI y 1.3.0, el backlog y el cierre del lote
3. Los contratos leídos incluyen `actions.py`, el enrutado, la política
de acciones, el estado de artefactos, el árbol/cache, los servicios
de documento/sesión/kernel y las vistas de ejecución y resultados.
Se modificaron `main_window.py` y, bajo `gui/pyxcybsim_workbench/widgets/`,
`workspace_chrome.py`, `model_workspace.py`, `experiment_workspace.py`,
`source_editor.py`, `monitor_workspace.py`, `project_tree.py`,
`info_panel.py`, `workspace_documents.py` y la consulta de alcance
en `assistant_workspace_agent.py`. Se añadió
`tests/gui/test_workbench_layout_ux.py` y se acotó el contraste de Source
y de la esquina de tabla Monitor en `resources/styles/{dark,light}.qss`.
También se actualizaron este informe y el backlog. Se conservaron las
operaciones científicas y de agente.

## Validación

Todos los recibos de fase se enlazan desde
`notes/agent-runs/2026-11-30/p1-ux-lot4/`. `preflight.log` e `imports.log`
salieron 0 y sitúan Core y Workbench en el worktree con Python 3.12.16 y
PySide6 6.11.3 de `om_env`. `lot3-acceptance.log` registra los controles
y el commit documental separados, cada uno con salida 0.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_layout_ux.py tests/gui/test_workbench_import_smoke.py tests/gui/test_workbench_settings_isolation.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_result_artifacts.py tests/gui/test_workbench_project_tree_cache_service.py tests/gui/test_source_editor_lifecycle.py tests/gui/test_workbench_notebook_ux.py tests/gui/test_workbench_notebook_document_service.py tests/gui/test_workbench_notebook_session_service.py tests/gui/test_workbench_notebook_kernel_service.py tests/gui/test_workbench_notebook_generation_service.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_theme_service.py --timeout 210
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_layout_ux.py --timeout 90
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
```

`regression-checked.log` registra salida 0, 95 pruebas aprobadas y 7
deseleccionadas por el filtro canónico. Incluye seguridad de artefactos,
modelo/experimento, árbol incremental, exportaciones, Source,
persistencia, kernel local y Review/Undo con datos sintéticos. Qt
Windows ejecutó dos pruebas por variante, con ambos anchos solicitados
de 1024 y 1320 píxeles lógicos. La matriz fijó el factor de pantalla
de laboratorio y comprobó el DPR efectivo de Qt en ambos anchos. Los
wrappers registran QSettings intacto y enlazan el log con las medidas.
El escalado global de Qt multiplica el factor nativo, según la
[documentación de Qt](https://doc.qt.io/qt-6/highdpi.html#qt-scale-factor).

| DPR | Tema claro | Tema oscuro |
| --- | --- | --- |
| 1,0 | `checked-light-100.log` | `checked-dark-100.log` |
| 1,25 | `checked-light-125.log` | `checked-dark-125.log` |
| 1,5 | `checked-light-150.log` | `checked-dark-150.log` |

Se verificaron límites de geometría y texto de los controles principales,
apertura por Intro, teclado y retorno de foco de More, disponibilidad
contextual, navegación a Provenance, dock acoplado/flotante, restauración
de layout y archivos tras reinicio y ausencia de cambios en los bytes,
dirty state y kernel durante los gestos de presentación. Las pruebas
de Source también verifican cambios externos, desaparición del archivo y
un Save posterior válido. El acceso por teclado y nombres accesibles
corresponden a Qt. Esta fase no reproduce los ensayos hablados históricos.

## Capturas y procedencia

La comparación usa el mismo modelo y experimento de fixture, un script
en una ruta sintética larga y un resultado Monitor fabricado. Tema
oscuro y DPR 1,25 en los dos anchos. Las capturas sin composición
conservan dimensiones, DPI y trazabilidad en `captures.json`.
`comparativa-layout-qt.png` reúne la ventana principal y la vista dividida
y enfocada. `comparativa-superficies-qt.png` reúne Model, Experiment, Source
y Monitor. Los comandos exactos, entorno, códigos y logs de comparación
quedan en `captures-qualified.log` y en los recibos `ux4_before_*.log`
de `notes/agent-runs/2026-11-30/`.

Se conservan los intentos previos, incluidos el oráculo inicial incorrecto
de apertura del capturador, un import GUI de diagnóstico fuera de su
función, la ubicación de un fixture fuera del filtro de proyecto, el
primer intento de foco de teclado, los controles de ancho y la
reaparición del panel inferior al guardar después del cierre del kernel.
`regression-two-rows.log` conserva la regresión inicial de Guardar
durante Review y `regression-checked.log` acredita su corrección. La
primera tanda `matrix-*.log` registró DPR 0,8, 1,0 y 1,2, pues cambió
el factor de pantalla entre tandas. Sus comprobaciones se conservaron y
la evidencia de la matriz solicitada procede de `checked-*.log`. La revisión
independiente fue favorable tras revisar el layout, las rutas de
reapertura, la protección de Source, el alcance de Review y Export.

La ejecución del lote 5 se autorizó de forma independiente. Presupuesto
consumido de OAuth, inferencia remota y resets reales, cero.
