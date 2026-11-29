# P1 O-I1 · App-server general y aprobaciones nativas offline

**DONE · AUTHOR APPROVED — 29-11-2026.** El autor aceptó el PASS
técnico offline del cierre local `2400f88` para el alcance de este
informe, incluidas las herramientas generales, aprobaciones nativas,
edición multiarchivo, recuperación y turnos prolongados.

## Entrada y autoridad

El 29-11-2026 el autor aceptó el
[O-D reformulado](../design/codex_general_workbench_integration.md)
y autorizó exclusivamente O-I1 con Codex oficial 0.167.1, proveedor
sintético y presupuesto remoto cero.

Antes de editar, `git status --short --branch --untracked-files=all`
mostró el roadmap modificado, la retirada del antiguo archivo de
`doc/design/` y dos archivos sin seguimiento correspondientes al
diseño reformulado y a la copia bajo `doc/archive/`. El índice estaba
vacío y `git diff --check` devolvió 0. El worktree era
`codex/authenticated-product-integration`, en `1094a04`, con
`main` y `origin/main` en `d44ac3d`, ambos ancestros. Se verificó
la ascendencia de `be712a5`, `8914391` y `77a73fa`.
Los SHA-256 del ZIP D1 y del instalador D2-A coincidieron con
los respectivos recibos históricos.

## Composición y contratos

- `app.py` expone la entrada de calificación `--codex-offline`.
  El launcher selecciona explícitamente proyecto, ejecutable y puerto
  sintético. El panel existente de Workbench controla instrucciones,
  actividad, aprobaciones, edición y cancelación. El launcher normal
  puede abrir Workbench sin un agente seleccionado.
- `codex_local_runtime.py` comprueba las huellas del ejecutable y
  auxiliares, usa un `CODEX_HOME` temporal, un Job para el ciclo de vida
  y el sandbox Windows MXC nativo con el usuario actual. El relay de
  calificación conecta exclusivamente con el puerto local seleccionado.
  El entorno omite credenciales y proxies de la cuenta. El runtime
  conserva un valor interno para autorizar el acceso al relay. Ese
  valor no llega al entorno del shell ni como cabecera al proveedor
  sintético.
- `codex_agent.py` comprueba la configuración offline y el sandbox,
  revisor, política y directorio efectivos del hilo. El RPC de control
  y las decisiones de aprobación son tipados. El runtime mantiene
  la autoridad de ejecución de sus herramientas. La lectura,
  escritura, Python, Git y pruebas no requieren un catálogo adicional.
  El cliente conserva la identidad de cada solicitud incluso si
  precede al acuse de `turn/start`.
- `_codex_stdio.py` mantiene tamaño acotado, orden y contrapresión.
  Una aprobación pendiente es una respuesta diferida y el lector
  puede seguir consumiendo eventos mientras el usuario decide.
  La finalización o resolución correlacionada retira las decisiones
  pendientes. El acuse de una interrupción debe ir acompañado de
  un terminal. Si falta, termina la recuperación de ese control
  con un error en plazo.
- `assistant_workspace_agent.py` presenta decisiones y efectos nativos.
  El historial visible mantiene una memoria acotada con aviso de
  omisión de texto anterior. Se mantiene íntegro el texto final del
  ensayo. Seleccionar rutas de revisión delimita lo que puede
  comprobar la vista sin condicionar las operaciones del agente.
  Una escritura de shell queda en Review only. Undo requiere
  atribución y revisión sin cambios concurrentes.

El ámbito calificado es Workbench con el proveedor sintético,
Codex oficial 0.167.1 y Windows MXC con `workspace-write` y
`on-request`. La entrada admite seleccionar `read-only`, `untrusted`
y `never` como opciones de configuración nativas. Cada combinación
adicional conserva su propia calificación. El perfil de piloto
reforzado conserva sus puntos de entrada y evidencia.

## Evidencia de desarrollo

Los logs se conservaron en `notes/agent-runs/2026-11-29/`.
Se usó `conda run --no-capture-output -n om_env python`.

| Ensayo | Resultado y recibo |
| --- | --- |
| `tools/agent/env_check.py` vía `run_monitored.py` | 0, `p1_oi1_env_121107.log`. La comprobación de origen de `core.llm.codex_agent` y del servicio Workbench devolvió 0 y ambos módulos resolvieron al worktree. |
| Regresiones focales durante el desarrollo | 0, 208 PASS, `pytest_sandbox_tests_test_codex_agent.py_tests_test_codex_jsonl_flow.py_tests_test_a1_codex_offline_transport._121749.log`. Incluye contrapresión con una aprobación pendiente y plazo tras acuse de interrupción sin terminal. |
| Ensayo nativo corto inicial con Windows MXC | 0, `pytest_sandbox_tests_gui_test_workbench_codex_native.py_121529.log`. 21 POST, 20 resultados de herramientas y 44 ítems. |
| Regresiones nativas A1 y SIWC sintético | 0, 3 PASS, `pytest_sandbox_tests_gui_test_workbench_codex_native.py_121843.log`. |
| Primer ensayo nativo prolongado, `PYXCYBSIM_OI1_LONG=1` | 0, 1 PASS y 3 excluidas por el filtro. `pytest_sandbox_tests_gui_test_workbench_codex_native.py_121715.log`. Turno de 220,41 s, 21 POST, 20 resultados de herramientas y 44 ítems en la última petición. La primera lectura relativa usó el directorio del proyecto sin un `workdir` explícito en esa llamada. |
| Regresiones focales sobre el código final | 0, 209 PASS, `pytest_sandbox_tests_test_codex_agent.py_tests_test_codex_jsonl_flow.py_tests_test_a1_codex_offline_transport._122037.log`. Incluye 101 mensajes completos en la prueba de memoria acotada de la vista. |
| Suite nativa completa sobre el código final, `PYXCYBSIM_OI1_LONG=1` | 0, 5 PASS, `pytest_sandbox_tests_gui_test_workbench_codex_native.py_122037.log`. Guarda Qt sin cambios. Turno general de **221,50 s**, 21 POST, 20 resultados de herramientas y 44 ítems en la última petición. Texto final completo, desconexión sin fallo y retirada del home temporal. |
| `tools/agent/check_notes_lifecycle.py` y `git diff --check` | 0 y 0. El wrapper de ciclo documental conservó su recibo en `p1_oi1_lifecycle_122316.log`. La comprobación del ámbito confirmó que las secciones históricas del roadmap y las huellas de ambas baselines seguían intactas. |

Los dos comandos de pruebas focales emplean el wrapper canónico.
Para el segundo se configura `PYXCYBSIM_A1_CODEX_EXE` con el binario
verificado y `PYXCYBSIM_OI1_LONG=1`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_agent.py tests/test_codex_jsonl_flow.py tests/test_a1_codex_offline_transport.py tests/test_codex_d1_recovery.py tests/gui/test_workbench_workspace_agent.py --timeout 420
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_native.py --timeout 420
```

Los ensayos anteriores de diagnóstico conservaron sus resultados.
El wrapper se lanzó primero con `-k` fuera del separador y devolvió 1.
La primera ejecución de regresiones devolvió 1 antes de recoger
pruebas por `WinError 5` en la guarda de Qt. Se corrigió la invocación
y se usó escalación administrada para la validación Windows.
Los ensayos nativos `121127` y `121223` devolvieron 1 con el motor
`unelevated`. La lectura relativa se resolvió en la carpeta de
PowerShell en ese entorno y el runtime pidió una aprobación de
reintento. La calificación continuó con MXC nativo explícito.
El ensayo `121345` devolvió 1 porque el test esperaba `Decline` en
una solicitud de comando que ofrece `accept` y `cancel`.
El caso corregido acredita la denegación con una solicitud de
cambio de archivo que sí admite esa decisión.

El caso general comprobó lectura relativa, edición estructurada de
dos archivos, shell, Python, consulta local con Git y una prueba
mediante `unittest`. Una aprobación de comando produjo el archivo
esperado. Una denegación de cambio de archivo preservó el original,
y una cancelación nativa dejó el terminal interrumpido sin el efecto
solicitado. Se comprobaron Review only, Undo de un cambio atribuido,
preservación de una edición concurrente y recuperación mediante
instrucción nueva después de un HTTP 400 sintético. El turno largo
incluyó una espera de aprobación seguida de ejecución y continuaciones.

## Revisión independiente

La revisión inspeccionó el esquema 0.167.1 fijado, el cambio de
transporte, la autoridad sintética, la composición Windows y la UI.
No identificó bloqueos de autoridad, correlación o cierre. La
revisión señaló que el resumen debía distinguir el alcance parcial
de diff y que un pedido de cambio muy temprano puede preceder al
detalle de la operación. La UI distingue las rutas seleccionadas
de una revisión sin configurar y señala expresamente una vista
previa ausente. Las decisiones siguen vinculadas a la solicitud
nativa en ambos casos.
La revisión de seguimiento cerró los dos hallazgos. Su dictamen
es favorable para el alcance sintético con Windows MXC.

## Alcance posterior

La elección entre autenticación gestionada por Codex y SIWC de
PyxCybSim queda explícita en O-D. Esta composición solo abre la
vía sintética autorizada y carece de despacho a cuenta real.
Los contratos D1, D2-A, A1 y SIWC conservan sus baselines y
evidencia. La siguiente propuesta es O-I2 bajo autorización
independiente. O-I3, O-I4, D2-R, D2-L y multibackend conservan
sus puertas y quedan fuera de este incremento.
