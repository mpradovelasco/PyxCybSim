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
