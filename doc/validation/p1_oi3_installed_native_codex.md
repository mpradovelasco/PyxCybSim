# P1 O-I3 · Provisión opcional y calificación instalada D1/D2

**DONE · AUTHOR APPROVED — 29-11-2026.** El autor aceptó el PASS
técnico offline del cierre `e356dcd` para el alcance de este informe.

## Entrada y alcance

El autor aceptó [O-I2](p1_oi2_native_session_offline.md) sobre
`bb6fd18` y autorizó exclusivamente O-I3 el 29-11-2026.
La aceptación está en `0ff20b0`. El worktree
`codex/authenticated-product-integration` estaba limpio.
`main` y `origin/main` apuntaban a `d44ac3d`. Se verificó la
ascendencia de las baselines, los orígenes de `om_env` y las
huellas del ZIP D1 y el instalador D2-A aceptados.

El arranque normal abre Workbench con o sin Codex. El menú Codex
busca un runtime de usuario previamente provisto y ejecutables
compatibles en PATH a petición del usuario. Comprueba la versión
fijada por huellas y no ejecuta binarios para verificarlos.
La copia opcional requiere seleccionar los archivos locales y
confirmar su provisión. Se valida y publica una copia nueva bajo
el estado del usuario. Se conservan las instalaciones existentes
y los archivos de autenticación, configuración e historial
permanecen fuera de esa copia.

El launcher Windows admite la ruta de prueba sintética desde
`--codex-offline` con proyecto y puerto explícitos. El runtime
seleccionado mantiene su sandbox y aprobaciones nativas. Se
mantienen separados el modo sintético, la autenticación
administrada por Codex y el SIWC de PyxCybSim. El producto
instalado no requiere un broker privilegiado, tres cuentas ni
una copia administrativa. Esta provisión local conserva el
conjunto aprobado de ejecutables Windows. No se calificó la
paridad íntegra con el layout WinGet ni el descubrimiento
automático del ripgrep de dicho layout desde la copia plana.

## Candidato congelado

`PyxCybSim-1.2.0-p1-oi3-native-rc1` se construyó desde la
fuente limpia `59d698e331b1c5ec8e0ed6fe31c42a85be5c7837`.
El overlay `packaging/p1_oi3_native_overlay.json` reutilizó el
payload D2-A. Conservó 18 000 miembros y autorizó nueve cambios
de contenido. El auditor independiente confirmó coincidencia
exacta con el overlay y que no hubo adiciones, retiradas ni
colisiones Windows. Los miembros nativos y científicos son
idénticos al candidato base. El instalador mantiene el AppId,
el ámbito por usuario y la versión de producto 1.2.0.

| Artefacto local | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 portátil | 204291001 | `14086945c84ed058837120acbf895da91d3f4330c07001375449b6693f8a62dd` |
| D2 instalador por usuario | 143718845 | `a3b791d96b0019ccf86d81919890dd9ff1e183ac90593bebc507bfe46099ae15` |
| D2 fixture de actualización 1.1.99 | 143718820 | `d785dff38940dd386ad7b66aa3a2699b51c533035ab42adc13aa8b6bc5f285f9` |

El fixture de actualización usa el mismo payload y AppId con
una versión inferior del instalador. Permite crear historial
nativo antes de actualizar. No representa una versión publicada
ni una migración desde una versión histórica de Codex.
Los tres archivos, el manifiesto, la procedencia, los avisos y
el recibo del constructor se conservan juntos en
`dist/candidates/PyxCybSim-1.2.0-p1-oi3-native-rc1/`.

## Comandos y recibos

Las ejecuciones de host usaron `conda run --no-capture-output -n
om_env python`. Los logs están en `notes/agent-runs/2026-11-29/`.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label p1_oi3_build --review-after 60 --hard-timeout 1800 -- python tools/agent/build_release_candidate.py --candidate PyxCybSim-1.2.0-p1-oi3-native-rc1 --repackage-from dist/candidates/PyxCybSim-1.2.0-p1-d2-jsonl-offline-rc1 --overlay-policy packaging/p1_oi3_native_overlay.json --iscc '<ISCC.exe local>' --upgrade-fixture-version 1.1.99
```

| Ejecución | Resultado |
| --- | --- |
| `env_check.py` | 0, `p1_oi3_env_130323.log`. |
| Constructor canónico e inventario | 0, `p1_oi3_build_130537.log`. Inno preflight devolvió 1 al mostrar el banner reconocido. El probe con Python embebido, las dos compilaciones, el inventario y las equivalencias devolvieron 0. |
| Regresión de release, Assistant, protocolo y ciencia | 0, 331 aprobadas, `pytest_sandbox_tests_test_release_candidate.py_tests_test_documentary_repackaging.py_tests_test_d2_installer_c_131343.log`. |
| Suite Qt Windows de Codex con 0.167.1 | 0, 7 aprobadas, `pytest_sandbox_tests_gui_test_workbench_codex_native.py_131343.log`. |
| `check_notes_lifecycle.py` | 0, `p1_oi3_lifecycle_140343.log`. |
| `git diff --check` | 0. |

La primera combinación de ambas suites devolvió 1 después de
333 aprobadas. Reutilizó el `QApplication` offscreen y falló
la comprobación de plataforma Windows de A1 antes de ejecutar
ese caso. La repetición separada conserva los dos resultados
y la verificación de que Qt no modificó sus ajustes en el host.

El primer intento de invitado devolvió 1 antes de ejecutar el
arnés por `0x80070520`, con el inicio de sesión aún pendiente.
La invocación siguiente esperó únicamente ese estado transitorio.
El invitado `guest-e0c7baf8` acreditó el arranque de ambos formatos
sin Codex, la instalación limpia D2, detección y provisión.
Después devolvió 1 porque Windows PowerShell interpretó una línea
de stderr del proveedor sintético como `NativeCommandError`.
La corrección separó stdout, stderr y código de salida del proceso.
Las comprobaciones del Python embebido usan rutas explícitas a los
scripts de prueba, respetando su aislamiento importable.
Los dos intentos conservaron íntegros sus recibos y el inventario
final de Windows Sandbox vacío. El candidato congelado no cambió.

| Intento de Sandbox | Recibo y alcance |
| --- | --- |
| `guest-ebeedfb4` | `p1_oi3_guest_131413.log`, salida 1 por inicio de sesión pendiente. |
| `guest-e0c7baf8` | `p1_oi3_guest_131446.log`, salida 1 de captura PowerShell. |
| `guest-588c604d` | `p1_oi3_guest_131949.log`. El wrapper devolvió 0 con `exit.txt` vacío y no se emitió un recibo completo. El paso D1 devolvió 1 tras la aprobación y antes de una continuación del proveedor. Git había informado la propiedad del repositorio desechable. Este intento no acredita el turno completo. |
| `guest-ecf58116` | `p1_oi3_guest_132929.log`, salida 1. D1 mantuvo la aprobación 212,03 s. Codex rechazó el terminal del fixture por faltar `usage.total_tokens` en `response.completed`. |
| `guest-e74da2cd` | `p1_oi3_guest_133817.log`, salida 1. El turno largo y la cancelación D1 pasaron. La reasociación posterior se agotó en el arnés por un botón Qt eliminado durante la confirmación. No se consideró un PASS completo de este invitado. |

Se acotó la configuración de Git al repositorio sintético
en el propio comando. El arnés comprueba el código de salida
numérico y la presencia del recibo completo antes de admitir PASS.
Se conserva stderr de Codex y el error del terminal para
distinguir transporte, runtime y arnés.
El fixture corregido incluye `total_tokens` y coincide con el
esquema de Codex 0.167.1. La revisión independiente comprobó la
causa y el cambio del fixture. Los bytes del candidato no
cambiaron en las repeticiones.

Para la comprobación de continuidad se activa la acción nativa
de reasociación y se devuelve una respuesta afirmativa de fixture
al diálogo de confirmación. El arnés comprueba su título, sus
opciones y que la decisión predeterminada sigue siendo cancelar.
El controlador puede reutilizar los controles ya completados
en otro invitado del mismo par mediante `-PriorEvidence`.
Antes verifica los SHA-256 del par, los recibos del turno largo
D1 y la instalación limpia, el arranque sin Codex y la retirada
de D2. Conserva sus huellas y no reutiliza el hilo ni el estado
interno del invitado anterior.

## Evidencia D1

El turno largo de `guest-e74da2cd` se ejecutó con los módulos
de Workbench, core, NumPy y SciPy dentro del ZIP extraído y su
Python embebido, sin checkout ni Conda. Duró **239,78 s** con
21 POST para el turno completo, 20 resultados nativos y
47 ítems en la continuación final. El POST 22 corresponde al
turno independiente cancelado. Pasaron lectura, edición de
dos ficheros, shell, Python, Git local, unittest, aprobación,
denegación, cancelación, diff, Review only y Undo. La espera
de aprobación alcanzó 212,02 s. Los terminales fueron
`completed` e `interrupted` según correspondía.

`guest-a582afd4` inició un hilo persistente en D1, cerró
Workbench y trasladó el portátil a `C:\O\moved-d1`. El
siguiente proceso arrancó con el Python embebido de esa
ubicación. Reasoció y reabrió el mismo identificador de hilo,
conservó un marcador de la primera instrucción y mantuvo
`gpt-6.1-sol` y esfuerzo `low`. Los módulos se resolvieron
desde el payload trasladado y su verificación de equivalencia
devolvió 0.

## Evidencia D2 y cierre de Sandbox

El instalador 1.2.0 acreditó una instalación limpia en HKCU,
arranque sin Codex, equivalencia con D1 y retirada. En el
invitado final, el fixture 1.1.99 inició un hilo nativo.
La actualización a 1.2.0 y la reinstalación arrancaron
procesos nuevos del Workbench instalado y reabrieron ese
mismo hilo. El proveedor sintético recibió los marcadores de
las instrucciones previas, con el mismo modelo y esfuerzo.
Los identificadores de D1 y D2 fueron distintos y se usaron
proyectos externos distintos. Los módulos de D2 se resolvieron
desde su payload con Python embebido, sin checkout ni Conda.

El turno largo de D2 tras la actualización duró **240,47 s**.
El turno completo usó 21 POST, 20 resultados de herramientas
nativas y 49 ítems en la continuación final. El POST
adicional corresponde al turno cancelado. La espera
de aprobación alcanzó 212,05 s. Pasaron lectura, edición
multiarchivo, shell, Python, Git local, unittest, aprobación,
denegación, cancelación, diff, Review only y Undo.
El terminal del turno largo fue `completed`. El del turno
cancelado fue `interrupted`.

Las verificaciones instaladas exigieron los 18 000 archivos
del ZIP más únicamente el ejecutable y los datos de
desinstalación de Inno. Tras desinstalar D2 se retiraron el
registro y los archivos de propiedad del instalador. Se
mantuvieron por huella los archivos de proyecto externos,
los historiales y sus referencias. También se mantuvieron
una preferencia personal de 300 minutos y el runtime opcional
provisto fuera del árbol del producto.

La ejecución final devolvió 0 en
`p1_oi3_continuity_134922.log`. El recibo
`guest-a582afd4/evidence/qualification.json` enlaza las
verificaciones al par congelado. `guest-final-processes.json`
y `host-final-inventory.json` quedaron vacíos. Las huellas
de ambos candidatos y las baselines D1 y D2-A volvieron a
coincidir al cierre.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label p1_oi3_continuity --review-after 60 --hard-timeout 1750 -- pwsh.exe -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-29/p1-oi3/run-guest.ps1 -Candidate dist/candidates/PyxCybSim-1.2.0-p1-oi3-native-rc1 -RuntimeDirectory '<runtime WinGet local 0.167.1>' -GitFixture notes/agent-runs/2026-11-24/f4r-rc7-installed/runtime.zip -PriorEvidence notes/agent-runs/2026-11-29/p1-oi3/guest-e74da2cd/evidence
```

El dictamen se limita a Windows Sandbox sin red externa, con
loopback IPv4 sintético y Codex oficial 0.167.1. El consumo
de OAuth e inferencia remota fue cero. La revisión
independiente validó el inventario, recalculó por separado las
huellas de las 18 entradas del invitado final y cotejó los
recibos acumulados de ambos formatos. Los cambios versionados son el
launcher, el servicio de runtime, el overlay, la prueba focal,
este informe y el roadmap.
