# UX global 1.3.0 · Lote 2 · Uso, conexión y revisión

**AUTHOR APPROVED · 30-11-2026.** El autor aceptó la implementación
`18aa402`, la presentación, los controles de revisión y la evidencia
de 107 pruebas, seis variantes Qt Windows y revisión independiente.
La fuente de partida fue `12e28ed` en
`codex/authenticated-product-integration`, con el árbol limpio. El lote 1
conserva su aceptación y la observación de voz de Narrator.

## Implementación y límites

- El botón de uso presenta un anillo estático y el porcentaje restante de
  una ventana identificada, o el número de límites cuando hay varios. El
  texto, el tooltip y el nombre accesible distinguen los datos actuales,
  anteriores y no disponibles. Espacio abre el detalle. Escape o Cerrar
  devuelven el foco al botón cuando sigue en su conversación.
- El detalle muestra el alias enmascarado, el plan acreditado, las ventanas,
  los restablecimientos, los créditos y la frescura. La etiqueta semanal
  exige una duración explícita de 10 080 minutos. El alias conserva como
  máximo el primer carácter ASCII alfanumérico. Solo se muestran planes del
  enum de `account/read`. El correo completo, el workspace y los
  identificadores de cuenta o crédito quedan fuera de la presentación.
- Cuenta y uso viajan juntos en la proyección que ya publica
  `UsageSubscription`. El cambio de cuenta descarta la proyección anterior.
  El cambio de conversación oculta el detalle anterior. Una desconexión
  conserva la última observación como anterior y el panel descarta
  observaciones tardías durante el cierre. Se mantuvieron
  `account/rateLimits/read`, `account/rateLimits/updated` y la cadencia
  existente de consulta.
- El menú Session separa conversación, conexión y referencias de hilos.
  Conexión identifica Codex-managed y muestra los datos de la última
  comprobación. Los detalles distinguen esa vía de SIWC, el modelo de la
  próxima instrucción, la última solicitud, el modelo de sesión y el
  reroute. La inferencia se muestra como verificada solo cuando su recibo
  vigente para la conversación contiene ese dato. La ruta nativa puede
  informar sesión y reroute sin acreditar qué modelo atendió la inferencia.
- El detalle de resets del producto es de solo lectura. La confirmación y
  su cancelación se comprobaron en una copia del prototipo con datos
  sintéticos. No se añadió una vía de consumo.
- Los tooltips aclaran el efecto de cerrar una revisión y las condiciones
  de Undo. Se conservan la atribución, la comprobación de la revisión del
  archivo, las restricciones de propiedad y el bloqueo de reenvío con
  cambios pendientes.

En `core/llm/` se editaron `codex_usage.py`, `codex_managed.py` y el
DTO de `codex_agent.py`. En `gui/pyxcybsim_workbench/widgets/` se
editaron `codex_usage.py`, `codex_connection_dialogs.py` y
`assistant_workspace_agent.py`. Los
cambios de la capa Codex se limitan a los campos de presentación del
estado verificado. Las pruebas abarcan `tests/test_codex_usage.py`,
`tests/test_codex_managed.py`, `tests/gui/test_workbench_codex_usage.py`,
`test_workbench_codex_connection.py` y el fixture reutilizado de
`test_workbench_workspace_agent.py`.

## Validación

Los recibos se conservan en `notes/agent-runs/2026-11-30/`. Las rutas
relativas al directorio `p1-ux-lot2/` incluyen `preflight.log`,
`imports.log`, `validation-native.log`, `validation-final.log` y
`matrix-*.log`. El preflight y
los imports aislados terminaron con salida 0. `om_env` resolvió Core y
Workbench al worktree y PySide6 6.11.3 al entorno. El binario fijado informó
`codex-cli 0.167.1` y SHA-256
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`.
El esquema de presentación se comprobó con
`codex app-server generate-json-schema --out <directorio-local>`, salida 0.

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_usage.py tests/test_codex_managed.py tests/test_codex_agent.py tests/gui/test_workbench_codex_usage.py tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_codex_turn_status.py tests/gui/test_workbench_codex_native.py --timeout 720
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_usage.py --timeout 180
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label ux2_reset_fixture --review-after 60 --hard-timeout 100 -- python notes/agent-runs/2026-11-30/p1-ux-lot2/reset-fixture/validate_prototype.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
```

Los wrappers de Qt se ejecutaron con `QT_QPA_PLATFORM=windows` y
`PYXCYBSIM_A1_NATIVE_GUI=1`. La regresión nativa usó el binario fijado y un
proveedor sintético de loopback. La matriz ejercitó tema claro y oscuro,
dock acoplado y flotante y DPR efectivos 1,0, 1,25 y 1,5. Para las variantes
flotantes se solicitaron anchos lógicos 420 y 610. La geometría efectiva
respetó los mínimos del dock y se registra en los logs y capturas.

| DPR efectivo | Recibo claro | Recibo oscuro | Anchos flotantes lógicos observados |
| --- | --- | --- | --- |
| 1,0 | `123448` | `123456` | 610 y 495 |
| 1,25 | `123503` | `123441` | 499 en ambos |
| 1,5 | `123518` | `123510` | 499 y 610 |

Cada variante pasó una prueba con salida 0, guard de QSettings intacto y
seis capturas. Los recibos siguen el patrón
`pytest_sandbox_tests_gui_test_workbench_codex_usage.py_<hora>.log`.

La matriz cubre teclado, foco, plan conocido y omitido, lectura anterior,
ventana semanal y secundaria sin duración, créditos y cambio de
conversación. Los fixtures de protocolo cubren ventanas múltiples,
actualizaciones parciales, cambio de cuenta y respuesta antigua. Las
pruebas de Workbench y del lote 1 cubren revisión pendiente, diff, Undo,
atribución y conflictos. Los datos de cuenta y reset fueron sintéticos.
El prototipo conservó salida 0 y `reset_cancellation_fixture=true` en
`ux2_reset_fixture_123142.log`.

La comparativa `p1-ux-lot2/comparativa-uso.png` usa las capturas de la
referencia y las capturas actuales del mismo DPR y tema. Las vistas
posteriores incluyen un alias y un plan de fixture. La matriz completa
queda bajo `p1-ux-lot2/final/`. La revisión independiente identificó una
reutilización posible de la procedencia del último turno al reasignar el
dueño desde una acción auxiliar. La corrección vincula el recibo a su
conversación y se verificó con un caso de cambio de dueño. La revisión
posterior fue favorable.

El primer intento `122936` terminó con salida 1 por la capitalización
de la etiqueta de uso no disponible. Se conservó la etiqueta acordada.
El focal siguiente `123141` terminó con salida 0. La regresión completa
`123300` terminó con salida 0 y 107 aprobadas antes de la corrección
de procedencia mencionada.

La regresión final de la fuente corregida terminó con salida 0 y
107 pruebas aprobadas, guard de QSettings intacto y un aviso de
deprecación de Dash en pytest. El log de prueba es
`pytest_sandbox_tests_test_codex_usage.py_tests_test_codex_managed.py_tests_test_codex_agent.py_tests_gui_test__123657.log`.
Los controles documentales y de diff terminaron con salida 0 en
`p1-ux-lot2/documentation-check.log`.

El alcance accesible acredita nombres y descripciones en Qt, teclado y
retorno de foco. La escucha de Narrator del lote 1 se conserva con el
alcance ya aceptado. Este lote usó cero OAuth, inferencia remota y consumo
real de resets. La versión efectiva permanece en 1.2.0 y el objetivo en
1.3.0.

## Fechas sintéticas de restablecimiento

El fixture GUI usa la observación `1796032800` (30-11-2026 11:00
UTC+01:00) y el restablecimiento semanal `1800000000` (15-01-2027
09:00 UTC+01:00). La conversión de ambos valores es coherente. El intervalo
es de 45 días y 22 horas, por lo que esas fechas sirven como prueba de
presentación y conversión de época. No representan un ciclo de siete
días a partir de la observación. La expiración del crédito usa el mismo
instante sintético y es un dato distinto del restablecimiento semanal.
El fixture unitario también verifica la proyección con una época
independiente. Se conservan los valores y recibos originales. La
observación es no bloqueante y el producto presenta las fechas
comunicadas por Codex. El consumo de resets requiere autorización
independiente.
