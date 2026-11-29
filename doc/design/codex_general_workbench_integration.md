# P1 O-D · Codex como agente general de Workbench

**P1 O-D — DONE · AUTHOR APPROVED, 29-11-2026.**
La rectificación vinculante del autor sustituye la propuesta de
admisión ordinaria del commit `1094a04`. Codex será un backend agéntico
opcional de propósito general en D1 portátil y D2 por usuario.
Workbench aporta contexto de proyecto, interacción y herramientas
científicas especializadas. Codex conserva la ejecución de sus
herramientas nativas y la aplicación de sus permisos.
[Roadmap](codex_authenticated_product_integration_roadmap.md) ·
[Diseño histórico sustituido](../archive/codex_ordinary_installed_admission.md).

## Qué demuestra la rama actual

| Componente inspeccionado | Reutilización y cambio de alcance |
| --- | --- |
| `app.py`, `main_window.py`, `LocalCodexRuntime.binding`, `WorkspaceAgentBinding` | El arranque normal abre Workbench sin binding. La entrada explícita A1 requiere ruta de Codex, puerto loopback y rutas de revisión. Reutilizar el punto de composición, la selección de proyecto y el panel. Añadir una composición ordinaria opcional desde la UI con runtime elegido y verificado. Las entradas A1 y de piloto conservan su comportamiento y sus fixtures. |
| `core/llm/codex_agent.py`, `_codex_frames.py`, `_codex_stdio.py` | Reusar handshake, transporte stdio, framing, correlación, control de turnos, recepción de avisos y operaciones de hilo. El cliente actual restringe `turn/start` a fixture o loopback en `_request`, exige MXC fijo en esa ruta y devuelve denegaciones de aprobación en `_deny_request`. Esas decisiones son del adaptador actual. Incorporar un camino ordinario explícito, con métodos tipados según el esquema y respuesta interactiva a las solicitudes nativas. |
| `codex_local_runtime.py` | Reutilizar verificación del ejecutable y auxiliares, arranque, cierre, gestión de salida y, cuando corresponda, el Job de vida del proceso. El TOML A1 fija `approval_policy=never`, proveedor loopback y perfil MXC. El camino D1 reduce además la superficie de herramientas con su propia configuración. Esas políticas quedan en sus vías históricas. El camino ordinario usa la configuración nativa elegida y comprueba su efecto. |
| `assistant_workspace_agent.py`, `_codex_workspace.py` y `agent_workspace_changes.py` | Reusar conversación, cancelación, terminales, vinculación de proyecto, vista de diff y Undo condicionado a revisiones. La señal de denegación actual es observable pero no constituye un diálogo de aprobación. Añadir representación de llamadas y solicitudes nativas y correlación con su turno. La falta de atribución conserva `Review only`. |
| `core/llm/siwc.py`, `codex_siwc.py`, `siwc_installed_pilot.py`, `codex_d1_pilot.py`, `codex_d1_content.py` y `codex_responses.py` | Conservar los pilotos y su evidencia. D1 demostró SIWC del host, relay, catálogo y cuerpo proyectados, tarea y fuente medidas, reserva de campaña y continuidad v7 limitada a su ámbito. `D1TurnContent` fija `MAX_CALLS=12` y `MAX_ITEMS=32` y la capa instalada fija 210 s por defecto. Los ocho POST son un recuento histórico. El diseño anterior propuso ese recuento como tope de producto. Ninguno de esos valores gobierna el modo ordinario. |
| `codex_windows_*`, `p1_windows_egress.cpp`, `credential_host_windows.py` | Conservar el perfil reforzado y sus pruebas P1-A/P1-C/D1 como opción con alcance propio. La copia administrativa, tres SID, broker SYSTEM, guardas WFP y provisión permanente del O-D anterior dejan de ser dependencias del uso ordinario. El Job de ciclo de vida, si se usa, resuelve cierre y cancelación. Por sí solo no acredita aislamiento. |
| `scientific_worker.py`, servicios de especificaciones y ejecución, Monitor y exportadores | Reusar las rutas de ciencia establecidas y sus pruebas. Ofrecer herramientas científicas optativas al agente mediante el registro nativo admitido por la combinación runtime/proveedor. Los servicios científicos siguen validando entradas, resolviendo modelos y produciendo resultados y procedencia. Shell y herramientas generales siguen disponibles según la política de Codex. |

La evidencia D1 aceptada en `8914391` es autenticada para el trayecto
SIWC/Responses v7 medido. D2-A, aceptada en `77a73fa`, acredita instalación
sintética IPv4/IPv6 y sus controles de empaquetado y limpieza. Los ocho
POST y siete operaciones observados, los 960 deltas, los cuatro casos
LTI, los cinco CSV P1-C y los fallos históricos con sus recuperaciones
conservan sus recibos. La experiencia general, la sesión nativa con
proveedor real y el nuevo modo de aprobaciones requieren evidencia
propia. [D1](../validation/p1_private_authenticated_pilot.md) ·
[P1-C](../validation/p1_installed_product_qualification.md) ·
[D2-A](../validation/p1_d2_offline_qualification.md).

## Arquitectura mínima

```mermaid
flowchart LR
    U["Usuario"] --> W["Workbench · proyecto, sesión, aprobaciones y resultados"]
    W <-->|"stdio JSON-RPC v2"| C["App-server Codex · usuario Windows"]
    C <-->|"Autenticación y API de la configuración elegida"| P["Proveedor"]
    C -->|"Permisos y aprobaciones nativos"| G["Archivos, shell, Python, Git, tests y herramientas"]
    C <-->|"Herramienta registrada, cuando esté admitida"| S["Servicios científicos de PyxCybSim"]
    S --> M["Monitor, resultados, métricas y exportaciones"]
```

**Arranque y distribución.** La misma composición ordinaria sirve al
launcher portátil y al instalado. Workbench puede abrirse, editar y
ejecutar ciencia con Codex ausente o desactivado. «Usar Codex» muestra
la ruta resuelta, procedencia, versión y compatibilidad del ejecutable.
El usuario elige una instalación existente compatible o autoriza
aprovisionar una versión verificada en una ubicación por usuario.
Se propone 0.167.1 y su esquema v2 como primera combinación a
calificar. Versiones adicionales entran mediante compatibilidad
probada. El aprovisionamiento comprueba artefactos oficiales, dependencias,
huellas y avisos aplicables, conserva el runtime previo ante fallo y
mantiene los archivos de usuario fuera del payload. Elegir un
ejecutable es un acto explícito. Detectar ausencia o incompatibilidad
solo presenta estado. D2 conserva su instalación por usuario y
D1 su portabilidad. [Operación Windows](../operations/release_candidate_windows.md) ·
[Release fijado](https://github.com/openai/codex/releases/tag/rust-v0.167.1).

**Proyecto y sesión.** El usuario selecciona la raíz de trabajo y su
configuración Codex. Workbench vincula origen del runtime, `CODEX_HOME`,
proyecto, identidad de cuenta disponible, proveedor y política efectiva
al hilo nativo. Se puede optar por el estado de una instalación
existente o por un directorio de estado de Codex propio del perfil del
usuario, fuera del payload. `thread/start` abre una sesión y
`thread/read`/`thread/resume` consultan o retoman el historial admitido.
El inspector de revisión mantiene la identidad que circunscribe los
cambios a los que Workbench puede atribuir Undo. Los permisos de
ejecución los decide Codex. Ante cambios de cuenta, proveedor,
política o proyecto se vuelve a comprobar compatibilidad y se
solicita selección explícita de sesión si corresponde. La ruta y
el alias de cuenta son insuficientes para reanudar cuando falta
identidad confirmable. La lectura local de un historial accesible conserva
su propia semántica. [Protocolo v2 fijado](https://github.com/openai/codex/tree/rust-v0.167.1/codex-rs/app-server-protocol/src/protocol/v2).

El estado de cuenta, el hilo y el turno tienen ciclos independientes.
Un cambio de proyecto o de cuenta requiere cerrar o cancelar el turno
activo antes de volver a vincular la sesión. Renovar la cuenta mediante
el runtime actualiza su estado. Continuar un turno, reabrir un hilo y
volver a autorizar una sesión siguen sus propias comprobaciones. Un
cierre por inactividad puede terminar el proceso conservando la
referencia al hilo, sin tratar la actividad de un turno como inactividad.
Ante una desconexión, mostrar el último resultado confirmado y el estado
de efectos pendientes. Conservar el historial y los archivos existentes.
El usuario puede revisar el diff y resolver conflictos antes de reanudar.

**Política de ejecución.** Workbench muestra perfiles, sandbox, red y
aprobaciones soportados por la versión, Windows y la configuración
administrada. Como opción inicial se propone escritura en workspace
con aprobación a petición donde esa combinación se acredite. El
usuario puede seleccionar las opciones nativas disponibles, incluidas
lectura y permisos más amplios, con el alcance efectivo visible.
La UI transmite las decisiones nativas disponibles para la solicitud
real, con sus identificadores y duración. Cancelar, cerrar la ventana
o recibir una solicitud incompatible resuelve o cancela la solicitud
sin aprobarla implícitamente. El cliente conserva una superficie
tipada de RPC. El catálogo de RPC de control es distinto del catálogo
de acciones que Codex puede decidir y ejecutar con sus herramientas.
Workbench presenta las solicitudes de aprobación nativas sin añadir
un catálogo de herramientas ni confirmaciones propias en el despacho.
Una política inaplicable se explica en UI y requiere selección
explícita. Un fallo del sandbox no degrada automáticamente la
protección. [Políticas del app-server fijado](https://raw.githubusercontent.com/openai/codex/rust-v0.167.1/codex-rs/app-server/README.md).

**Cuenta y proveedor.** La vía preferida usa configuración y
autenticación gestionadas por Codex mediante los mecanismos nativos
calificados. Workbench muestra cuenta, modo y estado mediante el
protocolo de cuenta y solicita login o logout por acción del usuario.
Cuando la autenticación de Codex y el SIWC de PyxCybSim estén
disponibles y calificados, el usuario elegirá entre ambas rutas.
La selección cambia por decisión explícita del usuario.
El proveedor elegido se toma de la configuración admitida. La selección
de modelos usa el catálogo efectivo y muestra errores de elegibilidad
o cuota del proveedor cuando éste los devuelve. El catálogo local
por sí solo no acredita permisos de cuenta. Los hilos existentes
conservan su proveedor conforme al runtime. Un cambio puede requerir
un hilo nuevo y nunca implica cambio silencioso de cuenta o destino.
La disponibilidad de un método en el esquema acredita capacidad de
protocolo. La elegibilidad del producto y de la cuenta se confirma
antes de su calificación real. [Cuenta y sesión en App Server](https://learn.chatgpt.com/docs/app-server) ·
[Proveedor en 0.167.1](https://raw.githubusercontent.com/openai/codex/rust-v0.167.1/codex-rs/app-server/README.md#model-provider-admission).

**Custodia.** En modo nativo, las credenciales pertenecen al almacén
soportado por Codex. Workbench retiene únicamente referencias y
metadatos de autoridad que necesita para la sesión. Evitar secretos en
argumentos, logs, historial, contexto y representaciones Qt. Los
secretos que tenga PyxCybSim para otros servicios se mantienen en sus
almacenes propios y quedan fuera de los datos entregados al agente
y del entorno de sus herramientas. Cuando una credencial del host
necesite protección frente a procesos del mismo usuario, usar almacén,
política efectiva de acceso o frontera adecuada antes de exponer
ese modo de credencial. La ejecución amplia bajo el SID del usuario
lleva sus permisos efectivos. La UI comunica ese alcance y la
posibilidad de acceso a archivos y credenciales del propio usuario
en esa configuración.

**SIWC de PyxCybSim.** Mantener el acceso con tokens administrados por
Workbench como vía especial a calificar por separado. El relay D1 v7
es un hito y un corpus de regresión de esa vía. Su reconstrucción de
contenido y catálogo medidos carecen de autoridad para restringir la
ruta nativa. Cualquier ampliación de SIWC debe respetar el contrato de
ChatGPT plan aplicable, acreditar que las herramientas generales
permitidas se conservan y proteger tokens frente a herencia y acceso
de herramientas. El destino, las capacidades de esa combinación y
el contexto enviado se muestran al usuario. Una función rechazada por
el proveedor se presenta como tal y se conserva la elección explícita
de otra ruta compatible. [Integración SIWC](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server) ·
[Límites de SIWC](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations).

**Ciencia.** Las operaciones de proyecto nativas pueden editar y
ejecutar modelos admitidos por sus permisos. Las herramientas
especializadas añaden, según capacidad efectiva, inspección y
validación mediante parsers, Bind/Lower, Run supervisado y acceso
estructurado a resultados. Reusar la autorización de cada operación
de Workbench cuando invoque un servicio científico del host, incluido
el Worker donde corresponda. Las operaciones usan las fuentes
declarativas, unidades, ejecución, linaje y exportadores existentes.
Modelica/FMU siguen disponibles a través de su integración ya
establecida. Su calificación como herramientas especializadas
distingue simulación fake-first y runtime externo real. Cuando un
proveedor carece del registro de herramienta requerido, Editor y
Monitor siguen accesibles al usuario y Codex conserva sus herramientas
nativas disponibles. Ninguna parte de la ciencia forma una lista
cerrada de lo que el agente puede hacer.

### Límites efectivos y protección del transporte

| Origen | Límite y respuesta |
| --- | --- |
| Codex y Windows | Esquema v2 fijado, capacidades negociadas, perfiles y política administrada, permisos efectivos de NTFS y procesos, y disponibilidad de ejecutables, red y runtime. Son restricciones observables. Mostrar el efecto aplicado y conservar errores nativos. Validar por versión antes de ofrecer capacidades adicionales. |
| Modelo y proveedor | Contexto, funcionalidades, catálogo habilitado, autorizaciones, cuota real, rate limits, latencia, semántica de reintento y contrato de red. Para ChatGPT plan vía SIWC, aplicar las restricciones de Responses de esa vía, incluidas las de herramientas alojadas y de continuación HTTP. Las herramientas locales compatibles se evalúan aparte. |
| Pilotos y propuesta sustituida | Tarea y raíz fijas, LTI, anexo único, reserva de campaña, política `never`, hilos efímeros obligatorios, 210 s, 8 POST, 12 llamadas y 32 ítems. Conservar sus controles en los ensayos respectivos. Omitirlos del contrato ordinario. El timeout global de 60 s de la API cliente y la cota local de páginas del catálogo también se revisan donde impidan un comportamiento nativo legítimo. Terminar la paginación por cursor con progreso y detección de ciclos, sin ocultar entradas por un tope fijo de páginas. |
| Integridad del cliente | Retener validación de frames y correlación, contrapresión en colas acotadas, orden de terminales y agrupación exclusiva de deltas compatibles. Conservar límites de cada unidad de memoria y un camino claro para contenido mayor que ese límite. Desacoplar la espera de usuario y callbacks científicos del lector, preservar control y resultado terminal, y explicar cualquier fallo de capacidad. Mantener plazos de handshake/RPC y recuperación de un canal que dejó de progresar. Una tarea activa o una aprobación pendiente siguen vivas bajo su ciclo nativo y son cancelables. |

Las cotas del cliente no se trasladan a un contador acumulado de turno.
El renderizado y el scrollback pueden usar vistas paginadas del
historial nativo. Un evento terminal, aprobación o resultado de
autorización exige entrega o error explícito. Recuperar una sesión
con el hilo nativo requiere revalidar su asociación. Workbench no
reenvía por su cuenta un `turn/start` de entrega indeterminada.
Conservar frame 65, 960 deltas y los controles de 95/97/~100 s en
el corpus histórico. La variante general debe acreditar carga larga y
esperas legítimas sin heredar la ventana de ~100 s de la ruta
de callback D1 como límite de producto. [Transporte JSONL](../architecture/codex_jsonl_transport.md).

La validación comienza en [O-I1](codex_authenticated_product_integration_roadmap.md#p1-o-i--propuesta-de-implementación-incremental)
con el agente general y las aprobaciones nativas mediante un proveedor
sintético. La calificación instalada distingue la vía ordinaria, los
pilotos previos y el funcionamiento sin Codex.
