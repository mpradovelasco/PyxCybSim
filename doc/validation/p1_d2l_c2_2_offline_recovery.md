# Recuperación offline de admisión de C2.2

**BLOCKED técnico · 1 de diciembre de 2026.** El instalador Inno original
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
