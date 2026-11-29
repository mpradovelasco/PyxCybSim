# P1 D2-R · Entrada instalada de autenticación administrada por Codex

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
