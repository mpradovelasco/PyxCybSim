# C2.2 · Admisión de cuenta y catálogo sin turno

**C2.2 — AUTHOR APPROVED · 2026-12-01.** El autor aceptó el PASS
técnico de `70180d2b73f3b04d2b0903967f7232a21fa53dbd`, la
revisión independiente y los recibos. La aceptación cubre el D2-L
RC2 genuino instalado y los 18 004 archivos verificados, el login
autorizado, la cuenta y el ámbito confirmados, el catálogo real,
`openai / gpt-6.1-sol / low / native`, el logout, la ausencia
posterior de cuenta y la limpieza. El ensayo registró cero hilos,
turnos, inferencia y resets. El modelo efectivo sigue pendiente.

La [pasada conectada con excepción de red](#cuenta-y-catálogo-real-con-excepción-autorizada--1-de-diciembre-de-2026)
obtuvo **PASS técnico**. Se conservan a continuación los dos dictámenes anteriores.

La [continuación autorizada](#continuación-autorizada--1-de-diciembre-de-2026)
quedó **BLOCKED** por la frontera de egreso. El dictamen de la admisión
original se conserva a continuación.

**C2.2 — BLOCKED EN ADMISIÓN: AUTHOR ACCEPTED · 01-12-2026.**
El autor aceptó el dictamen del commit local
`0e627a21531b5a169b9ab0cfc94df42592f8452b` y la revisión independiente
favorable. El entorno D2-L RC2 instalado exacto no pudo verificarse en
las ubicaciones autorizadas disponibles. El bloqueo corresponde a ese
prerrequisito de admisión. La fase se detuvo antes de solicitar
consentimiento personal y no acreditó un fallo funcional del producto.
Se conservan las aceptaciones C1 y C2.1, las huellas, los recibos y
los resultados sintéticos. D2-L Live histórico sigue **PARTIAL**.
C2.3 sigue sin autorización.

La admisión partió de `333fe3833f4ec315bc27f5b1cc15d97b11ff8d52` en la
rama `codex/authenticated-product-integration`, con worktree limpio,
versión efectiva 1.2.0 y objetivo 1.3.0. El presupuesto consumido fue
cero login, OAuth, inferencia, hilos, turnos, resets y reenvíos.

## Evidencia nueva

| Control | Resultado |
| --- | --- |
| Identidad RC2 | Coinciden el instalador D2, SHA-256 `a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd`, los manifiestos y el archivo portátil. La auditoría en lectura confirmó 18 004 rutas Windows únicas y 154 miembros del lock matemático. |
| Insumos, runtime y esquema | Coinciden el ZIP del proyecto, sus cuatro miembros, la tarea corregida `71d2857e6a14884acf6636af65e0e843a8372142442ea2fe6ee139ecb5645441`, el ZIP autoritativo de Codex oficial 0.167.1 y sus seis binarios. Los archivos v2 cotejados incluyen cuenta, catálogo, turno y fin de ítem. |
| Observador | `capture.py` conserva la huella `6bd022f1ae30c22a3a877880127c3f63e8383bc2381f7b168def2d1a6c950006`. En `om_env` pasaron las ocho pruebas de carga, correlación, códigos ausentes y redacción con eventos sintéticos. Cero omitidas o deseleccionadas, QSettings intacto. Este control precede a la verificación del observador con el Python embebido del entorno objetivo. |

## Bloqueo de admisión

- `wsb.exe list --raw` devolvió código 0 e inventario vacío. El Python
  embebido de la ruta histórica `C:\D2L\Product` tampoco está presente
  en el host.
- La instalación por usuario visible en el host contiene Python
  embebido, pero su `assistant_workspace_agent.py` tiene SHA-256
  `4132289131d626c6cb87d2d58c7c2be52572b809253c174c16ec7e1dc7aa084f`.
  El mismo archivo del payload RC2 congelado tiene
  `16ca4ba6e82c84283091edbc1c912e6d0522217ddc52c02ed2bb9ef7a4192b60`.
  La diferencia descarta esa instalación como entorno RC2.
- El portátil de RC2 disponible acredita la identidad del payload. El
  [ensayo C2.1](p1_d2l_c2_1_local_capture.md) acredita su ejecución
  reubicada con proveedor local simulado. El [recibo D2
  instalado](p1_d2l_live.md) sigue siendo evidencia histórica. Para
  la repetición D2-L se requiere un entorno instalado RC2 exacto,
  por usuario estándar y con perfil nuevo. No se lanzó el instalador
  ni se reutilizó la instalación del host o el portátil para la cuenta.

Quedaron sin ejecutar en el entorno objetivo la verificación del
lanzador y del observador embebido, el proyecto Git limpio sin remotos,
y la comprobación efectiva de stdio, perfil y permisos. Sus recibos
de C1 y C2.1 permanecen como antecedentes. No se solicitó consentimiento
personal ni se accedió a una cuenta. Permanecen pendientes la identidad
y el ámbito del titular, `account/read(refreshToken:false)`, `model/list`
y `config/read`. La disponibilidad de `gpt-6.1-sol` con `low` y la
configuración `openai` con `native` quedan sin comprobar en vivo.

El inventario inicial y final de Sandbox quedó vacío. No se abrió un
invitado ni se inició Workbench o app-server en esta fase. Logout no
aplicó, porque no se abrió una sesión de cuenta.

## Comandos y recibos

Recibos locales en `notes/agent-runs/2026-12-01/c2-2-account-catalog/`.

| Control | Código y recibo |
| --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` y sonda de imports con `python -I -c` | 0 ambos, `env.log`. Python 3.12.16, PySide6 6.11.3 y Core y Workbench procedentes del worktree. |
| `Get-FileHash -Algorithm SHA256` y lectura de miembros en streaming | 0, `identities.log` y `observer-runtime.log`. Se cotejaron RC2, fixtures, el runtime completo y el observador. |
| Auditoría histórica `audit_candidate.py` en `om_env` | 0, `candidate-audit.log`. |
| `tools/agent/run_tests.py --scope sandbox --paths` sobre el oráculo C2.1 | 0, `observer-synthetic.log`. Ocho pruebas sintéticas en host. Comando, opciones y log hijo registrados por el wrapper. |
| Inventario Sandbox, presencia de Python embebido y comparación de huellas | 0, `target-environment.log`. La comprobación terminó normalmente y descartó el entorno localizado por identidad distinta. |
| Ciclo de notas, `git diff --check` y estado final | 0, `documentation.log` y `git-final.log`. |

**Revisión independiente favorable al dictamen BLOCKED.** El revisor
cotejó los recibos de identidad y disponibilidad y distinguió el
entorno portátil histórico del D2 instalado. Entre los entornos
comprobados no se identificó un D2-L RC2 instalado exacto y autorizado.
La comprobación de cuenta quedó sin alcanzar. El consentimiento
personal sigue pendiente.

El [prompt propuesto para recuperar la admisión](../design/assistant_agentic_roadmap_p0.md#próximo-prompt-propuesto--recuperación-de-admisión-de-c22)
se limita a instalar el D2 original y verificarlo offline en un
invitado desechable. La preparación del invitado requiere autorización
expresa. El consentimiento personal, el login y las lecturas sin turno
siguen siendo decisiones separadas de esa recuperación. La autorización
del despacho corresponde a C2.3.

## Continuación autorizada · 1 de diciembre de 2026

**BLOCKED antes del consentimiento.** Las identidades de RC2 se
verificaron. La frontera de egreso requerida para un invitado conectado
quedó sin acreditar. El autor autorizó conectividad externa solo para
la autenticación oficial y las consultas de cuenta y modelos, con red
deshabilitada para las herramientas del agente.

La admisión partió de `acbe94addf942344792bba15e1b19f3dd36ad17d` en la
rama `codex/authenticated-product-integration`, con worktree limpio,
versión efectiva **1.2.0** y objetivo **1.3.0**. Se validaron 19 archivos
y diez miembros de ZIP, incluidos el Inno original
`a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd`,
el D1 de referencia, los manifiestos, Codex oficial 0.167.1 y los cinco
binarios auxiliares, los esquemas, el fixture de cuatro archivos, la
tarea corregida y el observador. El Python de `om_env` importó Core y
Workbench desde el worktree.

### Frontera de egreso

- La receta aprobada y su recibo `run-0fe765ec` acreditan
  `Networking=Disable`, cero rutas externas por defecto, portapapeles
  deshabilitado y tres mapas de solo lectura. El arranque del ensayo
  Live histórico usó `Networking=Enable` con un canal de copia
  privado. Ese recibo no acredita filtrado de egreso.
- `Networking=Enable` conecta Windows Sandbox al conmutador
  predeterminado. La configuración documentada ofrece activar o
  desactivar la red, y el comando de inicio de sesión se ejecuta
  después de iniciar sesión. Cambiar solo el XML o aplicar reglas
  desde ese comando deja sin acreditar la frontera desde el arranque.
  [Configuración oficial de Windows Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file).
- La consulta local de Hyper-V mostró un ajuste activo con
  `DefaultOutboundAction=Allow`; el único creador enumerado fue WSL.
  Las reglas visibles no aportaron evidencia de una política de
  egreso aplicable a Windows Sandbox. La inspección del conmutador
  mediante `Get-VMSwitch` terminó con denegación de acceso. Volver a
  intentar esa consulta sin modificar el host no proporciona por sí
  solo un filtro de tráfico.
- El código congelado en `726ab90` separa los controles. Codex-managed
  prepara MXC y el perfil del proceso y valida el origen inicial de
  la URL de OAuth. La ruta rechaza un `network_broker` inyectado y
  fija `respect_system_proxy=false`. El broker local del producto
  tiene contratos para relay y herramientas locales. Ninguno de
  esos controles demuestra filtrado externo para el app-server, el
  navegador y el invitado. La restricción de RPC sigue siendo
  necesaria para impedir hilos, turnos e inferencia.

Se detuvo la admisión antes de habilitar red o arrancar un nuevo
invitado. El instalador, la comprobación de la instancia objetivo y
el app-server quedaron sin ejecutar en este incremento. La
[recuperación offline AUTHOR APPROVED](p1_d2l_c2_2_offline_recovery.md)
permanece válida y sus pruebas no se repitieron. Para reanudar, hace
falta una frontera previamente activa y verificable para la salida
oficial del invitado, compatible con RC2 intacto y con red denegada
a las herramientas. La verificación de esa frontera debe preceder
al consentimiento y al login.

### Recibos de esta continuación

Los recibos se conservan bajo
`notes/agent-runs/2026-12-01/c2-2-account-catalog/`.

| Comprobación | Código y evidencia |
| --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` | 0. `continuation-env.log` |
| `conda run --no-capture-output -n om_env python -I -B -c "import core.models_py as c; import gui.pyxcybsim_workbench as w; print(c.__file__); print(w.__file__)"` | 0. `continuation-imports.log` |
| `Get-FileHash -Algorithm SHA256` y SHA-256 en streaming de los miembros de ZIP, contra `c2-2-offline-recovery/identities.json` | 0. 29 coincidencias. `continuation-identities.log` |
| `wsb.exe start --help` y `wsb.exe list --raw` | 0. CLI disponible e inventario inicial vacío. `continuation-egress-preflight.log` |
| `Get-NetFirewallHyperVVMSetting -PolicyStore ActiveStore`, `Get-NetFirewallHyperVRule -PolicyStore ActiveStore` y `Get-NetFirewallHyperVVMCreator` | 0. `continuation-hyperv-policy-readonly.log` |
| `Get-VMSwitch` | 1 en la primera consulta por acceso denegado. `continuation-hyperv-policy.log`. La segunda conservó la excepción como resultado de la comprobación |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`, `git diff --check` y `wsb.exe list --raw` | 0. Ciclo documental, Git e inventario final vacío |

No se solicitó consentimiento personal. Login, OAuth, consultas de
cuenta y catálogo reales, hilos, turnos, inferencia, reenvíos y resets
consumidos fueron cero. Logout no aplicó. La revisión independiente
confirmó el dictamen **BLOCKED** por la frontera de egreso y la
distinción respecto del PASS offline. D2-L Live histórico sigue
**PARTIAL**. C2.3 y cualquier `turn/start` siguen sin autorización.

## Cuenta y catálogo real con excepción autorizada · 1 de diciembre de 2026

**PASS técnico de C2.2.** El autor aceptó el bloqueo por egreso del
commit `29b2a770591520ca663ba3cb19eb53d6b4963746` y concedió para este
ensayo la excepción de red estándar de Windows Sandbox. La sesión
`run-e7b5574d` instaló D2-L RC2 por usuario, verificó cuenta y
catálogo con consentimiento personal y cerró la cuenta y el invitado.

### Admisión de la instancia

La admisión partió del HEAD limpio `29b2a770591520ca663ba3cb19eb53d6b4963746`
en `codex/authenticated-product-integration`, con `om_env`,
versión efectiva **1.2.0** y objetivo **1.3.0**. El lanzador cotejó
19 archivos y diez miembros de ZIP, incluidos el Inno original
`a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd`,
el D1 de referencia, los manifiestos, Codex oficial 0.167.1 y los cinco
binarios auxiliares, los esquemas, el fixture de cuatro archivos, la
tarea corregida y el observador `capture.py`.

La receta conectada deriva de la recuperación aprobada. Su XML activó
`Networking=Enable` con conectividad estándar de Hyper-V, conservó tres
mapas de solo lectura y deshabilitó portapapeles, GPU virtual y
redirecciones de audio de entrada, vídeo e impresora. El invitado informó
una ruta externa por defecto, dentro de la excepción autorizada. El
alcance del ensayo admite conectividad general en el invitado. La receta
no modificó políticas de red ni la instalación del host.

El Inno original se ejecutó una vez como usuario estándar y perfil nuevo.
El código fue 0. La comparación de identidad del producto instalado
verificó 18 004 archivos byte a byte, con `unins000.exe` y
`unins000.dat` como únicas excepciones. El actor verificó Python
embebido (`-I -B`), Qt Windows, orígenes instalados, Git limpio y sin
remotos y ausencia de credenciales heredadas. Cargó el observador
aprobado y reprodujo el perfil `pyxcybsim-managed`. La conexión utilizó
app-server por stdio, perfil MXC, keyring, exclusión de `CODEX_HOME`,
`workspace-write`, aprobación `on-request` y revisión acotada al
`README.md`. El perfil de herramientas se conservó. El arnés usó
las APIs instaladas de Workbench y el navegador del invitado para
la autenticación personal. La ventana principal de Workbench y las
suites completas de recuperación offline quedaron fuera de esta pasada.

### Consentimiento, consultas y cierre

Se verificó la ausencia inicial de cuenta antes de pedir consentimiento.
El titular lo concedió expresamente y completó un único login interactivo
oficial en el navegador del invitado. Después confirmó la cuenta y el
ámbito. Alias del ensayo `titular-c22`. La comprobación de estabilidad
de la identidad usó únicamente memoria del invitado. Los recibos
exportados contienen indicadores numéricos, sin identificadores de
cuenta, credenciales, URL de OAuth, códigos de dispositivo ni frames crudos.

| Control | Resultado |
| --- | --- |
| `account/read(refreshToken:false)` | 8 lecturas de comprobación en el flujo, incluidas ausencia inicial, cuenta ChatGPT y ausencia posterior al logout |
| `model/list` | 1 solicitud y 10 entradas visibles. `gpt-6.1-sol` disponible y `low` admitido |
| `config/read` | 10 lecturas del perfil. Proveedor integrado `openai`, MXC y configuración conforme antes y después del login |
| Reintentos | Binding `native`, sin override `finite` en la invocación. Conserva la política nativa del runtime |
| Correlación con la cuenta | El titular confirmó cuenta y ámbito. El actor verificó estabilidad de la identidad antes y después del catálogo |
| Despacho e inferencia | Cero hilos, turnos, herramientas, inferencia y resets. Guardia RPC cerrada a inicialización, configuración, cuenta, catálogo y operaciones de login/logout |
| Cierre | 1 `account/logout`, ausencia de cuenta confirmada sin refresco y cierre del app-server. Cero procesos remanentes del conjunto verificado. El cierre del invitado descartó el navegador y el perfil efímero. `wsb list --raw` quedó vacío |

El catálogo acredita la disponibilidad observada en esa sesión. La
procedencia interna de cada entrada del catálogo y el modelo efectivo
en inferencia quedan fuera de la observación. `refreshToken:false`
acredita ausencia de una solicitud de refresco por el cliente.

### Recibos, códigos y revisión

Los scripts y recibos se conservan bajo
`notes/agent-runs/2026-12-01/c2-2-connected/`. En los comandos siguientes
`$r` representa ese directorio desde la raíz del worktree.

| Comando | Código | Evidencia |
| --- | ---: | --- |
| `conda run --no-capture-output -n om_env python tools/agent/env_check.py` | 0 | Entorno canónico sin fallos requeridos |
| `conda run --no-capture-output -n om_env python -I -B "$r/make-recipe.py"` y parser PowerShell/Python | 0 | Adaptadores locales y copia de los scripts en `run-e7b5574d/scripts/` |
| `conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label c2-2-connected --review-after 60 --hard-timeout 2500 -- pwsh.exe -NoProfile -File "$r/run-guest.ps1"` | 0 | `c2-2-connected_130942.log`, `run-e7b5574d/identities.log` y `lifecycle.log` |
| `pwsh.exe -NoProfile -File "$r/control.ps1" -Id <id> -Action <acción>`, acciones `status`, `consent` y `scope` | 0 | `control-status.log`, `control-consent.log` y `control-scope.log`. Estado de invitado 10, 20, 30 y 40 para admisión, navegador, cuenta y fin del actor |
| Inno, equivalencia, Python, actor y coordinador | 0 cada uno | `run-e7b5574d/guest-receipt.json`. Códigos separados del wrapper y de las señales de control |
| `conda run --no-capture-output -n om_env python -I -B "$r/audit-receipt.py" "$r/run-e7b5574d"` | 0 | `audit-receipt.log`. SHA-256 `371939ab09e4f8d302812be56f26883a193bf555f550eff80e1da66fff440027` |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`, `git diff --check` y `wsb.exe list --raw` | 0 | `notes-lifecycle.log` y `final-verification.log` |

En el arranque se registró un `0x80070520` transitorio mientras Windows
preparaba la sesión local. El canal respondió después con el canario
`16909060`. Bootstrap, parada y cierre de la conexión devolvieron 0.
La sesión se completó al primer intento, dentro del plazo supervisado.

La revisión independiente cotejó las 29 identidades, el checksum, la
dispensa de conectividad, los controles de no despacho y los recibos de
catálogo y limpieza. Su dictamen fue favorable a **PASS técnico de C2.2**,
aceptado por el autor. C2.3 y cualquier `turn/start` requieren
autorización expresa independiente. D2-L Live histórico sigue
**PARTIAL**. Versión efectiva **1.2.0**, objetivo **1.3.0**.
