# C2.2 · Admisión de cuenta y catálogo sin turno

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
