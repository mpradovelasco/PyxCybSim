# Recuperación offline de admisión de C2.2

El [cierre instrumental](#cierre-instrumental--1-de-diciembre-de-2026)
obtuvo **PASS técnico**. Los dos intentos anteriores se conservan a
continuación.

**C2.2 — Recuperación offline: AUTHOR APPROVED.** El autor aceptó el
PASS de `bcd281d7589611c6847112a9aa8a4feffc69910c`, incluida la
instalación genuina del D2 RC2, la equivalencia de 18 004 archivos, los
ocho campos completos, las pruebas focales, la revisión independiente y
la limpieza. El bloqueo previo de infraestructura queda **RESUELTO**.
Solo se repetirá la recuperación offline si cambia un insumo o falla
una precondición posterior. La
[continuación de cuenta y catálogo](../design/assistant_agentic_roadmap_p0.md#próximo-prompt-definitivo--c22-cuenta-y-catálogo-sin-turno)
requiere autorización separada y consentimiento personal del titular.
C2.3 y cualquier `turn/start` siguen sin autorización. D2-L Live
histórico sigue **PARTIAL**. Versión efectiva **1.2.0**, objetivo **1.3.0**.

**Primer intento, BLOCKED técnico · 1 de diciembre de 2026.** El instalador Inno original
de D2-L RC2 se ejecutó una vez como usuario estándar en Windows Sandbox y
registró una instalación por usuario satisfactoria. El arnés terminó antes
de acreditar el payload instalado y las comprobaciones offline. El bloqueo
corresponde a la calificación instalada. La ejecución no identificó un fallo
funcional del candidato.

## Admisión e identidades

Worktree `notes/worktrees/a1-supervised-linear` y rama
`codex/authenticated-product-integration`. HEAD de entrada
`03dd1a8c5aa19188258236d746509f284423c97a`, limpio. Versión efectiva
**1.2.0** y objetivo **1.3.0**. `env_check.py` en `om_env` devolvió 0 con
cero fallos requeridos. Los imports aislados de Core y Workbench resolvieron
al worktree. Ruff era opcional y no estaba instalado. La CLI de Windows
Sandbox estaba disponible y el host informó hipervisor activo, build 26300.

`run-c4bad889/identities.log` coteja 19 rutas, seis miembros del ZIP de
Codex oficial 0.167.1 y los cuatro del proyecto sintético.

| Identidad | SHA-256 |
| --- | --- |
| Inno D2-L RC2 | `a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd` |
| D1 RC2, referencia de equivalencia | `ad98694c84db2b0741e108777bc56e2e338a036ac0290642327d70f137db052c` |
| Manifiesto portátil | `0a00ac58b14219065b22f72f1355a5b31e5f6747f6144134150dfe1cdf718832` |
| Manifiesto del candidato | `d58d76ef3ad7c7154b6decf8a67f09b5535ad12066ba197f0b005ce83c5634b1` |
| ZIP de Codex y cinco binarios auxiliares | `c6833f72bc789b3623c26de6d0119fe7b866bc7afceff199b52953c6c2301bb9` |
| ZIP con cuatro archivos sintéticos | `4f9d2b69598607c3bf73f853d53cb969f4d7eec4b92358650c694060cb0d9f93` |
| Tarea corregida, fixture y copia congelada | `71d2857e6a14884acf6636af65e0e843a8372142442ea2fe6ee139ecb5645441` |
| Observador `capture.py` | `6bd022f1ae30c22a3a877880127c3f63e8383bc2381f7b168def2d1a6c950006` |

Los manifiestos y esquemas v2 se cotejaron por huella. La prueba de
equivalencia debía contrastar los 18 004 archivos **del árbol instalado**
con el D1 congelado. Esa comprobación sigue pendiente.

## Ejecución y evidencia

El primer arranque quedó a la espera de la conexión de escritorio. Se
comprobó el canario del canal `wsb exec --raw` y se cerró el invitado antes
de iniciar al coordinador. La CLI devolvió `0x8007139F` al repetir la
sonda previa al bootstrap tras el cierre. El inventario quedó vacío. En el
segundo arranque se habilitó el escritorio en paralelo y se trataron las
respuestas transitorias `0x80070520` mientras se iniciaba la sesión local.

La configuración XML de ambos invitados deshabilitó la red, el
portapapeles, la GPU virtual y las redirecciones de audio, vídeo e
impresora. Las tres carpetas del host se montaron con
`ReadOnly=true`. El segundo invitado notificó cero rutas por defecto
externas. El actor comprobó el usuario estándar y el perfil recién creado
antes de ejecutar Inno. Las sondas acreditaron esos dos controles mediante
los centinelas del actor. Las comprobaciones posteriores de la cuenta
Codex quedaron pendientes.

El actor estándar verificó la huella del instalador copiado en el
invitado antes de lanzarlo. El comando ejecutado fue

```text
C:\D2L\Inputs\PyxCybSim-1.2.0-p1-d2l-offline-rc2-installer-win64.exe /CURRENTUSER /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=C:\D2L\Product /LOG=C:\D2L\ActorEvidence\inno.log
```

El canal de recibos solo devolvió enteros de un esquema fijo, verificados
con SHA-256. El recibo principal quedó en etapa 4, código 1 del coordinador,
con error en la llamada a `Start-Process @actorOptions`. El actor sí llegó
a ejecutar Inno. El diagnóstico adicional bajo
`run-c4bad889/installation-observation.log` conserva los comandos y las
máscaras de las dos consultas.

| Observación | Resultado |
| --- | --- |
| Código del wrapper de cada consulta WSB | 0 |
| Consulta de centinelas | 71. Actor estándar, perfil nuevo, log Inno y recibo presentes |
| Consulta posterior de Inno | 3864. Actor 24, archivo de código Inno presente, Python embebido presente y dos marcadores Inno confirmados |
| Marcadores del log Inno | `Installation process succeeded.` y `Administrative install mode: No` |
| Código Inno | Nulo en el recibo principal. La rama que produjo actor 24 exige que el actor haya leído 0 de Inno antes de continuar. El valor del archivo no se leyó desde el host |
| Códigos del coordinador y del supervisor | 1 y 1 |
| Procesos supervisados restantes y cierre | Cero procesos de producto/runtime en el filtro del coordinador. `wsb stop` 0 y `wsb list --raw` vacío |

El arnés esperaba `Administrative install mode: False` y el registro
real decía `No`. Esa diferencia explica el código 24 del actor. El log
Inno completo quedó dentro del invitado por el aislamiento del ensayo.
Solo se conservaron los indicadores verificados. El recibo principal
conserva los nulos de los campos que el coordinador no obtuvo. Su
SHA-256 es
`ce9777762ba88044f88d6b281b89074fdd18dde46f8655600ddf3b65cfe7b911`.
Se destruyó el invitado tras recoger el recibo. Se respetó el límite de una
ejecución del instalador en este incremento.

## Validación y omisiones

| Comando | Código | Evidencia |
| --- | --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` | 0 | `env-check.log` |
| `conda run --no-capture-output -n om_env python -I -B -c "import core.models_py as c; import gui.pyxcybsim_workbench as w; print(c.__file__); print(w.__file__)"` | 0 | `admission-imports.log` |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths notes/agent-runs/2026-12-01/c2-1-local-capture/test_capture.py` | 0 | `observer-synthetic.log`. Ocho pruebas del observador, cero deseleccionadas |
| `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label c2-2-offline-recovery --review-after 60 --hard-timeout 840 -- pwsh.exe -NoProfile -File notes/agent-runs/2026-12-01/c2-2-offline-recovery/run-guest.ps1` | 1 en ambos intentos | `c2-2-offline-recovery_102403.log` y `c2-2-offline-recovery_102628.log`. Sin timeout |
| Parser PowerShell y `ast.parse` de la receta corregida | 0 | Comprobación estática. Receta corregida sin ejecución en invitado |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` | 0 | `notes-lifecycle.log` |
| `git diff --check` | 0 | Higiene del cambio documental |

No se ejecutaron la equivalencia del árbol instalado, los imports del
intérprete instalado, la carga de Help y avisos, la consulta Rehearsal de
cuenta y perfil MXC, ni el control de correlación y redacción desde
Python del D2 recién instalado. Las ocho pruebas locales sí cubrieron
correlación, redacción y distinción entre código entero, ausente, nulo e
inválido. La prueba histórica C2.1 con Codex real y proveedor simulado
mantiene su propia evidencia.

## Receta conservada y revisión

Los recibos y la receta quedan en
`notes/agent-runs/2026-12-01/c2-2-offline-recovery/`. Los subdirectorios
`run-847c7b8f` y `run-c4bad889` conservan la configuración, los scripts
de invitado y sus resultados. El script de lanzamiento en la raíz y los
adaptadores adyacentes incorporan la corrección estática. El launcher
inicia la conexión de escritorio en paralelo. El coordinador espera el
centinela numérico del actor y el comprobador de Inno reconoce
`Administrative install mode: No`. La receta corregida requiere una
ejecución nueva para acreditar el proceso completo.

Tras una nueva autorización, desde la raíz limpia del worktree se
ejecutará el mismo comando supervisado de la tabla. El launcher comprueba
hashes, inventario inicial y un canario numérico antes de iniciar el único
actor. Tras Inno, el actor ejecuta `verify_payload_equivalence.py` con
`--allow-extra unins000.exe --allow-extra unins000.dat`, después
`qualify.py` con Python embebido. Este último separa Rehearsal real
sin despacho y los eventos fabricados servidos por HTTP en loopback.
El cierre exige códigos numéricos de Inno, actor y coordinador, recibo
con checksum, cero procesos supervisados y lista vacía. Se detiene ante
cualquier condición material incumplida.

La revisión independiente cotejó las 19 rutas, los seis miembros del
runtime y los cuatro del proyecto, recalculó el checksum del recibo,
revisó aislamiento y cierre, reconcilió los códigos y confirmó el
diagnóstico del arnés. Su dictamen es favorable a **BLOCKED**.

Consumo de login, OAuth, inferencia remota, turnos autenticados y resets
reales igual a cero. C1 y C2.1 siguen aceptados en sus alcances. D2-L Live
histórico sigue **PARTIAL**. Cuenta y catálogo de C2.2 continúan
pendientes. C2.3 sigue sin autorización.

## Reejecución autorizada · 1 de diciembre de 2026

**PARTIAL técnico de la recuperación.** La instalación y todas las
aserciones de calificación offline terminaron en el invitado nuevo. La
exportación de ocho campos de calificación quedó incompleta. La admisión
C2.2 sigue **BLOCKED** para avanzar a cuenta y catálogo con este recibo.

Se partió del HEAD limpio `897e957a5521a859a3280d37581d6bfc98b40954` en la
misma rama y versión. `om_env` e imports aislados resolvieron al worktree.
`run-9382977a/identities.log` contiene 29 cotejos válidos, con las 19 rutas
y los diez miembros de ZIP indicados en la matriz anterior. Se ejecutó
una sola vez el mismo comando Inno, con usuario nuevo y estándar, sin
red externa ni portapapeles y con los tres mapas en solo lectura.

| Control | Resultado acreditado |
| --- | --- |
| Inno original | Código 0 exportado. Marcadores de éxito y modo por usuario confirmados |
| `verify_payload_equivalence.py`, mediante Python embebido | Código 0. 18 004 archivos byte a byte. Dos excepciones permitidas, `unins000.exe` y `unins000.dat` |
| `qualify.py`, mediante Python embebido con `-I -B` | Código 0. `qualify.json` presente, según la sonda de hitos |
| Actor estándar | Código 0 exportado |
| Coordinador, launcher y supervisor | Código 1, salida ordinaria. Fallo en la línea 153 del `guest.ps1` ejecutado, antes de leer `qualify.json` |
| Cierre y aislamiento | Cero rutas externas por defecto. Cero procesos remanentes del conjunto verificado. `wsb stop` y conexión de escritorio 0. Inventario final vacío |
| Integridad del recibo | SHA-256 `028adb897aa824c950b62b3a295bf1f76b75eac09c74e467b251f5600432934c` verificado de forma independiente |

La sonda local transmitió solo una máscara de hitos. Al empezar observó
`7`, correspondiente a los centinelas de usuario estándar y perfil nuevo
y al log Inno. Tras la calificación observó `4095`, correspondiente a los
doce hitos, incluidos código Inno, equivalencia, código de Python,
`qualify.json` y recibo binario. Ambos diagnósticos WSB terminaron con
código de wrapper 0. `qualify.py` solo llega a escribir el JSON y salir
con 0 después de comprobar imports desde el árbol instalado, Qt Windows,
Git limpio y sin remotos, Help y avisos, los seis esquemas científicos y
Codex oficial 0.167.1. El mismo recorrido comprueba el perfil MXC, stdio,
`workspace-write`, `on-request`, keyring y exclusión de `CODEX_HOME`,
así como `account/read(refreshToken:false)` sin cuenta y Rehearsal sin
despacho. La captura offline pasa los eventos fabricados por loopback y
exige un código sintético 7, correlación con un recibo fabricado y
redacción de los canarios. Esa prueba no crea hilos ni turnos y preserva
la distinción entre código del evento y estado terminal. Los seis esquemas
se comprobaron en el producto instalado sin despachar herramientas.

El coordinador intentó analizar `qualification-stdout.log` aunque
`qualify.py` había devuelto 0. El log de diagnóstico estaba vacío y
`Get-Content -Raw` produjo `$null`. La llamada a `Regex.Match` falló
antes de leer el JSON. El recibo exportado conserva como nulos los ocho
campos de Help, herramientas, Rehearsal y captura. El éxito del proceso
y sus aserciones está acreditado por sus códigos y el código ejecutado.
El JSON interno se perdió al destruir el invitado y sus valores no se
volcaron al recibo como resultados medidos.

La receta local se corrigió para leer el log de diagnóstico solo ante
un exit de calificación no cero y aceptar contenido vacío. Se reprodujo
`ArgumentNullException` con la ruta anterior y se comprobaron tres casos
con la rama corregida, extraída del script PowerShell. Éxito con log vacío,
fallo con log vacío y fallo con línea diagnóstica. Código 0, sin volver a
ejecutar Inno. La corrección sigue pendiente de una verificación completa
del canal de exportación en invitado bajo autorización separada.

| Validación de la reejecución | Código | Registro |
| --- | --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` e imports con `python -I -B` | 0 | Admisión de la reejecución |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths notes/agent-runs/2026-12-01/c2-1-local-capture/test_capture.py` | 0 | `retry-observer.log`. Ocho pruebas, cero deseleccionadas |
| `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label c2-2-offline-recovery-retry --review-after 60 --hard-timeout 840 -- pwsh.exe -NoProfile -File notes/agent-runs/2026-12-01/c2-2-offline-recovery/run-guest.ps1` | 1 | `c2-2-offline-recovery-retry_115908.log` y `run-9382977a/guest-receipt.json` |
| `pwsh.exe -NoProfile -File notes/agent-runs/2026-12-01/c2-2-offline-recovery/test-qualification-diagnostic.ps1 -Evidence notes/agent-runs/2026-12-01/c2-2-offline-recovery/run-9382977a` | 0 | `run-9382977a/diagnostic-projection-control.log` |
| Cotejo SHA-256 del recibo, configuración XML e inventario | 0 | `run-9382977a/audit-receipt.log` |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` y `git diff --check` | 0 | `retry-notes-lifecycle.log` e integridad Git |

Revisión independiente favorable a **PARTIAL**. Confirmó las identidades,
el checksum, el aislamiento, el cierre y la separación entre las
aserciones satisfechas y los campos sin exportar. No hubo login, OAuth,
inferencia remota, turnos autenticados ni resets reales. D2-L Live
histórico sigue **PARTIAL** y C2.3 sigue sin autorización. La versión
efectiva se mantiene en **1.2.0**, con objetivo **1.3.0**.

## Cierre instrumental · 1 de diciembre de 2026

**PASS técnico de la recuperación offline.** El autor aceptó el **PARTIAL**
de `6479ec67020ab506fce5345b781a9cdd42c064c3` y autorizó resolver la
exportación. La primera de las dos pasadas permitidas fue suficiente. Se
conservan íntegros los recibos de los intentos anteriores.

La pasada `run-0fe765ec` partió de ese HEAD limpio en
`codex/authenticated-product-integration`. Los 29 cotejos de identidad
volvieron a coincidir y los imports de `om_env` resolvieron al worktree.
El instalador Inno D2-L RC2 original, con SHA-256
`a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd`,
se ejecutó una vez con el comando Inno documentado en este informe.
El invitado nuevo tenía el portapapeles y la red externa deshabilitados,
cero rutas externas por defecto y tres mapas de solo lectura. El perfil
era nuevo y el instalador se ejecutó como usuario estándar.

La equivalencia con el D1 congelado verificó **18 004 archivos byte a
byte**, con `unins000.exe` y `unins000.dat` como únicas excepciones
del instalador. `qualify.py` se ejecutó con el Python embebido
mediante `-I -B`. Comprobó que Qt era Windows, los imports resolvían al
producto instalado, el proyecto sintético estaba limpio y sin remotos,
y Help y avisos cargaban desde el producto. El Rehearsal con Codex
oficial 0.167.1 verificó stdio, perfil MXC `pyxcybsim-managed`, keyring,
proveedor integrado, exclusión de `CODEX_HOME`, `workspace-write` y
`on-request`. La cuenta estaba ausente y el perfil temporal se retiró al
cerrar Rehearsal.

| Campo del contrato | Valor | Procedencia del resultado |
| --- | ---: | --- |
| `help_topics` | 18 | Índice instalado y temas cargados con el proyecto sintético activo |
| `scientific_tools` | 6 | Esquemas de herramientas del producto instalado, comprobados por nombre, sin despacho |
| `rehearsal_account_reads` | 1 | Una solicitud real `account/read(refreshToken:false)` sin cuenta |
| `readonly_rehearsal` | 1 | El observador de Rehearsal solo admitió inicialización, configuración y lectura de cuenta |
| `synthetic_loopback_requests` | 1 | Una petición al proveedor HTTP simulado en el loopback del invitado |
| `synthetic_command_exit` | 7 | Campo entero del evento fabricado de `python_unittest`, conservado por `capture.py` |
| `synthetic_correlated` | 1 | Correlación de hilo, turno e ítem fabricados con el recibo de Workbench |
| `synthetic_redacted` | 1 | Canarios de token y URL excluidos de la proyección con el observador aprobado |

Los ocho campos se exportaron como enteros y se cotejaron con el
contrato. El código 7 pertenece al evento fabricado. El instalador,
`verify_payload_equivalence.py`, `qualify.py`, el actor, el coordinador,
el launcher y el supervisor devolvieron **0** cada uno. Los códigos de
WSB para arranque, canario, bootstrap, parada y cierre de la conexión
también fueron 0. Se conservó en el log el `0x80070520` transitorio del
arranque, recuperado antes del canario. El inventario final estaba vacío
y el invitado registró cero procesos remanentes del conjunto verificado.

El recibo binario proyecta solo los campos numéricos de `fields.txt`.
La auditoría local recalculó su SHA-256
`0687fbc3a16c4bcd9978a0a3ee7e43b7a59d667a6f3a7da7982dde6c0fb64b05`,
comprobó el XML y cotejó los ocho valores. El diagnóstico se clasificó
como log vacío (`qualification_diagnostic_state=1`) y sin línea de
error. Esa condición por sí sola carece de valor probatorio. El
coordinador requiere códigos explícitos y el JSON de calificación
completo, válido y conforme antes de publicar éxito.

### Comandos y recibos del cierre

Los scripts y recibos se conservan bajo
`notes/agent-runs/2026-12-01/c2-2-offline-recovery/`.
Desde la raíz del worktree, `$r` representa ese directorio.

| Comando | Código | Evidencia |
| --- | ---: | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` | 0 | `close-env.log` y `close-imports.log` para la sonda de imports aislados |
| `pwsh.exe -NoProfile -File "$r/test-receipt-export.ps1" -Evidence $r` | 0 | `close-preflight-export.log`. 15 casos, ida y vuelta y alteración de checksum rechazada |
| `powershell.exe -NoProfile -File "$r/test-receipt-export.ps1" -Evidence $r -ProjectionOnly` | 0 | `close-preflight-windows-powerShell.log`. 15 casos bajo el motor del invitado |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths notes/agent-runs/2026-12-01/c2-1-local-capture/test_capture.py` | 0 | `close-observer.log`. Ocho pruebas, cero deseleccionadas |
| `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label c2-2-offline-recovery-close --review-after 60 --hard-timeout 840 -- pwsh.exe -NoProfile -File "$r/run-guest.ps1"` | 0 | `c2-2-offline-recovery-close_121727.log` y `run-0fe765ec/lifecycle.log` |
| `conda run --no-capture-output -n om_env python -I -B "$r/audit-complete-receipt.py" "$r/run-0fe765ec"` | 0 | `run-0fe765ec/audit-complete-receipt.log` e inventarios |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py` y `git diff --check` | 0 | `close-notes-lifecycle.log` e integridad Git |

La prueba focal cubrió log ausente, vacío, incompleto y válido, además
de evidencia contradictoria, ausente, incompleta, nula, mal tipada o con
un control fallido. El transporte local probó también que una propiedad
adicional con un canario no se exporta. La receta corregida y el
snapshot empleado se conservan junto a los recibos. La revisión
independiente de la pasada final confirmó la procedencia de los ocho
campos, la integridad del recibo, el aislamiento y el cierre.

El alcance acreditado es la admisión offline de RC2. Los esquemas
científicos se verificaron sin ejecutar herramientas científicas y el
ejercicio de captura utilizó eventos fabricados. Quedan pendientes
cuenta y catálogo real de C2.2, sujetos a autorización y consentimiento
separados. Presupuesto real consumido de login, OAuth, inferencia,
turnos y resets igual a cero. C2.3 sigue sin autorización y D2-L Live
histórico sigue **PARTIAL**. La versión efectiva continúa en **1.2.0**,
con objetivo **1.3.0**.
