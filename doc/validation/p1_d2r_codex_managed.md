# P1 D2-R · Entrada instalada de autenticación administrada por Codex

**PASS técnico offline** el 29-11-2026 para el candidato RC2.
**AUTHOR APPROVED** sobre el cierre `f18e58c` para el alcance
offline acreditado.
La evidencia cubre Rehearsal sin despacho y comportamiento
sintético de producto. El login, el keyring con una cuenta
efectiva y la inferencia remota quedan para D2-L.

## Contrato de implementación

El autor autorizó una única fase con calificación offline y repetición
del Rehearsal sin despacho. El cierre anterior y sus recibos quedan
como [evidencia histórica](p1_d2r_native_admission.md).

El esquema v2 generado por Codex oficial 0.167.1 proporciona
`account/read`, `account/login/start` de tipo `chatgpt`,
`account/login/cancel`, `account/logout`, `account/updated` y
`account/login/completed`. Solo se consulta con `refreshToken:false`.
El login se inicia por acción del usuario. La respuesta de inicio
entrega la URL al navegador y un ID transitorio que correlaciona
cancelación y terminal. Un fallo de conexión invalida el proceso
abierto para que pueda recuperarse con una nueva consulta.

Workbench reserva un `CODEX_HOME` por usuario y específico de esta vía,
fuera de la instalación y del proyecto. Codex gestiona el almacén
nativo en modo `keyring`. Workbench no abre archivos de credenciales.
El perfil nativo hereda las facultades ordinarias y excluye ese
directorio tanto en las herramientas de Codex como en el Worker.
Los hilos
retenidos requieren identidad acreditada por el runtime. La proyección
experimental `workspaceRouting.chatgptAccountId` del esquema fijado
distingue ámbitos de cuenta. La vinculación incorpora además
`backendOrigin` y `accountRoutingOverride`. Si falta el ámbito
completo, la cuenta puede iniciar un turno en un hilo efímero.
La continuidad exige un ámbito acreditado. Si falta
el email, el runtime no acredita un principal utilizable.
La vinculación retenida usa un MAC local del ID de hilo, identidad,
proyecto, proveedor, runtime y política. Las identidades
incompatibles requieren otro hilo.

SIWC mantiene su recorrido independiente. El proveedor sintético
conserva su configuración y sus fixtures. El modo Rehearsal usa la
misma composición instalada de Codex-managed y restringe la frontera
RPC a inicialización y lectura de configuración y cuenta. El invitado
carece de credenciales de proveedor y de red externa. Los controles de
herramientas y simulación se ejecutan por separado con loopback.

La validación distingue el esquema del binario, las transiciones con
fixtures, Qt, la matriz instalada y el Rehearsal de producto.
Los motores, parsers y contratos científicos de O-I4 se reutilizan.

## Puerta A y candidato congelado

La entrada partió de `31e7245`, con worktree limpio y orígenes de
`core` y Workbench en ese checkout bajo `om_env`. Las huellas de
D1, D2-A, O-I3 y el D2-R anterior se cotejaron con sus recibos.
El recibo local es `p1-d2r-managed/baseline-identities.json`.

El binario oficial 0.167.1 tiene SHA-256
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`.
Generó el esquema v2 normal y experimental sin iniciar el servidor.
El bundle v2 tiene SHA-256
`f2576ca5d46be4cfb159906264fbc173efcfcc917ea8fdc38323770e7b657b5a`.
El `GetAccountResponse` experimental tiene SHA-256
`7abd8b4da37ad1ea748df40adb47d30529afb16eba71d190f8fff5322e9520ab`.

| Control de puerta A | Salida y recibo |
| --- | --- |
| Cuenta, UI, identidades, JSONL e instalador | 0, 101 pruebas, `pytest_sandbox_tests_test_codex_managed.py_tests_test_codex_agent.py_tests_test_codex_jsonl_flow.py_tests_gui__203208.log`. |
| Codex 0.167.1, O-I1 a O-I4 y Assistant con loopback | 0, 126 pruebas, `pytest_sandbox_tests_gui_test_workbench_codex_native.py_tests_gui_test_workbench_codex_science.py_tests_gui_te_202649.log`. |
| Builder del candidato | 0, `p1_d2r_managed_build_203253.log`. La llamada de preflight de Inno devolvió 1 con su ayuda. Ambos pasos de compilación devolvieron 0. |
| Auditoría de huellas, inventario y delta | 0, `p1_d2r_managed_audit_204319.log`. 18 002 rutas, nueve modificaciones, un alta y ninguna baja. 154 entradas del lock Math verificadas. |

Se conservaron las salidas 1 iniciales de la prueba de cuenta
`202617` (faltaba preparar el atributo SIWC del fixture) y la de
Qt `203108` (el criterio solo esperaba texto inglés en un
entorno español). Las repeticiones corrigieron los fixtures.
La revisión independiente del commit `2c71d80` verificó
identidad, correlación, ventanas de cancelación y la barrera
RPC de Rehearsal. Las observaciones sobre el MAC y el perfil
de credenciales se incorporaron antes de congelar el candidato.

El sucesor `PyxCybSim-1.2.0-p1-d2r-managed-rc1` se construyó
sobre la fuente limpia `2c71d805d814b01d120b32e871d986d6d85aff94`
con la política `packaging/p1_d2r_managed_overlay.json`. El smoke
embebido se ejecutó en una extracción física corta del mismo ZIP,
verificada antes y después, con salida 0. La unidad temporal
sigue reservada al compilador Inno.

| Forma | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 portátil | 204339664 | `01482b2c9305f12e68531ea535e4e5e5b61fc78de95438c7869fd7319687888b` |
| D2 instalador | 143733001 | `cd56025210ebfc03f24f07cd22f9d6e83d3731ef3a791e69074cf09692707136` |
| Fixture de actualización 1.1.99 | 143733000 | `6041e1d8d2c70bfe27082b04bada035777c94f62db438ecb85cef77029eac410` |

## Incidencias conservadas de RC1

El invitado estándar de RC1 cerró con salida 1 en
`p1_d2r_managed_standard_204321.log`. Pasaron la actualización
desde 1.1.99, el cotejo instalado, la reinstalación,
Assistant, el canario del Worker y la desinstalación con
retención del fixture. El inventario final de invitados quedó vacío.

Los Rehearsal de D1 reubicado y D2 mostraron OpenAI y la cuenta
ausente. Sus trazas RPC solo registraron inicialización y las
dos consultas permitidas. Ambos fallaron al comprobar el
cierre visible después de intentar login. El worker emitía el
resultado antes de terminar el cierre del job. Qt podía consumirlo
y detener su temporizador mientras el cierre seguía en curso.
`cefd8f1` marca el cierre antes de publicar el resultado. La
regresión retiene el contexto del job y comprueba ese orden.
Pasaron 104 pruebas focales con salida 0 en el recibo
`pytest_sandbox_tests_test_codex_managed.py_tests_test_codex_agent.py_tests_test_codex_jsonl_flow.py_tests_gui__205012.log`.

El mismo invitado registró un fallo independiente en el corpus
D2 a 120 DPI. El worker entregó 15 imágenes y `math_timeout`.
Assistant pasó en ambas escalas. El resultado del corpus y la
huella del payload se conservan en `p1-d2r-managed/standard/`.
El runtime matemático del producto se mantiene fijado al lock
de los candidatos y el render conserva su plazo interno.

El carril sintético de RC1 cerró con salida 1 en
`p1_d2r_managed_synthetic_rc1_205146.log`. La provisión,
reubicación y actualización de la sesión pasaron y la
aprobación del turno largo esperó 212,01 s hasta continuar.
El turno completó. Su segunda comprobación esperaba una
aprobación para escribir en un fichero hermano del proyecto.
El arnés había colocado ese fichero bajo `%TEMP%`, que el
perfil nativo permite escribir. La repetición sitúa la prueba
fuera de ese directorio. Se conservan el recibo y los logs de
los procesos bajo `p1-d2r-managed/synthetic-rc1/`.

## Comandos de reproducción

Los recibos están en `notes/agent-runs/2026-11-29/`. Los
arneses y sus entradas están bajo `p1-d2r-managed/`. Se usó
`conda run --no-capture-output -n om_env python`.

```powershell
python tools/agent/env_check.py
python tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_managed.py tests/test_codex_agent.py tests/test_codex_jsonl_flow.py tests/gui/test_workbench_codex_connection.py tests/test_release_candidate.py tests/test_documentary_repackaging.py tests/test_d2_installer_contract.py --timeout 200
python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_native.py tests/gui/test_workbench_codex_science.py tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_scientific_worker.py tests/gui/test_assistant_scientific_rendering.py --timeout 650
python tools/agent/run_monitored.py --label p1_d2r_managed_build --review-after 60 --hard-timeout 1800 -- python tools/agent/build_release_candidate.py --candidate PyxCybSim-1.2.0-p1-d2r-managed-rc1 --repackage-from dist/candidates/PyxCybSim-1.2.0-p1-d2r-oi4-offline-rc1 --overlay-policy packaging/p1_d2r_managed_overlay.json --iscc 'C:/Users/usuario/AppData/Local/Programs/Inno Setup 6/ISCC.exe' --upgrade-fixture-version 1.1.99
python tools/agent/run_monitored.py --label p1_d2r_managed_audit --review-after 45 --hard-timeout 120 -- python notes/agent-runs/2026-11-29/p1-d2r-managed/audit_managed.py dist/candidates/PyxCybSim-1.2.0-p1-d2r-managed-rc1
python tools/agent/run_monitored.py --label p1_d2r_managed_rc2_build --review-after 60 --hard-timeout 1800 -- python tools/agent/build_release_candidate.py --candidate PyxCybSim-1.2.0-p1-d2r-managed-rc2 --repackage-from dist/candidates/PyxCybSim-1.2.0-p1-d2r-managed-rc1 --overlay-policy packaging/p1_d2r_managed_close_overlay.json --iscc 'C:/Users/usuario/AppData/Local/Programs/Inno Setup 6/ISCC.exe' --upgrade-fixture-version 1.1.99
python tools/agent/check_notes_lifecycle.py
git diff --check
```

El binario de O-I1 a O-I4 se fijó con
`PYXCYBSIM_A1_CODEX_EXE`. `PYXCYBSIM_OI4_P1C_REFERENCE`
apuntó a la exportación histórica de P1-C y
`PYXCYBSIM_OI4_RECEIPT` a `p1-d2r-managed/host-science`.

## Candidato corregido RC2

El builder cerró con salida 0 en
`p1_d2r_managed_rc2_build_205055.log`, con fuente limpia
`cefd8f15733c5595b45a72491ab5a21ad11c3b11`. El único
archivo funcional distinto de RC1 es
`assistant_workspace_agent.py`. Los otros dos cambios
corresponden a procedencia y `RECORD`. La auditoría
`p1_d2r_managed_rc2_audit_210140.log` pasó y verificó
18 002 rutas exactas, 154 miembros Math, cero altas y cero bajas.

| Forma | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 portátil | 204339666 | `b6dd320bc16624ee534dcbe0f6539f83f30821bc5eff4f5a587630dcc44e242d` |
| D2 instalador | 143726561 | `cbd9a30ddb80f525bc28d90d36be261bcb832a6f2da6ae4478ef9b5b8f0f04c0` |
| Fixture de actualización 1.1.99 | 143726560 | `63516c0248a3816ddb0bd80151646027b89612b0937d250519dbcb062366b213` |

## Rehearsal instalado de RC2

El carril estándar cerró con 41 controles y salida 0 en
`p1_d2r_managed_standard_rc2_210140.log`. Se ejecutó en
Windows Sandbox con cuenta estándar, red externa deshabilitada
y medios de candidato de solo lectura. Pasaron la actualización
desde 1.1.99, la reinstalación, el cotejo de 18 002 archivos,
Assistant, la desinstalación y la retención del fixture de usuario.

Los recibos `standard-rc2/d2-managed-rehearsal.json` y
`standard-rc2/d1-managed-rehearsal-relocated.json` recogen el
Workbench real con intérprete embebido y su launcher instalado
o reubicado. La pantalla mostró OpenAI, cuenta ausente y la
opción de inicio de sesión. Se intentó login y logout
desde los controles de Workbench y ambos se bloquearon.
Cada recibo registra tres `initialize`, cuatro `config/read`
y un `account/read` con `refreshToken:false`. El control
de frontera esperaba exactamente esos métodos. Hubo cero
credenciales de proveedor, login, OAuth, reservas,
`turn/start` y POST remotos. El resultado del cierre de
Workbench fue 0 en ambos formatos e inventario final vacío.

El canario inerte D2 confirmó que el Worker podía leer los
datos del proyecto y que el perfil nativo denegaba la lectura
del directorio protegido. Este control ejercitó rutas y
permisos con un fichero inerte. El almacenamiento, renovación
y admisión con una cuenta efectiva quedan para calificación
separada. Los recibos del renderer de D1 y D2 confirmaron
el corpus a 96 y 120 DPI, AppContainer y retirada de su
staging. El reensayo D2 terminó con 22 imágenes por escala.
Sus entradas verificadas son MiniRacer 0.14.1, V8 15.7.112.43
e ICU 78.2. El invitado ejecutó solo el intérprete embebido.

```powershell
python tools/agent/run_monitored.py --label p1_d2r_managed_standard_rc2 --review-after 60 --hard-timeout 1330 -- pwsh.exe -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-29/p1-d2r-managed/run-lane.ps1 -Candidate dist/candidates/PyxCybSim-1.2.0-p1-d2r-managed-rc2 -Lane standard -ReceiptName standard-rc2 -TimeoutSeconds 1100
python tools/agent/run_monitored.py --label p1_d2r_managed_synthetic_rc2 --review-after 60 --hard-timeout 1500 -- pwsh.exe -NoLogo -NoProfile -NonInteractive -File notes/agent-runs/2026-11-29/p1-d2r-managed/run-lane.ps1 -Candidate dist/candidates/PyxCybSim-1.2.0-p1-d2r-managed-rc2 -Lane synthetic -ReceiptName synthetic-rc2 -TimeoutSeconds 1250
```

## Calificación sintética instalada y retención

El invitado estándar separado de RC2 cerró con salida 0 en
`p1_d2r_managed_synthetic_rc2_210839.log`. Se acreditaron
arranque sin Codex, detección, denegación y permiso de provisión,
runtime 0.167.1 y reapertura del mismo hilo tras relocalizar
D1. D2 reabrió su hilo después de actualizar O-I3 al mismo
AppId y después de reinstalar RC2. Se conservaron los archivos
ajenos del fixture de proyecto y las preferencias. La comprobación del instalador
cotejó los 18 002 miembros tras la reinstalación.

El turno completado duró 240,14 s con 212,05 s de aprobación
pendiente. Se observaron 21 POST al proveedor de loopback,
20 resultados de herramientas y 49 ítems de continuación.
El POST adicional pertenece al turno cancelado con terminal
`interrupted`. Pasaron shell, Python, Git, pruebas, edición
multiarchivo, revisión, restauración de cambios y aprobación
y denegación nativas. Estos contadores son sintéticos.

El ensayo instalado de O-I4 pasó con 15 POST mixtos, seis
herramientas científicas, cuatro casos LTI, un TMDD, cancelación
del Scientific Worker y análisis estático bajo la política
nativa `untrusted`. Sus cinco CSV igualaron por bytes a los
originales de P1-C. `native-synthetic/science-export/`
contiene las exportaciones y `d2-installed-oi4.log` sus huellas.

La política de desinstalación conserva el estado de usuario
fuera de la carpeta del producto. El invitado cotejó cuatro
archivos nativos (rollouts y referencias), la preferencia
de 300 minutos y los archivos de proyecto antes y después
de desinstalar. Retiró el producto y su entrada de desinstalación.
El índice independiente de identidad Codex-managed también
permaneció intacto con datos de prueba y sin credenciales.
`synthetic-rc2/native-synthetic/qualification.json` conserva
el resultado detallado y las huellas. El inventario final
del invitado quedó vacío.

La revisión independiente verificó integridad, diferencias
entre candidatos, controles del Rehearsal, canario y ciencia
sintética. Su recibo local es `p1-d2r-managed/independent-review.md`.
El control final de `om_env` dio 0 en
`p1_d2r_managed_env_final_210930.log`. Los imports de `core`
y Workbench resolvieron al worktree activo.
El ciclo documental dio 0 en `p1_d2r_managed_lifecycle_212003.log`.
`git diff --check` dio 0.

## Propuesta separada de D2-L

La [preparación offline y la propuesta de admisión vigentes](p1_d2l_preflight.md)
desarrollan el planteamiento inicial conservado a continuación.

El autor debe autorizar de forma expresa la autenticación administrada
por Codex y el presupuesto de inferencia en el D2 de RC2 identificado
por su SHA-256. Debe escoger cuenta, ámbito, modelo, esfuerzo,
proyecto sintético y presupuesto. Los datos de cuenta y proyecto
quedan fuera de los recibos. La autorización de esta comprobación
se limita a sus propios efectos.

Admitir primero el producto y el perfil dedicados. Verificar el
estado de cuenta proyectado por Codex, el catálogo, la compatibilidad
del ámbito y el perfil de ejecución antes de habilitar una prueba de
inferencia. Mantener separados los controles de login y turno. Si
el runtime carece de identidad de ámbito, usar un hilo efímero
compatible con el alcance o parar si el piloto exige continuidad.

Propuesta de inferencia bajo aprobación posterior. Un turno inicial
en un proyecto sintético, sin reintentos, con sus continuaciones
nativas dentro del presupuesto. Registrar por separado terminal,
modelo efectivo si está disponible, consumo observado, cancelación
cuando corresponda y limpieza. Conservar solo metadatos no sensibles.
Cerrar si cambian candidato, ámbito, modelo, perfil o presupuesto.
