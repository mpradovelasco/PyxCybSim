# P1 D2-A · Calificación offline del instalador por usuario

Campaña autorizada en `codex/authenticated-product-integration` tras el
cierre de D1 en `89143919fa3282bf292aa2286832b59936a76c98`.
Se registró el prompt ejecutable en el
[roadmap canónico](../design/codex_authenticated_product_integration_roadmap.md#p1-d2-a--corrección-del-inventario-y-calificación-offline-del-instalador-por-usuario)
y se cotejó con el alcance aprobado antes de modificar el overlay.
Presupuesto remoto cero. Windows desechable y TLS sintético de loopback.

## Inventario y candidato

El ZIP `PyxCybSim-1.2.0-d1-jsonl-rc2`, fuente
`be712a525061a19a65a1c3db42d255d4ac90b938`, conserva SHA-256
`c5276317fb385a19e3371eab42791f9ab7bbba46f93ac071b8bb0f740c1112b3`.
El inventario interno de 17 993 rutas omite estos miembros del conjunto
de 18 000 archivos:

- `app/core/project_code_boundary.py`
- `app/gui/pyxcybsim_workbench/services/codex_connection.py`
- `app/gui/pyxcybsim_workbench/services/codex_d1_content.py`
- `app/gui/pyxcybsim_workbench/services/codex_d1_stream.py`
- `app/gui/pyxcybsim_workbench/services/codex_response_protocol.py`
- `app/gui/pyxcybsim_workbench/services/siwc_renewal_windows.py`
- `app/gui/pyxcybsim_workbench/widgets/codex_connection_dialogs.py`

`packaging/p1_d2_jsonl_overlay.json` activa la regeneración existente.
El auditor cotejó las dos listas completas con los ZIP y los manifiestos,
verificó SHA-256 de cada miembro y rechazó diferencias de conjunto,
incluidas rutas omitidas, ajenas y duplicadas por equivalencia Windows
de separador y mayúsculas. Requirió rutas relativas sin componentes
ambiguos. El generador excluye `__pycache__`; no había miembros de ese
tipo. Las adiciones del desinstalador pertenecen a la verificación del
árbol instalado. Cambiaron solo `D2-PAYLOAD-PATHS.txt` y
`BUILD-PROVENANCE.json`. Los restantes 17 998 archivos, incluidos 657
nativos, broker, avisos, código y fuentes científicas, son idénticos.

| Artefacto `PyxCybSim-1.2.0-p1-d2-jsonl-offline-rc1` | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 sucesor `-portable-win64.zip` | 204497011 | `e120cd1e47b4fdccdbaeb53ec77c1822ed59d0c8e33808cb5c4017a3befc640c` |
| D2 `-installer-win64.exe` | 143719747 | `749c312003dff0ccd5c8611fd07f920d158dd376d4af3e08fe94bf7d5dddaa9e` |

Fuente de ambos `f5eb5878a5e4d54f41a329bd62a38269fdd79bc9`, limpia.
Producto 1.2.0, mismo AppId e Inno por usuario. Codex externo y opcional,
0.167.1, esquema v2. Los manifiestos, la procedencia, el inventario de
dependencias y el aviso presentado por Inno están junto al par bajo
`dist/candidates/`. Se preserva la baseline D1 y su dictamen autenticado.

## Construcción, recuperación y regresiones

Los comandos completos y salidas están bajo
`notes/agent-runs/2026-11-28/`. Se ejecutaron mediante
`conda run --no-capture-output -n om_env python` y los wrappers canónicos.

| Ejecución | Salida y evidencia |
| --- | --- |
| `env_check.py` y comprobación canónica de importación | 0 y 0. Python 3.12.16 y `core` en el worktree. Ruff opcional ausente. |
| `run_tests.py`, empaquetado y contrato D2 | 44 aprobadas, salida 0, `pytest_sandbox_tests_test_documentary_repackaging.py_tests_test_release_candidate.py_tests_test_d2_installer_c_230024.log`. |
| `run_tests.py`, JSONL, protocolo, autoridad y fronteras Windows | 245 aprobadas, salida 0, `pytest_sandbox_tests_test_codex_jsonl_flow.py_tests_test_codex_protocol_conformance.py_tests_test_codex_respon_230053.log`. |
| `run_tests.py`, app-server y Qt nativos, workspace, Undo/conflicto y worker | 60 aprobadas, salida 0, `pytest_sandbox_tests_test_codex_siwc_native_wire.py_tests_gui_test_workbench_codex_native.py_tests_gui_test_wo_230239.log`. |
| `run_monitored.py` y `callback_window_probe.py` | 0, `p1_d2_a_callback_window_230238.log`. Entrega a 95 s, ACK y terminal interrumpido a 97 s, expiración a 100,016 s y los tres hijos recogidos. Sonda de proceso sintético. |
| `build_release_candidate.py` | 1, `p1_d2_a_build_230052.log`. Delta de overlay, freeze, inventario, compilación Inno y equivalencia de la entrada antes y después dieron 0. La sonda D1 desde `Z:\` falló al cargar _multiarray_umath con error de longitud de ruta. Inno preflight devolvió 1 con banner reconocido. |
| Misma `installed_llm_acceptance.py` con Python embebido `-I -B`, extracción físicamente corta | 0, `p1_d2_a_short_path_smoke_230835.log`. Equivalencia de los 18 000 miembros antes y después y recibo `p1-d2-a-offline/host-smoke-short-path.json` ligado a la procedencia exacta. El recibo del constructor conserva el fallo. Clasificación del fallo inicial: entorno Windows/longitud. |
| Auditoría de payload e inventario de la campaña | 0, `p1_d2_a_payload_230714.log`. Verifica los dos ZIP, hashes de miembros, delta, ausencia de colisiones y huella del instalador. |
| Cierre documental | `manage_prompt_projection.py --check`, `check_notes_lifecycle.py` y `git diff --cached --check`, salida 0. Logs `p1_d2_a_close_prompts_232628.log` y `p1_d2_a_close_lifecycle_232631.log`. |

La copia del arnés D2 admite esta recuperación solo con el fallo aislado
y documentado de la sonda original, los demás pasos de construcción
acreditados y la nueva sonda aprobada ligada a huella y procedencia.
Una primera invocación se detuvo en el guard del constructor antes de
lanzar Windows Sandbox. Se conserva el resultado de la compilación y
la prueba de recuperación como recibos separados.

## Matriz instalada

El primer invitado IPv4, `d2-jsonl-v4-1a531df0`, terminó con salida 1
en `p1_d2_a_guest_v4_231112.log`. Había pasado la actualización,
el arranque sin Codex, el corpus sintético, la reinstalación,
la equivalencia y el rechazo del archivo ajeno. Inno registró
desinstalación satisfactoria sin reinicio. El arnés recibió acceso
denegado al sondear por nombre el propio ejecutable durante su retirada.
El invitado cerró con inventario vacío. La corrección del arnés enumera
el directorio padre durante esa ventana y mantiene la comprobación
posterior de registro, archivos del producto, señuelo y hashes retenidos.
El intento se conserva como diagnóstico de arnés.

La repetición IPv4 `d2-jsonl-v4-b41c6a5f` pasó con salida 0 en
`p1_d2_a_guest_v4_retry_231614.log`. Registró en HKCU el fixture
1.1.99 de P1 workspace RC3 y la actualización a 1.2.0. El fixture
conserva SHA-256
`36a0f4f17106038b65a66aa402682d2f80864b5e7a738a6ea52c1daa5af53394`.
Se verificaron las seis fuentes del predecesor tras actualizar.
El invitado Windows 10.0.26100 inició Workbench desde Inicio y desde
el launcher antes de extraer el runtime opcional. Verificó los orígenes
embebidos y la equivalencia antes y después de Workbench y tras
reinstalar. El instalador rechazó con código 7 el archivo ajeno.
La desinstalación retiró el registro y los archivos de propiedad Inno
y dejó únicamente el señuelo en el directorio del producto.
`d2-retention.json` acredita 11 archivos externos con las mismas
huellas antes y después de reinstalar y desinstalar. El inventario
final quedó vacío. Los auditores de trayecto, proyección y paridad
devolvieron 0 en `p1_d2_a_audit_v4_232121.log`,
`p1_d2_a_projections_v4_232124.log` y `p1_d2_a_parity_v4_232126.log`.

IPv6 `d2-jsonl-v6-8907776c` pasó con salida 0 en
`p1_d2_a_guest_v6_232107.log`. Acreditó instalación limpia, arranque
sin Codex, orígenes embebidos, equivalencia instalada, reinstalación,
rechazo del canario ajeno y desinstalación. El corte del broker durante
una revisión pendiente produjo cero envíos sintéticos en ese control.
Se acreditaron la recuperación local y la revocación de sesión.
`d2-retention.json` conserva las cinco huellas externas en las tres
etapas. Los auditores devolvieron 0 en
`p1_d2_a_audit_v6_232512.log`, `p1_d2_a_projections_v6_232515.log`
y `p1_d2_a_parity_v6_232517.log`.

La prueba positiva de cada invitado registró ocho POST TLS sintéticos,
siete operaciones atribuidas y terminales Responses, Codex y Qt.
El texto exacto de 10 240 bytes y 320 líneas llegó mediante 960 deltas.
Se acreditaron Python y Git, la edición del README con diff y
`Review only`, Bind/Lower y Run y el cierre de ambos workers. Las cinco
tablas de cada invitado coinciden byte a byte con P1-C para IV/DEPOT
a 30 y 100 mg. Los tres archivos científicos conservaron su huella.
La revocación, los controles sobre archivos y egreso y la retirada de
procesos, Jobs, broker, WFP y cuentas se acreditaron en sus recibos.
Los árboles instalados coincidieron con los 18 000 miembros y solo
añadieron los dos archivos propios de desinstalación de Inno.

Los invitados conservaron `fingerprints.json`, `stages.jsonl`,
`d2-retention.json`, auditorías de texto y transporte,
`execution-policy-restored.txt`, equivalencia, exportaciones y
`final-inventory.json` en sus subdirectorios de
`notes/agent-runs/2026-11-28/p1-d2-a-offline/`. Cada inventario quedó
vacío. La lista de Sandbox del host devolvió 0 y ningún invitado en
`p1_d2_a_final_inventory_232537.log`. Las tres huellas de artefactos
volvieron a coincidir al cierre.

## Alcance de los contratos

Las pruebas de transporte usaron el app-server oficial y un proveedor
sintético. La sesión y los permisos usaron fixtures de la aplicación
en un invitado sin red externa. Se conserva la frontera Responses v7
del host, la entrega JSONL, el consentimiento separado, la retención de
herramientas hasta autorización, los leases y la separación efectiva de
Workbench, agente y Scientific Worker. El control de Undo bajo
atribución y el conflicto de revisión concurrente se ejecutaron en la
regresión Qt de esta campaña. El README de la ruta medida se examina
con la decisión de revisión que presenta el resultado del invitado.

La referencia científica sigue siendo el estudio TwoCompDepot/LTI
de P1-C. Sus fuentes maestras, unidades, malla, observables, dosis,
solver, semántica de saltos y definiciones de datasets y métricas
permanecen intactos. La campaña verifica bindings, ejecución y
resultados en Windows mediante el worker aislado para el trayecto LTI.
El alcance excluye Modelica/FMU y R/PKNCA reales, inferencia autenticada
y cambios fuera de P1 D2-A.

Se inspeccionaron las instrucciones y los prompts canónicos, la guía de
candidatos, las validaciones D1/P1-C, los contratos Responses y JSONL,
la ADR, el builder, el generador, el instalador, el verificador de
equivalencia y las pruebas y arneses focales. Los cambios versionados
se limitan al apartado P1 D2-A, su informe, la política de overlay y
la regresión de inventario. Los arneses y recibos de campaña son
evidencia operativa local.

## Revisión independiente y dictamen

La revisión independiente local recalculó las huellas del ZIP de
referencia, del par nuevo y de 20 entradas por invitado. Cotejó los
recibos de procedencia, los 43 pasos IPv4 y 41 IPv6, ambas retenciones,
las equivalencias, los terminales, el cierre de los workers, los
cinco CSV de cada invitado y los inventarios. Confirmó la recuperación
de la sonda en ruta corta y la corrección del sondeo de retirada.
Dictamen favorable, sin hallazgos materiales pendientes en el alcance.

**P1 D2-A — DONE · AUTHOR APPROVED, 28-11-2026.** El autor acepta
el PASS técnico offline de `PyxCybSim-1.2.0-p1-d2-jsonl-offline-rc1`,
instalador SHA-256
`749c312003dff0ccd5c8611fd07f920d158dd376d4af3e08fe94bf7d5dddaa9e`.
La aceptación se limita al alcance instalado y sintético acreditado
en IPv4 e IPv6, incluidos el inventario, la equivalencia del payload,
la instalación, la paridad científica, la revisión independiente y
la limpieza. El cierre técnico se registró en `57e8372`.

El constructor y el primer invitado IPv4 conservan sus salidas 1
originales. La sonda en ruta corta y la repetición IPv4 conservan
por separado sus salidas 0. La baseline D1, el candidato D2,
sus huellas y los recibos originales se preservan.

El presupuesto remoto consumido fue cero. P1 O-D queda pendiente
de autorización independiente.
