# P1 O-D · Admisión ordinaria instalada de Codex

**Histórico. Diseño sustituido y rechazado por el autor el 29-11-2026.**
La revisión de diseño original y la evidencia citada se conservan como
antecedentes del commit `1094a04`. El prompt O-I asociado quedó retirado.
El [diseño de integración general](../design/codex_general_workbench_integration.md)
rige la propuesta actual.

Diseño del perfil Windows provisionado para D1 portátil y D2 por usuario.
Entrada de la fase en `77a73fa`. El diseño propone cambios para P1 O-I.
La habilitación con un proveedor real conserva sus puertas propias.
[Roadmap de integración](../design/codex_authenticated_product_integration_roadmap.md).

## Diagnóstico y procedencia

| Entrada efectiva | Qué compone y qué acredita |
| --- | --- |
| Launcher ordinario → `app.main` → `create_workbench_window` | D1 incluye `PyxCybSim-Workbench.cmd` y Python embebido. D2 copia el payload y su acceso de Inicio apunta al mismo launcher. El camino ordinario pasa un `workspace_agent_binding` vacío. Assistant, editor y ciencia local funcionan. Con el binding, `main_window` conecta el panel y el ejecutor científico, y aplica su política al abrir otra raíz. |
| `--codex-runtime` con proyecto, puerto local y rutas de revisión | Entrada A1 explícita. `LocalCodexRuntime.binding` fija el binario y usa el proveedor loopback. |
| `--codex-siwc-pilot D1/D2` y `--codex-siwc-preflight` | `run_installed_pilot` y `check_guest` requieren formato y cuenta estándar del invitado, marcador protegido y runtime fijado. F4R RC7 acreditó inferencia real con tarea y proyecto sintéticos. Este perfil histórico difiere de P1-A. |
| `installed_fixture_binding` | Entrada para composición sintética con política de proyecto y actores provisionados. P1-A califica ACL, SID, Jobs, broker/WFP, recuperación y límites residuales. P1-C califica los dos formatos con proyectos E/I, Undo, conflictos y paridad LTI usando proveedor simulado. |
| `--codex-siwc-d1` → `run_d1_from_authority` → `run_provisioned_d1_pilot` | El marcador `d1-authority.json` de administrador exige `live-d1`, SID del host y dos actores, tarea y fuentes medidas y huella de `BUILD-PROVENANCE.json`. `installed_d1_binding` exige `D1Admission`, raíz fija y catálogo acotado. Usa hilo efímero y `turn-reserved` de campaña. Acopla la copia TwoCompDepot, un único anexo a README y Bind/Lower + Run. |
| D2-A en IPv4 e IPv6 | El arnés separado cargó desde el D2 instalado la composición de autoridad D1 con identidad y proveedor sintéticos. Acreditó el payload actual, TLS local, terminales, ciencia y ciclo Inno. Ese ejercicio aporta evidencia de compatibilidad instalada de la composición medida. |

`_require_installed_workbench` comprueba Windows, Python aislado y orígenes
`app/python` embebidos. D1 y D2 comparten ese layout. El chequeo de layout,
el hash de procedencia aislado y el registro HKCU no acreditan la cadena de
carga ni la modalidad por sí solos. El broker v4 autentica SID, sesión,
proceso, Job y actor. El SID autorizado del cliente representa al host y
no atestigua su imagen, la raíz del proyecto ni una decisión del usuario.
`core/project_code_boundary.py` reserva el rol de custodio durante toda la
vida del proceso. Tras ejecutar Python local ese proceso pierde elegibilidad
para custodiar credenciales. Un custodio tampoco puede volver a la ejecución
local en proceso al cerrar sesión.

Se inspeccionaron [app.py](../../gui/pyxcybsim_workbench/app.py),
[main_window.py](../../gui/pyxcybsim_workbench/main_window.py),
[piloto instalado](../../gui/pyxcybsim_workbench/services/siwc_installed_pilot.py),
[composición SIWC](../../gui/pyxcybsim_workbench/services/codex_siwc.py),
[frontera del proceso](../../core/project_code_boundary.py),
[launcher](../../packaging/build_portable.py),
[instalador](../../packaging/pyxcybsim_workbench.iss),
[broker v4](../../tools/agent/p1_windows_egress.cpp).

### Línea de evidencia

| Hito | Modalidad y límite |
| --- | --- |
| P1-A | Perfil ordinario provisionado sintético. Consultados `p1a2_ordinary_effective_v4_195411.log` y `p1a2_ordinary_effective_broker_fault_v6_195822.log` de 25-11, ambos salida 0. [Decisión de perfil](../design/codex_authenticated_product_integration_roadmap.md#p1-a--modelo-ordinario-revisado-por-el-autor) |
| P1-C | Instalado D1/D2 con proveedor sintético. El recibo D2 `p1c_rc3_d2_ipv4_retention_214416.log` del 25-11 devolvió 0. [Informe P1-C](../validation/p1_installed_product_qualification.md) |
| P1 D1 | `be712a5`, `PyxCybSim-1.2.0-d1-jsonl-rc2`, SHA-256 `c5276317fb385a19e3371eab42791f9ab7bbba46f93ac071b8bb0f740c1112b3`. Z es instalado sintético, AC es Rehearsal sin despacho y AD es el único Live aceptado. `d1_jsonl_rc2_authenticated_audit_011104.log` salió 0. Cierre `8914391`. [Informe D1](../validation/p1_private_authenticated_pilot.md) |
| P1 D2-A | `PyxCybSim-1.2.0-p1-d2-jsonl-offline-rc1`, instalador SHA-256 `749c312003dff0ccd5c8611fd07f920d158dd376d4af3e08fe94bf7d5dddaa9e`. Instalado y sintético en ambos invitados. Auditorías `p1_d2_a_audit_v4_232121.log` y `p1_d2_a_audit_v6_232512.log`, salida 0. Cierre `77a73fa`. [Informe D2-A](../validation/p1_d2_offline_qualification.md) |

Los recibos citados están bajo `notes/agent-runs/YYYY-MM-DD/`. Las
diferencias de alcance de F4R, D1 y D2-A se conservan. El release oficial
0.167.1 y la copia fijada `0a94398fa60c4fac0e7659e4213a0a36e613dd46` bajo
`notes/p1-codex-0.167.1-reference/` son la referencia nativa. El
despacho de `turn/start` y el ACK de `turn/interrupt` se cotejaron en
`codex-rs/app-server-protocol/src/protocol/common.rs`. El ACK acredita
la solicitud de interrupción y el cliente sigue esperando el terminal
correlacionado. El protocolo admite reanudación bajo su propio contrato.
El perfil propuesto usa hilos efímeros. [Release 0.167.1](https://github.com/openai/codex/releases/tag/rust-v0.167.1) ·
[App-server fijado](https://raw.githubusercontent.com/openai/codex/rust-v0.167.1/codex-rs/app-server/README.md).

## Arquitectura objetivo y confianza Windows

```mermaid
flowchart LR
    Admin["Operador Windows autorizado"] -->|Provisión explícita| Seal["Recibo y copia operativa protegidos"]
    Admin -->|Cuentas, servicio y guardas| Broker["Broker SYSTEM y WFP"]
    Local["Workbench local con editor y ciencia"] -->|Abrir Workbench con Codex| Host["Workbench nuevo y host protegido"]
    Seal -->|Identidad de formato y evidencia de origen| Host
    User["Usuario estándar"] -->|Cuenta, proyecto y confirmaciones| Host
    Host -->|stdio JSON-RPC v2| Codex["Codex 0.167.1 · SID agente"]
    Codex -->|Loopback bajo lease| Relay["Relay en el host"]
    Relay -->|Responses v7 · TLS| Provider["Proveedor autorizado"]
    Codex -->|Propuesta correlacionada| Host
    Host -->|Apertura de un uso| Worker["Scientific Worker · SID científico"]
    Worker -->|Resultado correlacionado y cierre| Host
    Broker -->|Proceso, Job, SID y egreso| Codex
    Broker -->|Verificación sin egreso| Worker
```

- **Workbench** presenta capacidades y estado, pide proyecto y decisiones
  explícitas y muestra cancelación, diff, resultados y fallos. El panel
  solo envía solicitudes tipadas al supervisor del host. Conserva la
  edición local y el flujo de ciencia sin Codex.
- **Host protegido** es un proceso Workbench estándar nuevo, de rol
  exclusivo. Custodia SIWC/DPAPI, mantiene los ciclos de cuenta y proyecto,
  mide revisiones, instala leases a través del broker y autoriza herramientas,
  ciencia, RPC y cada POST. Solo el relay agrega la credencial de acceso.
- **Codex** mantiene la sesión y propone llamadas por su protocolo nativo.
  Su configuración usa el perfil fijado y un home efímero sin credenciales
  ni configuración de la cuenta personal. Mensajes, argumentos, rutas,
  nombres de herramientas y salidas nunca amplían autoridad.
- **Scientific Worker** recibe una orden fija Bind/Lower o Run con
  identidad, revisión y cancelación. La capa científica existente gobierna
  parser, binding, resolución, solver, métricas, exportación y semántica.
  Solo un resultado correlacionado, vigente y de procedencia verificada
  llega a Monitor. La proyección para el proveedor tiene su permiso propio.

### Provisión y mantenimiento

Se propone **una instalación administrada por máquina para un trío de
SID estándar** y un único host protegido activo. El administrador de
Windows, por procedimiento explícito de provisión, prepara y verifica
la composición antes de que un usuario conecte. La primera calificación
O-I usa una copia operativa provisionada en invitados autorizados. El
aprovisionador distribuible y la incorporación de componentes a Setup
tienen puerta separada. Hasta disponer de provisión válida solo queda
habilitada la experiencia local.

| Recurso | Creación, autoridad y verificación | Retirada |
| --- | --- | --- |
| Copia operativa y descriptor | El administrador verifica artefacto y manifiesto de confianza y prepara una copia byte a byte en NTFS, bajo raíz y ancestros de SYSTEM/Administradores. Host estándar con lectura/ejecución. Actor y worker sin escritura, cambio de ACL, reemplazo ni aliases a esa cadena. El descriptor externo, protegido y versionado, liga formato, generación, SID del host/agente/ciencia, raíz y volúmenes/IDs, fuente D1 o D2, manifiesto, origen y producto provisionado, perfil, esquema y hashes de broker y runtime. Comprueba todos los miembros cargables, incluidas `._pth`, Python/Qt/DLL, app, recursos y módulo worker, y excluye extras ejecutables y resolución desde CWD/proyecto. El manifiesto de referencia procede del proceso de construcción revisado, independiente de la instalación presentada. | Un cambio de versión, alta, traslado o baja exige nueva generación. Revocar la anterior, cerrar procesos y verificar la nueva copia antes de admitirla. Un origen D2 ausente, movido o discordante anula la elegibilidad. |
| Codex y dependencias opcionales | El usuario pide detectar. Se muestra procedencia/versiones de ubicaciones conocidas o de una ruta que proponga el usuario. Una instalación hallada sirve de entrada a la provisión. Solo se ejecuta la copia administrada y verificada de 0.167.1, runner, code-mode host, esquema v2 y Git local requerido por Check. Hashes, handles y raíz coincidentes. Administrador provisiona de forma separada y explícita. | Runtime ausente, no fijado, discrepante o movido deja Codex no disponible. Actualizar implica cancelar y cerrar la generación anterior. |
| Broker y guardas estáticas | Administrador copia el broker verificado al árbol protegido, registra el servicio SCM con imagen fija como SYSTEM y aplica guardas WFP a los SID de agente y ciencia **antes** de habilitar las cuentas para el host. Usa una composición v4 y sucesores solo con validación propia. El host verifica descriptor, configuración, SCM/PID/imagen, propietario SYSTEM del pipe, identidades y prueba efectiva de guardas. Pipe ocupado, versión errónea o lease ajeno fallan cerrado. | Al cierre ordinario verificar broker ocioso y cero excepciones dinámicas, con guardas estáticas activas. Para desprovisionar, el administrador bloquea nuevas admisiones, recoge todos los Jobs, recupera grants, deshabilita o retira cuentas y solo entonces quita guardas y servicio. |
| Identidades, secretos Windows y Jobs | Administrador crea cuentas locales estándar distintas bajo el alcance aprobado y acredita SID, perfiles y pertenencias. El operador autorizado entrega sus secretos Windows al custodio protegido mediante diálogo volátil, con el mecanismo `WindowsLogon` existente y borrado al terminar la apertura. El host crea procesos suspendidos, asigna Jobs, verifica proceso e hilos, token consultable, IPC y no herencia de secretos antes de continuar. Un Worker nuevo por operación autorizada. | El host invalida la generación, corta la ruta y recoge árbol de Jobs y workers. Ningún proceso vivo conserva sus leases. Las cuentas provisionadas permanecen inactivas bajo guardas entre usos. Su retirada es parte de desprovisión, no de cada turno. |
| ACL, locks, pipes y leases | Host aplica grants NTFS recuperables por identidad de archivo y SID, con journal y lock excluyente. La apertura acredita derechos efectivos, exclusiones, protección del host, orden antes de reanudar y correlación de generación, proyecto, proceso, Job, familia, destino y vigencia. Relay con lease exacto de loopback para app-server. La red del agente, herramientas y Worker permanece cerrada durante O-I. | Revocar primero el permiso de despacho y bloquear nuevas aperturas. Cortar tráfico, cancelar, recoger Jobs y retirar excepciones antes de retirar ACL. Solo revertir ACE propias. Journal inconcluso impide la siguiente admisión hasta recuperar o demostrar retirada. |

**D1 portátil.** El descriptor deriva de ZIP verificado con manifiesto y
ubicación del portátil. La base local conserva reubicación. La copia
protegida mantiene su ruta fijada. Seleccionar otro origen o reubicar el
inscrito requiere reinscripción para Codex.

**D2 por usuario.** El administrador vincula la copia protegida al
instalador medido, al AppId, al registro por usuario correspondiente y
a una instalación D2 efectivamente verificada, con extras Inno admitidos.
El árbol per-user mantiene su ciclo de instalación y actualización. De él
no se carga código en el custodio ni se ejecuta el servicio como SYSTEM.
La apertura verifica registro y equivalencia del origen, y los ancla
al descriptor. Los guardas de turno revalidan generación, raíces y
revisiones de control de instalación. El mantenimiento administrado
revoca la generación antes de actualizar o retirar, aun en reinstalación
de la misma versión. Una discrepancia observada durante el turno revoca.
El protector de credenciales jamás se mueve a una imagen nueva por
cambio de registro o archivo. D2 no adquiere elegibilidad a partir de
una extracción D1 renombrada, una cadena de ruta o un marcador HKCU.

**Arranque.** El botón «Abrir Workbench con Codex» abre un proceso nuevo
por ruta absoluta verificada a la copia operativa, con argumentos fijos,
directorio de trabajo protegido y entorno acotado. No hereda CWD de
proyecto, PATH de usuario ni ajustes Python/Qt/Codex. El arranque
administrado distingue la imagen por el descriptor protegido y usa el
mismo punto de entrada ordinario. Reserva la frontera de credenciales
antes de crear servicios de proyecto o admitir Python. Ningún texto
de proyecto, ruta propuesta o permiso llega como autoridad desde el
proceso anterior. Resolver primero guardados pendientes y seleccionar
el proyecto explícitamente en la nueva ventana. Para volver al modo
local, cerrar custodio y abrir otro Workbench. Un error deja disponible
la apertura local y no recurre a flags de piloto.

**Modelo de amenaza.** Se aplica el perfil P1-A aceptado. Las cuentas
estándar separadas pueden conservar lecturas ambientales de Windows
y derechos medidos sobre pantalla y portapapeles de `WinSta0`.
El usuario los ve en el consentimiento. Se rechazan exclusiones
sensibles sin denegación efectiva. El administrador y el SID anfitrión
autorizado son de confianza. Un proceso hostil arbitrario que ya corre
como ese SID queda fuera de la garantía, al igual que un compromiso
del sistema operativo. Los controles limitan lo que pueden leer,
modificar o transmitir los actores bajo el alcance medido. Los datos
enviados legítimamente no pueden retraerse al revocar. [Perfil P1-A](../design/codex_authenticated_product_integration_roadmap.md#p1-a--modelo-ordinario-revisado-por-el-autor).

## Experiencia y contrato de autoridad

1. El usuario usa Workbench local aunque falte Codex. «Detectar» muestra
   versión, origen, compatibilidad y estado de provisión. «Detectado,
   pendiente de provisión» no ejecuta el runtime. Detectar y abrir el
   host no autentican, ejecutan el proyecto ni transmiten contexto.
2. «Conectar cuenta» es distinta de abrir Workbench y de Enviar. El
   custodio verifica mediante SIWC el registro, callback, plan y catálogo.
   La UI muestra un alias local o dirección enmascarada solo al usuario,
   estado, caducidad, modelo y esfuerzo solicitado. No expone secretos ni
   identificadores internos. El modelo pertenece a la intersección de
   catálogo de cuenta, catálogo del app-server y perfil probado. O-I
   admite `gpt-6.1-sol` con `low` cuando ambos estén anunciados.
   El terminal confirma el modelo. `low` se etiqueta como solicitado.
   Una cuenta o modelo incompatibles bloquean el envío sin fallback.
3. Seleccionar proyecto requiere una raíz externa local NTFS explícita.
   El host comprueba volumen/ID, cadena canónica, permisos de usuario
   y del actor efectivo, ubicación fuera de instalaciones, runtime,
   perfiles y almacenes, DACL y exclusiones. Rechaza UNC, reparse points,
   enlaces físicos ambiguos, worktrees Git que resuelvan metadatos fuera
   de la raíz, dependencias externas y rutas no verificables. Las
   exclusiones sensibles deben quedar efectivamente denegadas. Las
   lecturas ambientales no forman parte del conjunto transmisible.
   Los archivos elegibles son relativos y tienen revisión medida. El
   estado Git sucio se muestra. Si el destino está sucio en el editor,
   obsoleto o en conflicto, se deshabilita escritura y se conservan ambas
   revisiones. Git limpio tampoco concede permiso de edición.
4. El diálogo de proyecto muestra raíz, identidad y formato, cuenta,
   modelo/esfuerzo, archivos y revisiones, lectura, modificación,
   capacidades de herramientas, destinos de datos y red, Worker,
   riesgos ambientales y plazo. La concesión del proyecto dura hasta
   30 minutos de reloj monótono, con caducidad anticipada por cambio de
   cuenta, modelo, esfuerzo, generación instalada, raíz, ACL, política
   o revisiones de entrada. La actividad automática no renueva el plazo.
   La selección de otra raíz bloquea inmediatamente la generación anterior.
5. Antes de enviar se presenta la instrucción exacta, la guía proyectada
   por el host y el inventario de datos y operaciones. El usuario confirma
   capacidades y efectos de ese turno, destino y tope de un RPC inicial.
   La casilla de retransmisión cifrada empieza desactivada en cada turno.
   Se exige además un permiso de despacho del supervisor, ligado a modo,
   artefacto, provisión, cuenta, perfil, destino y presupuesto. Una
   provisión correcta no habilita autenticación ni despacho real.
6. El host reserva y consume atómicamente un permiso de un uso bajo la
   última comprobación antes de escribir `turn/start`. Una reserva con
   transmisión posible queda gastada o indeterminada, sin reintento.
   Límite inicial de 210 s por turno, 8 POST incluidos el inicial y
   continuaciones, hasta 12 llamadas con identificadores distintos,
   32 ítems y 512 KiB según el ledger v7. Plazo y emisiones son límites
   separados. O-I prueba dos turnos explícitos sucesivos con instrucciones
   y raíces distintas y permisos sintéticos independientes. Cada envío
   nuevo usa un hilo efímero nuevo.
7. Interrumpir cierra el turno y retira su autoridad. Retirar permiso
   bloquea las vías de la generación. Desconectar cierra la composición
   local y exige reconexión explícita. Cerrar sesión retira la concesión
   local y solicita revocación del proveedor. Una revocación remota
   indeterminada se muestra y deja local y durablemente inhabilitada
   la credencial. Se puede resolver el estado sin reabrir inferencia.
   El diff y los documentos guardados siguen siendo locales.

### Operaciones iniciales y egreso

| Capacidad | Aprobación y resultado |
| --- | --- |
| Pregunta y lectura | Instrucción exacta del usuario y guía del host como entradas iniciales. Los tres roles de lectura existentes resuelven a archivos UTF-8 medidos de hasta 64 KiB por rol. Se muestran rutas relativas y revisiones. Solo salen los bytes de la selección y los resultados tipados autorizados. Configuración del actor, rutas absolutas, entorno, stdout/stderr, credenciales y archivos mencionados incidentalmente quedan fuera del wire. |
| Bind/Lower y Run | Un .experimentspec guardado de modelo `linear`, motor `lin` y backend `serial`, con .modelspec y .py derivado explícitos y medidos. Validación inerte de familia y referencia al módulo esperado antes de abrir el Worker. El Worker carga y verifica la procedencia efectiva del módulo en la raíz admitida. Se exige decisión para el mismo par en cada turno, Bind satisfactorio antes de Run y una apertura por operación. Salen solo estado, digest, códigos de diagnóstico permitidos y recuentos acordados. Resultados completos y exportación permanecen en Monitor por decisión local. Los botones de ciencia del host protegido requieren permiso de operación local separado y pasan por Worker, con cero autoridad de relay. |
| Python/Git | `pyxcybsim_check` solo ejecuta la comprobación fija de intérprete aislado y `git diff --check` delimitado al README. Imágenes y rutas fijadas del runtime protegido, sin argumentos libres, red, hooks, fsmonitor, diff externo, textconv ni configuración ajena a la política. Git ausente o metadato externo deshabilitan Check. |
| Edición | Un anexo de hasta 1000 caracteres en el README existente si se autorizó en ese turno y sobre la revisión exacta. El host ejecuta sustitución condicionada y registra el efecto. El conflicto preserva guardado y cambios ajenos. `Review only` cuando la atribución no permite Undo. Undo requiere revisión de salida e identidad vigentes. Las fuentes científicas y módulos derivados quedan de solo lectura en la fase. |
| Red e historial | Relay host al destino oficial de D1 con TLS y sin redirecciones. Loopback sintético por inyección exclusiva de fixture local confiable. Shell general, herramientas de red/MCP, otros endpoints y proveedores y reenvío de historial entre turnos quedan fuera del catálogo. |

El catálogo se congela antes del RPC. O-I no espera una decisión humana
dentro de un callback JSONL. La confirmación previa fija rutas, revisiones
y efectos, y el host vuelve a comprobarlos al ejecutar. Una operación
fuera de alcance se rechaza, dejando al usuario evaluarla en otro turno
explícito. Solo se admite una ejecución de cada operación por revisión,
salvo las tres lecturas por rol. Worker y Check conservan sus límites
de 90 s y 15 s y sus presupuestos de salida. El transporte conserva
su ventana bajo presión.

El relay construye el cuerpo de cada POST desde la autoridad del host.
La partida une permiso de despacho, revisión de proyecto, generación de
cuenta, modelo, esfuerzo, destino, hilo, ordinal y digest. Se comprueba
antes de conectar y al escribir. El cuerpo conserva `store=false`,
`stream=true` y continuidad v7. Una llamada ejecutable espera un terminal
válido del proveedor y ACK nativo y requiere permiso de un uso ligado a
`call_id` y argumentos validados. La apertura del Worker y la aceptación
de su resultado repiten la comprobación. Los sobres auténticos solo
continúan en el mismo turno, con permiso separado e identidad, posición
y TLS acreditados. El ledger los purga al cerrar.
[Contrato Responses v7](../architecture/codex_d1_responses_protocol.md).

## Máquina de estados

La provisión antecede a los ciclos de cuenta, proyecto, sesión y turno.
Estos ciclos se modelan en paralelo. «Sesión preparada» exige
todas las precondiciones. La etiqueta Qt no concede autoridad.
`generación` es un número monótono de autoridad local, distinto de
los identificadores de hilo y turno de Codex.

| Ciclo y transición | Disparador y autoridad | Efecto, persistencia y recuperación | Prueba futura |
| --- | --- | --- | --- |
| Provisión · Agente no configurado → Runtime detectado | Detectar y consultar pasivamente candidatos | Estado de presentación sin persistir autoridad. Ausente deja funciones locales. | Arranque sin agente ni Jobs, con cero tráfico |
| Provisión · Detectado → Runtime verificado | Abrir host protegido con generación, hashes, identidades y guardas válidos | Validar cadena de carga, reservar rol y lock. Falta de runtime recuperable. Integridad, origen o rol incorrectos bloquean. | Trío válido, imagen sustituida, D1 trasladado y D2 falso |
| Cuenta · Autenticación necesaria → Cuenta autenticada | Conectar con host verificado y permiso de autenticación de la modalidad | SIWC del custodio o fixture. Verificar plan, registro y catálogo. Access lease en memoria. Fallo mantiene bloqueado el envío. | Proveedor sintético positivo, plan o modelo ausente |
| Cuenta · Autenticada → Renovada → Autenticada | Conectar/restaurar explícito tras opt-in, o refresh previo al turno con lock | Rotar en custodia con `Mantener conexión` explícito. Exigir vida mínima de lease de 250 s al preparar. El turno usa una sola generación de lease. Cambio de cuenta, plan, catálogo o autoridad invalida proyecto y sesión. Caducidad activa revoca. | Segundo host denegado, refresh concurrente, cuenta cambiada, caducidad con Run |
| Proyecto · Sin proyecto → Proyecto seleccionado → Proyecto verificado | Selección externa y comprobación de raíz/ACL/identidades/fuentes | Medir alcance y revisiones en memoria. Si no se puede medir, dejar apertura local. Seleccionar no escribe ni simula. | Raíz válida y excluida, sustitución, conflicto de editor |
| Proyecto · Verificado → Consentimiento pendiente → Autoridad concedida | Mostrar modelo, cuenta, recursos, destino y límites. Decisión explícita | Emitir solo permiso de proyecto por generación. Denegar conserva selección sin actor ni POST. Operaciones y despacho siguen separados. | Declinar, nueva raíz con el mismo nombre, replay inicialmente apagado |
| Sesión · Cerrada → Sesión preparada | Instrucción y revisión nuevas, conexión vigente, proyecto y operaciones consentidas, presupuesto externo | Medir entradas y composición y abrir app-server aislado. Sesión efímera. Fallo antes de reserva desmonta sin gastar turno. En O-I solo un fixture provee presupuesto sintético. | Sin presupuesto, renovación previa, preparar sin turn/start |
| Turno · Preparado → Activo | Enviar y guard host de exactitud y límites | Consumir permiso al escribir turn/start. Correlacionar hilo/turno y ordinal. Transmisión posible gasta permiso. Cada POST depende de su ledger y lease. | Rechazo antes de reserva, doble clic, respuesta RPC perdida |
| Turno · Activo → Cancelación solicitada → Cerrado | Interrupt, plazo o error de transporte | Bloquear partidas y aperturas. Si vive el canal, drenar ACK y terminal. Al vencer, recoger Jobs. Descartar resultado tardío. Preservar efectos previos y gasto. | Callback a 97 s, cancelar Run, terminal adelantado o ausente |
| Turno · Activo → Cerrado | Terminales congruentes y resultado vigente, cierre de workers | Entregar texto exacto y diff. Cerrar ledger, home y Job. Otro turno exige nuevo acto explícito. | 960 deltas, Qt, recibos de cierre y dos turnos seriales |
| Cuenta/proyecto · Vigente → Revocación → Sesión cerrada | Revocar, cambiar raíz/cuenta/modelo, perder broker, vencer lease o cerrar | Bloquear partidas de forma síncrona, aumentar generación y descartar tardíos. Cerrar sesión anterior antes de conectar otra cuenta. Preservar fuentes, diffs y conversación local. | Viejo lease, raíz cambiada en espera y revocación remota indeterminada |
| Sesión · Cerrada → Error recuperable | Credencial caducada, proveedor caído, conflicto o error sin pérdida de frontera | Mostrar causa y acción local. Nueva conexión o envío requieren decisión expresa. Reapertura compatible solo local y sin hilo remoto. | Reapertura compatible local e hilo incompatible, proveedor caído |
| Sesión · Cualquiera → Error bloqueante | Pérdida de integridad, falta de prueba de limpieza, journal inconcluso o token inverificable | Cerrar Jobs y recursos, activar cuarentena del perfil. Recuperar por ID y mantener ACE ajenas. Sin prueba de retirada no se readmite. | Caída abrupta, residuo que fuerza intervención administrativa |

### Persistencia

- Custodia exclusiva por SID y perfil mediante `CredentialStore.for_workbench`,
  `SignInWithChatGPT` y `renewable_store`. Access token y contraseñas
  Windows en memoria. Autoridad de cuenta volátil por defecto. Opt-in
  de renovación guarda el mínimo DPAPI en estado privado Workbench con
  ACL, lock y ancestros comprobados contra ambos actores. QSettings
  guarda preferencias. Actualizar puede conservar esas preferencias
  y el estado local, pero no permisos, leases ni reservas utilizables.
- Home Codex y pipes efímeros. El perfil inicial no habilita
  `thread/resume`. Ver o reabrir conversación local compatible no
  recupera autoridad ni reenvía contexto. Otra cuenta, proyecto,
  proveedor, perfil, runtime o generación inhabilitan reanudación.
  Se conserva la regresión de retención optativa en otros trayectos.
  La retención nativa ordinaria requiere política y calificación propias.
- Journal NTFS y marcas de consumo guardan identidades, estado y códigos
  saneados fuera del payload, proyecto y alcance de actores. Las marcas
  supervivientes impiden repetir una campaña. Los recibos excluyen
  contraseñas, cuerpos, razonamiento, datos privados y argumentos brutos.
  El usuario conserva fuentes y exportaciones bajo sus permisos normales.

### Origen de los permisos de campaña

El registro de provisión habilita la composición local. El operador
supervisor preaprovisionado solo puede emitir autorización real fuera
del proceso Workbench, bajo aprobación del autor para esa fase.
El registro de campaña separado se custodia bajo la misma frontera
administrativa que el descriptor Windows, con propietario y cadena
de directorios verificados y sin escritura desde el host ni los actores.
La configuración de proyecto, el modelo, la UI, los flags y las
variables de entorno carecen de autoridad para emitirlo.

El verificador propuesto acepta un permiso de autenticación de un uso
ligado a candidato, forma, generación de provisión, destino y ventana
de campaña. Se consume al abrir el flujo de conexión, incluido el
restablecimiento optativo. La conexión ya admitida puede renovar su
lease antes de un nuevo turno mientras conserve identidad y vigencia.
Una reconexión posterior exige nuevo permiso y la renovación tampoco
revive un turno abierto. Cuenta verificada y consentimiento aún no conceden
inferencia. El permiso independiente de despacho contiene además
identidad opaca de cuenta, raíz y revisión de proyecto, perfil, huella
de tarea, límites y un `permit_id` único. Su consumo se registra fuera
del proyecto bajo lock y se revalida antes del RPC y de cada POST.
El fixture offline tiene procedencia distinta y solo admite loopback.
O-I verifica que una provisión válida sin permisos de campaña, un
permiso sintético reutilizado en modo real o un registro aportado
fuera de la raíz protegida se rechazan antes de OAuth o del RPC
pertinente. O-I no emite ni ejercita permisos reales.

El verificador y la ruta cerrada forman parte del candidato O-I
para que D2-R y D2-L puedan usar el mismo binario. D2-R reutiliza su
identidad, composición y entradas medidas y acredita cero despacho
con la puerta real cerrada. Después de D2-R, la entrega de permisos
de campaña autorizados independientemente y la activación de la
ruta real que esos permisos delimitan son las diferencias previstas.
Son actuaciones auditadas externas al payload. Cambiar el payload,
arnés u otros insumos medidos obliga a repetir la calificación
aplicable y Rehearsal.

## Interfaces propuestas para O-I

Son contratos internos de Codex y Workbench. Los nombres de tipos nuevos
son propuestas. Ninguna fila habilita una API pública ni una ruta genérica
para otros backends.

| Frontera y código | Entradas y salidas | Autoridad, ciclo y errores | Prueba |
| --- | --- | --- | --- |
| Provisión/arranque, nueva `services/codex_ordinary_admission.py`, `app.py` y `main_window.py` | Descriptor local versionado de administrador con formato `D1|D2`, generación de provisión, tres SID, manifiestos, identidades de raíz y runtime/perfil fijados. Devuelve provisión verificada efímera y una vista de diagnóstico sin secretos. Entrada local para detectar y abrir. | Solo descriptor protegido y origen efectivamente cargado. Revalidar antes de conectar y en las partidas, sin autoridad derivada de la URL, CLI, registro o UI. Inhabilitar ante generación anterior, ausencia o discrepancia. El administrador conserva la única fuente persistente de provisión. | Provisión positiva en ambos formatos y negativos de layout, huellas, SID, origen y proceso previamente local. |
| Cuenta, `core/llm/siwc.py`, `services/siwc_renewal_windows.py` y `services/codex_connection.py` | Reusar `CredentialStore`, `Account`, lease, catálogo y `CodexConnection`. La UI recibe un estado inerte con alias, caducidad, opciones y razón saneada. | Host único bajo ACL y lock. El lease exacto solo es válido en la cuenta y generación que lo emitió. Error de catálogo o refresh bloquea envío y una rotación no renueva permisos de proyecto. Única persistencia de cuenta mediante opt-in DPAPI bajo su SID. | Conectar, expirar, rechazar cuenta/plan, reconectar, rotar, bloqueo de un segundo custodio, revocar. |
| Admisión de proyecto, `services/codex_ordinary_admission.py`, `codex_siwc.py`, `main_window.py` y diálogos | Selección `Path` local y mapa de roles existentes a rutas relativas, revisiones y huellas, junto con ámbitos, capacidades solicitadas y elección de modelo y esfuerzo. Devuelve una concesión de proyecto inmutable por generación y una vista de consentimiento. | La raíz canónica y el SID autorizados se comprueban con `WorkspaceGrant` y `WindowsProjectScope`. Vida máxima de 30 min en memoria. Una solicitud fuera de alcance devuelve diagnóstico, sin conceder. Cambio de proyecto/quiebra de revisión invalida el estado anterior síncronamente. | Consentir o rechazar, sustituir raíz a mitad de sesión, datos excluidos, revisar cambios concurrentes. |
| Despacho y política, nueva `services/codex_ordinary_turn.py`, `codex_siwc.py` y `codex_local_runtime.py` | Solicitud tipada con instrucción exacta, concesión de proyecto, modelo/esfuerzo, revisiones, lista de operaciones de un uso y replay booleano. Permiso del supervisor vinculado a candidato, formato, cuenta, generación, destino, modo, plazo y un RPC inicial. Devuelve sesión preparada, registro saneado de consumo y terminales. | Dos emisores separados: host tras confirmación del usuario y supervisor de admisión. El host verifica un permiso de registro externo protegido, con identidad y no repetición. El fixture entrega permiso sintético dentro del arnés confiable. O-I no ofrece emisor real ni entrada pública de bypass. Toda reserva potencial sale gastada. | Dos turnos distintos serializados, falta de permiso, doble solicitud, presupuesto indeterminado y generación anterior. |
| Ledger/ejecución, `codex_d1_content.py`, `codex_siwc.py` y `codex_local_runtime.py` | Añadir a `D1TurnContent` una política tipada e inmutable de catálogo y proyección para el turno ordinario, conservando semántica y valores del constructor D1. El call recibido debe coincidir en `call_id`, argumentos y turno con el sellado. Devuelve autorización de paso único y resultado tipado. Usar `D1Post` con bytes y digest producidos en host. | Camino ordinario explícito y cerrado. Mantener el tipo estricto de admisión del piloto y su marcador. Usar mismo lector, parseo v7, relay, ACK y terminales. Sin registrar un catálogo del actor o delegar confianza a Codex. Errores de secuencia, integridad o estado cierran la partida. Todo volátil. | Corpus v7, controles de resultado atribuido, modelo rerouted, presupuesto de transporte, replay y terminal incompleto. |
| Ejecutor científico, `scientific_worker.py` y autoridad en `codex_siwc.py` | Reusar `ScientificExecutor.execute(operation, path, cancellation)`, `BindResult` y `ExperimentExecutionResult`. Proponer un parámetro de perfil ordinario opcional al adaptador con ruta, par medido, revisión del módulo y tipo de permiso. El Worker recibe esa expectativa con la orden y devuelve resultado correlacionado. | Solo SID científico con Job, proyecto de solo lectura y sin red ni secreto. Comprobar ruta y revisiones antes de abrir. Usar la resolución del módulo solo dentro del Worker. Denegar si no se puede garantizar el origen antes del efecto. Volver a comprobar autoridad y correlación antes de aceptar o compartir. Fallo, timeout o cancelación descartan resultado. | Modelo sustituto, referencia no lineal/externa, pérdida de lease, un Job por operación, cero efectos fuera de alcance y cinco CSV de P1-C. |
| Qt y cambios, `widgets/codex_connection_dialogs.py` y `widgets/assistant_workspace_agent.py` | Acciones de detectar, conectar, aceptar ámbitos, Enviar, revocar, cancelar y salir. Vista de solo lectura de estado y resultado. Reusar revisión exacta y restauración existente de `agent_workspace_changes.py`. | La vista dispara solicitudes y el host comprueba vigencia. Hasta cierre comprobado se muestra Cancelando. QSettings solo conserva preferencias. Los cambios previos se pueden revisar con un editor local. | Idioma/teclado, progreso, integridad literal, botón bloqueado con permisos denegados, Review only y conflictos. |

`_Session` hoy acopla el piloto a `D1Admission`, rutas, tarea, RUN
y argumentos fijos. La composición ordinaria debe crear otro camino
explícito que seleccione una política antes de levantar el actor.
Los valores por defecto del constructor D1 y el binder histórico
se mantienen. El hook de autoridad de ítems ya existe en
`D1ResponseStream`. `codex_responses.py` exige `D1Post` y retiene
la autoridad por partida. El ejecutor local solo publica vistas
del resultado comprobado. Se mantiene la frontera de contenido
exacto en `codex_response_protocol.py` y el protocolo nativo en
`core/llm/codex_agent.py` y `_codex_stdio.py`.

La autorización científica conserva handles de directorios y de las
revisiones de entrada con denegación de sustitución/escritura mientras
se vinculan, importan y usan, o exige una copia sellada equivalente.
El host acredita esos objetos, Job, SID y correlación. La procedencia
declarada por el resultado puede corroborar la ruta esperada. Una
cadena emitida por código editable o un mensaje del agente carecen de
autoridad sobre esa comprobación. Una carrera o resolución ambigua
impiden abrir o aceptar la operación.

El contrato de host mantiene proyecto, consentimiento, procedencia,
autorización de operaciones y revisión. App-server, perfil concreto,
SIWC, esquema RPC, relay v7 y replay son específicos de Codex.
Worker, dominio, datasets, exportación y métricas pertenecen al
contrato científico de PyxCybSim. MB-1, MB-2 y MB-3 siguen diferidos.
El diseño conserva esos límites para una extracción posterior,
sin abstraer el adaptador ni incorporar OpenCode.
[ADR existente](../decisions/adr_agent_backends.md).

## Matriz de conformidad futura

Cada negativo usa contadores de OAuth del fixture, reservas, RPC, POST,
aperturas de worker y cambios de bytes según la frontera. Se registran
terminales, Jobs y estado del broker cuando han existido. «Cero POST»
se aplica desde el rechazo. La transmisión previa autorizada sigue en
el recibo.

| Caso | Bloqueo y estado conservado | Evidencia |
| --- | --- | --- |
| Codex ausente | Mantener disponibles el editor y la ciencia local sin conectar ni descargar. | Qt y launcher D1/D2, cero apertura de actor. |
| Versión incompatible | Mostrar el candidato como no elegible y bloquear carga e inicio de sesión. | Versión/config y cero RPC. |
| Binario o módulo con huella incorrecta | Rechazar la composición, incluso si coincide el nombre o procedencia superficial. | Negativos de broker, runtime, DLL/Qt/Python, .pth y módulo worker. Cero credenciales o ejecución de proyecto. |
| Cuenta no autorizada | Catálogo en error, ningún permiso de proyecto, preferencias conservadas. | Fixture de plan denegado, reserva y POST cero. |
| Modelo no disponible | Deshabilitar Enviar, conservar selección del proyecto y borrador. | Intersección vacía sin fallback. El reroute posterior cierra el turno. |
| Proyecto fuera de alcance | Sin actor autorizado, lectura/edición/worker y egreso bloqueados. | Raíz instalada, UNC, reparse, hardlink, exclusión legible y Git externo. |
| Cambio de raíz durante sesión | Invalidar consentimiento y cortar la ruta. Guardar documentos y journal como corresponda. | Autoridad de volumen/ID observada, cero partidas posteriores. |
| Consentimiento denegado | Mantener selección y edición local, sin permisos de proyecto o turno. | Diálogo declinado, cero reservas, aperturas y POST. |
| Consentimiento revocado | Bloquear partida y abrir revisión de efectos previos reconocidos. | Cierre de router/Job, nuevos envíos y workers cero. |
| Herramienta no autorizada | Rechazar operación antes de efecto, mantener evidencia de llamada y efecto previo. | Nombre, argumento, ordinal o duplicado no permitidos, con contadores y canarios. |
| Ejecutar antes de adquirir autoridad | Impedir ejecución Python local en host protegido y todo worker o RPC fuera de permiso. | Negativos de rol, apertura antes del terminal/ACK y de permiso externo. |
| Lease caducado | Cancelar y cerrar el turno. Mantenerlo cerrado tras cualquier refresh. | Reloj controlado, ruta viva y contador de escrituras. |
| Pérdida de broker | Bloquear partidas y forzar el cierre. Conservar diagnósticos y archivos previos. | Invitado real con caída y verificación de guardas y Jobs. |
| Cancelación durante Run | Interrumpir Worker y no aceptar materialización parcial. | Worker termina, Monitor preserva resultado anterior y no se abre exportación. |
| Resultado tardío | Descartar por generación/ID/lease. | Inyectar respuesta tras cancelación, Qt no muestra un éxito nuevo. |
| Conflicto de edición | Preservar la modificación ajena y bloquear reemplazo y Undo. | Comparar bytes, diff y revisión tras un guardado concurrente. |
| Cambio de cuenta o proyecto | Identidad y permisos anteriores invalidados antes de readmitir. | Nuevo consentimiento y permiso, cero uso del lease previo. |
| Reapertura incompatible | Rechazar nativo e historial de otra autoridad. Conservar estado local y fuentes. | Prueba cruzada de cuenta, raíz, modelo, runtime y perfil sin RPC de reanudación. |
| Error de transporte | Fallar sin reintento y conservar los efectos acreditados y el gasto. | SSE inválido, presión, deadline y cierre JSONL. |
| Terminal incompleto | Sin estado completed ni ejecución a partir de ese lote. | Terminal perdido, texto discordante y herramienta retenida. |
| Cierre abrupto de Workbench | Jobs y concesiones dinámicas cierran. Recuperar journal antes de nueva admisión. | Salida del host, ACE anteriores intactas y reapertura en otra generación. |
| Fallo de limpieza | Perfil bloqueado y recurso residual trazable, máxima recuperación permitida. | Inyectar journal/Job pendiente y denegar la admisión siguiente. |
| Reinstalación/actualización con estado anterior | Conservar fuentes/preferencias, invalidar generación de autoridad y exigir reprovisión. | D2 1.1.99 → candidato, reinstalación y retirada con hilos y leases anteriores inhabilitados. |

### Pruebas, evidencias y alcance de O-I

1. Añadir arranque, descriptor y diagnóstico con proceso fresco, sin
   autoridad cuando falta provisión. Cubrir D1 reubicado y D2 origen
   registrado con copia protegida. Fijar dependencia de los tres SID y
   guards al admitirla. Probar ausencia de escalación y de fallback a
   cualquiera de los flags de piloto o A1.
2. Añadir selector y composición de cuenta/proyecto, consentimiento,
   cambio de cuenta, revocación y fuente de permiso independiente.
   Verificar la propiedad de cada estado. Probar un turno ordinario y
   otro con distinta raíz y tarea, sin solaparlos.
3. Integrar catálogo dinámico por revisión, guarda RPC/POST, operaciones
   limitadas, cierre y presentación. Calificar el fixture P1-C más una
   segunda copia elegible con otra ruta y tarea. Exigir que el Run
   que reproduce P1-C obtenga sus cuatro casos y cinco CSV exactos.
4. Congelar **un par sucesor nuevo** con el builder canónico si se
   modifica código distribuido. Registrar hashes, versiones, delta
   permitido por fuente, installer, runtime y broker, y toda evidencia
   por modalidad. Usar Windows limpio IPv4/IPv6, proveedor TLS loopback,
   origen embebido, arranque local y protegido, dos composiciones
   D1/D2 y controles P1-A/P1-C/D2-A relevantes. Para D2 comprobar
   instalación, Inicio, actualización/reinstalación, retención y retirada.
   Cotejar grants/recuperación, protección de procesos y credenciales,
   matriz sintética, revocación y limpieza. Usar copias de arnés:
   `notes/agent-runs/2026-11-27/p1-d1-jsonl-qualification/` y
   `notes/agent-runs/2026-11-28/p1-d2-a-offline/`. Adaptar solo sus
   copias nuevas y auditar terminales y paridad.

Focos comprobados para el wrapper
`conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths`:

- Admisión y seguridad. `tests/test_codex_d1_recovery.py`,
  `tests/test_codex_windows_boundaries.py`, `tests/test_codex_siwc.py`,
  `tests/test_codex_installed_pilot.py`, `tests/test_siwc_pilot_preflight.py`,
  `tests/test_installation_tree_boundary.py` y
  `tests/gui/test_workbench_project_code_boundary.py`.
- Transporte. `tests/test_codex_agent.py`, `tests/test_codex_jsonl_flow.py`,
  `tests/test_codex_protocol_conformance.py`, `tests/test_codex_responses_route.py`
  y `tests/test_siwc_turn_diagnostics.py`. Repetir la sonda
  `callback_window_probe.py` bajo `run_monitored.py` desde
  `notes/agent-runs/2026-11-27/p1-d1-jsonl-rc2-confirmation/`.
- Native Qt/loopback. Separar
  `tests/test_codex_siwc_native_wire.py` y
  `tests/gui/test_workbench_codex_native.py` con
  `PYXCYBSIM_A1_CODEX_EXE` fijado al binario verificado.
  `tests/gui/test_workbench_codex_connection.py`,
  `tests/gui/test_workbench_workspace_agent.py`,
  `tests/gui/test_workbench_installed_example.py` y
  `tests/gui/test_workbench_scientific_worker.py`.
- Distribución. `tests/test_release_candidate.py`,
  `tests/test_documentary_repackaging.py` y `tests/test_d2_installer_contract.py`.

La secuencia de O-I y sus archivos se registran en el prompt sucesor.
Usar `run_monitored.py` para arneses y comprobar
`verify_payload_equivalence.py` y `compare_export.py` bajo su
procedencia. Revisar regresiones A1/Workbench y actualizar solo el
apartado de fase. No usar un PASS de revisión estática como un PASS
instalado. Las condiciones posteriores son:

| Dictamen | Umbral |
| --- | --- |
| PASS O-I | Todo el catálogo acotado funciona en ambos formatos, autoridad separada, paridad, negativos, evidencia de candidatos y revisión independiente sin hallazgo material. Cero despacho real. |
| PARTIAL O-I | Evidencia válida y limpieza probada, faltan controles instalados o cobertura auxiliar. |
| BLOCKED O-I | No se puede acreditar provisión, custodia, ausencia de fallback, resultado científico, cierre o límites efectivos, o aparece un cambio fuera de los archivos o contratos autorizados. Mantener la ruta real inhabilitada. |
| D2-R | Tras PASS O-I y autorización propia, usar el candidato exacto, arnés vinculado, insumos cerrados y red externa deshabilitada. El Rehearsal acredita cero OAuth, reservas, turnos y POST, además de inventario vacío. |
| D2-L | Requiere D2-R válido y autorización nueva del autor para identidad de candidato, cuenta/proyecto, datos, destino y presupuesto. Separar evidencia real, sintética e instalada por origen y modalidad. |

### Regresiones y recalificación

El principal cambio compartido previsto es parametrizar con autoridad
tipada el catálogo que hoy es constante en el ledger y el despacho
ordinario. No se modifican las baselines. Preservar 0.167.1, Responses
v7, terminales, el frame 65, los 960 deltas, límites por entradas/bytes,
ACK de cancelación y ventana 90 + 10 s. Mantener replay separado,
atestado y efímero, autorización previa, recursos de los actores y
custodia, procedencia del worker, resultados P1-C, fuentes inmutables,
Review only y Undo con identidad de revisión. Preservar unidades,
malla, dosis, solver, ZOH y saltos, observables, datasets y métricas.
El modo sin agente mantiene sus operaciones. Repetir regresiones de
D1 y D2-A que correspondan al sucesor en muestras instaladas.

Si cambia el comportamiento de la ruta D1 autenticada en autoridad de
cuenta o proyecto, credenciales, sesión, POST, herramientas, terminales,
aislamiento o resultados, D1 en el sucesor requiere calificación propia
antes de D2-L con candidato fijado, Rehearsal y permiso Live separado.
Si solo se añade una composición y se acredita que el camino D1 conserva
alcance y comportamiento mediante regresión y revisión, se conserva
su aprobación como referencia del escenario observado. La distinción y
su evidencia quedan documentadas antes de considerar D2-L.
[Contrato JSONL](../architecture/codex_jsonl_transport.md).

### Riesgos y decisiones de aceptación

La provisión externa y el snapshot protegido son requisitos del
perfil de esta fase. El alcance de una sola composición por máquina,
las cuentas de Windows separadas, la nueva instancia, la política
LTI acotada y el hilo efímero reducen superficie y permiten verificar
la autoridad de principio a fin. El coste es una provisión previa y
una transición de proceso. La UX local queda operativa si falta esa
composición. El mantenimiento descoordinado puede dejar el origen no
elegible hasta reprovisión. La autoridad viva se mantiene solo para el
snapshot protegido inscrito. Cualquier discrepancia detectada bloquea
partidas y el mantenimiento administrado revoca antes de empezar.

Permanecen los límites P1-A de lectura ambiental y escritorio
compartido, el límite de aproximadamente 100 s con presión y la
ausencia de retransmisión auténtica observada en D1. O-I usa el
corpus sintético de replay y el control de expiración sin ampliarlos.
La prueba real del caso, las familias científicas adicionales, rutas
largas de ejecución, distribución de la provisión y multibackend
conservan decisiones propias. La aceptación del diseño debe ratificar
el alcance LTI inicial, la copia operativa protegida y el tope de
despacho propuesto antes de autorizar O-I.

## Revisión y cierre de diseño

La revisión independiente de arquitectura y seguridad cotejó el
árbol de carga, los tres SID, el broker y el rol exclusivo del host
contra el código. Verificó la separación de la provisión, autenticación,
proyecto, operación y despacho. Revisó específicamente las revisiones
retenidas por el host durante el import del Worker, el mantenimiento
D2, los negativos de egreso, las rutas de 21 pruebas existentes y el
handoff O-I. Dictamen favorable, sin hallazgo material pendiente.

| Validación de O-D | Resultado |
| --- | --- |
| `git worktree list --porcelain`, `git status --porcelain=v1 --branch --untracked-files=all`, `git rev-parse`, `git merge-base --is-ancestor` y `git rev-list --left-right --count` | Salida 0. Entrada limpia en `77a73fa`, ancestro común `d44ac3d` de main/origin/main, 0 commits por detrás y 101 por delante de origin/main. Ascendencia D1 verificada. |
| `env_check.py` y control aislado `find_spec` en om_env, mediante `run_monitored.py` | Salida 0. Python y módulos del worktree. `notes/agent-runs/2026-11-29/p1_od_env_000840.log` y `p1_od_origins_002549.log`. Ruff opcional ausente. |
| `Get-FileHash -Algorithm SHA256` sobre el ZIP D1, ZIP compañero D2-A e instalador | Salida 0. Las tres huellas coinciden con las baselines. |
| Inspección de rutas, enlaces y anclas y `git diff --check` | Salida 0. Verificadas 21 rutas de pruebas existentes, 19 enlaces locales y dos anclas. |
| `check_notes_lifecycle.py` mediante `run_monitored.py` | Salida 0. `notes/agent-runs/2026-11-29/p1_od_lifecycle_002740.log`. |

**P1 O-D — PASS DESIGN · AWAITING AUTHOR APPROVAL.**
Esta fase solo ejecutó inspección y validación documental. P1 O-I
requiere que el autor acepte el diseño y autorice su implementación.
