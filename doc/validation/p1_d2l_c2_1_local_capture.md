# C2.1 · Captura local de resultados de comandos en RC2

**C2.1 — AUTHOR APPROVED · 01-12-2026.** El autor aceptó el PASS técnico
del commit local `889b03efdb5c46f865ebf70bfe2bca716f914806`, este informe
y la revisión independiente favorable. La aceptación comprende las
identidades congeladas, los eventos y códigos de app-server, la
correlación con Workbench, los efectos y la validación de Bind/Lower,
la separación de los códigos de actor y wrappers, la redacción y la
limpieza verificada.

La captura quedó acreditada en el payload exacto de RC2 reubicado y Codex
oficial 0.167.1 contra un proveedor sintético local. C2.1 partió del
cierre aprobado de C1, `725a70107da82fbb0e6ffc707a133f083a171fe1`, en
`codex/authenticated-product-integration`, con worktree limpio. Versión
efectiva 1.2.0 y objetivo 1.3.0. **D2-L Live histórico sigue PARTIAL.**
Presupuesto consumido de OAuth real, inferencia remota, resets reales
y turnos autenticados: cero.

## Identidades

| Entrada | SHA-256 cotejado en C2.1 |
| --- | --- |
| Instalador D2 histórico `PyxCybSim-1.2.0-p1-d2l-offline-rc2`, 143 729 434 bytes | `a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd` |
| D1 portátil del mismo RC2 | `ad98694c84db2b0741e108777bc56e2e338a036ac0290642327d70f137db052c` |
| `portable-manifest.json` | `0a00ac58b14219065b22f72f1355a5b31e5f6747f6144134150dfe1cdf718832` |
| `release-candidate.json` | `d58d76ef3ad7c7154b6decf8a67f09b5535ad12066ba197f0b005ce83c5634b1` |
| ZIP de proyecto corregido y sus cuatro archivos | `4f9d2b69598607c3bf73f853d53cb969f4d7eec4b92358650c694060cb0d9f93`. Cada miembro coincide con el manifiesto y con C1. |
| Tarea corregida versionada y congelada | `71d2857e6a14884acf6636af65e0e843a8372142442ea2fe6ee139ecb5645441` |
| ZIP autoritativo de Codex oficial 0.167.1 | `c6833f72bc789b3623c26de6d0119fe7b866bc7afceff199b52953c6c2301bb9`. Coinciden los seis binarios, incluido `codex.exe`, SHA-256 `c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`. |
| Esquema v2 `ItemCompletedNotification.json` | `0bbb11679b32e39a58546d3b532ccae2c1f8f9051a20ce2b4947edb84fc35f08`. También se cotejaron los esquemas de turno, cuenta y catálogo. |

La auditoría repetida confirmó el origen RC2
`726ab902b041d9bf09b1e22f47775a9411c7ca75`, 18 004 rutas Windows únicas,
154 miembros del lock matemático y el overlay histórico frente a D2-R.
La equivalencia byte a byte del árbol local y del payload de un D2
instalado se conserva en [C1](p1_d2l_c1_offline_admission.md). En C2.1
se ejecutó el Python embebido de una extracción reubicada del ZIP
congelado. El instalador solo se leyó para verificar su identidad.

## Arquitectura y alcance

RC2 lanza el app-server fijado por stdio. El contrato v2 entrega
`commandExecution.exitCode`, estado y salida agregada en
`item/completed`. `StdioRpc._read` llama a `decode_frame`. La tarjeta
`Local turn receipt`, creada por Workbench al cierre, conserva hilo,
turno, estado y rutas de revisión. Su proyección habitual carece del
código por comando. El exportador histórico de SIWC observa otro
transporte. El perfil Codex-managed desactiva la exportación de
telemetría y la ejecución efímera carece de un rollout persistente
utilizable como fuente de esta evidencia.

El adaptador separado `capture.py` se conservó bajo `notes/agent-runs/`.
Observa el retorno de `decode_frame` y de `ExecutionWidget.add_card`
mediante el perfilador de Python, sin cambiar funciones, retornos,
binarios, fuentes ni perfiles de producción. Mantiene una lista
permitida de eventos y campos. Correlaciona hilo, turno e ítems en
memoria, exporta alias por recibo, y reconoce los comandos del fixture
mediante su texto exacto o la misma orden en el envoltorio PowerShell
admitido. Exporta una referencia y su huella, códigos enteros y
comprobaciones de salida específicas. Los comandos no reconocidos
quedan identificados como tales, sin copiar texto libre. Los códigos
ausentes, nulos o inválidos quedan diferenciados. No se exportan frames
crudos ni el contenido libre de stdout o stderr.

## Ejecución y evidencia

| Control | Observación |
| --- | --- |
| Entorno actual | Windows Sandbox local, sin red externa, sin rutas por defecto externas, sin portapapeles compartido y con medios congelados montados en lectura. El actor fue un usuario estándar nuevo y desechable. Se verificaron orígenes embebidos y un proyecto Git limpio, sin remotos. El arg de revisión fue `README.md`. |
| Rehearsal actual | El oráculo congelado usó la ruta de proveedor integrado `openai`, perfil `pyxcybsim-managed`, MXC con exclusión de `CODEX_HOME`, keyring de Codex y las opciones `workspace-write` y `on-request`. La sesión confirmó cuenta ausente, autenticación requerida y cero despacho. La validación instalada y la auditoría histórica de las seis herramientas de D2 siguen en C1. El ensayo actual acreditó Bind/Lower con la herramienta del payload reubicado. |
| Edición | Ítem 1 del mismo hilo y turno, estado `completed`, `exitCode=0`. La salida agregada del comando estaba indisponible. El oráculo independiente verificó el SHA exacto de README y los demás archivos intactos. |
| Python dentro del turno sintético | Ítem 2, `exitCode=0`, comprobaciones «Ran 1 test» y «OK». Por separado, las sondas directas con Python embebido devolvieron 1 con el comando histórico y 0 con el corregido. |
| Git dentro del turno sintético | Ítem 3, `exitCode=0` y diff de README con la línea eliminada y la sustitución esperadas. |
| Bind/Lower | Ítem 4 de `pyxcybsim_science.bind_lower`, `completed` y éxito. La sonda verificó ruta `fixture.experimentspec`, SHA-256 `55e03745125d5225e294c80bd16b18294ae3e20e1ea4e973a46d4817e7f144c1` y cero diagnósticos. No se asignó un código de proceso a esta herramienta. |
| Terminal y revisión | Cinco POST al proveedor guionizado de loopback. El terminal oficial `completed` y `Local turn receipt` comparten los alias de hilo y turno de los cuatro ítems. Qt mostró el texto final. README quedó en revisión, sin conflicto de editor ni rutas no verificadas. La escritura por shell quedó como solo revisión, sin atribución para Undo. |
| Confidencialidad | Ocho pruebas focales incluyeron datos canario en identificadores, salida, campos de cuenta, rutas y campos libres de errores. Se comprobó correlación, rechazo de turnos cruzados e ítems duplicados, código 7 sintético, y códigos ausentes, nulos e inválidos. La exportación del invitado pasó el cotejo de campos y ausencia de material sensible. |
| Limpieza y códigos externos | El actor escribió su resultado numérico 0, derivado del proceso Python embebido. El handle .NET del coordinador para el PowerShell de otro usuario careció de `ExitCode`. El centinela obligatorio, la evidencia y el wrapper concordaron en 0. Hubo cero procesos de producto, Codex y Git restantes e inventario final vacío. |

Los códigos por comando proceden de app-server. El código de la sonda
directa y los códigos del actor y de los wrappers tienen su propia
evidencia. La observación sintética no acredita inferencia autenticada
ni una nueva instalación D2.

## Comandos, resultados y revisión

Recibos, scripts, hashes y comandos exactos bajo
`notes/agent-runs/2026-12-01/c2-1-local-capture/`.

| Control | Código y recibo |
| --- | --- |
| `env_check.py`, sonda aislada en `om_env` e inventario inicial de Sandbox | 0, `env.log`. Core y Workbench proceden del worktree. Inventario inicial vacío. |
| `Get-FileHash -Algorithm SHA256` y lectura de miembros en streaming | 0, `identities.log` y `runtime-authoritative.log`. |
| `python -B notes/agent-runs/2026-11-29/p1-d2l-usage/audit_candidate.py` en `om_env` sobre RC2 | 0, `candidate-audit.log`. |
| `tools/agent/run_tests.py --scope sandbox --paths` sobre el oráculo local | 0 en ambas pasadas, siete y ocho pruebas respectivamente. Cero omitidas o deseleccionadas en la final, QSettings intacto. `focal.log` y `focal-final.log`. |
| `tools/agent/run_monitored.py` sobre el invitado final | 0, `guest-launch-final.log`, hijo `c21_rc2_capture_093934.log`. `guest-1ede15e4/evidence/` conserva los recibos de captura, sonda, centinela e inventario. |
| Cotejo de exportaciones y códigos con PowerShell | 0, `export-audit.log`, incluida la huella SHA-256 del adaptador comprobado. |
| `check_notes_lifecycle.py` en `om_env` y `git diff --check` | 0, `documentation.log`. |

El primer invitado, `guest-759d39a7`, exportó la correlación y los
tres códigos por comando. Su wrapper mostró 0 pese a que el código
del actor estaba vacío. Se descartó ese 0 como evidencia del estado
del actor. También se corrigió el oráculo, que agrupaba el estado
«solo revisión» de README con los conflictos de editor. El arnés final
exige un centinela numérico y conserva por separado editor, alcance de
revisión e integridad de rutas. La repetición conservó los resultados
por comando y completó ambos controles de forma verificable.

**Revisión independiente favorable.** Cotejó correlación, valores y
ausencias de código, redacción, ámbito de revisión y limpieza en los
recibos finales. La revisión fue de solo lectura y dejó delimitado el
alcance del payload reubicado y del proveedor local sintético.

## Propuesta de autorización C2.2

Tras la aceptación expresa de C2.1, autorizar únicamente la comprobación
de cuenta y catálogo sin turno. Primero fijar por huella RC2, runtime,
tarea y versión del adaptador validado. Cotejar el lanzamiento y la
captura sin turno en el entorno exacto autorizado. Con permiso
independiente para la cuenta, el titular usaría un único login
interactivo, confirmaría cuenta y ámbito por alias, y comprobaría
`account/read(refreshToken:false)` y `model/list`. El proveedor
propuesto es `openai`, modelo solicitado `gpt-6.1-sol`, esfuerzo
`low` y reintentos `native`. Son la selección histórica y deben
confirmarse con el catálogo actual. Mantener cero inferencia y resets.
Detenerse ante discrepancias de identidad, condiciones del entorno o
captura insegura. Si se espera o se deniega el envío, aplicar el cierre
autorizado y verificar limpieza.

Antes de una eventual decisión de despacho, fijar con el autor el
tratamiento de resultados sin código y comandos que el adaptador no
reconozca. La calificación requiere conservar la evidencia exacta de
Python y Git. Los códigos ausentes, nulos o inválidos, los comandos
desconocidos y las operaciones sin atribución suficiente conservan
esas categorías. El terminal `Completed` acredita el cierre del turno.
La sola observación de una escritura no habilita Undo. El
[prompt definitivo de C2.2](../design/assistant_agentic_roadmap_p0.md#próximo-prompt-definitivo--c22-cuenta-y-catálogo-sin-turno)
requiere nueva autorización expresa y conserva una decisión separada
para el único turno autenticado de C2.3.
