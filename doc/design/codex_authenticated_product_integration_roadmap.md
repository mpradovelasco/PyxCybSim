# Codex Authenticated Product Integration

**P1 D1 — DONE · AUTHOR APPROVED.** Cierre formal del 28-11-2026.
[Baseline aceptada y regresiones obligatorias](#p1-d1--done--author-approved).

**Decisiones de cierre vigentes · 30-11-2026.** El autor retiró
`RDX3-RESULT-PROVENANCE-01` del alcance activo
(**WITHDRAWN BY AUTHOR / NOT REQUIRED**). Conserva la procedencia
implementada y los resultados históricos. Los estados abiertos y
las instrucciones de conservar esa obligación que figuran en
registros fechados corresponden a esas fases. El
[mapa consolidado 1.3.0](assistant_agentic_roadmap_p0.md#cierre-de-pyxcybsim-130)
recoge las puertas vigentes. El [backlog UX](../pyxcybsim_workbench_ux_stabilization_backlog.md#ux-global-de-workbench-para-130)
es la autoridad de UX global.

**Estado.** UX-A aceptada visualmente. Fase 1 de diseño y revisión
independiente superada el 23-11-2026. Fase 2 implementada para
fixtures y runtime offline. Fase 3 calificada para el piloto sintético
en los dos límites acordados el 23-11-2026. Fase 4 contó con autorización
para un turno sintético por formato. SIWC instalado D1/D2 quedó **PARTIAL**.
En ambos formatos pasaron autenticación, permiso del plan, catálogo y
revocación. Los dos turnos enviados al proveedor terminaron en `failed`.
El cupo de RC2 está agotado. La [recuperación diagnóstica offline](#recuperación-diagnóstica-de-fase-4)
separó los fallos posibles y validó la instrumentación con Codex 0.167.1.
La causa individual de los dos intentos sigue abierta. [F4R](#f4r--recuperación-autenticada-d1d2-y-proyectos-privados)
cerró con **PASS / AUTHOR ACCEPTED** para el alcance autenticado
sintético instalado D1/D2 de RC7. El primer piloto privado D1 de
[P1](#p1--integración-productiva-con-proyectos-privados) cerró
**PARTIAL** con autenticación, inferencia real y Bind/Lower. El
turno autorizado se consumió. La
[calificación D1 de Metadata RC1](#p1-d1--política-del-relay-y-metadatos-internos-de-responses)
cerró con PASS offline y paridad científica P1-C. La
[confirmación autenticada de Metadata RC1](#p1-d1--cierre-de-la-confirmación-autenticada-de-metadata-rc1)
cerró PARTIAL con paridad P1-C y un bloqueo de mensaje en el octavo POST.
La [calificación de Items RC1](#p1-d1--conformidad-integral-de-responseitem-y-mensajes-finales)
cerró PASS offline. Su [confirmación autenticada](#p1-d1--cierre-de-la-confirmación-autenticada-de-items-rc1)
cerró PARTIAL tras completar Responses y la ejecución científica.
Véase el
[registro de Fase 4](#registro-de-fase-4). Base
`d44ac3d0c5211f6250ebac79bdbd7e444062b48f`, verificada
en `main` y `origin/main` tras el avance rápido de A1 el 23-11-2026.
El recibo local `a1_main_promotion_125900.log` conserva el push normal,
el aviso de la excepción vigente del propietario, los códigos de salida y
los SHA. La política Git se aplicará de nuevo a esta línea cuando corresponda.

## Objetivo y punto de partida

Permitir que el usuario trabaje ordinariamente con Codex autenticado
desde Workbench sobre su proyecto autorizado, con edición directa,
herramientas, diffs, Undo condicionado a revisiones y continuidad de sesión.
Se conservan L7, UX3, C3, A1 local y el modo Apply supervisado.
El [cierre local de A1](assistant_agentic_roadmap_p0.md#a1--cierre-del-alcance-local)
registra el alcance aceptado. R4 demuestra viabilidad autenticada con datos
sintéticos bajo las condiciones del piloto. R6 acredita D1/D2 con
app-server real e inferencia simulada. La inferencia autenticada instalada
y la aptitud para proyectos privados se califican en esta línea.

## Capas y contratos que se conservan

- **App-server y proveedor.** Usar interfaces oficiales y capacidades
  verificadas en el runtime admitido. Tratar la identidad, el directorio
  de estado y los permisos efectivos del servidor como una frontera propia.
  Registrar por separado el acceso a archivos, IPC, procesos hijos y quién
  puede abrir conexiones, incluidas las dependencias de inicio de sesión.
- **Comandos y herramientas.** Conservar MXC y comprobar que su perfil
  efectivo limita a los procesos que ejecutan herramientas, incluidos sus
  hijos. Proteger recursos sensibles y escrituras fuera del workspace.
  Verificar la separación entre la red autorizada del servidor y la red
  de las herramientas. Aplicar cancelación, plazo y limpieza al árbol
  de procesos pertinente.
- **Proyecto y usuario.** El host vincula sesión, cuenta, runtime, perfil y
  proyecto. La autoridad de editar el proyecto y el consentimiento para
  transmitir su contenido tienen alcances distintos. Antes de cada
  transmisión, la autorización vigente debe cubrir destinatario y datos
  que el agente pueda incorporar durante el turno, incluidos archivos
  leídos y salidas de herramientas. Conservar la revisión, los conflictos
  de Undo y las autorizaciones de Apply existentes.
- **Identidad y continuidad.** El servicio local de autenticación conserva
  los secretos de Sign in with ChatGPT (SIWC) en un almacén propio
  protegido. Las conversaciones y los proyectos contienen referencias y
  metadatos locales mínimos.
  El historial de Codex es la autoridad para reabrir su thread. Una
  reapertura requiere una asociación compatible de cuenta, proyecto,
  perfil y runtime. Desconectar, cerrar sesión y borrar historial tienen
  efectos distintos y explícitos.
- **Ciencia y distribución.** Preservar especificaciones, unidades,
  dimensiones, convenciones, ejecución y procedencia. Codex permanece
  opcional para el funcionamiento base. Los manifiestos y binarios
  proceden del empaquetado canónico y las pruebas conservan su
  procedencia. Los candidatos A1 y L7 RC13 se preservan.

## Fase 1 — Diseño de autenticación y fronteras de confianza

**Dependencia.** A1 local aceptada y promovida. Una autorización de esta
fase habilita el diseño y la inspección estática.

**Archivos editables.** Solo este roadmap. Contexto de solo lectura
en `core/llm/codex_agent.py`, `core/llm/_codex_workspace.py`,
`gui/pyxcybsim_workbench/services/codex_local_runtime.py`,
`gui/pyxcybsim_workbench/services/codex_windows_process.py`,
`gui/pyxcybsim_workbench/widgets/assistant_workspace_agent.py`,
`tools/agent/a1_authenticated_pilot.py`, los registros R3–R6 y la
[guía de candidatos Windows](../operations/release_candidate_windows.md).

**Trabajo.** Contrastar la documentación oficial vigente con el esquema
y las capacidades verificables del runtime fijado por A1. Identificar
la ruta de inicio de sesión con ChatGPT aplicable al producto, requisitos
de cuenta y aplicación, alta o aprobación requerida y ciclo de credenciales.
Definir un mapa de identidades, datos, accesos, IPC y egress para servidor,
MXC, host y proveedor. Diseñar el consentimiento para archivos y salidas de
herramientas, con criterios para rechazar proyectos privados cuando el
alcance efectivo no se pueda comprobar. Distinguir garantías de controles
de sistema, supuestos y límites técnicos. Definir recibos sin secretos y
controles positivos y negativos con recursos sintéticos.

**Puerta.** Revisión independiente del diseño y matriz de pruebas antes
de la implementación. Validar con `check_notes_lifecycle.py`,
`git diff --check` y las referencias de esta fase. Los resultados
de esta puerta acreditan el diseño. La identidad de producto, la
protección efectiva y la admisión remota se califican en sus puertas
posteriores.

### Decisión y evidencia de protocolo

La ruta candidata para PyxCybSim local es **Sign in with ChatGPT (SIWC)
con uso del plan y Codex app-server por stdio**. El servicio local de
PyxCybSim administra OAuth. El app-server envía inferencia a Responses
por HTTPS/SSE. Mantiene las herramientas de Codex y la edición directa
bajo el perfil autorizado. El proveedor se fija por el host con
`base_url` de la API oficial, `env_key`, `wire_api = "responses"`,
`requires_openai_auth = false` y `supports_websockets = false`.
El nombre estable de PyxCybSim en `clientInfo` y el de registro deben
corresponder. Se conserva el hilo local. Se verificará `store: false`,
`stream: true`, la ausencia de `previous_response_id` por HTTP y el
formato de herramientas con app-server real contra un stub sintético
antes de cualquier ensayo remoto. La disponibilidad
de shell local se prueba por separado de las funciones alojadas de
Responses, que tienen límites durante la preview.
[Integración SIWC con app-server][siwc-app] · [Límites de preview][siwc-limits].

El login **Codex-managed** entrega el ciclo de credenciales al propio
Codex. El esquema fijado ofrece `chatgpt` (navegador) y
`chatgptDeviceCode`, además de leer cuenta, cancelar login y cerrar
sesión. El piloto R4 solo califica el código de dispositivo con una
cuenta del piloto, MXC y datos sintéticos. El modo experimental
`chatgptAuthTokens` de app-server recibe credenciales externas con
otro contrato, incluido `chatgptAccountId`, y el esquema fijado lo
marca para uso interno de OpenAI. Queda fuera de la ruta SIWC
de producto, que usa el token de la aplicación como Bearer de Responses.
La app comienza con su propio contexto de registro y almacén. No se
migran `auth.json`, sesiones de VS Code, cookies ni tokens de otra
aplicación. El piloto y el backend local de A1 siguen siendo rutas
separadas y conservan su configuración.
[Autenticación de Codex][codex-auth] · [Protocolo app-server][codex-app].

El 23-11-2026 se cotejó documentación vigente, el
[esquema de configuración upstream 0.167.1][codex-config], el
esquema v2 local generado por el binario y el código del host.
La huella del binario es
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`
y la del esquema v2, `b1e5d17224b9d9732b5976012438ba78e2cf7e418b67f8f8a5f5cffe301b875d`.
`ConfigReadResponse`, `ThreadStartResponse` y `ThreadResumeResponse`
permiten comprobar perfil y configuración de sesión. `ModelListResponse`
expone catálogo, esfuerzos admitidos y predeterminado.
`TurnStartParams` admite `model` y `effort`,
y `ModelReroutedNotification` identifica una redirección por hilo y
turno. El terminal de turno aporta su estado. Estas capacidades del
esquema y la configuración documentada permiten diseñar los adaptadores.
El `CodexSession` de producto actual mantiene su lista de métodos y
restringe los turnos reales al proveedor loopback. Usar esta ruta con
SIWC 0.167.1 sigue pendiente de verificación offline y calificación
autenticada. El Code Mode del piloto en otra ruta no califica
`tool_search` ni `programmatic_tool_calling` de nivel superior,
que la preview excluye. Si el binario emite campos o herramientas que la
preview rechaza, desactivar únicamente las funciones incompatibles comprobadas
o calificar otra versión con autorización. Sin reparación mediante una
API privada, una clave alternativa implícita o un segundo motor agéntico.

### Registro, credenciales y habilitación

1. **Registro y consentimiento de cuenta.** La documentación describe
   registro dinámico para el flujo OSS local. Proponer un identificador
   opaco estable por host, el nombre real de la app y un registro por
   cuenta y workspace de ChatGPT. El registro emite un `client_id`
   propio por autorización, reutilizable con la misma identidad.
   El navegador del sistema hace el login. El servicio local abre
   antes un callback unívoco ligado a `127.0.0.1`, con URI exacta,
   plazo, un solo intento activo y cierre en éxito, error o cancelación.
   Mantener esquema, host y ruta entre registro y reautorización.
   Solo puede variar el puerto entre intentos. Validar el cliente
   emitido o previamente asociado, y fijar el recurso a la API oficial
   `https://api.openai.com/v1`.
   OAuth/OIDC usa código, PKCE S256, `state` y `nonce` nuevos. Antes de
   activar la cuenta, validar callback e ID token mediante JWKS, emisor,
   audiencia del `client_id`, caducidad, nonce e identidad verificada.
   Guardar los permisos devueltos por el intercambio y exigir permiso
   de uso del plan para inferencia. La IP y el puerto del callback, el
   código y las URL con pistas de sesión quedan fuera de los registros
   de soporte si permiten recuperar el flujo. El navegador mantiene su
   propia sesión y el servicio solo recibe el callback previsto.
   [Registro y validación SIWC][siwc-signin].
2. **Almacén y renovación.** Servicio local de confianza fuera del
   proyecto, con registro por emisor, sujeto validado y cliente emitido.
   Email sirve para mostrar la cuenta. Candidato Windows con protección
   por usuario mediante DPAPI y ACL sobre un archivo transaccional
   privado. DPAPI por usuario cifra el estado en reposo y requiere
   comprobar por separado el acceso de las otras identidades y procesos.
   Mantener ID y refresh token en el servicio. Dar únicamente el access
   token al nuevo app-server en su entorno privado, sin argumentos,
   herencia a herramientas, configuración, QSettings, transcript o
   logs. Verificar ausencia también en memoria de hijos accesible a
   otros procesos, volcados y vías de diagnóstico conforme al modelo de
   amenaza. Serializar renovación por registro entre instancias y
   sustituir de forma atómica los tokens rotados y sus permisos.
   Renovar antes de admitir un turno que no pueda terminar en el plazo
   de validez. Con `env_key`, cerrar el app-server anterior, iniciar
   otro con el token nuevo y reanudar un hilo retenido compatible en un
   límite de turno. Una expiración, revocación o resultado incierto
   durante un turno interrumpe el envío y conserva revisión de disco.
   Cualquier reintento con efectos requiere una nueva acción explícita.
   [Cuentas, renovación y revocación SIWC][siwc-sessions].
3. **Elegibilidad y trámites.** La licencia BSD-3-Clause de PyxCybSim
   convive con una distribución y un repositorio privados. La guía
   describe la vía OSS local y menciona clientes locales. No acredita
   la admisión de esta configuración privada. Aclarar con OpenAI si
   aplica el registro dinámico al destino de distribución previsto,
   los requisitos de aplicación, cuenta, workspace y región, y si
   corresponde otro procedimiento. La guía indica un formulario
   para interés en aplicaciones de pago o alojadas remotamente.
   No se ha identificado un trámite manual previo universal para OSS
   local, ni se ha registrado esta aplicación. El registro por el
   usuario, el aviso de privacidad, la transparencia de uso,
   los controles de consentimiento y revocación, y el cumplimiento
   de los términos aplicables sí forman parte de la ruta. Los términos
   exigen que el uso del plan a través de SIWC esté disponible sin
   pagar ni actualizar a una versión de pago de la aplicación. El servicio
   se limita a solicitudes del propio usuario en su runtime, sin acceso
   genérico al plan para terceros. La guía de límites menciona clientes
   privados, pero no acredita la admisión de esta distribución concreta. Revisar
   identidad y marca, habilitación voluntaria, gestión de uso y sus
   límites, derechos, tratamiento de datos y obligaciones de
   distribución antes del piloto de producto. La cuenta admisible,
   el permiso de plan y el acceso al modelo siguen comprobaciones
   separadas. No se ha contactado con OpenAI ni usado cuenta en esta
   fase. [Alcance de SIWC][siwc-overview] · [Términos][siwc-terms]
   · [UX de uso del plan][siwc-ux].
4. **D1 y D2.** Mantener Codex opcional, instalado por separado y
   verificado por versión y huellas. D1 portátil no transporta tokens,
   perfil de usuario ni host ID al copiar su carpeta. D2 instala el
   producto y el estado autenticado se crea solo bajo el usuario
   estándar que lo usa. Ambos formatos arrancan sin servidor ni
   cuenta. La ausencia del runtime, MXC incompatible, almacenamiento
   inaccesible o red no calificada deja indisponible la ruta
   autenticada con diagnóstico. No se añade servicio privilegiado,
   dependencia nueva ni descarga automática por defecto. Evaluar
   verificador OIDC/JWKS y backend de credenciales en Fase 2.
   El inventario D1 de A1 RC1 y `pyproject.toml` no acreditan una
   biblioteca JOSE distribuida. Verificar un componente soportado o
   una primitiva de plataforma documentada, con vectores negativos.
   Usar HTTPX calificado por L7 para transporte donde corresponda.
   Cualquier incorporación que
   cambie el empaquetado exige revisión y autorización aplicable.
   Incluir instalación, actualización, retención y eliminación del
   estado por usuario en Fase 4. Un futuro empaquetado binario de
   Codex requeriría calificar licencia, avisos, procedencia y servicing
   de esos artefactos. [Licencia upstream de Codex 0.167.1][codex-license].

### Fronteras de confianza y controles verificables

| Componente e identidad | Acceso admitido y frontera | Evidencia requerida |
| --- | --- | --- |
| Workbench y servicio local de autenticación, usuario estándar que activa la cuenta | El host concede capacidades y consentimiento. El servicio opera con el almacén propio y el navegador del sistema. IPC local autenticado por identidad o handles privados. El intercambio, JWKS, catálogo y revocación del servicio usan solo destinos OAuth/API oficiales efectivamente permitidos. Sin RPC de archivos o credenciales para el agente. | Denegar IPC a otra cuenta, conexión no ligada al intento y callback repetido. Validar que las credenciales nunca cruzan a proyecto, eventos, trazas ni historial de Workbench. |
| Codex app-server fijado, proceso con identidad de ejecución limitada | El lanzador verifica binario, runner y configuración. El servidor tiene stdio privado, un home dedicado y solo las lecturas/escrituras justificadas para ese rol. Recibe un access token de vida corta, nunca el almacén. Sin acceso al perfil general del usuario, otros workspaces ni recursos sensibles. Lanzamiento sin elevación, ACL de proceso y handles explícitos, Job Object y limpieza. | Canarios específicos del servidor para lectura, escritura, alias y otros IPC. Comprobar identidad efectiva, accesos directos y campos de configuración, procesos que quedan y destinos alcanzados. Un Job Object ancla el ciclo de vida. La ACL y los controles efectivos de E/S determinan el confinamiento. |
| Herramientas y descendientes bajo MXC | Perfil nominal comprobado en cada hilo y turno; lectura de raíces admitidas, edición directa en workspace autorizado, herramientas locales. Red deshabilitada. Excluir todo secreto y credencial del entorno permitido. Sin acceso al proceso servidor o al host de autenticación, sus pipes, IPC, handles, almacén, clipboard o servicios que actúen por ellos. | Sondas sintéticas de lectura/escritura, credencial, procesos e IPC, herencias y red IPv4/IPv6 con controles positivos y negativos. Conservación de herramientas, diff, Git local y Undo. |
| Workspace autorizado y rutas protegidas | Canonicalizar identidad y raíces de lectura/escritura; denegar instalación, estado, otros proyectos, secretos y rutas de trabajo ajenas. Las rutas que se eligen para diff/Undo no definen el permiso de lectura ni de envío. Verificar alias y cambios de identidad; si no se puede cumplir una exclusión, no admitir el ámbito. | Positivos con herramientas y edición directa dentro de ámbito, negativos con symlink, junction, hardlink, edición concurrente y cambio de proyecto. |
| Proveedor, identidad de la aplicación y cuenta seleccionada | TLS validado hacia la API oficial. La identidad del app-server puede realizar inferencia solo al destino permitido. La herramienta carece de ese canal. Rechazar redirecciones o destinos inesperados, herencia de proxy, telemetría e integraciones sin política aprobada. | Control de egreso aplicable al proceso y a descendientes, incluyendo destinos permitidos y no permitidos, proxy, resolución, canales locales y evidencias sin payload. Un ajuste `base_url` no restringe sockets. |
| Estado de sesión e historial | Codex es la autoridad del contenido de sus threads. Workbench conserva referencia, identidad y recibos mínimos. Los hilos retenidos y sus archivos quedan fuera del proyecto y no entran automáticamente en consentimientos nuevos. | Reanudación solo con asociación compatible, bloqueo de otro proyecto/cuenta y exclusión de historiales en paquetes, estado del usuario o logs ajenos. |

R3 acreditó controles de MXC sobre herramientas y una lectura del
servidor fuera del ámbito pretendido en un diagnóstico. R4 agregó
un entorno sintético desechable con red del invitado para el servidor
y denegación comprobada de red de herramientas. Ni esa excepción ni
los límites de MXC acreditan separación de lectura o egreso del servidor
en D1/D2. Para proyectos reales, Fase 3 debe calificar una identidad
limitada y una política de E/S efectiva para el servidor, además de MXC.
Candidatos a evaluar son identidad de ejecución dedicada con ACL de
mínimo privilegio y filtrado de Windows, o un aislamiento equivalente
que mantenga el workspace y las herramientas. Si se usa un intermediario
de red controlado, impedir salida directa y verificar que comprueba
identidad y destinos de la ruta oficial. Calificar estos mecanismos
sin aceptar IP compartidas, una lista de configuración o red bloqueada
solo en el shell como evidencia suficiente. LPAC estricto o Hyper-V
requerirían una necesidad demostrada. Si la frontera del servidor o
de sus descendientes no se acredita, el modo privado permanece cerrado.
[Ámbito documentado del sandbox Windows][codex-windows].

### Consentimiento de proyecto y acciones

- **Operación local.** La asociación con el workspace se fija a partir
  de la identidad canónica, capacidades verificadas y perfil. Puede
  permitir ediciones directas y ejecución local dentro del ámbito.
- **Transmisión.** Pedir permiso explícito para el destinatario y uso
  del plan, y describir la categoría de contenido que puede salir.
  Incluye instrucciones, archivos leídos durante el turno, diffs,
  salidas y errores de herramientas, artefactos y contexto histórico
  reutilizado, aunque no estén en el borrador inicial. Adjuntos,
  Sources/RAG, memoria, resultados y rutas del Assistant quedan fuera
  por defecto. La política de lectura real debe limitar todo contenido
  que pueda llegar a una petición, incluido el accesible desde
  configuraciones de proyecto, herramientas e IPC. Este permiso es
  de alcance efectivo, no una promesa de preview exacta por archivo
  de un flujo dinámico. Login y catálogo del servicio de autenticación
  pueden usar su ámbito independiente de cuenta. El app-server con
  egreso y acceso al proyecto o historial espera hasta verificar el
  consentimiento aplicable y las fronteras de ese ámbito.
- **Acciones de mayor riesgo.** No ampliar permisos por instrucción
  del modelo ni por consentimiento de red. Fase 2 conserva
  `approval_policy = "never"` para ampliaciones automáticas y usa
  la confirmación host existente para acciones que requieren una
  decisión individual. La escritura general puede borrar archivos
  dentro de un ámbito autorizado. Si una política exige proteger
  una acción que el perfil no distingue, admitir solo un modo que
  haga cumplir esa restricción y comunicar el límite.

El permiso de transmisión puede mantenerse en la sesión para el mismo
proyecto, cuenta, perfil y versión de política, con duración visible,
recibo de metadatos y revocación. Modelo, destino y alcance quedan
congelados por turno. Un cambio de cuenta, ámbito, perfil, proveedor,
condiciones del uso del plan o material autorizado exige recalcular
la política y, cuando amplía o cambia el consentimiento, pedirlo de
nuevo. Un alcance más estrecho invalida el historial formado con
datos fuera del ámbito nuevo. Revocar bloquea futuros envíos,
interrumpe el activo y limpia
el proceso. La revocación no recupera datos que ya llegaron al
proveedor. El límite técnico de la primera versión es autorizar
el contenido al que el turno puede acceder bajo una política
verificada. Si solo se autorizan algunos archivos, reducir el alcance
efectivo o usar la ruta de revisión de contenido seleccionada por
el usuario; jamás tomar el manifiesto de diff como filtro de envío.
`store: false` es una condición de la API, no garantía de retención
cero. Elegibilidad de los datos privados y aprobación para transmitir
siguen siendo decisiones separadas del login.

### Modelos, razonamiento y ciclo de sesión

- Para SIWC, el catálogo de cuenta se obtiene del `GET /v1/models`
  oficial con el mismo token cuando su uso esté autorizado. Filtrar
  modelos visibles y cruzar con capacidades de Codex de `model/list`
  paginado sin ocultos. Mostrar esfuerzos soportados y el predeterminado
  de cada modelo conocido. Si no hay selección, conservar la última
  elección de esa cuenta y ruta mientras siga disponible, u ofrecer
  el predeterminado compatible del runtime, identificado en pantalla.
  Si no existe una opción comprobable, solicitar selección o mostrar
  el bloqueo. Si falta evidencia de la capacidad, omitir
  el esfuerzo explícito y mostrar «Predeterminado», o deshabilitar la
  elección si el runtime no puede operar en ese estado. Sin inferir
  derechos de un catálogo empaquetado o cacheado. Invalidarlo en cambio
  de cuenta, proveedor o runtime, al perder permiso y al expirar.
  Los cambios de selección se aplican al turno siguiente en la misma
  ruta compatible. Cambiar de proveedor, cuenta o política incompatible
  requiere una sesión compatible o un hilo nuevo. Usar errores reales
  de admisión, cuota, modelo o capacidad. Sin reintento ciego ni fallback.
  [Catálogo e inferencia SIWC][siwc-models] · [Errores y recuperación][siwc-errors].
- Mostrar modelo seleccionado/configurado, modelo de sesión confirmado
  por el runtime y modelo de inferencia solo si hay un dato correlacionado
  y fiable. Una redirección correlacionada es evidencia del cambio que
  indica el evento. Un estado `completed` sin metadatos de modelo no
  identifica quién produjo la respuesta. UX-B1 muestra explícitamente
  simulación, uso autenticado del plan o estado sin confirmación. UX-B2
  mantiene una cabecera breve y los detalles diagnósticos en Session.
- Workbench reutiliza el selector, borrador, permisos y recibos de
  UX-A. Para cada referencia conserva identidad de conversación, origen
  de cuenta/registro/host, proyecto, perfil y runtime, y el ID de Codex.
  Modelo, esfuerzo y su evidencia se guardan en recibos del turno
  según la retención admitida. Al crear un hilo, efímero por defecto.
  Retención optativa explícita para continuidad entre procesos,
  incluida renovación. Si el hilo era efímero al reiniciar, queda
  cerrado sin replay ni reconstrucción automática. Reapertura solo
  con misma asociación comprobada, autorización vigente y capacidades
  del runtime. Incluir en el consentimiento todo historial que Codex
  pueda reenviar aunque el cliente omita los turnos al recuperarlo.
  Si su ámbito no se puede acreditar, abrir un hilo nuevo antes del
  siguiente envío. Sin copiar
  mensajes o estado entre cuentas o proyectos. Descarta eventos
  antiguos tras cambio de proceso, turno, cuenta o proyecto.
- **Desconectar** detiene y limpia procesos, pero puede conservar la
  cuenta y una referencia retenida. **Cerrar sesión** bloquea nuevos
  turnos, detiene procesos y revoca la sesión renovable en SIWC según
  el endpoint oficial de descubrimiento. Si la revocación remota no se
  confirma, eliminar credenciales locales y comunicar el estado y el
  control de revocación en ChatGPT. **Olvidar** retira una referencia
  del host. **Borrar un thread** elimina historial local de Codex solo
  tras confirmación y verificación con su contrato efectivo. Ninguna
  acción de historial se presenta como borrado de datos del proveedor.
  Caducidad o revocación invalida el turno y reabre autorización
  únicamente mediante el flujo oficial; retención y limpieza se
  comprueban también al desinstalar. Los perfiles L7 y el backend
  local permanecen diferenciados en configuración, contabilidad y
  egress. No se convierte una sesión agéntica en Assistant convencional.

[siwc-overview]: https://developers.openai.com/siwc/token-sharing-open-source
[siwc-signin]: https://developers.openai.com/siwc/token-sharing-open-source/sign-in
[siwc-app]: https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server
[siwc-sessions]: https://developers.openai.com/siwc/token-sharing-open-source/profiles-and-sessions
[siwc-models]: https://developers.openai.com/siwc/token-sharing-open-source/models-and-inference
[siwc-errors]: https://developers.openai.com/siwc/token-sharing-open-source/errors-and-recovery
[siwc-limits]: https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations
[siwc-ux]: https://developers.openai.com/siwc/ui-ux-guidelines
[siwc-terms]: https://openai.com/policies/sign-in-with-chatgpt-terms/
[codex-auth]: https://learn.chatgpt.com/docs/auth
[codex-app]: https://learn.chatgpt.com/docs/app-server
[codex-windows]: https://learn.chatgpt.com/docs/windows/windows-sandbox
[codex-config]: https://raw.githubusercontent.com/openai/codex/rust-v0.167.1/codex-rs/core/config.schema.json
[codex-license]: https://github.com/openai/codex/blob/rust-v0.167.1/LICENSE

## Fase 2 — Sesión protegida, modelos y consentimiento

**Estado.** Implementada con fixtures y runtime offline. El host
solo admite el transporte HTTP simulado para OAuth y un proveedor de
inferencia sintético en loopback para esta fase. La ruta remota sigue
inhabilitada en el producto.

**Dependencia.** Diseño aprobado y autorización de implementación.
**Capa editable.** Adaptador y transporte Codex en `core/llm/`, servicios
y vista Workspace Agent del Workbench, ayuda y pruebas focales.
El piloto R4 y la capa científica son contexto de solo lectura.

**Trabajo.** Implementar la ruta oficial elegida con autenticación
interactiva, almacenamiento protegido, diagnóstico de elegibilidad,
caducidad, revocación, cierre de sesión y limpieza. Evitar copia de
credenciales y registro de secretos. Enumerar los modelos que admite
la ruta efectiva, presentar las opciones de esfuerzo de razonamiento
compatibles y aplicar el valor predeterminado documentado cuando
proceda. Comunicar selecciones no disponibles de forma explícita.
Vincular el consentimiento al alcance comprobado, incluida la
incorporación indirecta de contenido durante un turno. Mantener el
modo local y las rutas L7 como opciones disponibles.

### Mejoras UX-B integradas en Fase 2

| Mejora | Contrato y verificación |
| --- | --- |
| **UX-B1 — Identificación de inferencia** | Separar modelo configurado, modelo de sesión y modelo que produjo la respuesta cuando el backend lo confirma. Identificar la ejecución determinista con «Simulado · sin inferencia remota» o equivalente. Mostrar uso autenticado del plan cuando se acredite. Probar cambios de modelo y esfuerzo, redirección correlacionada, metadatos ausentes, backend simulado y errores. |
| **UX-B2 — Cabecera compacta** | Conservar modo, proyecto, estado y configuración efectiva relevante. Mantener la indicación de uso del plan junto al compositor o selector cuando corresponda, con acceso a gestionar su uso. Trasladar versión de Codex, runtime, perfil MXC y metadatos extensos a Session o detalles. Probar ambos modos, accesibilidad y ancho reducido. |
| **UX-B3 — Advertencia de Undo** | Usar un indicador visible y accesible cuando la reversión automática no sea segura, con detalle ampliable que conserve conflicto de revisión, concurrencia, atribución insuficiente y riesgo de sobrescritura. Undo permanece bloqueado en esos casos. Probar que la acción y la elección del usuario siguen la semántica A1. |

Las tres mejoras comparten la vista Codex Agent de UX-A con sesión,
catálogo y razonamiento. El uso efectivo del plan y el modelo que
produzca una inferencia remota se mostrarán cuando puedan acreditarse.

**Puerta.** Fixtures de cuenta elegible y no elegible, errores de inicio
de sesión, matrices de modelos y esfuerzo, cambios de perfil y proyecto,
credenciales aisladas, cancelación y falta de consentimiento. Ejecutar
`run_tests.py --scope sandbox --paths` sobre las pruebas afectadas, las
regresiones Codex/A1 y la integración del Assistant. La prueba con cuenta
real requiere una autorización específica.

**Archivos de implementación cuando se autorice.** Reutilizar
`core/llm/codex_agent.py`, `core/llm/_codex_frames.py` y
`core/llm/_codex_stdio.py` para protocolo. Limitar los módulos nuevos
de OAuth, almacén y consentimiento a las capas de integración del
proveedor en `core/llm/` y los servicios de
`gui/pyxcybsim_workbench/services/` que correspondan. Adaptar
`codex_local_runtime.py` y `codex_windows_process.py` solo donde sea
necesario compartir el arranque y la gestión sin cambiar loopback.
Reutilizar `assistant_workspace_agent.py`, `llm_assist.py`, la ayuda
y los estilos existentes para UX. Añadir pruebas focales junto a
`tests/test_codex_agent.py`, `tests/test_a1_codex_offline_transport.py`,
`tests/gui/test_workbench_workspace_agent.py` y
`tests/gui/test_workbench_llm_generation_consent.py`. El piloto R4,
la capa científica, empaquetado y artefactos calificados son de solo
lectura en Fase 2.

## Fase 3 — Seguridad efectiva, herramientas y recuperación

**Estado.** PASS para el alcance sintético revisado. Se verificaron el
rechazo de redirecciones de Responses y la separación del secreto
renovable de la sesión. La identidad de Windows del servidor conserva
acceso a archivos ordinarios de la cuenta. La ruta privada sigue bloqueada.

**Dependencia.** Sesión y consentimiento verificados con fixtures.
**Capa editable.** Servicios de proceso y permisos, transporte,
integración del Assistant, pruebas y sondas defensivas con datos sintéticos.
MXC calificado, semántica científica y artefactos aceptados son referencias
de regresión.

**Trabajo.** Probar por separado identidad y acceso efectivo del
app-server y de los comandos MXC a canarios de archivos sensibles,
credenciales, dispositivos de comunicación y destinos de red. Verificar
qué límites se pueden imponer al servidor, qué conexiones exige cada
flujo oficial y cómo se observa el egreso sin capturar secretos. Mantener
bloqueadas las herramientas sin autorización de red. Calificar ejecución
de herramientas, edición directa, diff, Git, Undo frente a revisiones
concurrentes, interrupción y recuperación. Comprobar reapertura,
desconexión y borrado por cuenta, proyecto, perfil y runtime.

**Puerta.** Ejecutar las sondas de Windows aprobadas, la prueba nativa
de Workbench y las regresiones A1/UX3/C3. Documentar los límites de la
restricción de egreso. Un recurso privado alcanzable fuera del alcance
autorizado, una credencial visible para herramientas o una exposición
de datos que el usuario no pueda autorizar mantienen deshabilitada la
ruta privada.

## Fase 4 — Calificación autenticada instalada y aceptación

**Dependencia.** Puertas anteriores satisfechas y autorización específica
de autenticación e inferencia para el conjunto de datos y los destinos
de la prueba. **Capa editable.** Empaquetado y documentación de una
candidatura distinta, pruebas instaladas y correcciones focales.
Conservar los candidatos A1 y L7 RC13.

**Trabajo.** Construir candidatos identificados por el flujo canónico
y calificar D1/D2 en Windows limpio, con y sin Codex opcional. Empezar
con un proyecto sintético. Verificar inicio de sesión, selección de
modelo y razonamiento, inferencia real, herramientas, edición, Undo,
continuidad, cancelación, limpieza y cierre o revocación. Repetir las
regresiones L7/UX3/C3 y A1 local, incluida la operación sin repo o Conda.
Cualquier validación con un proyecto privado usa un proyecto elegido
por el autor y consentimiento explícito para los datos y el egreso
verificados. D1 y D2 requieren evidencia autenticada por formato y
presupuesto autorizado para cada ensayo. Si el permiso solo cubre
un turno o un formato, registrar el otro como pendiente.

**Puerta.** Revisión independiente técnica, de seguridad, científica,
UX y de distribución. Conservar huellas, comandos, códigos de salida
y recibos de ambos formatos. Identificar por separado pruebas simuladas,
offline reales, autenticadas sintéticas y, si se autorizaron, privadas.
La habilitación productiva, la aceptación del autor y la publicación
son decisiones explícitas. La ampliación residual
`RDX3-RESULT-PROVENANCE-01` fue retirada el 30-11-2026.
A2–A4 quedan fuera del alcance.

### Matriz de pruebas para Fases 2–4

| Fase y nivel | Casos positivos y negativos | Evidencia y decisión |
| --- | --- | --- |
| **2 · Fixtures sin red externa** | OAuth válido, rechazado, cancelado y caducado; puertos, `state`, `nonce`, firma, emisor, audiencia, identidad o `client_id` incorrectos; plan denegado, credenciales rotadas y refresh concurrente; logout con revocación confirmada o indeterminada; cuentas separadas; falta de consentimiento, ampliación o cambio de ámbito; cambio de modelo y catálogo no habilitante; UX-B1/B2/B3 y reanudación compatible o rechazada. | Pruebas unitarias y GUI. Verificar que el backend real queda inactivo y que los recibos carecen de secretos y contenido no aprobado. Reusar pruebas de preview, Sources, Apply, UX-A, Git y Undo. |
| **2 · Runtime offline fijado** | JSON-RPC válido e inválido, perfil efectivo, modelo/effort, cambios de proceso, expiración, eventos tardíos y reinicio/resume con token señuelo. Stub de Responses para inspeccionar petición sintética, headers acotados, streaming, compatibilidad de herramientas y ausencia de campos incompatibles. | Capturas solo sintéticas y recibos redactados. Superar el stub demuestra compatibilidad local. La cuenta, modelo efectivo y aceptación del servicio quedan sin calificar. |
| **3 · Windows nativo** | Sondas independientes de app-server y MXC con control permitido y denegado de archivos, alias, entorno, almacén, IPC, procesos y egress. Verificar contexto tool/servidor, Git local, interrupción, tiempo límite, retención, cambio de ámbito, expiración y limpieza. | Probar accesos efectivos y cierre seguro en Windows soportado, sin fallback automático. Si el entorno no ofrece frontera verificable, conservar diagnóstico y ruta privada bloqueada. |
| **4 · D1/D2 autenticada con autorización separada** | Usuario estándar, instalación limpia y copias portátiles. Con y sin runtime. Flujo oficial de cuenta, alcance, plan, catálogo, cambio de modelo, ejecución directa de herramienta y un turno sintético autorizado. Validar renovación, revocación, limpieza y retención sin añadir inferencia sin permiso. Regresiones instaladas L7/UX3/C3 y A1 local. | Recibos separados por formato, hash, cuenta sin datos identificativos, modelo, perfil, resultado, cambios y Undo. Calificación de un proyecto privado requiere además decisión específica sobre datos y egress. |

## UX-A — Workspace Agent en Workbench

**UX-A — PASS / AUTHOR VISUAL ACCEPTED.** El 23-11-2026 el autor
revisó las capturas comparativas y aprobó la vista de Codex Agent
implementada en `af49e31`. Aceptó su acento cobalto, separación
del Assistant, controles pertinentes, envío simplificado, gestión
compacta de sesiones, actividad y cambios desplegables y el aumento
del espacio disponible. Se preservan L7/UX3/C3, edición directa,
diff, Undo condicionado y Git. UX-A es la referencia visual de la
integración autenticada. Los cinco fallos de renderizado matemático
de la suite ampliada son una incidencia previa reproducida en
`036181e` y siguen abiertos. La aceptación conserva ese resultado
y se apoya en las 35 pruebas focales, la evidencia Qt nativa y el
app-server real con inferencia simulada.

**Dependencias.** A1 local aceptada y promovida. UX-A se puede ejecutar
independientemente de las fases de autenticación y conserva sus puertas.

**Alcance.** Diferenciar Assistant y Codex en el mismo panel. Reutilizar
el borrador, conversaciones, sesiones agénticas y recibos existentes.
Mostrar proyecto, sesión, backend y modelo cuando se conozcan, y separar
progreso, errores y denegaciones de la actividad técnica desplegable.
Dar prioridad a una acción de envío y a la revisión de cambios cuando
existan. Reunir gestión de sesión e historial en un menú. Mantener
visibles advertencias y confirmaciones relevantes. Restaurar opciones,
fuentes, Context Preview y Apply al volver al Assistant.

**Capa editable.** Los widgets `assistant_workspace_agent.py` y
`llm_assist.py` bajo `gui/pyxcybsim_workbench/widgets/`, el metadato
de presentación del runtime local, estilos, ayuda y pruebas GUI
focales según sea necesario. Mantener el contrato de transporte,
permisos, autenticación, ejecución científica y artefactos aceptados.

**Puertas.** Registrar capturas antes y después de Qt nativo con
dimensiones equivalentes y medir espacio de conversación. Verificar
temas claro y oscuro, escalado, panel estrecho, foco y navegación de
teclado, restauración del Assistant, errores y denegaciones, archivos,
diff y Undo. Usar `run_tests.py` para pruebas del agente, Assistant y
Apply, sonda nativa offline del app-server y
`check_notes_lifecycle.py` para el cierre documental. No se amplían los
permisos ni se inicia sesión. Registrar estado, logs y límites antes
de solicitar la revisión visual del autor.

### Resultado y evidencia de UX-A

La navegación distingue **Assistant** y **Codex Agent** y conserva la
misma conversación y el mismo borrador. La vista agéntica muestra el
proyecto, la conversación, el backend y el modelo configurado cuando
existe ese dato. Se ocultan Task, perfiles y presupuesto convencionales,
Context Preview y sus avisos, compactación, adjuntos y el envío
convencional. Una autorización convencional pendiente conserva su
decisión explícita. Al volver a Assistant, se recuperan sus controles,
incluidos Sources, Research y Apply supervisado.

**Session** agrupa nueva conversación, cambio de conversación, historial,
datos de ámbito, desconexión y gestión de threads cuando está disponible.
**Run instruction** acepta Ctrl+Enter. **Interrupt** aparece durante el
turno. La conversación separa respuestas de actividad técnica y mantiene
visibles errores y denegaciones. La lista de archivos y el diff se
despliegan cuando hay cambios y se pueden contraer. Undo mantiene las
comprobaciones de revisión y atribución. El perfil MXC, los permisos
y la configuración local efectiva conservan el comportamiento de A1.

En Qt nativo de Windows, a 125 % y 700 × 815 píxeles lógicos, el área
de conversación pasó de 89 a 569 px en espera y a 333 px con la
revisión abierta. Al contraerla tras un turno quedaron 536 px. El
borrador pasó de 95 a 70 px en Codex Agent. Se comprobó también el
tema oscuro con un panel estrecho de 499 px lógicos a 150 %. La
comparación usa Workbench real y el mismo proyecto sintético con
Codex CLI 0.167.1 y un proveedor determinista en loopback. La
edición del ejemplo queda en solo revisión por la atribución
disponible. La prueba nativa separada sí verificó Undo sobre
ediciones corroboradas, además de diff, sincronización e interrupción.

La evidencia operativa está en `notes/agent-runs/2026-11-23` del
worktree. Las capturas nativas completas y el script de comparación
están en su carpeta `ux-a`. En `om_env`, con
`P = conda run --no-capture-output -n om_env python tools/agent`:

| Evidencia | Comando y resultado |
| --- | --- |
| Capturas nativas antes y después | `P/run_monitored.py --label <etiqueta> --review-after 60 --hard-timeout 100 -- python notes/agent-runs/2026-11-23/ux-a/capture.py <before\|after\|after-narrow> <light\|dark> <ancho>`. Salida 0 en `ux_a_before_light_131910.log`, `ux_a_before_dark_131920.log`, `ux_a_final_light_144725.log`, `ux_a_final_dark_144736.log` y `ux_a_final_narrow_144744.log`. El antes reprodujo una excepción al entrar en el índice del agente, corregida en UX-A. |
| App-server real, Qt nativo y loopback | `P/run_tests.py --scope sandbox --paths tests/gui/test_workbench_codex_native.py` con `PYXCYBSIM_A1_CODEX_EXE` apuntando al binario fijado. 1 prueba, salida 0, `pytest_sandbox_tests_gui_test_workbench_codex_native.py_144725.log`. |
| Teclado y cambio de modo en Qt nativo | `P/run_tests.py --scope sandbox --paths tests/gui/test_workbench_workspace_agent.py`, con `PYXCYBSIM_A1_NATIVE_GUI=1`, `QT_SCALE_FACTOR=1.5` y `PYTEST_ADDOPTS=-k test_agent_mode_preserves_assistant_controls_and_exposes_tool_denial`. 1 prueba, salida 0, `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_144937.log`. Incluye Tab, Ctrl+Enter, visibilidad de denegaciones y conservación del borrador. |
| Suite focal | `P/run_tests.py --scope sandbox --paths tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_a1_source_authoring.py tests/gui/test_workbench_llm_context_preview.py tests/gui/test_workbench_llm_generation_consent.py`. 35 pruebas, salida 0, `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_tests_gui_test_workbench_a1_source_authoring.py_tes_145216.log`. |
| Regresión de agente y Assistant | `P/run_tests.py --scope sandbox --maxfail 0 --paths …`, 234 pruebas aprobadas y 5 fallos del render de fórmulas, salida 1. El comando completo consta en `pytest_sandbox_tests_gui_test_workbench_workspace_agent.py_tests_gui_test_workbench_a1_source_authoring.py_tes_144737.log`. |
| Control del render de fórmulas | `P/run_tests.py --scope sandbox --maxfail 0 --paths tests/gui/test_workbench_llm_chat.py` desde la fuente base limpia `036181e`. Reprodujo los mismos cinco fallos, con 32 pruebas aprobadas y salida 1. Se conserva `ux-a/baseline-036181e-chat.log` y la primera reproducción aislada `ux-a/baseline-036181e-math.log`. El renderizador devolvió `math_renderer_unavailable` y mostró LaTeX en texto. El editable de `om_env` quedó de nuevo vinculado al worktree de UX-A. |
| Ciclo documental | `P/run_monitored.py --label ux_a_notes_lifecycle --review-after 60 --hard-timeout 120 -- python tools/agent/check_notes_lifecycle.py`, salida 0 en `ux_a_notes_lifecycle_144905.log`. |

Las fases de autenticación productiva mantienen sus puertas
independientes. La validación de UX-A usó datos sintéticos y no abrió
sesiones autenticadas ni transmitió datos a un proveedor remoto.

## Cierre de Fase 1

**PASS de diseño para implementar Fase 2 offline, previa autorización.**
Un agente revisor separado inspeccionó el diff, el esquema 0.167.1, el
adaptador que solo habilita turnos reales para loopback y las fuentes
oficiales. La revisión técnica y de seguridad recomendó avanzar con
fixtures tras incorporar los siguientes hallazgos:

| Severidad de diseño | Hallazgo y disposición |
| --- | --- |
| Alta | La reapertura puede reenviar historial fuera de un permiso reducido aunque se excluyan los turnos de la respuesta de reanudación. Se requiere acreditación previa de ese historial, hilo nuevo para ámbito dudoso y ausencia de replay tras rotación. |
| Alta | La ruta del piloto R4 no prueba la forma del payload de la preview SIWC. Se incorpora verificación offline de campos, streaming y herramientas con el runtime real y un stub sintético. |
| Media | Precisar URI, recurso y vinculación del cliente en OAuth, los términos sobre uso del plan y el carácter interno de `chatgptAuthTokens` en el esquema fijado. Se incorporan en el contrato y las pruebas. |
| Media | La existencia de transporte HTTP no acredita verificación JOSE en D1/D2. Queda definida una puerta de dependencia y su validación. UX-B2 conserva la indicación de uso del plan y su control de gestión. |
| Menor | La evidencia autenticada se registra por D1 y D2, con presupuesto explícito y sin extrapolar un formato al otro. |

Quedan por acreditar la elegibilidad para la distribución privada y
la cuenta previstas, el componente OIDC/JWKS y su distribución, la
protección efectiva de app-server y MXC, la compatibilidad de la
preview con los turnos y los límites de egreso. No hay bloqueo para
diseñar y probar con fixtures. La confirmación del alcance de SIWC
para el destino de distribución, la eventual activación de políticas de
cuenta/workspace y la calificación instalada requieren decisiones
posteriores. A1, L7, UX3, C3 y sus artefactos se conservan.

**Validación documental.** En el worktree de la rama
`codex/authenticated-product-integration`, `om_env` importó `core`
desde ese worktree. `Get-FileHash -Algorithm SHA256` cotejó el
binario, el esquema v2 y ambos artefactos A1 RC1 con los registros
R3/R6. La comprobación estática confirmó 24 rutas de referencia,
14 etiquetas de fuentes oficiales y los encabezados de cierre y
handoff. `conda run --no-capture-output -n om_env python
tools/agent/check_notes_lifecycle.py` y `git diff --check` salieron 0.
Se conserva `codex_product_phase1_documentation.log` bajo
`notes/agent-runs/2026-11-23`. La ejecución se
limitó al documento; el diseño conserva los resultados UX-A y
no repitió pruebas funcionales ni realizó operaciones autenticadas.

## Cierre de Fase 2

**PASS con fixtures y app-server real offline.** Autorización de Fase 2
recibida sobre `a0e40f1`. Implementación y pruebas en la rama
`codex/authenticated-product-integration` (commit `d187b85`).

| Capa | Evidencia |
| --- | --- |
| SIWC local | `core/llm/siwc.py` prepara la autorización con URI de loopback, PKCE S256, estado, nonce, cliente dinámico y permiso de uso del plan. El listener reserva `127.0.0.1` antes de entregar la URI, comprueba autoridad, ruta y estado y cierra tras el callback, la cancelación o el vencimiento del plazo. Las pruebas entregan el callback sintético. El producto carece todavía de una acción que abra el navegador para SIWC. |
| Identidad y credenciales | `core/llm/_siwc_windows.py` verifica RS256 mediante Windows CNG y protege por usuario el estado en SQLite mediante DPAPI. El almacén serializa la renovación, invalida leases rotados y conserva un registro mínimo sin credenciales tras cerrar sesión. La revocación simulada distingue confirmada de indeterminada. No se instalaron dependencias. |
| Transporte, consentimiento y continuidad | `core/llm/codex_agent.py`, `codex_local_runtime.py` y `codex_siwc.py` reutilizan el transporte y el launcher. La ruta SIWC de esta fase acepta exclusivamente el endpoint de inferencia sintético en loopback. La autorización por conversación, cuenta y proyecto se comprueba al despachar el turno y durante la espera. Se interrumpe al invalidar la autorización. Un fixture verifica reabrir un hilo compatible tras rotación sin repetir el turno. |
| UX-B en UX-A | `assistant_workspace_agent.py` muestra «Simulated · no remote inference», separa configuración de los datos reportados por el runtime, ofrece catálogo y esfuerzos compatibles y registra modelo y razonamiento por turno cuando están disponibles. Session contiene los metadatos técnicos, el consentimiento y el cierre de sesión de la cuenta simulada. «Review only» explica por qué un cambio carece de Undo automático. Se mantienen Assistant convencional, edición directa, revisión, Undo condicionado y Apply opcional. |
| Runtime y Qt nativo | Dos pruebas ejecutaron el app-server real, una con A1 loopback y otra con SIWC simulado. El stub de Responses recibió peticiones en streaming con `store: false` y sin `previous_response_id`, `tool_search` ni `programmatic_tool_calling`. Se observaron edición desde herramientas MXC, sincronización con editor y árbol, diff, Undo verificable, interrupción y desconexión. En la variante SIWC se observó el token señuelo en el stub y su ausencia en el entorno del comando. Se denegaron lecturas de canarios protegidos y escrituras fuera del workspace. |

**Revisión independiente.** Un revisor separado encontró que una
reautenticación pendiente podía restaurar credenciales tras logout y
que otra instancia podía rotarlas entre la preparación y el envío.
Se corrigieron con comparación transaccional de la revisión y una
comprobación de credencial y consentimiento en el despacho. Se
verificaron revocación durante la espera de confirmación y en reposo,
esfuerzo predeterminado tras un cambio de modelo, metadatos por turno
y fijación de configuración. El listener valida `state` antes de
aceptar el callback, usa reserva exclusiva de Windows y comprueba el
destino HTTP literal. Se añadieron pruebas para el bind competidor,
el estado o destino incorrectos y la expiración.

**Comandos y recibos.** Ejecución desde el worktree A1 con Python
3.12.16 de `om_env`. Prefijo común `conda run --no-capture-output -n
om_env python`. Los logs se conservan en `notes/agent-runs/2026-11-23`.

| Comando después del prefijo, salvo Git | Resultado y recibo |
| --- | --- |
| `tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/test_codex_siwc.py tests/test_codex_agent.py tests/test_a1_codex_offline_transport.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_llm_generation_consent.py tests/gui/test_workbench_a1_source_authoring.py tests/gui/test_workbench_llm_context_preview.py tests/gui/test_workbench_sources_ux1.py tests/gui/test_workbench_scientific_results.py` | Salida 0, 146 aprobadas. Fixtures, Qt y regresiones focales de A1/L7, Sources y resultados. `pytest_sandbox_tests_test_codex_siwc.py_tests_test_codex_agent.py_tests_test_a1_codex_offline_transport.py_tes_194934.log`. |
| `tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/gui/test_workbench_codex_native.py` con `PYXCYBSIM_A1_CODEX_EXE` en el binario fijado de `a1-r6-agent-control` | Salida 0, 2 aprobadas. Qt Windows con app-server real 0.167.1 e inferencia simulada. `pytest_sandbox_tests_gui_test_workbench_codex_native.py_195007.log`. Se conservan las corridas fallidas de integración, incluido `pytest_sandbox_tests_gui_test_workbench_codex_native.py_194934.log`, cuyo último fallo fue una expectativa errónea del test sobre el código de logout. |
| `tools/agent/check_notes_lifecycle.py` y `git diff --check` | Salida 0. `codex_product_phase2_documentation.log` incluye la comprobación de referencias. |

El resultado heredado del renderizador matemático sigue abierto. La
base anterior a UX-A reprodujo los cinco fallos. Este conjunto focal
excluye esa suite y conserva su evidencia histórica. Los artefactos
aceptados A1 y L7 RC13 y la semántica científica se preservan.

**Límites.** OAuth, autorización, catálogo de cuenta y respuestas
remotas se simularon. El login navegador real, la renovación durante un
intercambio real, la elegibilidad y el uso del plan, el modelo que
produzca inferencia real y D1/D2 autenticados siguen sin calificar. El
plazo del listener limita la admisión. Tras aceptar el callback, el
intercambio mock termina bajo el servicio de autenticación. Se debe
verificar su cancelación y su ejecución fuera del hilo Qt antes de
habilitar OAuth real. DPAPI y las denegaciones MXC observadas no
acreditan aislamiento del app-server ni de otros procesos del mismo
usuario. El stub en loopback no acredita filtrado de egreso, proxies,
redirecciones ni el payload exacto de la ruta efectivamente servida
por `api.openai.com`. Las puertas de las Fases 3 y 4 conservan esos
requisitos. No se abrió un navegador de login ni se transmitió un
turno o un proyecto a un proveedor.

## Fase 3 — Primera calificación

**PARCIAL — controles locales verificados, ruta privada bloqueada.**
Ejecución sobre `87819a5` en `codex/authenticated-product-integration`.
Implementación y pruebas en `30a15f0`.
No hubo login, inferencia real ni transmisión a proveedor. Se
validaron desarrollos locales con Python 3.12.16 de `om_env`, Qt
Windows, app-server 0.167.1 y las huellas fijadas en Fase 1.

| Ámbito | Resultado y alcance |
| --- | --- |
| App-server, ACL y credenciales | **BLOCKED para proyectos privados.** Un comparador nativo obtuvo con `fs/readFile` un canario cifrado por DPAPI fuera del workspace. El adaptador rechaza ese RPC y el comando MXC tampoco pudo leer el archivo. El descifrado se comprobó desde el proceso de pruebas. El launcher usa `CreateProcessW` bajo la identidad del host. El home separado y DPAPI por usuario siguen siendo controles útiles, sin separar procesos de la misma cuenta. No se accedió a credenciales reales. [CreateProcessW](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw) · [DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata). |
| Egreso del app-server | **BLOCKED para proyectos privados.** La petición inicial fue a `127.0.0.1` y contenía el Bearer señuelo. Ante un HTTP 307, Codex reenvió el POST con el marcador de contenido a un segundo puerto local, sin el Bearer. Se excluyeron las variables de proxy y API de prueba del entorno inicial. La fixture fija `respect_system_proxy = false`. Esto no acredita la política de todo el servidor, resolución DNS, proxies del sistema ni conexiones HTTPS reales. No se usaron destinos externos. |
| Herramientas MXC | **PASS para archivos y comandos ensayados.** Python leyó el fichero del workspace y recibió acceso denegado en el canario protegido. Git respondió al control de ejecutable. Qt nativo verificó shell y edición directa. En TCP IPv4 e IPv6, el host conectó a ambos listeners y los comandos MXC agotaron el plazo sin conexión ni aceptación. **PARCIAL para atribución de red.** El resultado delimita esos dos destinos de loopback, sin un error explícito de política ni acreditación de DNS u otros destinos. Los controles de junction/symlink y Git local de R3 se conservan como evidencia histórica. |
| IPC, entorno y ciclo de vida | **PASS en el alcance observado.** Stdio inicializado con pipes explícitos. Se comprobó que la variable señuelo no llega al comando y que el PID sale tras cerrar el Job Object. El código espera primero la salida del servidor y después una población vacía, dentro del plazo de cierre. Accesos a memoria, handles de otros procesos, canales de diagnóstico o IPC ajenos siguen pendientes para una identidad distinta. |
| Callback y sesión | **PASS con fixtures.** `SignInWithChatGPT.start_fixture_sign_in()` reserva el callback y ejecuta espera e intercambio fuera del hilo llamante. Cierra el listener al admitirlo. Cancelar o dejar vencer el plazo impide persistir la respuesta tardía. Un handler simulado ya iniciado debe retornar antes de terminar su worker. El cierre, las autorizaciones y la reapertura compatible se verificaron con fixtures; el intercambio real y su revocación quedan pendientes. |
| Workbench y recuperación | **PASS local.** El proyecto desechable de Qt se creó fuera del checkout para evitar el descubrimiento de recursos por directorios ascendentes. Se comprobaron A1 loopback y SIWC simulado, shell, editor, árbol, diff, Undo, interrupción y desconexión. Un conflicto de revisión detectado al pulsar Undo conserva el archivo, activa el aviso compacto y deshabilita la acción para esa revisión. Los fallos de acceso transitorios conservan la opción de reintento. La regresión focal conserva comprobaciones de Apply, L7/UX3/C3, Git, retención y separación de conversaciones. |

**Alternativas soportadas.** El ensayo de redirigir `USERPROFILE`,
`APPDATA` y `LOCALAPPDATA` a subcarpetas del Codex home afectó al
proveedor de archivos y al modo de lenguaje de PowerShell bajo MXC.
Se retiró ese cambio para conservar las herramientas. Modificar
variables por sí solo tampoco introduce una identidad de seguridad.
Para el servidor, evaluar un token restringido con DACL de admisión,
escritorio e IPC adecuados, o una cuenta estándar separada y
aprovisionada explícitamente. Para un piloto sintético instalado,
Windows Sandbox sin carpetas mapeadas ni redirecciones reduce el
alcance a los datos del invitado. Habilitar su red no limita por sí
mismo los destinos. Ninguna de estas opciones sustituye MXC para
las herramientas ni se impone al agente local. [Tokens restringidos](https://learn.microsoft.com/en-us/windows/win32/secauthz/restricted-tokens)
· [Configuración de Windows Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file).

Codex 0.167.1 documenta `[application.network]` en requisitos
administrados para destinos de HTTP y WebSocket del propio runtime,
incluidas redirecciones. Se evalúa aparte de la red de herramientas.
El Workbench no instaló esa política ni cambió el firewall del host.
Su calificación debe incluir el comportamiento tras combinar los
requisitos efectivos y una frontera de red independiente cuando se
necesite garantizar egreso del proceso completo. Para consentimiento
privado limitado al workspace, acreditar un perfil de lectura
estricta, exclusiones estables y alcance de salidas e historial. El
perfil productivo local permite lecturas vecinas ordinarias.
[Red de aplicación en app-server 0.167.1](https://raw.githubusercontent.com/openai/codex/rust-v0.167.1/codex-rs/app-server/README.md#application-network-policy).

**Revisión independiente.** Un revisor separado confirmó tres
hallazgos de severidad alta para la ruta privada, sobre identidad y
acceso directo del servidor, aislamiento de DPAPI por cuenta y egreso.
También confirmó que el perfil de lectura de A1 no acredita
consentimiento restringido al proyecto. Revisó la admisión del
callback y la cancelación, el cierre Job y la sonda de redirección.
La indisponibilidad del uso privado se mantiene como disposición,
con una calificación de identidad y red aún pendiente. Los cinco
fallos heredados del renderizador matemático conservan su evidencia
de UX-A y quedaron fuera de esta regresión focal.

**Comandos y recibos.** Prefijo común `conda run --no-capture-output
-n om_env python`, ejecutado desde el worktree de la rama. Logs bajo
`notes/agent-runs/2026-11-23`.

| Comando después del prefijo, salvo Git | Resultado |
| --- | --- |
| `tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/test_codex_siwc.py tests/test_codex_agent.py tests/test_a1_codex_offline_transport.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_llm_generation_consent.py tests/gui/test_workbench_a1_source_authoring.py tests/gui/test_workbench_llm_context_preview.py tests/gui/test_workbench_sources_ux1.py tests/gui/test_workbench_scientific_results.py` | **148 PASS**, salida 0, QSettings intactas. `pytest_sandbox_tests_test_codex_siwc.py_tests_test_codex_agent.py_tests_test_a1_codex_offline_transport.py_tes_201740.log`. |
| `tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/test_codex_windows_boundaries.py tests/gui/test_workbench_codex_native.py`, con `PYXCYBSIM_A1_CODEX_EXE` en el binario fijado de `a1-r6-agent-control` | **4 PASS**, salida 0, Windows nativo, QSettings intactas. `pytest_sandbox_tests_test_codex_windows_boundaries.py_tests_gui_test_workbench_codex_native.py_201740.log`. PASS de la sonda indica que se reprodujo la redirección, no que el egreso esté restringido. |
| `tools/agent/check_notes_lifecycle.py` y `git diff --check` | Salida 0. `codex_product_phase3_documentation.log` incluye imports, huellas y referencias. |

Se conservan las ejecuciones intermedias con salida 1. La prueba de
red registró primero `WSAEWOULDBLOCK` al usar `connect_ex` y luego
un timeout sin código nativo con `connect`. La prueba final registra
el timeout separadamente de una denegación. También se conservaron el
ensayo de perfil de usuario desechable que alteró PowerShell y el
caso que detectó el aviso de Undo ausente tras un conflicto tardío.

## Fase 3 — Cierre del alcance sintético revisado

El autor autorizó conectividad configurable del backend para servicios
de integración y datos sintéticos. La admisión del piloto se decide por
el destino efectivo de cada envío de inferencia y el acceso al secreto
renovable. La red de las herramientas sigue bajo su perfil MXC. La
primera calificación anterior conserva el resultado del cliente HTTP
directo y el canario accesible por la cuenta de Windows.

| Comprobación | Resultado y frontera verificada |
| --- | --- |
| Redirección del contenido | El Workbench inicia una ruta HTTP local por proceso para A1 y SIWC. El único método admitido es `POST /v1/responses`. El host conecta directamente al puerto sintético autorizado, sustituye la credencial local de sesión por el bearer de acceso cuando corresponde y consume las respuestas 3xx devolviendo 403 sin Location. El binario 0.167.1 dirigió el POST marcado al origen de prueba y terminó el turno como fallido. El segundo listener recibió **cero peticiones**. La matriz local distingue destinos relativos y otro puerto. El camino 200 entrega eventos SSE antes del fin de la respuesta. [Esquema de proveedores del runtime fijado](https://raw.githubusercontent.com/openai/codex/rust-v0.167.1/codex-rs/core/config.schema.json). |
| Secreto renovable | Un proveedor desechable de diagnóstico usó el callback oficial de credencial del binario real. Su proceso hijo recibió únicamente dos cifrados generados para la prueba. Con DPAPI CurrentUser pudo verificar el primer señuelo. Con los mismos permisos y el cifrado de sesión disponible, el segundo quedó inaccesible. El app-server utilizó la respuesta de control del callback en una petición al listener autorizado. El proceso hijo hizo la operación criptográfica. Workbench excluye esa configuración de callback en su recorrido normal. |
| Almacén y sesiones | Workbench exige una base SQLite en memoria. DPAPI utiliza además 32 bytes aleatorios propios de cada almacén, que permanecen en el proceso host. El servidor recibe una capacidad aleatoria de la ruta local, sin bearer de proveedor ni tokens de renovación o identidad. La renovación dentro de la sesión sigue disponible. Tras cerrar el almacén se requiere autenticar de nuevo. Para retención explícita, `CredentialStore.for_workbench` conserva solo el identificador público estable en un archivo de metadatos. El propietario cierra primero la sesión del agente, después el servicio de identidad y el almacén. El almacén anterior en disco queda limitado a pruebas OAuth independientes y no se admite al crear el agente. |
| Consentimiento y herramientas | En SIWC, cada POST exige turno activo, consentimiento, lease vigente y ausencia de cancelación observada. La autorización cubre los envíos ya iniciados. La ruta finaliza al cerrar el proceso. El procesamiento de comandos, edición, Git, revisión, Undo, eventos y recuperación continúa en el harness y Workbench existentes. |

**Riesgo residual aceptado para estos ensayos.** La conectividad del
proceso puede ser más amplia que el proveedor autorizado. Las
comprobaciones cubren la ruta de inferencia configurada. Un servidor
hostil bajo la misma cuenta, lecturas de memoria, volcados, paginación,
otras conexiones y el acceso a archivos privados quedan fuera de las
garantías. MXC protege las herramientas según el perfil observado.
El buffer por POST admite hasta 16 MiB y hay cuatro conexiones locales
simultáneas por sesión. El transporte calificado llega a servicios
sintéticos en loopback. La instalación deberá verificar explícitamente
TLS, identidad del proveedor y transmisión del turno al incorporar la
ruta HTTPS oficial. El OAuth sigue en MockTransport. La autorización
actual termina antes del login, de la inferencia real y del uso privado.

**Revisión independiente y compatibilidad.** La revisión de seguridad
identificó la ventana entre la cancelación y el ACK de `turn/start`,
la revalidación del lease en cada envío, el cierre de sockets y la
estabilidad de la identidad pública para reanudar historiales. Se
corrigieron y revisaron esos puntos. La revisión final confirmó la
admisión antes de conectar al origen y de transmitir. Las 14 variantes
autorizadas produjeron 14 conexiones TCP y 14 POST al origen. Las
solicitudes denegadas no añadieron conexiones. El runtime conserva la
edición sobre el proyecto y el perfil MXC. Una configuración antigua
retenida que difiera de la configuración verificada se conserva y
requiere abrir una sesión compatible. La reapertura entre instalaciones
y su inferencia permanecen en la matriz D1/D2. Los cinco fallos
heredados de renderizado matemático mantienen su registro anterior.

**Validación del cambio `2223c94`.** Worktree
`codex/authenticated-product-integration`, Python de `om_env`.
Directorio de los recibos `notes/agent-runs/2026-11-23/`.

| Comando | Resultado y recibo |
| --- | --- |
| `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/test_codex_responses_route.py tests/test_codex_siwc.py tests/test_codex_agent.py tests/test_a1_codex_offline_transport.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_llm_generation_consent.py tests/gui/test_workbench_a1_source_authoring.py tests/gui/test_workbench_llm_context_preview.py tests/gui/test_workbench_sources_ux1.py tests/gui/test_workbench_scientific_results.py` | **152 PASS**, salida 0. Fixtures SIWC, HTTP local, protocolo, sesiones, Qt y regresiones A1/L7/UX3/C3. `pytest_sandbox_tests_test_codex_responses_route.py_tests_test_codex_siwc.py_tests_test_codex_agent.py_tests_te_205029.log`. |
| `$env:PYXCYBSIM_A1_CODEX_EXE=(Resolve-Path 'notes/agent-runs/2026-11-23/a1-r6-agent-control/codex.exe').Path` seguido de `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/test_codex_windows_boundaries.py tests/gui/test_workbench_codex_native.py` | **5 PASS**, salida 0. Codex 0.167.1 real, Qt Windows, MXC, una respuesta de control del callback, inferencia sintética. QSettings intactas en ambas suites. `pytest_sandbox_tests_test_codex_windows_boundaries.py_tests_gui_test_workbench_codex_native.py_205029.log`. |
| `conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py`, `git diff --check` y `git diff --cached --check` | Salida 0. Comandos, origen de importación, huellas y referencias locales en `codex_product_phase3_synthetic_closeout.log`. |

## Roadmap execution handoff

Ejecutor [action-execute-roadmap-phases](../../.github/prompts/action-execute-roadmap-phases.prompt.md).
Modo por defecto `stop_after_each_phase`. El prompt de planificación
no habilita implementación. La continuación automática requiere
invocar el ejecutor con `ROADMAP_EXECUTION_MODE = auto_continue_until_blocked`
y respetar las autorizaciones y puertas de cada fase.

### Prompt ejecutado — Fase 2

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Autorizo la Fase 2 de Codex Authenticated Product Integration para
implementación local y validación con fixtures, sin iniciar sesión ni
utilizar inferencia remota. Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y
doc/design/codex_authenticated_product_integration_roadmap.md.
Usa la rama local codex/authenticated-product-integration. Verifica
worktree, commits y om_env. Toma como línea base A1 aceptada, UX-A
visualmente aceptada y el diseño Fase 1 revisado. Inspecciona el esquema
v2 fijado y las fuentes de solo lectura de Fase 1, R3–R6 y R4.

Implementa el contrato SIWC de uso del plan de Fase 1 detrás de una ruta
que permanezca deshabilitada para tráfico real. Reutiliza el transporte,
CodexSession y su lista de métodos, el launcher, Workspace Agent de
UX-A y los servicios de cuenta, proyecto y auditoría que corresponda.
Usa el alcance editable de Fase 2. Conserva el backend loopback, L7,
UX3, C3, Apply optativo, herramientas, edición directa, Git, diff y Undo.
Mantén efecto real de permisos independiente de autenticación y de
consentimiento. No introduzcas un segundo Assistant o historiador.

Implementa registro OAuth/OIDC de la app, verificación JWKS con
componente soportado, almacén por usuario y registro, renovación
serializada, reinicio/resume compatible sin replay y logout con
revocación visible. Usa tokens y cuentas señuelo. Limita el token del
servidor a la configuración verificada del proveedor y excluye los
secretos de herramientas, proceso incorrecto, proyectos y registros.
Congela la autoridad del turno y vincula el consentimiento al
contenido accesible, herramientas e historial que puedan salir.
Si se precisa una dependencia nueva o una decisión sobre aislamiento
fuera de alcance, registra el bloqueo y no amplíes permisos.

Integra UX-B1/B2/B3 en la misma vista. Combina catálogo de la cuenta y
capacidades de Codex y selecciona modelos y esfuerzo sin fijar un
modelo único. Identifica simulación, configuración de sesión e
inferencia confirmada por separado. Conserva la cabecera compacta,
detalles accesibles y advertencia de reversión con la autoridad A1.
La elegibilidad, la red y los proyectos privados conservan sus puertas.

Aplica la matriz Fase 2 con fixtures sin red externa y, donde proceda,
Codex 0.167.1 real contra un stub de loopback sintético. Verifica el
payload de preview, credenciales señuelo, cancelación, recuperación e
identidad efectiva. Ejecuta en om_env el wrapper run_tests.py con
--scope sandbox --paths sobre tests/test_codex_agent.py,
tests/test_a1_codex_offline_transport.py,
tests/gui/test_workbench_workspace_agent.py,
tests/gui/test_workbench_llm_generation_consent.py,
tests/gui/test_workbench_a1_source_authoring.py y las pruebas nuevas
o afectadas. Califica Qt nativo y el caso Codex offline con
tests/gui/test_workbench_codex_native.py y el runtime fijado si procede.
Ejecuta tools/agent/check_notes_lifecycle.py y git diff --check.
Solicita revisión independiente, conserva comandos, salidas, logs,
los fallos heredados y el SHA local. Actualiza el roadmap y el prompt
de Fase 3. Detente tras el cierre de Fase 2.

No abras un flujo OAuth real, registres la app ante OpenAI, pruebes
una cuenta real, envíes datos, uses un proveedor remoto, cambies
main, reconstruyas candidatos aceptados ni publiques.
```

### Prompt ejecutado — Fase 3

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Autorizo Fase 3 de Codex Authenticated Product Integration para
implementar y calificar offline la seguridad efectiva en Windows, la
ejecución de herramientas y la recuperación. Trabaja en la rama
local codex/authenticated-product-integration. Verifica su HEAD, la
base A1 aceptada, las huellas del runtime y esquema fijados y el origen
de los imports en om_env. Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y este roadmap.
Usa Cierre de Fase 2 y los registros A1/R3, R4 y R6 como evidencia del
alcance exacto ya probado. Conserva resultados, artefactos y diagnósticos.

Implementa solo los ajustes de proceso, política e interfaz que exija
la frontera de Fase 3. Evalúa mecanismos soportados para restringir
al app-server con identidad y directorios de estado explícitos. Califica
por separado servidor, host y procesos MXC. Aísla el almacén por usuario,
el identificador de host, tokens, journals y handles de diagnóstico.
Usa canarios sintéticos para probar ACL, lectura, escritura, junctions
y symlinks, IPC, entorno, hijos, red y limpieza. Incluye control
permitido y denegado para cada frontera. Comprueba el perfil aplicado,
approval y cancelación sin ampliar permisos ni reemplazar el harness.
Protege el callback y prepara gestión fuera del hilo Qt y cancelación
del intercambio, con el navegador y la identidad simulados.

Modela y prueba offline el egreso del servidor y la denegación de red
para herramientas. Usa endpoints sintéticos controlados para comprobar
destino y puerto, DNS, IPv4/IPv6, redirecciones y proxies aplicables.
Registra qué parte impone el sistema y qué parte depende del runtime.
Comprueba permiso y lease vigentes, alcance del historial y de salidas
de herramientas, inspección sin secretos y cierre ante cambio de alcance.
Separa el formato SIWC observado con loopback de cualquier comportamiento
que requiera calificación posterior contra el proveedor oficial.

Con app-server real offline, verifica desde Workbench herramientas,
edición directa, Git local, diff, conflictos en Undo, editor y árbol,
interrupción, plazo y reanudación o eliminación de hilos por cuenta,
proyecto, perfil y runtime. Conserva UX-A/UX-B, A1 local, las rutas
L7/UX3/C3 y el Apply opcional. Reusa las pruebas tests/test_codex_siwc.py,
tests/test_codex_agent.py, tests/test_a1_codex_offline_transport.py y
tests/gui/test_workbench_codex_native.py con las regresiones afectadas.
Ejecuta tools/agent/run_tests.py --scope sandbox --paths con om_env,
tools/agent/check_notes_lifecycle.py y git diff --check. Solicita revisión
técnica y de seguridad independiente. Conserva comandos, códigos de
salida, logs, identidad de ejecución y límites. Si algún acceso privado,
egreso o secreto queda fuera del control comprobado, deja la ruta remota
inhabilitada y registra el bloqueo sin rebajar la política.

Actualiza este roadmap y prepara el prompt Fase 4, con autorización
independiente para la cuenta, datos, destinos, formato D1/D2 y número de
turnos. Detente tras Fase 3. No abras el OAuth real, registres la app
ante OpenAI, uses cuenta o proveedor reales, transmitas datos privados,
inicies Fase 4, reconstruyas artefactos aceptados, cambies main ni publiques.
```

### Próximo prompt ejecutable — Fase 4 (autorización utilizada)

La prueba instalada usará el alcance sintético revisado. El siguiente
texto es una propuesta de autorización para D1/D2. La aceptación de
la ruta privada mantiene su propia puerta.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Autorizo Fase 4 de Codex Authenticated Product Integration únicamente
para una calificación instalada con proyectos sintéticos. Trabajo en
la rama local codex/authenticated-product-integration. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
doc/documentation_lifecycle.md, el ejecutor action-execute-roadmap-phases,
este roadmap y la guía release_candidate_windows. Verifica base, commits,
entorno y huellas. Conserva la evidencia Fase 1–3, A1/R4 y R6.

Antes de usar la cuenta, verifica en cada instalación desechable la
identidad del servidor, la ausencia de datos privados y credenciales
ajenas, el perfil MXC y la limpieza de procesos. Adapta la ruta de
Responses al endpoint HTTPS oficial con verificación de certificado y
hostname, conexión directa y rechazo de 3xx. Comprueba el caso permitido
y un destino no autorizado con señuelos. Verifica el almacén renovable
de sesión, su cierre, consentimiento y cancelación antes del envío.
Para este piloto se autoriza conectividad del backend en el invitado
durante la prueba. Registra destinos configurados y limitaciones de
observación; la calificación cubre el contenido sintético enviado por
la ruta autorizada. Conserva las herramientas MXC sin red en este
perfil y mantén bloqueada la ruta privada.

Autorizo compilación, instalación y desinstalación de dos candidatos
nuevos D1 y D2, separados de A1 RC1 y L7 RC13, mediante los wrappers
canónicos. Codex permanece opcional, fijado y verificado por huellas.
Usa Windows desechable con usuario estándar, sin directorios o
credenciales del host. Comprueba arranque sin checkout ni Conda y
funcionamiento base sin Codex. El alcance editable es empaquetado
de candidatos, pruebas instaladas, correcciones focales del backend/UI,
ayuda y roadmap. Artefactos aceptados y capas científicas de solo lectura.

Para cada formato expresamente aprobado, usa una cuenta ChatGPT
designada y elegible. Autorizo el registro oficial del cliente SIWC y
la autenticación interactiva desde un perfil desechable por formato,
incluidos consentimiento y MFA gestionados por el usuario en el
navegador oficial. Usa los endpoints oficiales de autorización y
token de auth.openai.com, el discovery/JWKS y la revocación allí
anunciados y api.openai.com/v1 para catálogo y Responses. Prevalida
los dominios, puertos y redirecciones del navegador y, si procede,
las dependencias del proveedor de identidad elegido por el autor.
Si aparece otro destino imprescindible, detente para su aprobación.
Autoriza renovación y revocación de esas sesiones de prueba. No
copies credenciales ni uses otra instalación o clave API alternativa.

Autorizo un único turno real en D1 y uno en D2, como máximo dos en
total. Cada turno puede leer, modificar y validar únicamente un
workspace desechable con un módulo Python, una prueba y un README
creados para el ensayo. Incluye solo ese contenido, los mensajes
de prueba y sus salidas de herramientas. Usa el catálogo de la
cuenta y registra el modelo configurado, confirmado y razonamiento
sin fijar un único modelo. Un intento fallido consume el cupo salvo
evidencia concluyente de que nunca salió una petición de inferencia.
No repitas turnos para completar otras comprobaciones.

En ambos formatos verifica herramientas MXC, progreso, editor y árbol,
edición directa, diff, Undo y conflicto, Git local, continuidad,
interrupción sin turnos adicionales cuando proceda, logout, revocación
y limpieza. Comprueba errores y funcionamiento base sin cuenta.
Conserva evidencia por formato con comandos, salidas, logs, huellas y
cuenta sin datos identificativos. Usa run_tests.py, check_notes_lifecycle.py
y git diff --check, más wrappers canónicos de candidatos D1/D2.
Solicita revisión independiente técnica, de seguridad, UX y
distribución. Clasifica evidencia simulada, real offline y
autenticada; registra lo que quede pendiente y detente tras Fase 4.

No se autoriza transmisión de proyectos privados, ampliación de cupo,
uso productivo, dependencia nueva, cambios a main, A2–A4 ni publicación.
Aceptación del autor, uso privado y promoción requieren decisiones
separadas. Mantén RDX3-RESULT-PROVENANCE-01 abierto.
```

## Registro de Fase 4

El autor autorizó un turno SIWC por formato, datos sintéticos, autenticación
interactiva y experimentos de confinamiento Windows. El cliente OSS local
utiliza el registro dinámico en el navegador del invitado. La elegibilidad
requiere un callback válido, permiso del plan y catálogo de la cuenta.
La ejecución requiere además el evento terminal del servicio, modelo efectivo,
herramientas y comprobación de los efectos en el proyecto. Los transportes
simulados tienen su propio recibo. [Registro oficial de SIWC][siwc-signin].

**Distribución.** La fuente de RC2 es
`a571702c297363e480a23a937a018070f0b10f78`. El constructor canónico terminó
con código 0. Los dos formatos proceden del mismo árbol verificado, con
componentes nativos equivalentes a A1 RC1. Codex, el runner, Code Mode y
Git se provisionan por separado como herramientas del ensayo. El manifiesto
`dist/candidates/PyxCybSim-1.2.0-siwc-rc2/release-candidate.json` registra
argumentos, códigos y logs de cada paso.

| Formato RC2 | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 portátil | 203753512 | `29d838fde3c24fc5bfa4652d2407af767e3f0b58222c6fba9d223b629f5deecc` |
| D2 instalador por usuario | 143595734 | `d8bef63b757e7d58d3fcf0a8cf5e3765c892f1047ba7c408ad433c903ea29b35` |

**Cambios y revisión.** El commit `b848969` conecta la vista de agente al
piloto instalado. El acceso se habilita explícitamente para una identidad
estándar, marcador de provisión y proyecto sintético nuevo. Un Job del
navegador y un perfil efímero protegen el ciclo del login. El navegador
navega al origen oficial y el autor controla el consentimiento de cuenta.
Tras el callback, el host administra la sesión renovable en memoria. El
app-server recibe una capacidad local para el relay. El host comprueba la
credencial de acceso, el consentimiento del turno, el hilo raíz y el modelo
antes de cada POST. Rechaza las redirecciones de inferencia. Hay un solo
`turn/start` autorizado por formato y presupuesto persistente antes de
despacharlo. Las llamadas locales a herramientas pueden requerir varias
respuestas HTTP de continuación dentro del mismo turno. Se deshabilitan
subagentes y reintentos del proveedor en el perfil del piloto.

La revisión independiente encontró que mencionar un comando en una cadena
era evidencia insuficiente de su resultado. `46ba0e8` coteja el directorio,
el evento y su salida, exige identificación efectiva del modelo y verifica
los tres binarios antes del login. El inspector adicional ejecuta unittest
y Git bajo MXC. El mismo commit corrige una denegación en RC1 que comparaba
el nombre DNS del invitado con el nombre SAM local. `a571702` corrige el
timeout 124 de Qt en la ruta larga del constructor reutilizando una ruta
corta de identidad verificada. El error de RC1 y la repetición sobre los
mismos bytes se conservaron. La revisión científica de las fuentes frente
a `9552f8e` y `f320966` confirmó la conservación de las capas de modelos,
simulación y métricas. La revisión de UX distingue el consentimiento
sintético precargado en el driver de una aprobación manual del usuario.

**Puerta de proyectos privados — BLOCKED.** El token de Workbench también
rige al app-server. El Job supervisa el ciclo de vida y los handles heredados.
El proceso puede abrir por nombre recursos alcanzables con su propio token.
En Windows se observaron lectura de archivo y de un enlace físico del mismo
usuario y acceso a IPC sintético. La reducción de privilegios por sí sola
conservó el acceso. Un SID restrictivo con ACL explícitas denegó los señuelos
pero el binario fijado no llegó a iniciar. La identidad no elevada tampoco
obtuvo acceso para crear un servicio. Un ejecutor dedicado preaprovisionado
con ACL de proyecto, IPC y almacén queda pendiente de diseño y calificación
instalada. La protección del secreto renovable y MXC se conservan dentro
del alcance de Fase 3. Los ensayos acreditan el tratamiento de los handles
heredados y la inaccesibilidad del señuelo de otra identidad. Queda sin
acreditar la confidencialidad frente a un proceso del mismo usuario que
pueda abrir recursos de Workbench, incluida su memoria. Las pruebas de herramientas y el filtro del relay
no acreditan egreso universal del servidor ni del navegador.

**Evidencia reproducible.** Desde el worktree y `om_env`, el wrapper
`tools/agent/run_tests.py --scope sandbox` dio 168 PASS en el conjunto
focal SIWC, A1 y L7/UX3/C3, 5 PASS en Windows nativo y Qt, 37 PASS
de empaquetado y 6 PASS del builder corregido. Los controles de dominio,
token y comandos ejecutados tienen suites independientes. El directorio
operativo `notes/agent-runs/2026-11-23/phase4-installed/` conserva los
comandos, recibos por formato e intentos anteriores. La revisión de seguridad,
sus controles positivos y negativos y los códigos exactos se conservan en
`phase4-boundary/independent-review.md` del mismo día. Los informes
`development-evidence.md` e `installed-evidence.md` del directorio
operativo reúnen la correspondencia entre los comandos y sus logs.
Los cinco fallos
históricos del renderizador matemático mantienen su registro independiente.
`RDX3-RESULT-PROVENANCE-01` continúa abierto.

**D1 instalado, primer intento — PARTIAL.** En Windows Sandbox, con usuario estándar,
un proyecto sintético y sin directorios compartidos, el producto llegó al
navegador oficial. La autorización caducó con `expired_siwc_attempt`
(código 1 del piloto). Se retiró el perfil de Edge y el control de limpieza
devolvió 0. El producto no registró callback válido, catálogo de cuenta,
turno reservado ni POST de inferencia. Ese intento dejó íntegro el cupo D1. El modelo
remoto efectivo, herramientas con inferencia real y revocación de una
sesión auténtica siguen sin probarse. La ruta sin cuenta y L7 pasaron
en el producto instalado. Con Codex real y proveedor de respuestas simulado
se observaron shell, edición, diff, Undo y cierre desde la interfaz Qt nativa.

En el primer invitado RC2 la validación TLS de identidad falló y el piloto
se detuvo antes de OAuth. En el invitado limpio final se verificaron primero
discovery y JWKS mediante Windows, con los certificados normales. Después,
el cliente instalado superó su propia validación TLS, con GET sin credencial
a Responses (401), metadatos de identidad aceptados, redirección sintética
rechazada y cero peticiones al segundo destino. El resultado deja abierta
la dependencia del estado inicial de confianza de un Windows recién creado.

**D2 instalado, primer intento — PARTIAL.** Se verificó el SHA del instalador en otro
Windows Sandbox y se instaló con `/CURRENTUSER`. Pasaron el arranque sin
Codex, la regresión L7, la sesión nativa Qt con app-server real y proveedor
simulado, los controles de Code Mode y los señuelos del servidor. La sesión
de simulación mostró una edición real, su diff y Undo. El navegador del
piloto fue visible en el escritorio interactivo. Pasaron los controles de
identidad, TLS, redirecciones y MXC. El navegador oficial se abrió y el
callback de D2 caducó con `expired_siwc_attempt`. El piloto devolvió 1.
La desinstalación por usuario y la limpieza devolvieron 0. No se observó
sesión SIWC autenticada, catálogo de cuenta, reserva ni inferencia. El
cupo D2 quedó disponible tras ese intento. Se comprobó que ambos Jobs terminaron y que
la lista de entornos de Windows Sandbox quedó vacía.

**Primer cierre del 23-11-2026.** En ambos formatos la calificación pendiente
empieza en el callback de navegador. No se pudo determinar la elegibilidad
de cuenta o aplicación, el modelo efectivo, la continuidad de una sesión
autenticada ni el resultado de herramientas y recuperación en un turno real.
Los dos formatos reprodujeron por separado que el app-server podía leer
el canario del mismo usuario y su enlace físico. Windows denegó al actor
estándar y al servidor ambas rutas al recurso protegido del otro principal.
El perfil de producto para proyectos privados sigue bloqueado. La revisión
del autor y cualquier promoción conservan puertas propias.

Los archivos operativos por formato se llaman `d1-pilot-guest.txt` y
`d2-pilot-guest.txt`. Los correspondientes `*-stages-guest.txt`,
`*-local-agent-guest.txt`, `*-principal-guest.txt` y
`*-code-mode-guest.txt` separan la ejecución instalada, Qt, ACL y el
origen simulado. La lista de comandos del builder y sus códigos está en
el manifiesto del candidato. Los intentos descartados permanecen en
`rc1-d1` y `rc2-d1-initial` bajo el directorio operativo.

### Prompt de reanudación utilizado — piloto sintético de Fase 4

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Estoy disponible para completar el inicio de sesión de ambos formatos en el
navegador del invitado. Reanuda únicamente la parte autenticada pendiente
de Fase 4 desde codex/authenticated-product-integration. Verifica el
manifiesto y hashes de PyxCybSim-1.2.0-siwc-rc2, la fuente a571702 y los
recibos D1/D2, incluidos los de cualquier intento posterior a este cierre.
Usa los mismos artefactos y datos exclusivamente sintéticos. Conserva el
límite total de un turno por formato. En esta ejecución ambos cupos
quedaron íntegros. Confirma su disponibilidad en los recibos antes de
volver a abrir el navegador.

Por formato, usa un Windows desechable limpio con usuario estándar y las
comprobaciones instaladas de HTTPS, MXC, perfil y runtime. Verifica el
reloj y la confianza TLS de Windows para discovery, JWKS y Responses.
Abre la solicitud SIWC cuando el autor esté ante el escritorio del
invitado. Espera al callback, comprueba el permiso del plan y el catálogo
antes de despachar el turno del proyecto sintético. Registra el modelo
efectivo, comandos y resultados, diff, Undo y conflicto, logout, revocación
y limpieza. Conserva los recibos de fallos y la evidencia offline ya
obtenida. Clasifica cada formato de manera independiente, actualiza este
roadmap y detente. Mantén cerrado el acceso a proyectos privados,
preserva los candidatos aceptados y deja main y la publicación fuera
del ensayo.
```

### Reanudación de Fase 4 con el autor presente

Se verificaron el HEAD documental `76a3b2f`, los dos SHA-256 del
manifiesto RC2 y los recibos que acreditaban un turno disponible por
formato. Se reutilizaron los paquetes de `a571702`. Cada formato utilizó
un Windows Sandbox nuevo, usuario estándar y proyecto sintético. Los
recibos del cierre anterior quedaron en `rc2-first-pilots-20261123-222938`
dentro del directorio operativo `phase4-installed`.

**D1.** El callback oficial llegó, SIWC concedió permiso del plan y el
catálogo mostró ocho modelos compatibles. El selector indicó
`gpt-6.1-sol`. Se reservó un turno y se recibió HTTP 200 de Responses.
Workbench recibió el estado terminal `failed`. El recibo tiene cero
eventos `response.completed`, modelo efectivo desconocido, cero comandos,
cero archivos modificados y ningún diff. Se verificaron desconexión, limpieza
y revocación. El piloto devolvió 1 (`siwc_installed_turn_unqualified`).
Este intento consumió el único turno autorizado para D1.

**Límite de diagnóstico del candidato.** La revisión independiente sustituyó
el origen por un listener en loopback. Tanto un HTTP 200 con evento SSE
`error` como un HTTP 200 con tipo de contenido inesperado dejaron la misma
observación en el recibo instalado. El cliente recibió respectivamente HTTP
200 con el evento y HTTP 502. El control positivo registró
`response.completed` y su modelo. Las tres pruebas pasaron con código 0.
El comando fue `conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths notes/agent-runs/2026-11-23/phase4-installed/test_rc2_relay_diagnostics.py`.
Su log termina en `test_rc2_relay_diagnostics.py_224258.log`. La causa del
fallo real de D1 permanece indeterminada. El esquema v2 de
`turn/completed` permite observar la variante de `turn.error.codexErrorInfo`
cuando el runtime la aporta. Esa variante y las clases de respuesta SSE o
HTTP permitirían mejorar el diagnóstico sin conservar contenido de inferencia
ni texto libre procedente de la cuenta.

**D2.** Con la instalación por usuario se completó el callback oficial,
se concedió el permiso del plan y se encontraron ocho modelos compatibles.
El selector indicó `gpt-6.1-sol`. La reserva y el envío al proveedor se
produjeron una vez. Se recibió HTTP 200 y el turno terminó en `failed`,
con cero eventos `response.completed`, sin modelo efectivo acreditado,
comandos, edición ni diff. Se confirmó la revocación. El piloto devolvió 1.
La desinstalación y la limpieza devolvieron 0.

**Decisión tras los dos turnos.** SIWC instalado **D1 PARTIAL / D2 PARTIAL**.
Autenticación, concesión del plan, catálogo y revocación **PASS** en las dos
instalaciones. Ejecución del turno autenticado **FAIL** en ambas. Herramientas,
edición, diff y Undo conservan la calificación con app-server real y proveedor
simulado. Su ejecución con inferencia auténtica permanece pendiente.
El permiso para proyectos privados sigue **BLOCKED**. El presupuesto
autorizado se ha consumido por completo (2/2). No se hizo un tercer envío.
Las ejecuciones y sus códigos están en `siwc_p4_d1_author_present_222949.log`,
`siwc_p4_d1_author_present_observer_223218.log` y los correspondientes logs
`siwc_p4_d2_author_present_223849.log` y
`siwc_p4_d2_author_present_observer_224136.log`. La preparación instalada
devolvió 0 y el observador del piloto devolvió 1 en cada formato. La lista
final de invitados quedó vacía. Los recibos saneados por formato, las reservas
y los eventos observados se conservan en el directorio operativo.

### Próximo prompt propuesto — diagnóstico offline, pendiente de autorización

```text
Investiga el fallo posterior al HTTP 200 de Fase 4 sin iniciar sesión ni
usar inferencia remota. Conserva los artefactos RC2 y sus recibos. En
codex/authenticated-product-integration, añade la observación mínima
para distinguir tipo de contenido inesperado, evento SSE error, eventos
terminales, cierre prematuro, timeout y categoría de error de Codex
cuando exista. Registra únicamente clases y códigos de una lista cerrada.
Excluye cabeceras, cuerpos, mensajes libres, identificadores y secretos.
Con fixtures locales y el app-server fijado, reproduce cada clase,
conserva un control positivo y somete el cambio a revisión independiente.
Documenta qué causas permite distinguir y qué sigue sin conocerse sobre
los intentos reales. Detente antes de abrir el navegador, reconstruir
candidatos o enviar otro turno. Toda repetición autenticada requiere
nueva autorización expresa con cupo y formato.
```

### Recuperación diagnóstica de Fase 4

**23-11-2026 · Diagnóstico offline validado. SIWC instalado D1 PARTIAL / D2 PARTIAL.**
Se partió de `76bcea5`. Cada recibo RC2 acredita login, concesión de plan,
catálogo de ocho modelos, selección de `gpt-6.1-sol`, una reserva, recepción
de cabeceras HTTP 200 del proveedor y un turno fallido en Workbench.
El modelo efectivo es desconocido en ambos. El editor reflejó el archivo
original. No hubo comandos ni cambios observados. Los dos turnos siguen
consumidos. Los paquetes, los recibos originales y la revocación se conservan.

**Dónde se perdía la causa.** Workbench enviaba la instrucción por stdio al
app-server. Este emitía uno o más POST de Responses al intermediario local
durante un turno. El host comprobaba hilo, modelo, concesión y vigencia,
añadía la credencial de acceso y enviaba el cuerpo al destino HTTPS oficial.
RC2 registraba el estado del origen **antes** de comprobar el MIME. El
observador reconocía únicamente tres terminales con JSON en una línea;
omitía el evento `error`, el último evento útil, las diferencias entre EOF,
timeout y rechazo local, y los detalles estructurados del fallo. A la vuelta,
el adaptador descartaba la notificación RPC `error`, y el resumen de
Workbench conservaba solo el estado de `turn/completed`.
El intervalo histórico sin evidencia empieza en las cabeceras HTTP 200 y
termina en el fallo de Codex comunicado a Workbench. Los dos formatos
pueden haber fallado por motivos distintos.

| Control offline | Observación del intermediario | Observación de Codex o Workbench |
| --- | --- | --- |
| Respuesta válida y herramienta local | SSE `response.completed` asociado a su POST; la solicitud siguiente incluye la salida | El 0.167.1 ejecuta PowerShell bajo MXC y termina `completed` |
| Herramienta rechazada en stream HTTP 200 | `error`, `invalid_request_error`, parámetro normalizado `input` | Turno `failed`, categoría `other` |
| Campo rechazado con HTTP 400 sintético | `unsupported_parameter`, `client_metadata` | Turno `failed`, categoría `other` |
| SSE `response.failed` | Error de contexto del origen | Turno `failed`, `contextWindowExceeded` |
| SSE `response.incomplete` | Motivo `max_output_tokens` | Turno `failed`, `other` |
| HTTP 200 con JSON ordinario | Origen 200, MIME JSON, rechazo local 502 | Turno `failed`, `httpConnectionFailed` con 502 |
| EOF antes del terminal, stream truncado o timeout | Se identifican etapa, bytes, último tipo observado y motivo | El EOF reproducido termina en `failed`; el deadline local y la caída de stdio se registran por separado |
| Conflicto de ID, terminal sin ID, UTF-16 o envolvente inválida | Se conserva el flujo y se deniega el crédito de finalización | El runtime puede incluso terminar `completed` ante IDs contradictorios |
| Interrupción de turno | Se mantienen las observaciones HTTP que existan | La notificación correlacionada `turn/completed` conserva `interrupted` |

Los dos rechazos de campo/herramienta fueron programados en un proveedor
loopback. Ninguno demuestra que el proveedor oficial rechace ese campo o
herramienta. El MIME inesperado y el error SSE ya produjeron recibos
indistinguibles al repetir la lógica **original** de RC2.

**Corrección.** El intermediario entrega los bytes progresivamente y observa
los bloques SSE completos, incluidos BOM UTF-8, CR/LF y varias líneas
`data:`. El resultado incluye estado del origen, MIME y codificación
clasificados, estado local, escritura y cabeceras, terminal, último evento
reconocido, duración, cortes y causa de rechazo. Un límite de inspección
(512 KiB por evento, 64 MiB o 210 s de observación por POST) declara la
evidencia parcial y permite continuar el transporte. La conexión HTTPS
tiene un plazo de 10 s, la lectura del origen 60 s de inactividad, el turno
210 s y la espera de Workbench 235 s. Los plazos se miden por capa.
El inicio de escritura sólo indica que se intentó enviar. Un fallo de
escritura no permite recuperar automáticamente el cupo de inferencia.

El adaptador coteja hilo y turno antes de registrar `error` y
`turn/completed`. Conserva por separado la categoría del origen, la
variante v2 `codexErrorInfo`, HTTP comunicado por Codex si existe,
`willRetry`, el estado terminal y los errores locales de stdio.
El modelo efectivo del turno requiere éxito en Workbench, debe aparecer
en un terminal acreditado de la última petición autorizada y coincidir con
el solicitado o su variante fechada. Un modelo
distinto queda sin acreditar. Un POST puede completar la llamada a una
herramienta y todavía quedar pendiente la respuesta final del turno.

Cada ejecución y POST tiene una referencia local. El cotejo de IDs de
Responses ocurre en memoria cuando ambos están presentes. El exportador
sustituye las referencias por ordinales por archivo y sólo acepta
categorías y magnitudes previstas. Dentro del invitado, ejecutar con el
Python del candidato corregido
`python -I -B export_siwc_turn_trace.py <ruta-al-pilot.jsonl>`
y recoger su salida además del informe de calificación habitual. Este
script está en `tools/agent/`. El colector histórico de RC2 filtra los
nuevos eventos, por lo que por sí solo es insuficiente. El recibo excluye
cuerpos, texto de error libre, cabeceras literales, tokens e IDs externos.

**Contrato efectivo.** En el binario fijado, la primera petición del control
usa HTTP/SSE, `store:false`, `stream:true`, guía de desarrollador, entrada
del usuario y modelo explícito. La siguiente conserva el mensaje de progreso,
la llamada y su salida en `input`. Ninguna usa `previous_response_id`
ni los campos expresamente excluidos por SIWC. Se observaron
`additional_tools` de los namespaces `functions` y `clock`,
razonamiento con `effort` y `context` y la clave `client_metadata`.
El catálogo fijado activa el modo Lite para el modelo ensayado, que envía
su cabecera junto con esta forma de herramientas. Las pruebas no justifican
eliminar campos, deshabilitar herramientas ni actualizar el runtime.
La prueba de compatibilidad se limita a Windows, stdio, configuración y
proveedor simulado. [Requisitos SIWC](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations.md) ·
[Integración app-server](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server.md) ·
[Referencia Responses](https://developers.openai.com/api/reference/resources/responses/methods/create) ·
[Catálogo de la revisión oficial](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/models-manager/models.json#L177-L196).

**Revisión independiente.** Un revisor separado encontró falsos positivos
con JSON UTF-16 y con un nombre SSE sin envolvente coincidente. Con el
binario real comprobó además que un `response.completed` sin ID podía
contabilizarse aunque el turno fallara. Se corrigieron los tres casos y
se cotejaron también referencias contradictorias, límites de inspección,
privacidad y preservación de bytes. Los intentos iniciales permanecen en
los logs. El informe independiente está en el directorio operativo
`notes/agent-runs/2026-11-23/phase4-boundary/post-200-independent-review.md`.

**Validación y procedencia.** Implementación local `140a361`. Se comprobó
el origen editable de `core`, Python 3.12.16 en `om_env`, el SHA-256
del binario y del esquema v2, y ambas huellas de los paquetes RC2 de
`a571702` frente al manifiesto. El inventario de comandos, salidas y logs,
incluidos los intentos fallidos, está en
`notes/agent-runs/2026-11-23/phase4-recovery/validaciones.json`.
Los logs del wrapper que se indican por sufijo están en su directorio padre.

| Ejecución | Resultado | Log |
| --- | --- | --- |
| Regresión de SIWC y del transporte, A1, Workbench, consentimiento, Source/Context Preview y resultados científicos. Incluye 3 controles SIWC del binario real por loopback | 208 pasaron, salida 0 | `…231223.log` |
| Qt nativo de Windows, Workbench con app-server real, inferencia simulada y fronteras de Windows | 5 pasaron, salida 0 | `…231103.log` |
| Focal final de intermediario, recepciones incompletas y errores, referencias y exportación | 45 pasaron, salida 0 | `…231410.log` |
| Revisión independiente y addendum de atribución, incluidos 11 escenarios del app-server real | 33 pasaron, salida 0 | `…231133.log` |

Las suites se solapan. La corrección final que distingue un tipo SSE
desconocido de un bloque inválido pasó la focal y revisión estática.
La prueba en un solo proceso Qt con casos offscreen y nativos registró
dos fallos al observar la plataforma `offscreen` (`…230907.log`).
Las ejecuciones separadas acreditan cada plataforma. La suite ampliada
de renderizado matemático queda fuera de esta regresión focal; conserva
sus cinco fallos heredados. Se mantienen A1 local, la calificación
histórica L7 y `RDX3-RESULT-PROVENANCE-01` abierto.

Comandos en el worktree de la rama, desde PowerShell. El wrapper guarda
la invocación de pytest y sus argumentos completos, el intérprete y el
código de salida en cada log.

```powershell
$env:PYXCYBSIM_A1_CODEX_EXE=(Get-Command codex.exe).Source
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/test_siwc_pilot_preflight.py tests/test_codex_installed_pilot.py tests/test_codex_responses_route.py tests/test_codex_siwc.py tests/test_codex_agent.py tests/test_a1_codex_offline_transport.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_llm_generation_consent.py tests/gui/test_workbench_a1_source_authoring.py tests/gui/test_workbench_llm_context_preview.py tests/gui/test_workbench_sources_ux1.py tests/gui/test_workbench_scientific_results.py tests/test_siwc_turn_diagnostics.py tests/test_codex_siwc_native_wire.py
$env:PYXCYBSIM_A1_CODEX_EXE=(Resolve-Path 'notes/agent-runs/2026-11-23/a1-r6-agent-control/codex.exe').Path
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/gui/test_workbench_codex_native.py tests/test_codex_windows_boundaries.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_installed_pilot.py tests/test_codex_responses_route.py tests/test_siwc_turn_diagnostics.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --maxfail 0 --paths tests/test_siwc_turn_diagnostics.py notes/agent-runs/2026-11-23/phase4-boundary/test_diagnostic_observer_review.py notes/agent-runs/2026-11-23/phase4-boundary/test_recovery_actual_runtime.py
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/manage_prompt_projection.py --check
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check
```

### Prompt histórico — propuesta de reanudación instalada con cupo separado

La autorización y las puertas vigentes se registran en F4R.

```text
Autorizo exclusivamente la reanudación sintética de Fase 4 en la rama
codex/authenticated-product-integration. Comprueba el commit de recuperación,
el informe independiente y la limpieza del worktree. Conserva sin cambios
los paquetes históricos. Construye candidatos D1 y D2 nuevos e identificados
según el procedimiento canónico, verifica sus huellas y el runtime 0.167.1.
Califica primero offline cada formato, la exportación de diagnósticos saneados
y el control positivo de herramienta con el perfil MXC.

Autorización de inferencia NUEVA y separada: máximo un turno sintético D1
y, sólo si D1 completa su calificación, un turno sintético D2. Usa un
Windows desechable, usuario estándar y proyecto sintético distinto por
formato. Login SIWC oficial interactivo; sólo los recursos y el egreso
autorizados en el piloto previo. Verifica TLS, ausencia de redirecciones
y protección del secreto renovable. Antes de cada turno comprueba cuenta,
consentimiento, catálogo, modelo seleccionado y presupuesto del formato.
Reserva antes de enviar. Un intento fallido consume su cupo salvo evidencia
concluyente de que la petición de inferencia nunca salió. No reintentes.

Registra por separado autenticación, catálogos, correlación local de cada
POST, último evento y terminal SSE, categoría de Codex, modelo efectivo y
estado terminal del turno. Verifica comandos, edición, Git, diff, Undo,
desconexión, revocación y limpieza. Exporta sólo el recibo ordinario
saneado y la proyección de tools/agent/export_siwc_turn_trace.py. Ante un
fallo de D1, detente y presenta la etapa y categoría acreditadas antes de
gastar el turno D2. Califica D1 y D2 por separado. No usar datos privados,
publicar, promover a main, cambiar runtime ni iniciar otra fase.
```

## F4R — Recuperación autenticada D1/D2 y proyectos privados

**24-11-2026 · CODEX SIWC AUTHENTICATED D1/D2 — PASS / AUTHOR ACCEPTED FOR SYNTHETIC INSTALLED SCOPE.**
Una fase en la rama
`codex/authenticated-product-integration`, con cuatro etapas secuenciales
y una revisión independiente de solo lectura. Punto de partida `1098d2d`.
D1 y D2 de RC2 conservan sus estados PARTIAL, huellas y recibos. El
diagnóstico permite distinguir fallos en candidatos nuevos. Las causas de
los turnos RC2 siguen abiertas.

| Etapa | Trabajo y puerta |
| --- | --- |
| A · Preparación offline | Construir D1/D2 nuevos. Verificar importación, payload, manifiestos, Codex 0.167.1 y esquema v2. Comprobar arranque sin Codex, detección del runtime opcional e independencia de checkout y Conda. Con app-server real y proveedor sintético, probar SSE válido, errores SSE y JSON inesperado con HTTP 200, streams incompletos, inválidos, lentos e interrumpidos, correlación, saneamiento, herramienta, edición, sincronización, diff y Undo antes de enviar inferencia. |
| B · D1 | En Windows limpio con usuario estándar y proyecto sintético nuevo, verificar SIWC oficial, TLS, cuenta, consentimiento, catálogo y modelo. Reservar y ejecutar un turno de inspección, edición acotada y validación. Exigir terminales, modelo efectivo, herramienta, archivo, prueba, Git, sincronización, diff, Undo o conflicto y limpieza. Ante un fallo, conservar D2 y diagnosticar offline. |
| C · D2 | Tras PASS de D1, repetir en otro Windows limpio y otro proyecto sintético. Verificar instalación per-user, arranque, funcionamiento sin Codex, detección opcional, resolución instalada, sesión, revocación, limpieza, desinstalación y retención. D2 requiere evidencia propia. |
| D · Cierre | Revisar técnica, seguridad, UX, ciencia y distribución. Repetir A1, L7/UX3/C3, UX-A/UX-B, SIWC, Workbench, edición, Git, diff y Undo. Documentar los fallos matemáticos heredados, el alcance de las pruebas y las puertas de aceptación y publicación. |
| P · Revisión paralela | Un agente de solo lectura en el mismo estado Git documenta perfil ordinario y reforzado, garantías Windows/MXC/Workbench/Codex, consentimiento, credenciales, auditoría, red, ciclo de procesos, implementación mínima y validación pendiente con herramientas ordinarias. |

Capas editables según evidencia: roadmap, pruebas, herramientas de
calificación y correcciones focales del transporte, adaptador o Workbench.
Manifiestos, recibos y candidatos proceden de los wrappers canónicos.
Se conservan RC2, A1, L7 RC13, Apply supervisado, MXC, los contratos
científicos y Undo condicionado a revisión y atribución.
`RDX3-RESULT-PROVENANCE-01` sigue abierto.

### Prompt ejecutable — F4R

```text
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
MAX_PHASES_PER_RUN = 1

Ejecuta F4R de doc/design/codex_authenticated_product_integration_roadmap.md
con .github/prompts/action-execute-roadmap-phases.prompt.md. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
doc/documentation_lifecycle.md y doc/operations/release_candidate_windows.md.
Localiza con git worktree list --porcelain la rama
codex/authenticated-product-integration. Reconcíliala con 1098d2d y la
base d44ac3d0c5211f6250ebac79bdbd7e444062b48f, conserva cambios ajenos y
verifica el origen de core en om_env con env_check.py y la comprobación
canónica de importación. Lee los registros F4, R3, R4, R6, UX-A/UX-B y el
diagnóstico posterior a HTTP 200. Reutiliza el worktree original.

Inicia P como revisión independiente de solo lectura en ese mismo estado
Git. Entrega la decisión de diseño conforme a la tabla anterior. Si no
hay delegación disponible, registra la revisión separada sin atribuir
concurrencia.

Sigue las puertas A–D. Construye un par nuevo con
tools/agent/build_release_candidate.py y verifica manifiestos y huellas.
Conserva RC2, A1 y L7 RC13. Usa binario y esquema fijados por
tools/agent/a1_codex_offline.py. Ejecuta tools/agent/run_tests.py --scope
sandbox para relay, diagnóstico, piloto y protocolo nativo, con Qt nativo
en su propia ejecución. Reutiliza el stub de Responses y las sondas
instaladas. Corrige y vuelve a calificar offline antes de inferencia.

Cupo F4R separado de RC2: un turno D1 y un turno D2 como máximo. D2
requiere PASS de D1. Usa invitados limpios independientes, con usuario
estándar, sin compartidos del host, credenciales heredadas ni datos
privados. Mantén MXC sin red para herramientas. Verifica TLS, cuenta,
consentimiento, catálogo y modelo solicitado gpt-6.1-sol antes de
reservar. El autor gestiona SIWC oficial en el navegador del invitado.
Un fallo consume el cupo salvo prueba concluyente de que la petición
no salió. Diagnostica offline ante fallo y conserva D2 si D1 falla. Una
extensión requiere autorización expresa con etapa, diagnóstico,
corrección probada, número de turnos y evidencia esperada de cada uno.

Exporta la evidencia saneada con tools/agent/export_siwc_turn_trace.py
y los recibos del piloto. Documenta D1/D2 por separado. Ejecuta
regresiones A1, L7/UX3/C3 y UX-A/UX-B, check_notes_lifecycle.py y git
diff --check. Registra fallos heredados, comandos, códigos, logs, las
dos conclusiones independientes y las puertas pendientes. Confirma
únicamente cambios locales autorizados. Mantén bloqueado el uso privado.
Quedan fuera A2–A4, promoción a main, publicación y cambio de runtime.
```

### P · Decisión sobre operación con proyectos privados

**Diseño listo para revisión del autor. Habilitación productiva BLOCKED.**
El revisor separado trabajó en paralelo y en solo lectura sobre
`1098d2d`. Los controles históricos D1/D2 comprobaron que el app-server
podía leer el canario externo del mismo usuario y su enlace físico.
Windows denegó al servidor los canarios de otro principal. El primero
es un riesgo concreto para datos ajenos al consentimiento, incluso en
uso ordinario, y no invalida el piloto en un invitado sintético limpio.

**Perfil ordinario recomendado.** Autorizar una cuenta y raíces canónicas
seleccionadas durante un plazo explícito. Mantener edición, shell,
subprocesos, Python, tests, Git, herramientas científicas y flujos largos
en un perfil MXC verificado. Ejecutar el app-server con una identidad
estándar separada y ACL ajustadas a las raíces aprobadas, el runtime y
el estado que necesite, o con una frontera efectiva equivalente.
Conservar la credencial renovable en memoria del host y limitar el
egreso del servidor a rutas autorizadas. Cerrar por defecto la red de
herramientas y habilitar acciones de red por propósito y destino tras
autorización, a través de un intermediario o un perfil comprobado.

**Perfil reforzado opcional.** Usar otra identidad preaprovisionada o un
invitado dedicado con raíces de lectura explícitas, escritura en el
proyecto, staging de runtimes y datos, egreso cerrado salvo el
intermediario y retención desactivada por defecto. Ofrecer uso local
cuando la transmisión remota sea incompatible con el proyecto.

| Control | Garantía observada y límite |
| --- | --- |
| Windows | ACL por principal y Job para ciclo de proceso y handles seleccionados. El servidor del piloto usa el token de Workbench y el Job por sí solo no limita qué archivos abre por nombre. |
| MXC | Aplicación comprobada a herramientas y descendientes para las rutas y destinos ensayados. El app-server tiene una frontera distinta. |
| PyxCybSim | Comprueba cuenta, consentimiento, sesión, hilo y modelo antes de enviar por el intermediario. Mantiene la credencial renovable del piloto en memoria del host, verifica TLS y rechaza redirecciones. El control no acredita egreso del proceso completo ni filtra por procedencia cada byte del contenido. |
| Codex | Configuración fijada, integración y red de herramientas del piloto acotadas. La ruta de proyecto y el proveedor configurado no constituyen una ACL ni una regla de red de Windows. |

El perfil ordinario no exige defensa absoluta frente a un administrador
o un proceso hostil arbitrario ya ejecutado por el mismo usuario.
Conserva riesgos de instrucciones maliciosas, archivos mutables y
borrados dentro del alcance, y de divulgación tras un envío autorizado.
Los aliases y raíces compartidas, credenciales, otros proyectos, IPC,
egreso no autorizado y estado ajeno al proyecto requieren controles
efectivos y comprobación instalada. Para un alcance que no se pueda
delimitar, la ruta privada se mantiene cerrada.

**Consentimiento propuesto.** «Autorizar a Codex para [proyecto y raíces],
con [cuenta] y el proveedor ChatGPT, hasta [vencimiento]. Puede leer y
modificar el proyecto, ejecutar herramientas y enviar instrucciones,
archivos accesibles, diffs, salidas e historial habilitado. Las
modificaciones pueden incluir eliminaciones. Las operaciones de red
adicionales requieren autorización aparte. Revocar bloquea envíos nuevos.
Los datos ya enviados se rigen por las condiciones de la cuenta».

**Mínimo antes de habilitar.** Implementar y calificar la frontera efectiva
del servidor, las rutas de red separadas y el consentimiento vinculado
a raíces y exclusiones realizables. En D1/D2 estándar, usar canarios
sintéticos de archivos, aliases, credenciales, IPC y egreso por proceso
con controles positivos y negativos. Verificar revocación, cambio de
cuenta/proyecto, historia efímera y optativa, cancelación, caída y
limpieza. Repetir edición, shell, Python, tests, Git, editor/árbol, diff,
Undo y conflicto. Añadir un runtime científico por ruta autorizada,
una tarea larga cancelable y una operación de red autorizada. Revisar
consentimiento y elegibilidad de cuenta con el autor. La prueba de un
proyecto privado queda sujeta a autorización separada.

R3 acredita controles MXC con herramientas locales, R4 una inferencia
sintética autenticada por la ruta anterior y R6 ejecución instalada con
Codex real y proveedor simulado. Los recibos RC2 confirmaron la
comparación de principales en los dos formatos. El diseño conserva
esas capacidades y requiere probarlas de nuevo con la frontera elegida.

### A · Preparación offline de F4R RC4

El worktree original estaba limpio en `1098d2d`, descendiente de
`d44ac3d`. `env_check.py` y la comprobación canónica de `core` dieron
salida 0 en Python 3.12.16 de `om_env`. Se verificaron el binario Codex
0.167.1 y el esquema v2 por SHA-256. El runner y el host de Code Mode
se verificaron por separado en la copia del fixture y el preflight.

La revisión independiente de F4R RC2 detectó selección por defecto del
catálogo y evidencia insuficiente de Git y árbol. `06318f9` fija
`gpt-6.1-sol` antes de consentir y reservar. El piloto vuelve a validar
modelo y esfuerzo al preparar el turno. La prueba de extremo a extremo
reprodujo además el filtro del árbol y el rechazo de Undo para el
fixture en CRLF. `b1064e5` usa un notebook sintético visible en
Experiments y archivos de entrada LF para la atribución byte a byte.
El control nativo verificó el nuevo nodo, el editor, test, diff, cuatro
entradas Git, Undo de `sample.py` y preservación del cambio concurrente.
Se mantuvo la protección de Undo. El revisor confirmó esta corrección
contra la traza de loopback.

El constructor canónico construyó ambos paquetes RC4, con fuente
`b1064e5baa84bc555294d2efcd2727bc38254009`, overlay sobre A1 RC1 y
equivalencia del payload de 17.983 archivos. Codex se provisiona como
runtime opcional. El manifiesto `dist/candidates/PyxCybSim-1.2.0-siwc-f4r-rc4/release-candidate.json`
registra la fuente, comandos, códigos y logs de cada etapa. Se verificaron
las dos huellas contra los archivos congelados.

| Artefacto F4R RC4 | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 portátil | 203903146 | `65707a69e1f0b501db42eeaeee278dd3c8a1734bac7ecad444592f1499c93919` |
| D2 instalador por usuario | 143596713 | `bcfadc35d85fba34d0ea27041db1a150e49ac2c12fb3c9ceafcce45dd509baa2` |

**Puerta A PASS para D1.** El invitado limpio D1 de RC4 ejecutó la matriz
instalada de siete casos con app-server real y proveedor de loopback.
Comprobó éxito, SSE error, HTTP 200 con JSON rechazado por el relay,
incomplete, truncamiento, EOF y timeout. En host también se probaron
eventos malformados, correlación y saneamiento e interrupción nativa.
En el invitado pasaron arranque sin Codex, resolución instalada,
Qt/edición/diff/Undo, Code Mode, los controles de principales y TLS
contra discovery/JWKS y Responses. La comprobación no autenticada a
Responses devolvió 401 con TLS 1.3. El control redirigido registró cero
peticiones al destino alternativo. El pilotaje D2 limpio de F4R RC2
verificó también instalación, retención de un señuelo y desinstalación.
Las pruebas independientes de D2 RC4 corresponden a la etapa C.

**Candidatos y fallos conservados.** La primera construcción F4R RC1
devolvió 1 por acceso denegado a `subst`. El token gestionado permitió
construir F4R RC2 y RC3, ambos con salida 0. Esos pares acreditan las
pruebas locales registradas de sus fuentes. La calificación autenticada
usa RC4. Las huellas históricas de ambos formatos SIWC RC2 y A1 RC1 y
del D1 L7 RC13 coinciden con los manifiestos. La copia de entrada L7
RC13 conserva la huella registrada de D2.

### B · D1 autenticado con RC4

**PARTIAL, turno original consumido.** La autenticación interactiva
oficial completó el callback, concedió el permiso del plan y mostró ocho
modelos en la intersección con el catálogo del runtime. El piloto
seleccionó `gpt-6.1-sol` y reservó un único turno. En la petición
correlacionada quedó acreditada la escritura hacia Responses. El
proveedor devolvió **HTTP 200 sin `Content-Type`**. El intermediario
respondió **502 `unexpected_mime`** antes de inspeccionar el cuerpo.
Codex registró `httpConnectionFailed` con 502 y `turn/completed=failed`.
No hubo modelo efectivo, herramientas, edición, diff ni Undo en ese
turno. El cuerpo del origen seguía sin caracterizar y la causa de los
dos fallos de SIWC RC2 sigue abierta.

El piloto y el observador devolvieron 1. La exportación de trazas, el
cierre del perfil de navegador, la desconexión, la revocación y la
comprobación final de procesos terminaron correctamente. El inventario
final de Windows Sandbox quedó vacío. Recibos separados
`f4r-rc4-installed/d1-pilot-guest.txt`,
`f4r-rc4-installed/d1-trace-guest.txt` y
`f4r_rc4_d1_authenticated_101224.log` bajo `notes/agent-runs/2026-11-24/`.

**Corrección offline.** Para HTTP 200 con MIME ausente y codificación
identity, la ruta instalada puede comprobar un prefijo de hasta 512 KiB
mediante el observador SSE. Admite un primer `response.created` con ID
o un terminal reconocido en una trama completa. El relay conserva el
prefijo y el resto de los bytes en orden y emite SSE hacia Codex.
Respuestas vacías, sintaxis sin confirmar y exceso del límite conservan
el rechazo. MIME explícito incompatible, redirecciones, credenciales,
TLS y límites de consentimiento conservan los controles existentes.
La proyección de trazas registra la categoría y cantidad examinada.
No se registra el cuerpo.

La matriz focal vía `run_tests.py` pasó con código 0 en
`pytest_sandbox_tests_test_siwc_pilot_preflight.py_tests_test_codex_installed_pilot.py_tests_test_codex_respons_101948.log`.
El piloto completo con Qt, Codex real y cuatro respuestas de loopback
sin `Content-Type` pasó con código 0 en
`pytest_sandbox_notes_agent-runs_2026-11-24_f4r-rc4-installed_test_pilot_without_mime.py_102023.log`.
Esto reproduce el rechazo y la compatibilidad para SSE válido.
La forma del cuerpo oficial requiere una observación autenticada.

**Autorización adicional del 24-11-2026.** El autor aprobó exactamente
un turno D1 adicional con la cuenta designada, `gpt-6.1-sol` y un
proyecto sintético nuevo. El objetivo es distinguir el cuerpo recibido
sin MIME y verificar el resultado completo si hay SSE válido. El nuevo
candidato debe superar el gate offline e instalado antes de abrir
SIWC. D2 conserva su turno original y requiere un PASS autenticado de
D1. No se amplía el cupo para otros reintentos.

**Candidato de recuperación F4R RC5.** El constructor canónico terminó
con salida 0 en `f4r_candidate_build_headerless_sse_102232.log`. El
manifiesto `dist/candidates/PyxCybSim-1.2.0-siwc-f4r-rc5/release-candidate.json`
fija la fuente `befc1103d02cec14c7acb205a32e01f4bb38cc12`. Se
verificaron las huellas y tamaños de los artefactos. Los binarios
nativos se conservaron y el runtime Codex sigue siendo opcional.

| Artefacto F4R RC5 | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 portátil | 203903560 | `e28c07063f5fbf9f5e1240f598c828ec068d45f6ffdb21d03a116cd9d35c9a2c` |
| D2 instalador por usuario | 143603649 | `460f846a0b0c93441ba9135d464101324a5471453c21ad2379238e0f260ede77` |

**D1 RC5, inferencia real PASS y calificación instalada PARTIAL.**
RC5 pasó nueve casos instalados, incluido SSE sin cabecera y HTTP 200
vacío, y el preflight TLS en usuario estándar. El turno adicional
resolvió la incógnita del flujo oficial. Las cuatro peticiones de un
solo turno recibieron HTTP 200 sin `Content-Type`, codificación
identity y un prefijo SSE válido. Los cuatro streams terminaron en
`response.completed` con IDs correlacionados. Workbench y Codex
terminaron `completed` y se acreditó `gpt-6.1-sol`. Se observaron el
test y diff ejecutados por el agente, las ediciones, el editor, el
nodo nuevo del árbol y las cuatro entradas Git previstas.

El chequeo independiente `host-verification-mxc` informó
`test_passed=false`, con diff y estado Git correctos. El controlador
terminó antes de Undo y del control de conflicto, con
`siwc_mxc_verification_failed` y salida 1. Se confirmó la revocación,
limpieza y destrucción del invitado. D1 consumió su turno de extensión.
El recibo y la proyección saneada están en `f4r-rc5-installed`. Logs
`f4r_rc5_d1_offline_102325.log` (0) y
`f4r_rc5_d1_authenticated_103203.log` (1).

**Corrección del verificador instalado.** Con el intérprete embebido
de RC5, el comando original `-B -m unittest -v test_sample` falla al
resolver `test_sample` porque el `._pth` fijado excluye el directorio
actual. En el mismo binario y fixture, el modo discovery
`-B -m unittest discover -s . -p test_sample.py -v` devuelve 0 y
ejecuta una prueba satisfactoria. El piloto usa esta invocación para
la herramienta y la verificación independiente. Registra código de
salida, prueba detectada y resultado, sin incorporar la salida libre.
Conserva el `._pth` y la verificación de revisiones de Undo.
`f4r_rc5_embedded_unittest_103640.log` documenta ambos controles.
El recorrido Qt completo con Responses sintético sin cabecera, Codex
fijado y Python embebido para unittest verificó Git, árbol, Undo y
conflicto. Salida 0 en
`pytest_sandbox_notes_agent-runs_2026-11-24_f4r-rc5-installed_test_pilot_embedded.py_103756.log`.
La revisión independiente confirmó el alcance.

**Segunda extensión, 24-11-2026.** El autor autorizó otro D1 sintético
en RC6. Se reserva un solo turno adicional y se exige el gate de
instalación, diagnóstico y preflight antes de abrir SIWC. El criterio
pendiente es comprobar el mismo turno real hasta el verificador de
unittest embebido y Undo. D2 conserva el cupo original y su puerta
PASS de D1. Cualquier otro turno requiere autorización expresa.

**Candidato F4R RC6.** Fuente `3b46557d27c85caced5cd990cd93bdd98d8d4294`.
El constructor terminó con código 0 en
`f4r_candidate_build_embedded_unittest_103944.log`. Se cotejaron
tamaño, SHA-256 y manifiesto
`dist/candidates/PyxCybSim-1.2.0-siwc-f4r-rc6/release-candidate.json`.
La regresión focal final de piloto y relay dio 55 aprobadas y salida 0
en el log `pytest_sandbox_tests_test_siwc_turn_diagnostics.py_tests_test_codex_installed_pilot.py_tests_test_codex_respon_104102.log`.

| Artefacto F4R RC6 | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 portátil | 203903670 | `9ce776f4a3f366b3527d2c48c406bc12c5677f0b89b20e71a53f76c6c3547837` |
| D2 instalador por usuario | 143596941 | `88d12cf6a6e7d2ac0fec8eb1413e471a8d47a96f0678c20119610811021bacb5` |

**D1 RC6, inferencia y unittest embebido PASS, calificación PARTIAL.**
El preflight instalado reprodujo el contraste de unittest con salida 0
en `f4r_rc6_d1_offline_104036.log`. El turno real consumió la segunda
extensión. Los cuatro terminales del proveedor y el terminal de
Workbench acreditaron `gpt-6.1-sol`, ejecución de herramientas,
edición, editor, árbol, diff y estado Git. Por primera vez pasó la
verificación independiente de unittest en el mismo turno real
(`test_exit_code=0`, una prueba). El controlador terminó con
`siwc_change_note_unattributed` y salida 1 antes del recibo de
recuperación. La revocación y la limpieza pasaron. Recibos
`f4r-rc6-installed` y `f4r_rc6_d1_authenticated_104906.log`. El
mecanismo concreto de escritura de la nota real no quedó registrado.

**Criterio de recuperación corregido.** La calificación exige Undo
seguro o evidencia explícita de conflicto o falta de atribución.
El controlador rechazaba previamente una nota que no permitía Undo.
El control nativo con nota creada por shell reprodujo el mismo código
en `pytest_sandbox_notes_agent-runs_2026-11-24_f4r-rc6-installed_test_pilot_review_only.py_105257.log`.
Ahora el controlador prueba que el aviso `Review only` está visible,
Undo deshabilitado y los bytes preservados. Para una nota atribuida
mantiene el control de revisión concurrente. Para un archivo fuente
atribuido comprueba la restauración contra los bytes originales.
La lógica de atribución y Undo de Workbench se conserva. Pasaron
las tres variantes Qt nativas con runtime, Python embebido y
proveedor de loopback. Recibo
`pytest_sandbox_notes_agent-runs_2026-11-24_f4r-rc6-installed_test_pilot_review_only.py_105420.log`.

**Tercera extensión, 24-11-2026.** El autor autorizó un D1 adicional
en RC7, condicionado al preflight instalado. Debe observarse la
recuperación del mismo turno real mediante Undo seguro o solo
revisión preservada y visible. D2 conserva el turno inicialmente
autorizado y requiere D1 PASS. El presupuesto no incluye otros turnos.

**Candidato F4R RC7.** Fuente
`e8b92ec50bb01c3b4277a342a043f169d4bd7b1c`, manifiesto
`dist/candidates/PyxCybSim-1.2.0-siwc-f4r-rc7/release-candidate.json`.
La construcción canónica dio salida 0 en
`f4r_candidate_build_recovery_gate_105646.log`. Se comprobó la
equivalencia de entrada D2 y las huellas y tamaños de los artefactos.
La prueba de las tres rutas de recuperación con el código exacto de RC7
dio salida 0 en
`pytest_sandbox_notes_agent-runs_2026-11-24_f4r-rc6-installed_test_pilot_review_only.py_105645.log`.

| Artefacto F4R RC7 | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 portátil | 203903777 | `0500d6f5682c1c3a4c300c684c739d4c80a1d9812cc81f6c6734829221a5fe5b` |
| D2 instalador por usuario | 143603589 | `8f5756f9944c2c39593f642952dd323b2dc5658f6f01bd5a41c787d307819f3c` |

**D1 RC7, PASS técnico autenticado sintético.** El preflight instalado
`f4r_rc7_d1_offline_105734.log` y el piloto
`f4r_rc7_d1_authenticated_110616.log` terminaron con código 0. El
invitado estándar, separado de los intentos anteriores, validó
reloj, TLS, identidad, catálogo, permiso del plan y consentimiento
precargado para la tarea. Un turno produjo cuatro terminales
correlacionados de Responses con modelo efectivo `gpt-6.1-sol`.
Codex y Workbench terminaron `completed`. El agente ejecutó unittest
y Git, y el verificador embebido ejecutó una prueba con código 0.
Se comprobó edición, sincronización de editor y árbol, diff, cuatro
entradas Git, restauración byte a byte de `sample.py` y preservación
del cambio concurrente en el notebook. Pasaron extracción saneada,
desconexión, revocación y ausencia de procesos o invitados residuales.
La evidencia D1 reside en `f4r-rc7-installed/d1-pilot-guest.txt`,
`d1-trace-guest.txt` y `d1-stages-guest.txt`. El D1 autorizado
inicialmente y las tres extensiones están consumidos. Se abre la
puerta al único turno D2 original.

### C · D2 RC7, PASS técnico autenticado sintético

D2 verificó su huella y se instaló por usuario en otro invitado limpio
con proyecto y cuenta Windows estándar propios. Arranque sin Codex,
reconocimiento del runtime fijado opcional, imports instalados, L7/Qt,
matriz SSE, unittest embebido, TLS y preflight terminaron con código 0.
El intérprete y los recursos proceden del payload instalado.

El login oficial completó callback, permiso del plan y catálogo de
ocho candidatos. Se reservó un turno. Sus cuatro POST de Responses
recibieron HTTP 200 sin `Content-Type`. Cada prefijo acreditó SSE,
correlación y `response.completed`. El modelo efectivo
`gpt-6.1-sol` completó la tarea. Se observaron herramientas, edición,
unittest embebido con una prueba y código 0, Git diff y estado esperado,
editor y árbol. Undo restauró la fuente byte a byte. Para el notebook,
la revisión mostró el aviso, mantuvo Undo deshabilitado y preservó
el archivo. Este resultado acredita solo revisión para ese archivo.

Desconexión, revocación, borrado del perfil de navegador, desinstalación,
retención del estado sintético fuera del payload y comprobación de
procesos e invitados residuales pasaron. La retención instalada se
verificó con un señuelo de estado de usuario. La reanudación de
historial autenticado quedó fuera del piloto. El preflight
`f4r_rc7_d2_offline_110939.log` y el piloto
`f4r_rc7_d2_authenticated_111330.log` devolvieron 0.
Recibos propios en `f4r-rc7-installed/d2-pilot-guest.txt`,
`d2-trace-guest.txt`, `d2-stages-guest.txt` y
`d2-authenticated-final.json`. El cupo D2 original quedó consumido.

### D · Evidencia de validación y revisión técnica

Las ejecuciones se hicieron en el worktree de la campaña con
`conda run --no-capture-output -n om_env python`. Los comandos completos
figuran en las cabeceras de los logs bajo `notes/agent-runs/2026-11-24/`.

| Validación | Resultado | Recibo |
| --- | --- | --- |
| `tools/agent/build_release_candidate.py`, vía `run_monitored.py` | RC4 salida 0. Equivalencia de la entrada del instalador e inventario exacto. | `f4r_candidate_build_offline_qualified_100244.log` y manifiesto RC4 |
| `run_tests.py --scope sandbox --maxfail 0`, SIWC, relay, adaptador A1 y wire nativo | 175 pruebas, salida 0, incluye los dos casos del selector de modelo. | `pytest_sandbox_tests_test_siwc_pilot_preflight.py_tests_test_codex_installed_pilot.py_tests_test_codex_respons_095112.log` |
| `run_tests.py --scope sandbox --maxfail 0`, Qt Windows y fronteras nativas | 5 pruebas, salida 0. Proceso separado de Qt offscreen. | `pytest_sandbox_tests_gui_test_workbench_codex_native.py_tests_test_codex_windows_boundaries.py_093721.log` |
| `run_tests.py --scope sandbox --maxfail 0`, wrappers de distribución y L7 | 53 pruebas, salida 0. | `pytest_sandbox_tests_test_documentary_repackaging.py_tests_test_release_compliance.py_tests_test_source_master_093720.log` |
| `run_tests.py --scope sandbox --maxfail 0`, Workbench, A1, UX-A/B, Sources, Context Preview y resultados | 116 pruebas, salida 0. | `pytest_sandbox_tests_test_a1_source_authoring.py_tests_test_llm_evidence_review.py_tests_gui_test_workbench_wo_094254.log` |
| `run_tests.py --scope sandbox --maxfail 0`, control completo del piloto en Qt con Responses de loopback | 1 prueba, salida 0. Turno simulado, cuatro respuestas, dos herramientas de validación, árbol, estado Git, Undo y conflicto. | `pytest_sandbox_notes_agent-runs_2026-11-24_f4r-rc3-installed_test_pilot_e2e.py_100137.log` |
| `run_tests.py --scope sandbox --maxfail 0`, focal final de diagnóstico, piloto y ruta | 47 pruebas, salida 0. | `pytest_sandbox_tests_test_siwc_turn_diagnostics.py_tests_test_codex_installed_pilot.py_tests_test_codex_respon_100618.log` |
| D2 de F4R RC2, `stage-standard-format.ps1 -Form D2` y `finish-offline.ps1 -Form D2` bajo `run_monitored.py` | 0 y 0. Sin login ni inferencia. | `f4r_d2_offline_installed_094153.log` y `f4r_d2_offline_cleanup_095111.log` |
| D1 de F4R RC4, `stage-standard-format.ps1 -Form D1` bajo `run_monitored.py` | Salida 0. Identidad, matriz SSE, L7/Qt y preflight instalado. | `f4r_rc4_d1_offline_100338.log` y recibos `f4r-rc4-installed` |
| `run_tests.py --scope sandbox --maxfail 0 --timeout 1800 --paths tests/gui/test_workbench_llm_chat.py` | 32 aprobadas y los 5 fallos históricos del renderizador, salida 1. | `pytest_sandbox_tests_gui_test_workbench_llm_chat.py_094314.log` |

Los fallos iniciales de QSettings (WinError 5) y de montaje de ruta
se resolvieron con el token gestionado. El primer control nativo
carecía del host de Code Mode. Se recompuso el fixture con el binario
fijado y se repitió la matriz. Se conservan los intentos, incluido el
de atribución de Undo del fixture con CRLF. El delta desde `1098d2d`
abarca piloto, relay, exportación de trazas, pruebas y roadmap. La comparación científica es
estática. No se cambió la ejecución, unidades, modelos, observables,
datasets ni métricas. Se conserva `RDX3-RESULT-PROVENANCE-01`.

**Dictamen técnico independiente final.** El revisor de solo lectura
cotejó las huellas del manifiesto RC7, la transferencia a invitados,
salidas y recibos D1 y D2. Confirmó los dos PASS técnicos y el alcance
de las recuperaciones. Las trazas saneadas tienen 30 entradas y cuatro
peticiones ordinales por formato, sin cuerpos, tokens, cabeceras ni
identificadores del proveedor. El manifiesto conserva la salida 1 de
`ISCC /?` como `PASS (help banner)`. La compilación D2 y las
equivalencias del payload devolvieron 0.

| Ejecución final | Resultado | Log en `notes/agent-runs/2026-11-24/` |
| --- | --- | --- |
| `build_release_candidate.py --candidate PyxCybSim-1.2.0-siwc-f4r-rc7` bajo `run_monitored.py` | 0, ambos artefactos verificados contra el manifiesto. | `f4r_candidate_build_recovery_gate_105646.log` |
| `run_tests.py --scope sandbox` con wire nativo y relay corregido | 184 aprobadas, salida 0. | `pytest_sandbox_tests_test_siwc_pilot_preflight.py_tests_test_codex_installed_pilot.py_tests_test_codex_respons_101948.log` |
| `run_tests.py --scope sandbox` con Qt nativo y Python embebido, tres rutas de recuperación | 3 aprobadas, salida 0. | `pytest_sandbox_notes_agent-runs_2026-11-24_f4r-rc6-installed_test_pilot_review_only.py_105645.log` |
| `stage-standard-format.ps1 -Form D1` y `run-approved-pilot.ps1 -Form D1` | 0 y 0. | `f4r_rc7_d1_offline_105734.log` y `f4r_rc7_d1_authenticated_110616.log` |
| `stage-standard-format.ps1 -Form D2` y `run-approved-pilot.ps1 -Form D2` | 0 y 0. | `f4r_rc7_d2_offline_110939.log` y `f4r_rc7_d2_authenticated_111330.log` |

La inferencia real acreditada corresponde a `gpt-6.1-sol` con el
esfuerzo predeterminado del catálogo, una cuenta designada y la tarea
sintética del controlador en Windows. Otros modelos, esfuerzos,
reanudación autenticada y consentimiento manual de proyecto quedan
sin calificación real. Los controles de geometría UX, interrupción,
revocaciones simuladas y sesiones retenidas conservan su alcance
offline. Se acreditaron revocación y limpieza en ambos formatos.
El presupuesto total usado en F4R fue D1 cuatro turnos (uno inicial y
tres extensiones expresas) y D2 un turno. Cada turno puede incluir
varios POST en el mismo contexto de autorización.

**Aceptación del autor, 24-11-2026.** El autor acepta F4R RC7 para
SIWC y derecho del plan, inferencia con `gpt-6.1-sol` y esfuerzo
predeterminado, app-server 0.167.1, ejecución local real (Python/unittest,
Git, edición y validación), sincronización de editor y árbol, diff,
Undo seguro, Review only, revocación, limpieza e integridad de ambos
candidatos. D1 preservó la edición concurrente y D2 acreditó Review only
con Undo deshabilitado en el notebook. La decisión abarca únicamente los
invitados, cuenta, modelo, tarea y rutas calificadas. Proyectos privados,
otros modelos/esfuerzos, reanudación autenticada y perfiles de aislamiento
reforzados quedan fuera de la aceptación.

Se cotejaron de nuevo tamaños y SHA-256 de los dos binarios con
`release-candidate.json` de `e8b92ec50bb01c3b4277a342a043f169d4bd7b1c`,
los recibos de cada invitado y el dictamen técnico independiente en
`06c66cb`. Los artefactos y sus manifiestos conservan los bytes de RC7.
La aceptación se registra en este roadmap. Se conserva el alcance local
aceptado de A1 y la evidencia L7/UX3/C3.

### Prompt histórico — aceptación del alcance F4R

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Revisa para aceptación el cierre técnico de F4R en
doc/design/codex_authenticated_product_integration_roadmap.md.
Usa .github/prompts/action-execute-roadmap-phases.prompt.md para las
puertas y el cierre. Reutiliza el worktree de
codex/authenticated-product-integration. Lee el registro F4R y
coteja fuente e8b92ec, manifiesto y recibos D1/D2 RC7.
Informa por separado la conformidad del alcance sintético y la
decisión del autor sobre el perfil privado propuesto en P.
La revisión es de solo lectura salvo solicitud expresa de registrar
la decisión. No implica nuevos turnos, transmisión de datos privados,
habilitación productiva, publicación, promoción ni ejecución A2–A4.
```

## P1 — Integración productiva con proyectos privados

**24-11-2026 · IMPLEMENTACIÓN AUTORIZADA.** Se conserva la autoridad del
Workbench sobre identidad, proyecto, consentimiento y auditoría. Codex
gestiona sesión e inferencia, MXC gobierna las herramientas y sus
descendientes, y los servicios científicos gobiernan validación y
ejecución. El perfil ordinario debe conservar shell, Python, Git, edición
multiarchivo, tareas largas, diff y recuperación. Un perfil reforzado
opcional conserva sus propias puertas.

| Incremento | Alcance y puerta |
| --- | --- |
| P1-A | **PASS del perfil ordinario provisionado en composición sintética.** Identidades Windows separadas, ACL, IPC, grants NTFS recuperables, límites efectivos de red, relay, consentimiento, historial y cancelación. La ruta privada tiene su habilitación posterior. |
| P1-B | **PASS offline.** Selección de proyecto externo y trabajo con ejemplos distribuidos. Edición, binding, árbol, editor, diff y recuperación en un par editable fuera del payload. |
| P1-C | **PASS técnico instalado en D1 y D2 RC3.** El autor aceptó el alcance instalado y sintético el 26-11-2026. [Cierre y evidencias](../validation/p1_installed_product_qualification.md). |
| P1 D1 · Recuperación de admisión | **PASS offline en RC2.** Admisión P1-A, aprobación por POST, puente científico v2, IPv4/IPv6 y revisión independiente. [Dictamen y recibos](../validation/p1_private_authenticated_pilot.md#f-recuperación-de-admisión-d1). |
| P1 Private Authenticated Pilot · D1 con Recovery RC2 | **BLOCKED antes de OAuth en el candidato histórico.** La exigencia previa de una huella de cuenta queda sustituida por el primer inicio de sesión de la fila siguiente. [Puerta de cuenta de Recovery RC2](../validation/p1_private_authenticated_pilot.md#h-puerta-autenticada-de-recovery-rc2). |
| P1 D1 · Primer inicio SIWC | **PASS offline. BLOCKED antes de OAuth** en el controlador del intento oficial. Cupo **1 de 1** disponible. [Candidato, pruebas y puerta autenticada](../validation/p1_private_authenticated_pilot.md#i-primer-inicio-de-sesión-siwc-en-un-solo-flujo). |
| P1 D1 · Repetición controlada | [Preparación, candidato de recuperación, puerta SIWC y cierre](../validation/p1_private_authenticated_pilot.md#j-repetición-controlada-del-piloto-d1). |
| P1 D1 · UX final y ciclo de conexión | **Puerta A PASS offline. Puerta B PARTIAL.** RC4 final, revisión Astra Ultra y un único turno autenticado consumido. [Calificación y cierre](../validation/p1_private_authenticated_pilot.md#l-ux-final-y-ciclo-de-conexión-de-d1). |
| P1 D1 · Recuperación de alcance autenticado | **Scope RC3 PASS offline. D1 autenticado PARTIAL.** Tres turnos consumidos, cupo 0 de 3. [Diagnóstico y calificación](../validation/p1_private_authenticated_pilot.md#m-recuperación-de-alcance-autenticado-d1). |

### P1-A · Modelo ordinario revisado por el autor

**25-11-2026 · Decisión del autor.** El límite de privacidad ordinario se
basa en identidades Windows estándar separadas, protección acreditada de
procesos, credenciales, archivos e IPC, y control efectivo de egreso. El
perfil usa el escritorio compartido. Se acepta el riesgo residual de que
el actor obtenga derechos sobre pantalla y portapapeles de `WinSta0`. Los
recibos registran la apertura de handles con esos derechos. El alcance de
lectura comprende también los recursos que la cuenta estándar puede leer
por sus permisos ambientales. Esta política ofrece acceso más amplio que
un confinamiento estricto al proyecto.

La puerta vigente conserva los controles del SID, token, Job y DACL de
proceso e hilos, el IPC seleccionado y el aislamiento de Python editable
respecto de credenciales. Exige recuperar las ACE temporales en la próxima
admisión tras caída, preservar las ACE ajenas, verificar autorización
independiente de red de herramientas y acreditar la separación respecto
del relay. El consentimiento cubre cuenta, proveedor, raíces y derechos
medidos, lecturas ambientales, salidas e historial compatible, con
revocación y revalidación antes de transmitir. Python, PowerShell, Git,
Codex, Bind/Lower, Run, Monitor, diff y Undo deben conservar sus controles.
Cierran la puerta las regresiones de ciclo de vida, los controles nativos
positivos y negativos y la revisión independiente.

Las sondas de estación privada y sesión 0 quedan como evidencia histórica.
El perfil ordinario no depende de esos mecanismos. El autor permite una
sola evaluación opcional reversible de los dos derechos de estación,
condicionada a preservar las herramientas. Sin esa evaluación, los riesgos
residuales ya documentados siguen dentro del alcance aprobado. Los
proyectos privados y la inferencia remota conservan sus puertas propias.

### P1-A · Frontera nativa en evaluación histórica

**PARTIAL · Habilitación privada bloqueada.** Se seleccionó como base
una cuenta Windows estándar separada, stdio del app-server y Job con
alta antes de reanudar. Los comparadores se ejecutaron en Windows Sandbox
sin red externa, con dos cuentas estándar y archivos sintéticos.
El Workbench conserva el login y el relay. MXC sigue gobernando
los comandos y sus descendientes.

| Comparador | Resultado observado |
| --- | --- |
| `CreateProcessWithLogonW` con `STARTUPINFO` | Otro SID, stdio bidireccional, lectura/escritura permitida en el proyecto y lectura denegada del archivo protegido. El evento heredable ajeno a stdio quedó inaccesible en el ensayo. La DACL predeterminada permitió abrir el proceso host con `PROCESS_VM_READ` y el hilo ensayado con acceso a su contexto. No se leyó memoria. |
| `STARTUPINFOEX` con lista de handles | La composición ensayada con inicio de sesión alternativo devolvió WinError 87. Mantener la comprobación de IPC para cualquier transporte candidato. |
| DACL explícita de proceso e hilo | Denegó los derechos de lectura/duplicación de proceso y de contexto del hilo ensayado sin perder stdio ni acceso al proyecto. El comparador tiene alcance de un proceso y un hilo. La cobertura del Workbench Qt, hilos futuros, objetos IPC y broker requiere prueba propia. |
| Regla de Firewall por usuario para un puerto de loopback | La regla se registró y el control positivo se conectó. La cuenta del agente también alcanzó el puerto que debía bloquearse. La configuración ensayada no aporta una garantía de egreso. |
| Filtros dinámicos WFP ALE por SID y puerto | El actor estándar llegó al puerto positivo y fue rechazado en el puerto protegido mediante IPv4 e IPv6. El actor Workbench conservó ambos controles positivos. El cierre de la sesión retiró los dos filtros y la sonda verificó su ausencia. Este resultado cubre solo los puertos de loopback ensayados. |
| Codex 0.167.1 real bajo otro SID | El banco offline verificó el SID antes de reanudar, inició el app-server en un Job, comprobó la lectura permitida y denegada por el propio servidor y ejecutó Python con escritura y Git con MXC bajo el entorno del usuario del agente. Terminó el proceso al cerrar. El intento con rutas de perfil Workbench falló en MXC con WinError 5. |

Los comparadores no cargaron credenciales SIWC. La configuración actual
del producto sigue usando el token de Workbench para el app-server. La
frontera de producto requiere proteger el proceso, los hilos y los IPC
desde el arranque, validar la selección efectiva de proyecto y mantener
autorizaciones distintas para operación local, transmisión y acciones de
mayor riesgo. Los permisos de lectura de dependencias y raíces deben
formar parte de la autorización que se vuelve a comprobar en el relay.
El binding que importa Python editable debe ejecutarse fuera del host
que conserva las credenciales. También queda pendiente calificar egreso
del servidor y red configurable de herramientas. Los filtros WFP
dinámicos requieren aprovisionamiento privilegiado y su vigencia
depende de la sesión que los posee. La composición del producto debe
vincular esa vigencia al Job del app-server y calificar identidad de
aplicación, destino autorizado y cierre ante fallo del intermediario.
El diagnóstico de
Codex también advierte sobre patrones recursivos `**` de denegación.
La protección de secretos anidados requiere controles efectivos y
pruebas propias. Evaluar una política
ALE aplicada a la identidad de la aplicación y al SID sin extender la
configuración al resto del equipo.

La cuenta dedicada necesita un aprovisionamiento inicial y permisos
explícitos para el proyecto, el binario y el estado de sesión. Git puede
requerir configurar confianza para la raíz exacta al cambiar de
propietario, y los runtimes del usuario requieren un alcance de lectura
aprobado. Un perfil reforzado opcional sigue disponible como diseño
independiente con más coste de aislamiento y mantenimiento.

Referencias nativas
[seguridad de objetos de proceso](https://learn.microsoft.com/en-us/windows/win32/procthread/process-security-and-access-rights),
[inicio con otro principal](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-createprocesswithlogonw)
y [Windows Filtering Platform ALE](https://learn.microsoft.com/en-us/windows/win32/fwp/application-layer-enforcement--ale-).

### P1-B · Fuentes editables y contexto de instalación

**PASS en el alcance offline E/I de D1 y D2.**
Los candidatos D1/D2 instalan el código y los ejemplos en `app/`, el
intérprete en `python/` y las bibliotecas nativas en `native/`.
`core/config/paths.py` delimita el árbol completo. El par LTI representativo
está en `app/models/models_py/two_comp_depot.modelspec` y
`app/experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`.
El modelo generado original permanece administrado por el paquete.
El resolver científico detecta la colisión si una copia genera el mismo
módulo. Un nombre de modelo distinto y la referencia correspondiente del
experimento permiten resolver el módulo del proyecto conservando el
contrato de binding. La propiedad de un directorio por el usuario de
Windows no lo excluye por sí sola del ciclo de actualización/desinstalación.

**Implementado en `2dea28d` y `26d6d4e`.** File › Open Project asocia la
carpeta externa con una ventana nueva y su propio contexto. File ›
Installed LTI Example abre los maestros para inspección y muestra la ruta
de origen. Edit as Working Copy crea un proyecto nuevo fuera de la
instalación, conserva la estructura relativa, cambia únicamente el
nombre del modelo y la referencia del experimento, y genera el módulo
con el pipeline canónico. Los destinos y SHA-256 de origen quedan en
`.pyxcybsim/working_copy.json`. La selección o copia local no inicia
inferencia. El procedimiento soporta el par LTI identificado.

RC1 demostró edición, sincronización, revisión y reapertura en D1 y D2.
El intérprete incluido resolvió y ejecutó el estudio fuera de MXC.
Dentro de MXC, PyxCybSim recibió WinError 5 al comprobar
`.pyxcybsim/config.json`. RC2 registra el proyecto nuevo mediante un
`pyproject.toml` legible y permite usar ese marcador en la misma carpeta
si el anterior devuelve un error de permisos. La ausencia de un marcador
accesible conserva el error. Las carpetas externas con un marcador
público existente funcionan bajo ese mismo contrato. El acceso al estado
privado de Workbench permanece denegado. El alcance de escritura de
Codex excluye el árbol instalado y sus antecesores, y MXC permite leer la
instalación cuando no se solapa con un área protegida.

Unidades, orden de declaraciones, dimensiones, `K[dest, origin]`,
observables, eventos, mallas de tiempo y dosis, ejecución, datasets y
métricas conservan sus contratos. La comprobación de paridad ejecuta
los cuatro casos LTI y compara sus datasets y métricas. La
calificación utiliza el motor lineal instalado. Modelica, FMU y R/PKNCA
quedan fuera de estas ejecuciones.

### P1-C · Candidatos de workspace offline

**PARTIAL.** `PyxCybSim-1.2.0-p1-workspace-rc1` se construyó desde
`2dea28da4efc76ce06524fdae7ca83919291b746`. Se conserva como evidencia
de la integración inicial y del diagnóstico MXC. El candidato
`PyxCybSim-1.2.0-p1-workspace-rc2` procede de
`26d6d4e8e6cf9263ecca03edad1942d8a51e89d1`. Ambos usan el overlay
`packaging/p1_workspace_overlay.json` sobre F4R RC7 y conservan los
componentes nativos. Se comprobaron tamaños y SHA-256 de RC2 frente a
`release-candidate.json` tras la construcción.

| Artefacto RC2 | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 portátil | 204051910 | `bc444a1e2a69021006570906192c74354a5ca2835ebd9ecdb061a5a71f6dfcb3` |
| D2 instalador por usuario | 143601602 | `ed8d7757f25a159168e938f8cdd7a64fa4b0116c1b5aa0cf10366f2d84045d48` |
| D2 fixture de actualización 1.1.99 | 143601557 | `5677067052094a96230716a1d252f1324fa6e8b5cb25163c3e0d6f03468c3564` |

Los dos manifiestos se conservan en `dist/candidates/` con sus binarios.
La construcción, el complemento de Inno y la equivalencia del payload
terminaron con código 0 en
`notes/agent-runs/2026-11-24/p1_workspace_candidate_rc2_182438.log`.
Los invitados usan cuentas y orígenes sintéticos. El proveedor es
determinista por loopback con app-server real. El cupo autenticado nuevo
consumido es cero.

RC2 D1 completó el workspace E/I y la reubicación portátil en
`p1_workspace_rc2_d1_final_184129.log` (0). RC2 D2 completó su propio
workspace E/I bajo el fixture per-user 1.1.99. La actualización devolvió
7 en `p1_workspace_rc2_d2_lifecycle_184259.log` (wrapper 1). El log de
Inno identificó `app/core/llm/authoring.py` como ajeno a la versión,
aunque pertenece al payload. El inventario de rutas del invitado no
registró adiciones durante el uso de Workbench. El overlay heredaba
`D2-PAYLOAD-PATHS.txt` de una base anterior. La corrección se aplica en
el generador de overlays con autorización explícita en el allowlist de P1.
El inventario se recalcula antes de congelar un candidato nuevo.
Se mantienen tanto la protección contra archivos ajenos como los
artefactos históricos.

**RC3** se construyó desde
`bc84dd2db73a0876eb25ad8ed664ce534d1a2f87` en
`p1_workspace_candidate_rc3_184721.log` (0). La revisión independiente
comparó los **17 984** miembros del inventario con el manifiesto
portátil sin diferencias y comprobó la conservación de **656** archivos
nativos. Se cotejaron los tres artefactos con su manifiesto.

| Artefacto RC3 | Bytes | SHA-256 |
| --- | ---: | --- |
| D1 portátil | 204052065 | `3d32542c6145f27432633a4ba763e84df699ea61783a37c6d93b8e5a4e136d76` |
| D2 instalador por usuario | 143601513 | `f97a7fab21f5152f639c383d58c201ba2d22062d6b208c6c054b2211724c6761` |
| D2 fixture de actualización 1.1.99 | 143601468 | `36a0f4f17106038b65a66aa402682d2f80864b5e7a738a6ea52c1daa5af53394` |

D1 RC3 completó el workspace E/I y la reubicación portátil en
`p1_workspace_rc3_d1_185322.log` (0), con recibos
`p1-workspace/Workspace-D1-185323`. Cada proyecto se resolvió también
con el intérprete incluido tras mover el payload. El comparador de
Codex comprobó los hashes de los prompts instalados y su
inclusión en el primer POST sintético para la familia seleccionada.
El agente leyó el `AGENTS.md` local explícitamente por herramienta.

D2 RC3 completó su matriz propia en `p1_workspace_rc3_d2_185521.log`
(0), con recibos `p1-workspace/Workspace-D2-185521`. El fixture de
Inno 1.1.99 usa el mismo payload de aplicación y se registró en HKCU.
El instalador RC3 actualizó ese registro a 1.2.0 y los dos estudios
volvieron a validar y ejecutar. Setup rechazó un archivo ajeno al
paquete, con salida 7 esperada para ese control. El desinstalador
eliminó Python y el registro del producto. El archivo ajeno y las
cuatro declaraciones externas conservaron sus bytes.

| Formato y caso | Controles del Workspace Agent offline |
| --- | --- |
| D1 E | Selección de carpeta y modificación real del experimento. Python bajo MXC validó el vínculo y ejecutó el estudio. Git mostró el archivo modificado. Editor, árbol, diff, Undo byte a byte, conflicto preservado, cancelación y reapertura. |
| D1 I | Inspección del par instalado y creación de una copia fuera del payload. Codex modificó el experimento copiado y validó/ejecutó el estudio bajo MXC. Editor, árbol, diff, Review only, cancelación y reapertura. Sin Git. |
| D2 E | Selección independiente de carpeta, edición, Python/MXC, Git, editor, árbol, diff, Undo byte a byte, preservación del conflicto, cancelación y reapertura. |
| D2 I | Inspección del par instalado, copia vinculada y edición del experimento copiado. Python/MXC, editor, árbol, diff, Review only, cancelación y reapertura. Sin Git. |

Los cuatro casos usaron la proyección instalada seleccionada y leyeron
`AGENTS.md` por herramienta. La carga implícita de ese archivo no se
observó en el primer POST. Los controles MXC permitieron leer el modelo
instalado y denegaron la escritura del canario en ese árbol. Ambos
maestros conservaron sus bytes. D1 y D2 terminaron sin invitados
residuales. El alcance es la ruta A1 offline y el par LTI. La matriz
del perfil privado P1 sigue pendiente de integración y calificación.

### Validación y revisión de P1

Las órdenes se ejecutaron en `om_env`. Los logs debajo de
`notes/agent-runs/2026-11-24/` contienen las líneas completas, los
códigos, la fuente y los recibos. Los comparadores de cuenta y red no
iniciaron sesiones SIWC ni consumieron inferencia.

| Ejecución | Resultado y log |
| --- | --- |
| `env_check.py` y comprobación del origen de `core` | Salida 0, origen en el worktree de integración. |
| `run_tests.py --scope sandbox` focal de fuentes, asociación, binding, GUI y piloto | 136 aprobadas, 0. `pytest_sandbox_tests_gui_test_workbench_installed_example.py_tests_gui_test_workbench_explicit_project_root.py_182237.log`. |
| `run_tests.py --scope sandbox` de empaquetado y proyección | 43 aprobadas, 0. `pytest_sandbox_tests_test_documentary_repackaging.py_tests_test_release_compliance.py_tests_test_manage_prompt_184550.log`. |
| `run_tests.py --scope sandbox` de A1, Workbench, SIWC, UX científico y empaquetado | 247 aprobadas, 0. `pytest_sandbox_tests_test_codex_responses_route.py_tests_gui_test_workbench_workspace_agent.py_tests_gui_test__190006.log`. |
| `run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_chat.py --maxfail 0 --timeout 900` | 32 aprobadas y los mismos cinco fallos de render matemático, 1. `pytest_sandbox_tests_gui_test_workbench_llm_chat.py_181622.log`. |
| `run_monitored.py` y `run_guest.ps1 -Form D1 -Mode Identity` | Comparador de inicio alternativo y DACL, 0. `p1_secondary_logon_hardened_182236.log`. El control simple de Firewall no denegó el puerto en `p1_secondary_logon_egress_182634.log`. |
| `run_monitored.py` y `run_guest.ps1 -Form D1 -Mode CodexIdentity` | App-server real con SID alternativo, Job, canarios y herramientas MXC, 0. `p1_alternate_real_codex_actor_env_183059.log`. |
| `run_monitored.py` y `run_guest.ps1 -Form D1 -Mode WfpIdentity` | Filtros dinámicos, IPv4/IPv6 y retirada verificada, 0. `p1_wfp_ale_controls_184952.log`. |

El revisor independiente de solo lectura cotejó el alcance F4R, los
contratos de fuentes y recuperación, los comparadores Windows, el
inventario D2 y las rutas Workbench. La cualificación del perfil privado
requiere combinar los comparadores en la composición real de producto.

Dos ejecuciones amplias anteriores registraron WinError 10053 en la
sonda HTTP con una ruta de admisión inválida. El fixture enviaba un cuerpo
contra una ruta que se cierra antes de leerlo. La sonda de estados
HTTP usa una petición sin cuerpo para los rechazos por URL, host o
capability. Los controles de revocación y redirección mantienen
sus cuerpos y la comprobación de cero conexiones al destino alterno.
La diferencia de cierre respecto a la revisión de RC3 es documental
y del fixture de pruebas. El relay de producto conserva el código calificado.

### Prompt ejecutado — P1-A exploratorio y workspace offline P1-B/P1-C

```text
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
MAX_PHASES_PER_RUN = 3

Ejecuta P1 de doc/design/codex_authenticated_product_integration_roadmap.md
con .github/prompts/action-execute-roadmap-phases.prompt.md. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
doc/documentation_lifecycle.md, doc/operations/release_candidate_windows.md
y el cierre local de doc/design/assistant_agentic_roadmap_p0.md.
Reutiliza codex/authenticated-product-integration y verifica ancestro
d44ac3d0c5211f6250ebac79bdbd7e444062b48f, estado e imports de om_env.
Preserva la evidencia F4R RC7, A1 RC1 y L7 RC13. Solicita revisión técnica,
de seguridad, ciencia y UX de solo lectura en paralelo.

P1-A. Inspecciona codex_windows_process, codex_local_runtime, codex_siwc,
codex_responses y core/llm. Aplica la identidad, filesystem, IPC, red,
consentimiento y matriz de aceptación P1-A. Limita cambios a esa
composición, sus pruebas y herramientas de calificación. Mantén SIWC
en el host y MXC para herramientas. Usa run_tests.py --scope sandbox con
las pruebas focales y califica token, proceso, ACL y red nativos con
controles positivos y negativos en un invitado estándar.

P1-B. En paralelo con una limitación de P1-A, trabaja localmente sobre
apertura de proyecto, Workbench, protección de origen instalado, copia
de declaraciones y pruebas. Lee core/config/paths.py, project_context.py,
model_resolution.py, el registro de artefactos, el editor y los servicios
de generación. Reutiliza ambos parsers y genera el módulo de proyecto
desde la fuente copiada. Demuestra resolución explícita hacia el módulo
copiado preservando unidades, tiempos, estados/entradas, K[dest, origin],
eventos, observables, grids, datasets y métricas. La validación que ejecuta
Python de un proyecto requiere autorización de ejecución y una frontera
distinta del host que conserva las credenciales. Ejecuta run_tests.py
--scope sandbox con las pruebas focales de Workbench y resolución.

P1-C. Con puertas previas satisfechas, usa build_release_candidate.py
para un par D1/D2 nuevo. Califica en invitados estándar independientes
con proyectos externos y copias de ejemplos instalados, incluyendo
reapertura, cancelación, diff, Undo/conflicto, actualización y
desinstalación. Empieza offline usando Codex real y proveedor sintético.
Identifica candidatos, comandos, salidas y logs. Conserva los cinco
fallos de render matemático como incidencia conocida. Ejecuta
check_notes_lifecycle.py y git diff --check. Confirma localmente y
actualiza estados y próximo prompt tras cada puerta.

El cupo de turnos nuevos es cero. Un piloto nuevo requiere propuesta
acotada y autorización expresa antes de cualquier inferencia real.
Transmisión de fuentes privadas, A2–A4, promoción y publicación quedan
fuera de esta ejecución.
```

### Prompt ejecutado — Integrar el launcher alternativo de P1-A

```text
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
MAX_PHASES_PER_RUN = 3

Retoma P1-A en doc/design/codex_authenticated_product_integration_roadmap.md
con .github/prompts/action-execute-roadmap-phases.prompt.md. Usa el worktree
existente de codex/authenticated-product-integration. Verifica el ancestro
d44ac3d0c5211f6250ebac79bdbd7e444062b48f y el origen de imports de om_env.
Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
doc/operations/release_candidate_windows.md y los cierres de A1 y F4R.
Conserva RC7, A1 RC1, L7 RC13 y P1 workspace RC1–RC3 con sus recibos.

P1-A sigue parcial. Reproduce el comparador alternativo de SID, stdio,
DACL, Job y MXC con las sondas de p1-workspace en los recibos del 24-11-2026.
Mantén la cuenta estándar dedicada y evalúa la frontera real del host
Workbench, incluidos proceso, hilos existentes/futuros e IPC. Protege
los secretos antes de abrir el app-server. Fija SID y ejecutables antes de
reanudar. Prepara el entorno y las ACL de proyecto y estado para el usuario
efectivo del agente. Comprueba revocación, raíz anterior, aliases, Git y
los canarios del principal ajeno. Mantén contexto de instalación legible
y masters protegidos. El perfil ordinario conserva las herramientas de
Codex. Cualquier aprovisionamiento privilegiado debe ser explícito, acotado
y reversible, con uso posterior desde una cuenta estándar.

Califica egreso con una ruta positiva al relay y negativos al destino
alterno en IPv4/IPv6. Reutiliza la prueba WFP ALE por SID y puerto.
Integra la identidad de aplicación, configuración autorizada y
acoplamiento de ciclo de vida con el Job. Conserva la protección de red MXC y verifica
una operación de red de herramienta autorizada por separado. Vincula
consentimiento y caducidad a proyecto, identidad, proveedor y alcance de
lectura/escritura efectivo. Verifica en cada salida del relay. Mantén login,
refresh y revocación en el host. Ejecuta binding de Python editable en
un proceso autorizado que no aloje credenciales.

Archivos editables según evidencia: composición Workbench/Codex/relay
en gui/pyxcybsim_workbench/services/codex_*.py, app.py y widgets del
Workspace Agent, core/llm, pruebas focales y tooling de calificación.
Usa core/config/project_context.py, el registro de artefactos y servicios
científicos de P1-B como contratos de lectura. No alteres los pipelines
científicos ni la proyección de prompts. Pide revisión independiente
de solo lectura. Ejecuta tools/agent/run_tests.py --scope sandbox, las
sondas Windows estándar, check_notes_lifecycle.py y git diff --check.

Tras P1-A, califica P1-B/P1-C con el perfil efectivo en dos candidatos
nuevos mediante build_release_candidate.py y los cuatro casos E/I D1/D2.
Conserva la matriz offline de RC3 como regresión. Aplica las puertas antes
de actualizar estados y el próximo prompt. Un piloto autenticado nuevo
requiere autorización con candidato, modelo, cuenta, datos y turnos.
El cupo es cero hasta esa autorización. El uso privado real requiere
consentimiento específico. A2–A4, promoción y publicación quedan fuera.
```

### P1-A · Integración offline del launcher Windows, 24-11-2026

**PARTIAL.** El fixture SIWC offline de Workbench puede iniciar Codex
0.167.1 con un SID local estándar distinto. El launcher usa el mismo
transporte stdio y Job de A1. Antes de reanudar, comprueba el SID, el
perfil y la ausencia del grupo Administradores en el token hijo. El
Job se cierra y espera a que salga toda su población. El llamador
entrega un buffer mutable de contraseña y el launcher lo borra
después de la llamada a Windows. El aprovisionamiento del invitado es
un fixture desechable. El uso privado autenticado sigue deshabilitado.

La configuración MXC del fixture usa las rutas del perfil efectivo.
El primer intento pasó el canal stdio y el relay y falló al intentar
preparar una regla de denegación bajo el perfil inaccesible de
Workbench. El segundo pasó la escritura de Python y recibió
`Permission denied` al escribir `.git` con `git init`. El control
posterior usa un repositorio sintético precreado, declara confianza
Git para su raíz exacta y verifica `git status --short`. El perfil
de Workbench se comprueba por separado mediante un canario DPAPI
protegido por NTFS.

El relay oficial comprueba cuerpo, hilo y modelo independientemente
de que se configure un observador de diagnóstico. El cierre de
sesión intenta revocar y limpiar las credenciales cuando el worker
reporta un error de limpieza del proceso. La UI conserva ambos
resultados. El caso de un worker que nunca notifica la finalización
queda pendiente.

| Comprobación | Resultado y evidencia en `notes/agent-runs/2026-11-24/` |
| --- | --- |
| `env_check.py` y comprobación aislada de imports con `python -I` | 0. Intérprete `C:/DesarrolloyDatos/Areas/Working/Python/om_env/python.exe`. `core` y `gui.pyxcybsim_workbench` resuelven en `notes/worktrees/a1-supervised-linear`. El editable existente ya era correcto. |
| `run_monitored.py` y `p1-a-integrated/run_guest.ps1 -Form D1 -Mode CodexIdentity -Candidate dist/candidates/PyxCybSim-1.2.0-p1-workspace-rc3` | 0. Invitado limpio sin red externa. El llamador del launcher de Workbench y Codex usan cuentas estándar distintas. La copia extraída dentro del invitado incorpora los módulos de esta iteración. Canario positivo de proyecto, denegación de tres accesos a canarios protegidos, relay sintético, Python/MXC, estado de Git y vaciado del Job. Inventario Windows Sandbox vacío al cerrar. `p1_integrated_launcher_d1_fixture_seeded_git_210350.log`, recibo `p1-a-integrated/CodexIdentity-D1-210350/codex-identity.log`. Intentos previos con salida 1 en `p1_integrated_launcher_d1_fixture_205908.log` y `p1_integrated_launcher_d1_fixture_retry_210212.log`. |
| Mismo wrapper con el control de revocación | 0. Segundo invitado limpio. Tras revocar el permiso sintético de salida, el turno de control terminó con el rechazo esperado y el contador de POST recibidos por el proveedor permaneció intacto. Se repitieron los controles de archivos, herramientas, ciencia y Job. `p1_integrated_launcher_d1_fixture_revocation_210610.log`, recibo `p1-a-integrated/CodexIdentity-D1-210611/codex-identity.log`. |
| `run_tests.py --scope sandbox --maxfail 0 --timeout 480 --paths tests/test_codex_windows_boundaries.py tests/gui/test_workbench_codex_native.py` | 6 aprobadas, 0. Qt Windows, Codex 0.167.1, MXC y respuestas sintéticas. QSettings intactas. Incluye logout normal y con error de limpieza simulado. `pytest_sandbox_tests_test_codex_windows_boundaries.py_tests_gui_test_workbench_codex_native.py_205707.log`. |
| `run_tests.py --scope sandbox`, A1, SIWC/F4R, UX-A/UX-B, consentimiento, vista previa, copia E/I y tutoriales científicos | 265 aprobadas, una deseleccionada, 0. `pytest_sandbox_tests_test_codex_agent.py_tests_test_codex_siwc.py_tests_test_codex_responses_route.py_tests_te_210212.log`. La ejecución anterior salió con 1 sobre la prueba de inventario del libro porque `book/chapters/10_modelica_integration.tex` está ausente en el worktree. Se conserva `…205946.log`. Los primeros intentos sin escalación fallaron antes de pytest con WinError 5 al leer QSettings. |
| `run_tests.py --scope sandbox`, preflight y diagnóstico SIWC, empaquetado, proyecto explícito, fuentes y resultados | 107 aprobadas, 0. `pytest_sandbox_tests_test_siwc_pilot_preflight.py_tests_test_siwc_turn_diagnostics.py_tests_test_documentary_r_210831.log`. |
| `run_tests.py --scope sandbox --paths tests/test_codex_installed_pilot.py` | 44 aprobadas, 0. El runtime local ordinario y el piloto oficial rechazan el launcher alternativo. `pytest_sandbox_tests_test_codex_installed_pilot.py_210922.log`. |
| Regresión científica en host y en invitado | Se ejecutó la paridad cuantitativa de los cuatro casos LTI de P1-B en el host. El invitado validó `simple_tmdd_hybrid.modelspec` y el binding de `03_dynamic_nonlinear_baseline.experimentspec` bajo MXC, y ejecutó el ejemplo con runner FMU inyectado. `run_external_tutorials.py --mode fake-first` pasó ambos tutoriales en el host con 0, `external_tutorials_fake-first_summary_205459.json`. OpenModelica, FMU real y R/PKNCA real quedan fuera de esta evidencia. |
| `check_notes_lifecycle.py` y `git diff --check` | 0. `p1_launcher_notes_lifecycle_210833.log` y comprobación Git del parche. |

**Revisión independiente.** La revisión de seguridad verificó la
creación suspendida, las comprobaciones del token previo a reanudación,
la limpieza del Job y la admisión oficial con o sin observador. Siguen
pendientes las ACL de Workbench, sus hilos futuros, escritorio e IPC
y la herencia efectiva de handles con el launcher alternativo. La
revisión funcional siguió dos rutas fuera de esas garantías. Bind/Lower
y Run alcanzan Python editable dentro del host. File › Open Project
y Edit as Working Copy abren ventanas que carecen de un binding de
agente propio. RC3 acreditó los componentes E/I con ventanas de agente
instrumentadas por separado. La nueva calificación debe ejercitar
los menús y el agente sobre la misma ventana.

**Puerta de producción pendiente.** Falta integrar el alta segura y
revocable del SID, las ACL efectivas de raíz, dependencias, procesos e
IPC, y la separación de las acciones científicas que ejecutan Python
editable. Falta ligar el consentimiento de transmisión y el de
ejecución local a los permisos efectivos, historial, cuenta y vigencia.
El fixture actual valida Git status. Las operaciones que escriben
metadatos Git y el uso de temporales escribibles requieren un alcance
explícito y evidencia propia.

La alternativa de red evaluada es una denegación WFP base exclusiva
del SID del agente en una subcapa propia, con permisos dinámicos de
mayor peso en esa subcapa para la identidad de aplicación y el
destino autorizado.
Cerrar la sesión que posee esos permisos devuelve el SID a la política
base. La prueba histórica solo acredita un bloqueo dinámico por
puerto. Microsoft documenta que la adición de filtros exige derechos
en el contenedor y en la capa además de la subcapa. La implementación
debe evaluar un intermediario local acotado con aprovisionamiento único
y reversible y conservar el arbitraje de otros proveedores. El Job
y el controlador de red deben fallar de forma segura ante la pérdida
del intermediario. La evaluación es estática.
[Ciclo de objetos WFP](https://learn.microsoft.com/en-us/windows/win32/fwp/object-management) ·
[Arbitraje WFP](https://learn.microsoft.com/en-us/windows/win32/fwp/filter-arbitration) ·
[Permisos de alta de filtros](https://learn.microsoft.com/en-us/windows/win32/api/fwpmu/nf-fwpmu-fwpmfilteradd0).

**P1-C D1 y D2 · pendientes del PASS de P1-A.** El D1 extraído se
usó como base del fixture de launcher, sin calificación E/I ni
reubicación del perfil productivo. D2 conserva evidencia independiente
RC3 de actualización, rechazo de archivo ajeno, desinstalación y
retención para el perfil A1 offline. Se comprobaron los tres SHA-256
de RC3 contra sus manifiestos con salida 0. P1-C empezará con candidatos
nuevos. Los cinco fallos históricos de render matemático y
`RDX3-RESULT-PROVENANCE-01` mantienen su seguimiento separado.

La ejecución reutilizó el worktree `notes/worktrees/a1-supervised-linear`
de `codex/authenticated-product-integration`, limpio al inicio. HEAD
inicial `f5085b1fb2b1946e96b5e9308211257f1e22040d` y ancestro
`d44ac3d0c5211f6250ebac79bdbd7e444062b48f`, coincidente con
`main` y `origin/main`. Cero turnos autenticados nuevos y cero
transmisiones de proyectos privados.

### Prompt anterior — Completar las puertas P1-A y P1-C

```text
ROADMAP_EXECUTION_MODE = auto_continue_until_blocked
MAX_PHASES_PER_RUN = 2

Retoma P1-A en doc/design/codex_authenticated_product_integration_roadmap.md
con .github/prompts/action-execute-roadmap-phases.prompt.md. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
doc/documentation_lifecycle.md, doc/operations/release_candidate_windows.md
y los cierres A1, F4R, P1-B y del launcher P1-A. Reutiliza el worktree de
codex/authenticated-product-integration, comprueba Git y om_env.

Completa la composición efectiva del SID estándar con alta, recursos
y permisos revocables, DACL de host, hilos presentes y futuros e IPC.
Conserva el launcher offline como prueba de regresión y califica
la herencia efectiva. Evalúa con canarios el diseño WFP de denegación
base y permisos dinámicos acotados al SID, aplicación y destino.
Usa el relay SIWC existente y vincula la salida a un consentimiento
de sesión sobre el alcance efectivo de proyecto, dependencias,
lectura, escritura, historial, cuenta, proveedor y duración. Mantén
separada y revocable la autorización de red para herramientas.
Enlaza altas y retiradas al Job y prueba fallo, cancelación y cambio
de proyecto antes de cualquier habilitación privada.

Separa del host con credenciales las rutas Bind/Lower y Run que
ejecutan Python editable. Reutiliza los servicios científicos y
los contratos de resultados de Workbench. Vincula los menús Open
Project y Edit as Working Copy con una sesión recién autorizada en
la propia ventana, sin arrastrar la autorización anterior. Limita
la edición a Workbench, core/llm, pruebas y calificación. Conserva
las declaraciones, pipelines científicos, prompts y masters.
Solicita revisión independiente de solo lectura. Ejecuta las pruebas
focales, las sondas Windows estándar, check_notes_lifecycle.py y
git diff --check. Mantén la ruta privada deshabilitada si falla
cualquier control requerido.

Solo después de P1-A PASS, construye nuevos D1 y D2 con
build_release_candidate.py y califica E/I y seguridad en dos
invitados estándar independientes. Conserva los cuatro LTI de P1-B
y el control no lineal y fake-first. Identifica comandos, resultados,
SHA-256, reubicación D1, actualización y desinstalación D2. Registra
las puertas y commits locales. Tras PASS de ambas matrices prepara
la solicitud para un primer turno privado circunscrito a un formato,
candidato, cuenta, modelo, esfuerzo, proyecto, raíces, dependencias,
datos, herramientas y resultados autorizados. El cupo real sigue en
cero hasta autorización expresa. Conserva RC7, A1 RC1, L7 RC13 y
P1 workspace RC1–RC3. A2–A4, promoción y publicación quedan fuera.
```

### P1-A · Composición sintética de Workbench y exclusión de Python local

**24-11-2026 · PARTIAL.** El perfil privado autenticado sigue cerrado.
Se reutilizó `notes/worktrees/a1-supervised-linear` en
`codex/authenticated-product-integration`, limpio en
`05721f7410441b7de3f2facd69b011120d2d9f7b`, descendiente de
`d44ac3d0c5211f6250ebac79bdbd7e444062b48f`. La fuente calificada quedó
en el commit local `e0894b2750eede15b163add47f02bbd346387205`.
La ejecución se detuvo en P1-A conforme al límite de una fase.

| Frontera | Comportamiento del parche y límite |
| --- | --- |
| Workbench y ciencia | El piloto instalado establece el rol de credenciales antes de crear SIWC. El rol rige todo el proceso y es incompatible con haber admitido antes Python local. Bind/Lower interno, Run, snippets y arranque/reutilización de kernel quedan bloqueados en ese proceso con diagnóstico de aislamiento requerido. El análisis declarativo, la validación estática, el binding externo declarativo, la generación y la edición local conservan sus rutas. Falta servir las operaciones bloqueadas mediante un worker aislado y devolver el resultado completo a Monitor y a exportación. El rol carece de efecto entre instancias Windows independientes. |
| Identidad, proyecto y estado | El controlador SIWC sintético admite un actor Windows ya provisionado para catálogo y turnos. El launcher mantiene comprobaciones de SID y perfil previo a la reanudación, stdio y Job. La raíz se fija mediante handles durante el lanzamiento alternativo y se revalida frente al grant. Cada proceso usa un estado temporal con ACL heredada del staging del fixture. El alta y retirada de ACL reales, alias en descendientes y dependencias legibles del producto siguen pendientes. |
| Consentimiento y relay | El relay comprueba la autorización antes de conectar y otra vez antes de escribir el POST. Al desconectar, cerrar o abrir otro proyecto se revoca el permiso de la ventana anterior. La nueva ventana abre en modo local y necesita su propio binding. Un POST cuyo envío autorizado ya empezó puede completar la escritura. La comprobación sigue siendo de conversación, cuenta, raíz y vigencia. Falta vincular la autorización a dependencias, alcance NTFS, perfil e historial efectivos. |
| Procesos, IPC y red | La frontera productiva de proceso, hilo e IPC sigue sin calificarse. La DACL predeterminada permitió históricamente al SID alternativo abrir el Workbench con `PROCESS_VM_READ` y consultar contexto de un hilo. El bloqueo WFP histórico cubre dos puertos de prueba. El filtro base por SID y destino, la distinción IPv4/IPv6, la revocación de canales activos y la vigencia del permiso vinculada al Job siguen pendientes para el producto. MXC mantiene su política propia para herramientas. |

Los entry points inspeccionados fueron `main_window.py`, los widgets de
experimento, editor, Monitor y agente, los servicios de binding, generación,
snippets, kernels, launcher y SIWC/relay, y el resolver, lowering y ejecución
de `core/scenarios/experiment_specs/`. La generación emite Python y el binding
lo puede cargar. El análisis puramente declarativo continúa en Workbench.
Los cambios abarcan la capa Workbench, pruebas y el arnés Windows.
Se preservan unidades, dosis, grids, observables, semántica de solvers,
ZOH y saltos de estado, modelos generados, datasets, métricas y límites de
los runtimes externos. El par LTI mantiene los cuatro resultados de P1-B.

**Revisión independiente de solo lectura.** Confirmó la exclusión dentro del
proceso, la ruta sintética del launcher y la segunda admisión del relay.
Se corrigieron el diagnóstico de rol, el guard de binding declarativo externo
y la conservación de la identidad canónica del directorio de estado.
La revisión mantiene como bloqueadores el worker científico, las DACL
de proceso/hilos e IPC, la política de egreso y los grants efectivos
revocables. El cierre ante un worker que no reporta terminación sigue abierto.

#### Evidencia de ejecución

Los logs y recibos están en `notes/agent-runs/2026-11-24/`. Los comandos
Python se ejecutaron desde el worktree con
`conda run --no-capture-output -n om_env python tools/agent/<wrapper>`.

| Comando y alcance | Código y recibo |
| --- | --- |
| `env_check.py` e importación aislada con `python -I -c` de `core` y `gui.pyxcybsim_workbench` | 0 y 0. Origen en el worktree de integración. Intérprete `C:/DesarrolloyDatos/Areas/Working/Python/om_env/python.exe`. |
| `run_tests.py --scope sandbox --maxfail 0 --timeout 480 --paths` sobre frontera de código, ejecución, servicios declarativos, Python, kernel, relay, SIWC y piloto instalado | 0, 87 aprobadas y dos deseleccionadas por marcador. QSettings intactas. `pytest_sandbox_tests_gui_test_workbench_project_code_boundary.py_tests_gui_test_workbench_execution_service.py_214347.log`. El primer intento ordinario recibió WinError 5 en el control previo de QSettings y se repitió mediante escalación gestionada. |
| `run_tests.py --scope sandbox --maxfail 0 --timeout 600 --paths` sobre límites Windows, Workbench Codex nativo, Workspace Agent, ejemplo instalado, raíz explícita, Monitor y Codex Agent | 0, 78 aprobadas. Codex 0.167.1 y runner verificados por SHA-256. QSettings intactas. Incluye edición, diff, Undo, conflicto y paridad LTI de cuatro casos. `pytest_sandbox_tests_test_codex_windows_boundaries.py_tests_gui_test_workbench_codex_native.py_tests_gui_test__214056.log`. |
| `run_monitored.py --review-after 60 --hard-timeout 620 --expected-max-duration 540 --label p1a_final_workbench_d1_lti_acl -- pwsh -NoProfile -NonInteractive -File notes/agent-runs/2026-11-24/p1-a-final/run_guest.ps1 -Form D1 -Mode CodexIdentity -Candidate dist/candidates/PyxCybSim-1.2.0-p1-workspace-rc3` | 0. `p1a_final_workbench_d1_lti_acl_214840.log` y `p1-a-final/CodexIdentity-D1-214841/`. RC3 se verificó contra su manifiesto antes de extraerlo. El overlay se aplicó sólo a la extracción del invitado. |
| `run_external_tutorials.py --mode fake-first` | 0, dos tutoriales. `external_tutorials_fake-first_summary_213728.json`. Se usó runner FMU inyectado. OpenModelica, FMU real y R/PKNCA real quedan fuera de esta evidencia. |
| `check_notes_lifecycle.py` y `git diff --check` | 0 y 0. `p1a_final_notes_lifecycle_214902.log` y comprobación Git del parche. |

En el invitado, Workbench se ejecutó como usuario estándar con SID
`S-1-5-21-2047949552-857980807-821054962-1000`. El launcher verificó el
SID estándar `S-1-5-21-2047949552-857980807-821054962-1001` y el perfil
de cada hijo antes de reanudarlo. La misma ventana Qt acreditó un turno
sintético admitido, cero POST sin consentimiento y cero POST desde la
ventana anterior tras File › Open Project. Los controles directos
acreditaron lectura del canario autorizado, denegación del archivo privado
y el canario DPAPI, stdio, Python con escritura y estado de Git bajo MXC.
El proceso de comandos validó `simple_tmdd_hybrid` y el binding no lineal
y ejecutó el ejemplo FMU fake-first. Un comando científico MXC verificó
su SID, distinto del host, y rechazó la lectura de ambos canarios.
Identificó un módulo Python editable por su procedencia de proyecto
y ejecutó los cuatro casos LTI. Datasets y métricas coincidieron
exactamente con el maestro y el comando salió con 0. Tras quitar la
ACE del árbol LTI sintético el mismo comando devolvió 2, permiso
denegado, con el app-server todavía activo. Esto acredita el bloqueo
de nuevas aperturas de la copia. La operación se hizo
mediante el comando directo del arnés. Bind/Lower y Run de la UI
siguen pendientes de esa conexión.

El Job quedó vacío, los tres procesos
observados terminaron, los buffers de contraseña se borraron, el estado
temporal desapareció y el inventario Windows Sandbox terminó vacío.
La desaparición del invitado prueba limpieza del fixture. Quedan por
calificar la retirada de ACL generales y la limpieza del broker en el
host del producto. Un reintento arrancó el invitado y detectó `stdio_eof`
al preparar el catálogo con el directorio temporal de ACL restrictiva
(`p1a_final_workbench_d1_pwsh_214003.log`, 1). El ensayo de Qt con ACL
heredada pasó (`p1a_final_workbench_d1_inherited_dacl_214251.log`, 0).
El primer ensayo LTI encontró la ACL privada de la copia
(`p1a_final_workbench_d1_lti_214603.log`, 1). El intento inicial con
Windows PowerShell falló al resolver `Get-FileHash` antes de abrir el
invitado (`p1a_final_workbench_d1_213929.log`, 1).

Se conservaron los candidatos y cierres F4R RC7, P1 RC1–RC3, A1 RC1 y
L7 RC13. Se usaron proyectos desechables, catálogo simulado y proveedor
loopback sin red exterior. Cero inferencia real y cero transmisiones
privadas.

**Incidencias heredadas.** El render matemático tiene cinco fallos
reproducidos en la base `036181e` con `math_renderer_unavailable`.
Son `test_math_theme_cancellation_and_copy`,
`test_chat_surface_attachment_audit_and_native_themes` y tres casos de
`test_math_fallback_reasons_and_original` (dos de parseo y uno de límite).
Véase `pytest_sandbox_tests_gui_test_workbench_llm_chat.py_094314.log`
(32 aprobadas, cinco fallos, 1). Por separado,
`RDX3-RESULT-PROVENANCE-01` sigue abierto y conserva su puerta de
procedencia en la [validación RDX3](../validation/rdx3_s4_integrated_qualification.md).

### Prompt ejecutado — Continuación de P1-A

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Retoma únicamente P1-A del roadmap
doc/design/codex_authenticated_product_integration_roadmap.md
con .github/prompts/action-execute-roadmap-phases.prompt.md. Conserva el
worktree, el perfil privado cerrado y el cupo de inferencia real en cero.
Usa Codex 0.167.1 y un invitado Windows estándar sin red externa.

Completa una composición acotada sobre una raíz sintética y el par LTI.
Antes de reanudar al actor, verifica que el Job y su identidad no pueden
abrir memoria, duplicar handles ni consultar o alterar contexto de hilos
del host, incluidos los hilos creados después. Verifica también el IPC y
la eliminación de los grants NTFS de proyecto y dependencias. Selecciona
una política de egreso por SID y aplicación con permiso de relay y
limpieza verificable en IPv4, IPv6 y descendientes, separada de MXC.
Reutiliza el comando MXC o un worker confinado ya calificado para las
operaciones de ciencia. Devuelve diagnósticos y resultados materializados
mediante datos validados. Conserva Monitor, exportación, procedencia
y cancelación. El guard de Workbench sigue activo ante fallo.

En la misma ventana prueba Open Project, Edit as Working Copy y la
renovación de alcance. Demuestra Run y Bind/Lower con los cuatro LTI,
denegación de canarios de credenciales y cierre de canales y permisos.
Usa simple_tmdd_hybrid y el runner FMU inyectado como regresiones
acotadas. Conserva controles positivos y negativos por actor con
comandos, códigos y recibos. Pide revisión independiente, ejecuta los
wrappers focales, check_notes_lifecycle.py y git diff --check.
Detente en P1-A. P1-C requiere el PASS y una nueva ejecución.
```

### P1-A1 · Worker científico desde Workbench

**25-11-2026 · PASS de la puerta de integración sintética A1.** Se
reutilizó el worktree de `codex/authenticated-product-integration` en
`86e36c2d714ebfec020ea27b6c41ac4f1b7ac255`. El perfil privado conserva
su puerta P1-A2.

Bind/Lower y Execute usan el mismo launcher, SID alternativo y comando
MXC cuando Workbench recibe un actor separado provisionado. La sesión
científica tiene su propio Job y relay sin autorización de transmisión
y se abre sin pedir una credencial SIWC. El host fija la fuente guardada
y correlaciona la respuesta con operación, solicitud y SHA-256. El
resultado viaja por stdout como JSON limitado. Sólo se reconstruyen
datos validados y tablas materializadas. Monitor, la captura explícita
para Assistant y Export reutilizan sus servicios actuales. El host
mantiene la autoridad sobre las rutas. El guard anterior sigue activo
si falla o falta el ejecutor.

La UI conserva el hilo de eventos durante el trabajo. Cancelación y
cambio de fuente o proyecto impiden publicar una respuesta tardía.
La entrega espera la salida del contexto del Job. Usar las mismas
rutinas de binding, lowering y Run conserva contratos de solvers,
unidades, tiempo, dosis, observables, datasets, métricas y procedencia.
El transporte tiene límite de 16 MiB y el comando de 300 s. La prueba
instalada califica el runtime empaquetado y los tamaños de sus fixtures.

| Validación A1 | Resultado |
| --- | --- |
| `run_tests.py --scope sandbox --maxfail 0 --timeout 500 --paths tests/gui/test_workbench_scientific_worker.py tests/gui/test_workbench_project_code_boundary.py tests/gui/test_workbench_monitor_workspace.py tests/gui/test_workbench_execution_service.py tests/gui/test_workbench_scientific_results.py tests/test_codex_agent.py` | 45 aprobadas, salida 0. QSettings intactas. `pytest_sandbox_tests_gui_test_workbench_scientific_worker.py_tests_gui_test_workbench_project_code_boundary.py_134936.log`. |
| `run_monitored.py --review-after 60 --hard-timeout 620 --expected-max-duration 540 --label p1a1_d1_scientific_ui_final -- pwsh -NoProfile -NonInteractive -File notes/agent-runs/2026-11-25/p1-a1-scientific-ui/run_guest.ps1 -Form D1 -Mode CodexIdentity -Candidate dist/candidates/PyxCybSim-1.2.0-p1-workspace-rc3` | Salida 0. `p1a1_d1_scientific_ui_final_134937.log` y `p1-a1-scientific-ui/CodexIdentity-D1-134937/`. D1 RC3 contrastado con su manifiesto y overlay en la extracción desechable. |
| `env_check.py`, importación aislada y `run_external_tutorials.py --mode fake-first` | Salidas 0. Imports desde el worktree vigente. Dos tutoriales con runner simulado, `external_tutorials_fake-first_summary_134652.json`. |

En la misma ventana se ejecutaron el maestro y la copia LTI. Se
confirmaron los cuatro casos con igualdad exacta de datasets y métricas,
procedencia de módulo de proyecto, Monitor, exportación con manifiesto,
error de binding, cancelación durante import y descarte al cambiar de
proyecto. El módulo informa el SID del comando, coincide con P1Agent
y recibió denegaciones al leer ambos canarios. El contexto del Job
terminó y el inventario Sandbox quedó vacío. Los recibos incluyen las
regresiones de `simple_tmdd_hybrid` y del FMU con runner inyectado.

La revisión independiente corrigió nombres de artefactos con puntos,
metadatos y diagnósticos, y acotó las garantías del transporte y de
los canarios. Este ensayo califica la integración científica de A1.
La autoridad de Windows sobre memoria, hilos, IPC, permisos generales
y egreso pertenece a A2.

### P1-A2 · Protección del host y revocación del relay

**25-11-2026 · PARTIAL.** La composición sintética usa el mismo worker
calificado en `0245584a7ef3f33a29fdcf42c69838365883a830`. El controlador
con SID separado exige que Workbench lo haya protegido al entrar en
el rol de credenciales. El arranque del fixture instala una ACE de
denegación específica para el SID en el proceso, los hilos existentes
y el DACL por defecto del token antes de crear el almacén SIWC. Esta
operación conserva las ACE de los demás principales. Las tuberías
anónimas del launcher alternativo se crean con descriptor explícito,
con entrega de los extremos stdio al actor y con el Job de cierre.

Una primera sonda con el SID estándar sin MXC negó derechos sobre el
proceso y los hilos, pero permitió abrir un evento nombrado creado con
el descriptor por defecto. La sonda posterior usa un descriptor explícito
para el evento sintético. Esto valida ese patrón de IPC y el transporte
stdio de la composición dentro del invitado. El inventario de IPC,
estación, escritorio y la garantía de herencia en todos los launchers
siguen abiertos.
[Seguridad de tuberías anónimas](https://learn.microsoft.com/en-us/windows/win32/ipc/anonymous-pipe-security-and-access-rights).

El relay alternativo recibe una señal de revocación que cierra sockets
de subida y bajada incluso mientras otro hilo espera datos. La
comprobación antes del POST vuelve a validar cuenta y autorización.
File › Open Project corta el stream anterior y el Job se limpia. La
ventana nueva necesita su propia autorización. La señal cubre el relay
de la sesión sintética. Quedan por ligar el consentimiento al alcance
NTFS y al historial efectivo y por imponer el egreso del app-server
fuera del invitado.

**Revisión independiente.** Confirmó ambos SID, stdio, el evento
protegido, el cierre de stream y la limpieza. Separó la sonda de
evento del IPC de producto. Se corrigió la admisión ante un error
de `GetProcessIdOfThread`. Queda por verificar la herencia concurrente,
la estación de ventanas y el cierre forzado si un worker no coopera.

#### Comandos y recibos

Los comandos se ejecutaron desde el worktree con
`conda run --no-capture-output -n om_env python tools/agent/<wrapper>`.
Los recibos se guardan en `notes/agent-runs/2026-11-25/`.

| Ejecución | Resultado |
| --- | --- |
| Regresiones `run_tests.py --scope sandbox --maxfail 0 --timeout 600 --paths tests/test_codex_windows_boundaries.py tests/gui/test_workbench_codex_native.py tests/test_codex_siwc.py tests/test_codex_responses_route.py tests/test_codex_installed_pilot.py tests/gui/test_workbench_workspace_agent.py tests/gui/test_workbench_installed_example.py tests/gui/test_workbench_explicit_project_root.py tests/gui/test_workbench_result_artifacts.py` | 127 aprobadas, 0. Codex 0.167.1, A1 local, SIWC/F4R sintético, árbol, edición, diff, Undo y conflicto. `pytest_sandbox_tests_test_codex_windows_boundaries.py_tests_gui_test_workbench_codex_native.py_tests_test_code_135020.log`. |
| `run_tests.py --scope sandbox --maxfail 0 --timeout 480 --paths tests/test_codex_responses_route.py tests/test_codex_siwc.py tests/test_codex_installed_pilot.py tests/gui/test_workbench_project_code_boundary.py tests/gui/test_workbench_scientific_worker.py` | 77 aprobadas, 0. Verifica además el cierre del stream por revocación antes del teardown. `pytest_sandbox_tests_test_codex_responses_route.py_tests_test_codex_siwc.py_tests_test_codex_installed_pilot.p_135953.log`. QSettings intactas en ambas suites. |
| Ensayo D1 con objetos etiquetados, `p1a2_d1_named_controls_135731.log` | 1. Los cuatro derechos ensayados de proceso e hilos devolvieron acceso denegado. El evento predeterminado se pudo abrir sin MXC. Detalle en `p1-a2-host-boundary/CodexIdentity-D1-135731/codex-native-stderr.log`. |
| Ensayo D1 con DACL explícita, `p1a2_d1_private_ipc_135952.log` | 0. SID estándar y MXC. Evento protegido, comunicación stdio, revocación durante stream y limpieza. |
| Ensayo D1 con derechos de escritura y `git apply` reversible, `p1a2_d1_security_and_git_140238.log` | 0. `p1-a2-host-boundary/CodexIdentity-D1-140239/codex-identity.log`. Incluye acceso denegado al solicitar lectura y escritura de memoria, duplicación de handles y lectura y escritura de contexto para hilo inicial y futuro. Sólo se solicitó apertura de los handles. Git escribió y revirtió el árbol de trabajo. El índice y los metadatos de Git aún requieren su control específico. |
| `run_monitored.py --review-after 60 --hard-timeout 620 --expected-max-duration 540 --label p1a2_d1_final_boundary -- pwsh -NoProfile -NonInteractive -File notes/agent-runs/2026-11-25/p1-a2-host-boundary/run_guest.ps1 -Form D1 -Mode CodexIdentity -Candidate dist/candidates/PyxCybSim-1.2.0-p1-workspace-rc3` | 0. Repite la composición después de corregir el tratamiento de error al consultar la identidad del hilo. `p1a2_d1_final_boundary_140501.log` y `p1-a2-host-boundary/CodexIdentity-D1-140501/`. |
| `check_notes_lifecycle.py` y `git diff --check` | 0 y 0. `p1a2_notes_lifecycle_140543.log` y comprobación del parche final. |

Los SID verificados fueron `S-1-5-21-2047949552-857980807-821054962-1000`
para Workbench y `S-1-5-21-2047949552-857980807-821054962-1001` para
el actor estándar y el comando científico. El launcher comprobó el
token de cada proceso antes de reanudarlo. Se repitió la puerta
científica en la misma ventana y se verificaron estado, Job e
inventario Sandbox vacíos al cerrar. Las advertencias transitorias
`0x80070520` del arranque del invitado se recuperaron en el wrapper.

**Bloqueo productivo restante.** Falta un aprovisionador reversible de
la identidad y un lease que mida y retire los permisos efectivos del
proyecto y sus dependencias. La ACE de prueba de la copia LTI se retira
y bloquea nuevas aperturas. Esa evidencia no cubre cambios de permisos
concurrentes, alias de todas las dependencias ni grants del directorio
padre. Falta también vincular el Job con una política de egreso efectiva
por SID, aplicación y destino en IPv4 e IPv6. Al perder el controlador,
el actor debe quedar en denegación. El relay permitido y una autorización
separada para conectividad de herramientas requieren controles propios.
Windows Sandbox sin red exterior y los comparadores WFP de noviembre
siguen aportando evidencia acotada.

El siguiente incremento mínimo es cerrar un único lease de proyecto
y red en el launcher que ya usan Workbench y el worker. Debe
instalarse y comprobarse antes de reanudar, ligar al Job una denegación
base si falla el broker y retirar únicamente los grants propios. La
revalidación del consentimiento debe usar ese recibo de ámbito
efectivo. La prueba de cierre es un invitado con un proyecto sintético,
una dependencia legible y otra denegada, un cambio de ventana durante
la ejecución, relay y herramienta con autorizaciones distintas y
pérdida controlada del broker. El alcance instalado y D1/D2 de P1-C
quedan detrás de la puerta P1-A.

**P1-A global · PARTIAL.** Se conserva la calificación A1 y se mantiene
cerrado el perfil privado autenticado. Los cinco fallos heredados de
render matemático y `RDX3-RESULT-PROVENANCE-01` conservan su registro
independiente en el cierre anterior. No se consumieron turnos reales
ni se transmitieron proyectos privados. P1-C queda pendiente de
PASS y confirmación de una nueva ejecución.

### P1-A2 · Lease de ejecución y bloqueo de escritorio

**25-11-2026 · P1-A PARTIAL. P1-A1 PASS sintético conservado.**
El commit `42b39b03f8a082ee46296d9ba8b7c2df066b33df` integra las
concesiones y el egreso con el launcher que usa Workbench. El worktree
`notes/worktrees/a1-supervised-linear` continuó limpio desde
`29b477b8610b16a8acfb99b9bc9654754dd5c852`, descendiente de la base
`d44ac3d0c5211f6250ebac79bdbd7e444062b48f`.

#### Composición y evidencia efectiva

- **Identidad y ciclo de vida.** Workbench protege el proceso, los hilos
  y el IPC explícito frente a los SID de usuario de P1Agent y P1Science.
  Verifica el token estándar y el perfil de cada hijo suspendido antes de
  reanudarlo. En D1 ambos actores y Workbench compartieron el SID de
  logon, con SID de usuario distintos terminados en `1001`, `1002` y
  `1000`, respectivamente. Las concesiones usan `TokenUser` y cada
  cuenta tiene una reserva independiente en el broker. El invitado dio
  de alta y retiró las tres cuentas. La entrega de las contraseñas
  desechables usó una tubería privada y memoria temporal.
- **Archivos.** Workbench comprueba identidades canónicas y derechos
  del token suspendido mediante `AccessCheck`. Concede el proyecto y el
  estado temporal en escritura y una dependencia externa en lectura.
  La composición denegó archivos de otro proyecto, canarios del host y
  una exclusión anidada. Rechazó una junction como raíz y una
  dependencia con hardlink. Tras vaciar los Jobs, ambos SID perdieron
  nuevas aperturas del proyecto y de la dependencia. El alcance
  comprobado comprende la raíz provisionada y los archivos nominados.
  Faltan un límite para lecturas ambientales en otros árboles, la
  recuperación de ACE al perder Workbench y la calificación de alias
  arbitrarios bajo la raíz.
- **Egreso.** El broker de Windows instalado en el invitado mantiene
  cuatro bloqueos WFP ALE persistentes para las dos cuentas. En una
  sesión dinámica concede al Codex fijado TCP al relay exacto, por SID
  de usuario, aplicación, dirección y puerto. El carril científico
  verifica la base sin abrir una excepción. Workbench vigila la señal
  del broker y finaliza el Job y el relay si se pierde. Los ensayos
  permitieron el relay IPv4 e IPv6 y observaron `WSAEACCES 10013` en
  listeners distintos y operativos de IPv4, IPv6 e IPv4 mapeada. Los
  comandos MXC no establecieron esas conexiones en el plazo de prueba.
  El ensayo IPv6 interrumpió un stream activo al terminar el broker a
  la fuerza. La enumeración WFP comprobó que las excepciones se
  retiraron y el desmontaje dejó el invitado sin sus filtros, servicio,
  procesos y cuentas. El permiso WFP clasifica por cuenta e imagen y
  depende de reservar la cuenta mientras dura el Job. Queda pendiente
  el control positivo de un permiso de red independiente para
  herramientas MXC.
- **Consentimiento.** La asociación incluye cuenta, conversación,
  raíz, dependencias, permisos de metadatos Git y perfil del broker.
  El relay comprueba el ámbito medido y la cuenta antes de conectar y
  antes de escribir. Open Project revoca la autorización y cierra el
  stream. El selector abre el proyecto nuevo localmente con su propio
  contexto. La calificación de transmisión productiva aún requiere
  incluir todas las lecturas accesibles y el historial reenviable.
- **Ciencia y compatibilidad.** D1 ejecutó Bind/Lower y Run desde
  Workbench con P1Science. Los cuatro LTI de la copia editable
  conservaron procedencia, datasets y métricas exactos frente al
  maestro. Se verificaron Monitor, exportación, diagnósticos,
  cancelación y descarte al cambiar de proyecto con un worker activo.
  MXC ejecutó Python y Git con escritura y reversión del árbol y del
  índice. La suite Qt incluyó edición, diff, Undo, conflictos y Edit as
  Working Copy. El control de `simple_tmdd_hybrid` validó binding
  no lineal y el ensayo FMU utilizó un runner inyectado. Se mantuvieron
  el parser, IR, binding, lowering y ejecución científica existentes.

#### Bloqueo de seguridad y revisión

En `152207` P1Agent y P1Science abrieron `WinSta0\Default` con
derechos sobre sus objetos y hooks. También abrieron la estación con
derechos de portapapeles, pantalla y modificación de DACL. Las sondas
solicitaron handles en el invitado sintético. La evidencia de memoria,
hilos, proceso e IPC nombrado sigue siendo acotada a esos objetos.

Dos variantes con escritorio privado, `151635` y `151927`, crearon
el hijo suspendido y lo incorporaron al Job. El Workbench estándar
recibió `WinError 5` en `OpenProcessToken(TOKEN_QUERY)` antes de
reanudarlo, incluso al reducir las denegaciones de estación. La
segunda variante verificó restauración de la DACL durante la salida.
El parche final conserva la verificación obligatoria y la variante
privada queda archivada en `private-desktop-151927/` con huellas.
[Seguridad de estaciones](https://learn.microsoft.com/en-us/windows/win32/winstation/window-station-security-and-access-rights)
· [OpenProcessToken](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openprocesstoken).

La revisión independiente de solo lectura confirmó la reserva antes
de los grants, el cierre del Job y el alcance de los controles D1.
Identificó la colisión de SID de logon, la necesidad de vigilar las
guardias para ciencia y la admisión incorrecta de un código vacío por
el primer wrapper. Se corrigieron los tres puntos y se repitieron
los ensayos relevantes. La revisión mantuvo como bloqueante el
escritorio compartido. La herencia concurrente completa de handles,
la recuperación de ACL tras pérdida del proceso y el aprovisionamiento
ordinario fuera del fixture siguen pendientes de calificación.

#### Recibos y comandos

Los recibos están en `notes/agent-runs/2026-11-25/`. Los ensayos D1
usaron el RC3 existente con overlay de las fuentes de integración,
Codex oficial 0.167.1 y Windows Sandbox sin red exterior. La SHA-256
del D1 fue
`3d32542c6145f27432633a4ba763e84df699ea61783a37c6d93b8e5a4e136d76`.
La del broker fue
`73d1005778d95c4ef3ec183166df8b4166359675b8ef8f7bbc955e6959e17a89`.
El directorio de cada invitado guarda `identities.txt`,
`fingerprints.json`, `stages.jsonl` y `final-inventory.json`.

| Control | Código y recibo |
| --- | --- |
| Build focal del broker con MSVC | 0, `p1a2_build_egress_150602.log`. |
| IPv4 final, concurrencia, revocación y desmontaje | 0, `p1a2_d1_final_v4_152207.log` y `p1-a2-definitive/CodexIdentity-D1-152207/`. El diagnóstico de escritorio registra la puerta abierta. |
| IPv6 final y caída del broker con ambos SID | 0, `p1a2_d1_final_v6_crash_152423.log` y `p1-a2-definitive/CodexIdentity-D1-152423/`. |
| Escritorio privado con dos máscaras | 1 y 1, `p1a2_d1_private_desktop_v4_151635.log` y `p1a2_d1_private_desktop_min_v4_151927.log`. |
| Regresión local A1, SIWC/F4R, UX y Workbench | 246 aprobadas, 0, `pytest_sandbox_tests_test_a1_source_authoring.py_tests_test_a1_codex_offline_transport.py_tests_test_a1_authen_150644.log`. QSettings idénticas antes y después. |
| Tutoriales externos fake-first | 2 aprobados, 0, `external_tutorials_fake-first_summary_144920.json`. |
| `env_check.py` e imports con `python -I` | 0 y 0, `p1a2_final_env_152422.log` y `p1a2_final_imports_152430.log`. `core` y `gui.pyxcybsim_workbench` se cargan desde el worktree vigente. |
| `check_notes_lifecycle.py` y `git diff --check` | 0 y 0, `p1a2_closeout_lifecycle_152704.log` y comprobación Git del cierre. |

El comando nativo fue el siguiente, usando la familia indicada en
`p1-a2-definitive/staging/egress-family.txt` y la etiqueta del recibo.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --review-after 60 --hard-timeout 620 --expected-max-duration 540 --label p1a2_d1_final_v4 -- pwsh -NoProfile -NonInteractive -File notes/agent-runs/2026-11-25/p1-a2-definitive/run_guest.ps1 -Form D1 -Mode CodexIdentity -Candidate dist/candidates/PyxCybSim-1.2.0-p1-workspace-rc3
```

La regresión usó `run_tests.py --scope sandbox --maxfail 0 --timeout
600 --paths` con Codex fijado en `PYXCYBSIM_A1_CODEX_EXE`. El recibo
incluye los 17 archivos y el comando completo. La prueba del relay se
alineó con las dos comprobaciones de autorización ya presentes en
`29b477b`. Los cinco fallos históricos de render matemático
(`math_renderer_unavailable`, reproducidos en `036181e`) y
`RDX3-RESULT-PROVENANCE-01` conservan su seguimiento separado.

#### Próximo incremento de P1-A

Calificar una estación no interactiva y un escritorio separado para
cada actor. El broker existente puede verificar imagen, SID y token
del hijo suspendido y proporcionar a Workbench una vista de consulta
para `AccessCheck`, con el Job y stdio como autoridad de Workbench.
La aceptación requiere controles positivos del host y negativas de
estación y escritorio para ambos actores, incluyendo portapapeles.
Después se debe vincular el mismo lease al espacio de archivos
efectivo y a la recuperación de grants, acreditar el permiso MXC
independiente y hacer coincidir ese alcance con el consentimiento.
[AccessCheck](https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-accesscheck).

El perfil privado autenticado queda cerrado. Turnos reales y
transmisiones de proyectos privados en esta ejecución, cero. F4R RC7,
P1 workspace RC1–RC3, A1 RC1 y L7 RC13 conservan sus recibos. P1-C
queda detrás de la puerta P1-A.

### P1-A2 · Admisión del actor y compatibilidad con MXC

**25-11-2026 · P1-A PARTIAL. P1-A1 PASS sintético conservado.**
Este recibo conserva la puerta de escritorio vigente durante ese ensayo.
La decisión posterior del autor define el alcance ordinario actual.
La ejecución continuó desde `bbcef85e45d4dd0f43af12fc873ab8aef28318ff` en
`codex/authenticated-product-integration`. El árbol estaba limpio, la base
`d44ac3d0c5211f6250ebac79bdbd7e444062b48f` era ancestro y `om_env` cargó
`core` y Workbench desde `notes/worktrees/a1-supervised-linear`.

#### Token, orden de lanzamiento y protección

El `WinError 5` del escritorio explícito se reprodujo con el hijo aún
suspendido. Workbench estándar conservaba el handle del proceso con
`0x1fffff` y leyó su DACL con código 0. `OpenProcessToken` devolvió 5
al solicitar por separado `TOKEN_QUERY` y `TOKEN_DUPLICATE`. El broker
obtuvo el descriptor del objeto token y `AccessCheck`, con el token
del llamador de la tubería, denegó ambos derechos. La DACL del token
explica el rechazo observado.
[OpenProcessToken](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openprocesstoken)
· [AccessCheck](https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-accesscheck).

El broker v3 autentica el extremo local y comprueba la cuenta
Workbench configurada, sesión, PID, imagen fijada y SID estándar
del hijo. Workbench crea el Job y el actor suspendido, y conserva
stdio y la autoridad de reanudación. El broker consulta una copia
acotada del Job, comprueba que contiene únicamente al actor y cierra
su copia. Presta una vista `SecurityIdentification` no heredable
con acceso efectivo `0x8` y duplicación denegada. Workbench verifica
perfil, SID, ACL y revocación antes del commit. El broker revalida
la denegación base y permite únicamente el relay solicitado para el
carril Codex. El carril científico conserva la denegación de red.
Workbench reanuda tras la confirmación y cierra el Job antes de devolver
el lease. La autenticación de tubería tiene alcance de cuenta y sesión.
Una pérdida del broker entre duplicar y entregar el handle puede dejar
una vista de consulta abierta hasta que termine Workbench.

#### Bloqueo de estación y alternativas comprobadas

Workbench permaneció en `WinSta0`. El ayudante de prueba creó una
estación no interactiva y dos escritorios privados. La comprobación
de acceso previa a reanudar denegó a los actores la estación y el
escritorio interactivos. Con derechos completos en la estación
privada, `codex --version` dio 0 y la sesión del servidor completó
`initialize`, turno sintético, stdio y revocación del relay.
El primer comando MXC falló con `CreateProcessW` y WinError 5.

Los escritorios dedicados dentro de `WinSta0` del ensayo `175550`
seguían bajo la autoridad de la estación para el portapapeles. Con
las denegaciones aplicadas en esa estación, `codex --version` venció
sin salida. El ayudante que creó el hijo desde el escritorio privado
en `175908` consiguió consulta directa del token y reprodujo ese
vencimiento. [Derechos de estación](https://learn.microsoft.com/en-us/windows/win32/winstation/window-station-security-and-access-rights).

Un escritorio privado llamado `Default` dio el mismo resultado.
`cmd.exe /d /c echo P1-minimal-MXC` salió con 1 y stdout vacío.
El BaseContainerRunner fijado inicializa `lpDesktop` a cero y
adjunta PSEC a `CreateProcessW`. El error genérico 5 no identifica
qué derecho de esa llamada faltó. Quedaron sin completar los controles
de escritorio desde descendientes y la repetición del worker bajo
esa estación.
[Runner MXC b2112016](https://github.com/microsoft/mxc/blob/b21120168d70befe12356411423266bfef168446/src/mxc-sdk/src/backends/process_container/common/base_container_runner.rs#L644)
· [Estaciones de ventanas](https://learn.microsoft.com/en-us/windows/win32/winstation/process-connection-to-a-window-station).

El comparador del servicio ejecutó un supervisor Python con el SID
estándar de P1Agent en sesión 0. El supervisor inició el Codex fijado
en esa sesión con su adaptador local. `initialize`, `cmd.exe` y
Python bajo MXC funcionaron. PowerShell y Git terminaron con
`0xC0000142` (`STATUS_DLL_INIT_FAILED`) y sin salida. El comparador
acredita compatibilidad parcial dentro de sesión 0. La ruta
Workbench interactivo con actores en sesión 0 quedó sin calificar.
Los launchers experimentales se archivaron como fixtures locales.
[Estado NTSTATUS](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-erref/596a1078-e883-4972-9bbc-49e60bebca55)
· [Incidencia BaseContainer #1465](https://github.com/microsoft/mxc/issues/1465).

#### Recibos de la composición sintética

El código del broker y el launcher de la composición sintética corresponde a
`59750a57eac8bb4387ec7bdd1850f4b69d892afe`. Los ensayos reutilizaron D1
RC3 con overlay, Codex 0.167.1 fijado y Windows Sandbox con red exterior
deshabilitada. La SHA-256 de D1 fue
`3d32542c6145f27432633a4ba763e84df699ea61783a37c6d93b8e5a4e136d76`.
La del broker v3 final fue
`abb80d089b092fb9ba56fb03b9a7ef87962f466aef62a03549fbfc1405978efc`.
La del binario Codex fue
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`.

Los SID partieron de `S-1-5-21-2047949552-857980807-821054962`
y terminaron en `1000` (Workbench), `1001` (Codex) y `1002`
(worker). En los D1 exitosos el diagnóstico de ambos actores volvió a
registrar aperturas del escritorio y estación interactivos. Los
controles protegieron los canarios, la memoria y la duplicación de
handles del host, el contexto de hilos iniciales y nuevos, y el IPC
nombrado seleccionado. Stdio bidireccional y las operaciones ordinarias
de Python y Git siguieron operativas. En IPv6 la caída del broker
interrumpió un stream activo. Se retiraron los permisos WFP, el servicio y
las cuentas, y se comprobó que no quedaban procesos ni invitados.

En la misma Workbench D1, Bind/Lower y Run con P1Science conservaron
procedencia editable, Monitor, exportación, diagnósticos, cancelación y
descarte de resultados al cambiar de proyecto. Los cuatro casos LTI
igualaron los datasets y métricas del maestro. También pasaron el
control no lineal `simple_tmdd_hybrid` y FMU con runner inyectado.
La suite Qt repitió editor, árbol, diff, Undo, conflictos y copias
editables. Git escribió y revirtió tanto el árbol como el índice.

| Control | Código y recibo bajo `notes/agent-runs/2026-11-25/` |
| --- | --- |
| Build MSVC v3 final | 0 · `p1a2_broker_v3_final_build_182254.log`. |
| D1 IPv4, PID discordante, revocación y limpieza | 0 · `p1a2_broker_v3_d1_ipv4_182537.log`, `p1-a2-closeout/CodexIdentity-D1-182538/`. |
| D1 IPv6, egreso, caída, revocación y limpieza | 0 · `p1a2_broker_v3_d1_ipv6_fault_182707.log`, `p1-a2-closeout/CodexIdentity-D1-182707/`. En los destinos de control operativos se vio `WSAEACCES 10013` en el actor directo y ausencia de conexión dentro del plazo MXC. |
| Token con escritorio explícito | 1 · `p1a2_private_station_v4_174522.log`, `p1-a2-closeout/CodexIdentity-D1-174523/`. La vista prestada funcionó y `initialize` venció. |
| Estación privada, derechos completos, escritorios Codex y Default | 1 y 1 · `p1a2_private_station_full_local_180151.log` y `p1a2_private_default_cmd_qualified_181236.log`. Recibos `180151` y `181237`. El ejecutable y el relay funcionaron, y falla MXC. |
| Alternativa de sesión 0 | 1 · `p1a2_mxc_session_zero_commands_181954.log`, `p1-a2-closeout/CodexIdentity-D1-181954/session-zero-comparator.log`. Se observó la identidad estándar y los cuatro resultados de comandos. La alternativa S4U anterior terminó con acceso denegado en el aprovisionamiento (`181403`). |
| Regresión local con Qt, SIWC/F4R, A1 y Codex fijado | 0 · 248 aprobadas, `pytest_sandbox_tests_test_a1_source_authoring.py_tests_test_a1_codex_offline_transport.py_tests_test_a1_authen_182256.log`. Incluye los dos controles nativos de admisión y reanudación del Job. QSettings idénticas al inicio y al final. |
| Tutoriales externos fake-first | 0 · 2 aprobados, `external_tutorials_fake-first_summary_181916.json`. |
| Entorno e imports aislados | 0 y 0 · `p1a2_closeout_env_181510.log` y `p1a2_closeout_imports_181909.log`. |
| Ciclo de vida y parche Git | 0 y 0 · `p1a2_closeout_lifecycle_183023.log` y `git diff --check`. |

El wrapper nativo repitió el comando siguiente con `v4` y `v6` en
`p1-a2-closeout/staging/egress-family.txt`, y con la etiqueta indicada
en cada recibo. Cada invitado conserva `identities.txt`,
`fingerprints.json`, `stages.jsonl` e inventario final. El intento
`182331` terminó con código 1 por el argumento nuevo `token_view`
ausente en el observador de la sonda. Se corrigió y se repitieron
ambas familias.

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --review-after 60 --hard-timeout 620 --expected-max-duration 540 --label p1a2_broker_v3_d1_ipv4 -- pwsh -NoProfile -NonInteractive -File notes/agent-runs/2026-11-25/p1-a2-closeout/run_guest.ps1 -Form D1 -Mode CodexIdentity -Candidate dist/candidates/PyxCybSim-1.2.0-p1-workspace-rc3
```

La regresión local usó `run_tests.py --scope sandbox --maxfail 0 --timeout
600 --paths`. El recibo incluye los diecisiete archivos y el Python
efectivos. Los comparadores archivados se guardan bajo
`p1-a2-closeout/` en `desktop-trial-source/`,
`private-station-full-source/`, `private-station-default-source/` y
`session-zero/`.

Los cinco fallos históricos del render matemático se registraron en
`036181e` como `math_renderer_unavailable`, con 32 aprobadas y código 1
en `pytest_sandbox_tests_gui_test_workbench_llm_chat.py_094314.log`.
En un seguimiento independiente permanece abierto
`RDX3-RESULT-PROVENANCE-01`. [Validación RDX3](../validation/rdx3_s4_integrated_qualification.md).

F4R RC7, P1 workspace RC1–RC3, A1 RC1 y L7 RC13 conservan sus
candidatos y recibos. Turnos reales y transmisiones de proyectos
privados de esta ejecución, cero.

#### Controles pendientes en el cierre anterior

- **Estación y aprovisionamiento.** Falta un contexto soportado por
  el Codex oficial que mantenga memoria, handles, DACL, IPC y escritorio
  del host protegidos para los dos SID, y ejecute herramientas bajo MXC.
  El aprovisionamiento v3 se ejercitó en el invitado desechable.
- **Archivos.** El lease sintético comprueba los grants nominados y su
  retirada ordinaria. Falta recuperación de ACE propias tras caída del
  host y comprobación del alcance de lectura ambiental y alias.
- **Red.** La excepción WFP de Codex y la denegación base del worker
  conservan autoridades distintas. Sigue pendiente habilitar y acreditar
  una operación de red MXC por propósito y destino.
- **Consentimiento.** El relay revalida la salida y cierra el stream
  al cambiar de proyecto. Falta acreditar que el conjunto de lecturas,
  salidas e historial reenviable coincide con la autorización efectiva.

La revisión independiente de solo lectura verificó el orden del commit
y `ResumeThread`, la seguridad de la vista de consulta y los dos
resultados de compatibilidad. Su hallazgo de comprobar revocación justo
antes del commit quedó corregido. La calificación de la estación y el
tratamiento anómalo de recursos siguen pendientes.

El siguiente control mínimo es obtener soporte upstream para que
BaseContainer/PSEC lance herramientas en un contexto no interactivo
manteniendo cerrados pantalla, escritorio y portapapeles de la sesión
del usuario. El criterio de selección es ejecutar `cmd.exe`, PowerShell,
Python y Git nativos bajo MXC con el SID de actor. Una versión corregida
requiere fijación y calificación explícitas antes de repetir la
composición Workbench, Codex, worker y relay. El perfil privado
autenticado sigue cerrado y P1-C depende de PASS de P1-A.

### P1-A2 · Recuperación, red de herramientas y consentimiento ordinario

El trabajo continúa desde `5922b9a2970484a28dfc2b1cea5d78b87067e218`
bajo el modelo ordinario revisado. Workbench aloja las credenciales y
mantiene su estación interactiva. Codex y el worker conservan sus SID
estándar separados. El 0.167.1 fijado sigue gobernando los comandos por
MXC. El worker conserva los servicios científicos y la procedencia
del resultado. La pantalla y el portapapeles compartidos forman parte del
riesgo residual aceptado. La evaluación opcional de esos derechos no se
utilizó.

**NTFS.** Workbench escribe el registro antes de mutar la DACL. Se
mantiene bajo una carpeta con DACL privada e inherencia de Workbench
y SYSTEM. Una reserva por SID y un bloqueo de escritura común al
perfil coordinan las dos cuentas y las ventanas. La recuperación retira
sólo las ACE exactas de la operación, por handle del objeto, y conserva
las demás. Si cambia el nombre, vuelve a abrir el objeto original por
volumen e ID. Las rutas presentadas como reemplazos conservan su ACL.
El inventario registra también los objetos presentes al conceder un
lease por herencia. Rechaza puntos de reanálisis y hardlinks con nombres
fuera de la raíz. Un traslado dentro del volumen puede conservar la
ACE heredada aunque el objeto quede fuera de la propagación del árbol.
La recuperación quita primero la ACE directa del directorio y luego
retira las ACE heredadas que persistan por ID. Usa
`NtSetSecurityObject` para editar la DACL de ese objeto y verifica
la lista exacta resultante. El comparador con `SetSecurityInfo`
retiraba la ACE del lease y descartaba también una ACE anterior
heredada del padre original. [SetSecurityInfo](https://learn.microsoft.com/en-us/windows/win32/api/aclapi/nf-aclapi-setsecurityinfo)
· [OpenFileById](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-openfilebyid)
· [NtSetSecurityObject](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntifs/nf-ntifs-ntsetsecurityobject).

La retirada por herencia alcanza los archivos nuevos que permanecen
en el árbol. Para mover desde otro programa un objeto recién creado
fuera de las raíces administradas, el operador confiable debe cerrar
primero la sesión. Ese movimiento externo queda fuera del registro
previo de IDs. El control de salida de MXC se mide por separado.

**Red independiente.** La acción de Workbench autoriza propósito,
ejecutable, proyecto, IP literal, puerto y vigencia para una sola
operación local. Abre un Job y un perfil MXC propios y usa
`command/exec` sin abrir un hilo para el proveedor. El broker v4
verifica la imagen a partir del handle fijado y concede sólo TCP por
esa imagen, el SID reservado y el destino. El relay del servidor y
la operación local usan permisos distintos. El botón de interrupción
revoca el permiso y termina el Job. El resultado se muestra en
Actividad. Los comandos ordinarios conservan su política de red
predeterminada.

La primera sonda del perfil de red vio `TokenIsAppContainer=1` con
el SID dedicado e identificó conexiones aceptadas hacia los dos
destinos de control. Se añadió una condición de pertenencia al SID
dedicado a las ACE de capacidad de WFP. Así la denegación base se
aplica también al token observado en MXC. El permiso temporal sigue
clasificando por SID e imagen. El alcance de la operación comprende
esa imagen bajo la cuenta reservada mientras el Job está autorizado.
Los ensayos con restricción adicional por paquete o por grupo de
paquetes se conservaron como comparadores, y prevaleció el control
efectivo por SID, imagen y destino.
[Condiciones WFP](https://learn.microsoft.com/en-us/windows/win32/fwp/filtering-condition-identifiers-)
· [ACE condicionales](https://learn.microsoft.com/en-us/windows/win32/secauthz/security-descriptor-definition-language-for-conditional-aces-).

**Consentimiento.** Workbench vincula el proveedor, la cuenta,
conversación, versión, perfil, identidad y proyecto con un recibo de
derechos efectivos sobre la raíz, las dependencias nominadas y los
recursos de runtime e instalación. Comprueba las exclusiones conocidas.
El diálogo documenta las lecturas ambientales de la cuenta, las salidas
de herramientas y la posible exposición de pantalla y portapapeles.
El relay revalida el recibo y la cuenta antes de conectar y antes de
escribir. La autorización del hilo vivo se vincula al permiso que lo
creó. Se rechazan identificadores ajenos, un modelo diferente, el contexto
retomado desde el proveedor y cuerpos JSON ambiguos. Una invalidación
retira el permiso y detiene los flujos asociados. Los hilos retenidos
de la ruta legada usan una clave que incluye también el sujeto de la
cuenta. El perfil con actor estándar sólo usa su hilo vivo compatible.

El launcher provisiona cada raíz por separado. `Open Project` y
`Edit as Working Copy` revocan primero el contexto anterior y preparan
fuera del hilo Qt el contexto nuevo que apruebe esa política. El
descubrimiento es local. La ventana nueva obtiene otro ejecutor
científico y sólo adquiere permiso de envío con su propio consentimiento
de sesión. El editor local sigue disponible ante fallo del broker.

La calificación es la composición sintética del código de Workbench,
Codex 0.167.1, Scientific Worker y broker con D1 RC3 y un overlay. El
punto de entrada usado es el de Workbench con provisión explícita
pasada al launcher. Esa provisión es la entrada de la variante
sintética. La vinculación de la provisión con nuevos candidatos D1/D2
y su calificación tienen su puerta en P1-C. Inferencias remotas y
proyectos privados transmitidos durante este trabajo, cero.

#### Evidencia del perfil ordinario

Se reutilizó `notes/worktrees/a1-supervised-linear` en
`codex/authenticated-product-integration`. Al inicio, Git registró
`5922b9a2970484a28dfc2b1cea5d78b87067e218`, un árbol limpio y ascendencia
de `d44ac3d0c5211f6250ebac79bdbd7e444062b48f`. Se leyeron
`AGENTS.md`, las instrucciones de Copilot, la guía operativa, el contrato
de notas, el ejecutor de fases y la operación Windows de candidatos.
`om_env` cargó `core` y Workbench desde ese árbol.

Los invitados usaron D1 P1 workspace RC3
`3d32542c6145f27432633a4ba763e84df699ea61783a37c6d93b8e5a4e136d76`,
Codex 0.167.1
`c12aca02de615a9fcb76f955bf005a33f4b10b577f8a1730161953f57a1155b3`
y broker v4
`ad13c83dece4e21e578374f1194664d27c244de25b4cf13fc94c6eb019a48b27`.
El dominio sintético fue `S-1-5-21-2047949552-857980807-821054962`.
Los RID observados fueron Workbench `1000`, Codex `1001` y el worker
`1002`. El comando de red llevaba el RID `1001` y un token AppContainer.
Los recibos contienen PID, SID, máscaras y códigos nativos.

| Control | Resultado observado |
| --- | --- |
| Identidad, DACL, IPC y Job | Stdio bidireccional y arranque suspendido con token verificado. Un PID que no correspondía al handle se rechazó. La vista de token permitió consulta con derechos `0x8` y denegó duplicación. Se denegaron las aperturas de canarios, proceso de credenciales, hilos existentes y nuevos e IPC seleccionado desde los carriles medidos. |
| Recuperación y revocación | Salida abrupta del host `86` con Job activo. Terminó el PID y quedó el registro. La nueva admisión recuperó proyecto, estado y una hoja movida por ID, con igualdad de las ACE restantes. Se denegaron dependencias en escritura, canarios y otro proyecto. Tras el cierre, ambos SID obtuvieron denegación de lectura y `WRITE_DAC=5` sobre la hoja creada por MXC. MXC denegó mover esa hoja al perfil propio de la cuenta. |
| Red | Relay sintético y una operación de herramienta aprobada en su propio Job. El otro puerto, la otra familia y una imagen PowerShell con el mismo SID en el puerto permitido recibieron `10013`. La revocación desde Qt cerró la conexión activa de la herramienta. La caída de broker interrumpió el stream del relay. |
| Cambio de proyecto | En IPv4 se cerró el stream de origen, se descartó el resultado científico tardío y el destino abrió otro hilo después de un consentimiento nuevo. `Edit as Working Copy` abrió el experimento editable, con ejecutor separado y una sesión sin consentimiento ni hilo heredado. En IPv6, tras caer el broker, `Open Project` abrió el destino para edición local. |
| P1-A1 | Bind/Lower y Run desde Qt bajo `1002`, Monitor, exportación y procedencia. Los datasets y métricas de los cuatro casos LTI coinciden exactamente. Se ejercitaron error y cancelación. Validación focal de `simple_tmdd_hybrid` y FMU con runner inyectado. |
| Herramientas | Python y PowerShell ejecutaron bajo MXC. Git escribió y revirtió el árbol y el índice. Las regresiones de Workbench cubrieron editor, árbol, diff, Undo y conflictos. La copia se abrió fuera del payload y se reutilizó la evidencia P1-B para la protección de maestros. |
| Limpieza | Los recibos de invitado registraron Job, filtros dinámicos y guardas WFP retirados, servicio retirado y cuentas desechables eliminadas. El inventario final de Windows Sandbox quedó vacío. |

Las rutas que siguen son relativas a
`notes/agent-runs/2026-11-25/`. Cada wrapper deja en el log el
comando completo y el estado final.

| Wrapper o ensayo | Código y recibo |
| --- | --- |
| `run_monitored.py` y `run_guest.ps1 -Form D1 -Mode CodexIdentity -Candidate dist/candidates/PyxCybSim-1.2.0-p1-workspace-rc3`, IPv4 | 0. `p1a2_ordinary_effective_v4_195411.log` y `p1-a2-revised/CodexIdentity-D1-195411/`. |
| Mismo comando, IPv6 y caída de broker | 0. `p1a2_ordinary_effective_broker_fault_v6_195822.log` y `p1-a2-revised/CodexIdentity-D1-195823/`. |
| `run_tests.py --scope sandbox --maxfail 0 --timeout 600 --paths ...` | 253 aprobadas, 0. `pytest_sandbox_tests_test_a1_source_authoring.py_tests_test_a1_codex_offline_transport.py_tests_test_a1_authen_195118.log`. QSettings sin cambios. Incluye A1, SIWC/F4R, UX, relay, ACL, worker, editor, diffs y recuperación. |
| `run_tests.py --scope sandbox tests/test_codex_windows_boundaries.py -k acl_` | 3 aprobadas y 5 deseleccionadas, 0. `pytest_sandbox_all_testpaths_194519.log`. |
| `run_external_tutorials.py --mode fake-first` | 2 aprobadas, 0. `p1a2_ordinary_fake_first_192247.log`. Los dos tutoriales y el runner inyectado conservan clasificación fake-first. |
| `env_check.py` y comprobación de imports con `python -I` | Ambos 0. `p1a2_ordinary_env_192616.log` y `p1a2_ordinary_imports_192623.log`. |
| Compilación Windows del broker v4 | 0. `p1a2_ordinary_sid_image_build_192616.log`. |
| `check_notes_lifecycle.py` y `git diff --check` | Ambos 0. `p1a2_ordinary_roadmap_closeout_200133.log` y comprobación Git local. |

La ejecución separada de `run_tests.py --scope sandbox --paths
tests/gui/test_workbench_llm_chat.py --maxfail 0 --timeout 300`
devolvió 1 con 32 aprobadas y los cinco fallos históricos del renderizador
matemático reproducidos en `036181e`.
`pytest_sandbox_tests_gui_test_workbench_llm_chat.py_195522.log` conserva
los diagnósticos, incluido `math_renderer_unavailable`.

`RDX3-RESULT-PROVENANCE-01` conserva su seguimiento independiente en
[la validación integrada RDX3](../validation/rdx3_s4_integrated_qualification.md).
La procedencia de los resultados del worker se verificó dentro de P1-A1.

La revisión independiente de solo lectura identificó la ACE heredada
en un descendiente separado, el tratamiento del consentimiento tras
un fallo de revalidación y la apertura sin contexto protegido en una
segunda ventana. Se corrigieron y se repitieron los controles. La
revisión final dejó como condiciones observar la copia editable con
contexto propio y el editor local después de la caída del broker.
Ambos recibos nativos concluyeron con 0. La revisión considera la
calificación instalada una puerta de P1-C.

**P1-A PASS · 25-11-2026.** P1-A1 conserva su PASS sintético y P1-A2
cumple el alcance revisado del perfil ordinario con provisión explícita.
El código calificado corresponde a
`c35a77467ef0ccfadd8ff50849d4017a57b5f38d`. Los controles cubren los
recursos y derechos medidos. El proceso estándar conserva sus lecturas
ambientales y derechos de estación y escritorio compartidos, incluidos
portapapeles y pantalla. Las sondas midieron apertura de handles, sin
leer contenido. Los avisos del runtime fijado sobre globs de denegación
recursivos siguen siendo visibles. Las exclusiones acreditadas son las
rutas nominadas que se comprobaron por NTFS y MXC.

La fase se detiene aquí. P1-C está preparado y requiere autorización
explícita para comenzar.

### Prompt ejecutado · P1-C con el perfil integrado

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta únicamente P1-C de
doc/design/codex_authenticated_product_integration_roadmap.md.
Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
.github/prompts/action-execute-roadmap-phases.prompt.md y
doc/operations/release_candidate_windows.md. Reutiliza el worktree
codex/authenticated-product-integration. Verifica HEAD, limpieza,
ascendencia de d44ac3d0c5211f6250ebac79bdbd7e444062b48f y presencia de
c35a77467ef0ccfadd8ff50849d4017a57b5f38d. Comprueba el origen de imports en om_env.
Conserva F4R RC7, P1 workspace RC1–RC3, A1 RC1 y L7 RC13.

Usa la composición ordinaria sintética calificada en P1-A, con Codex
oficial 0.167.1, Scientific Worker, broker v4 y proveedor de loopback.
Conecta la provisión explícita de SiwcFixtureWorkspace.provisioned_projects
al punto de entrada sintético instalado de los nuevos candidatos.
Conserva la separación del host, SID estándar, DACL, IPC, Job, el
registro NTFS, WFP y el consentimiento por ventana. Califica una puesta
en marcha inicial acotada y reversible, seguida de uso como estándar.
Usa el alcance ordinario aprobado para escritorio y WinSta0.

Usa tools/agent/build_release_candidate.py y la receta operativa Windows
para crear un nombre nuevo, PyxCybSim-1.2.0-p1-integrated-rc1 si está
libre. Si el delta es apto para un overlay, registra una política
revisada y explícita que incluya el broker y sus huellas. Si no, usa el
constructor canónico con los exports nativos revisados. Congela D1 y
deriva D2 de su extracción verificada. Registra los SHA-256, la revisión,
el delta, el inventario y el fixture D2 1.1.99. Adapta la calificación
de p1_windows_identity_probe.py para lanzar cada candidato desde su
entrada instalada, con registro de la composición realmente cargada.

Ejecuta los cuatro casos en invitados Windows desechables con usuarios
estándar, datos sintéticos y red externa deshabilitada. D1-E y D2-E
deben cubrir Open Project sobre una raíz externa, edición, índice Git,
conflicto, diff, Undo y reapertura. D1-I y D2-I deben inspeccionar los
maestros y crear una copia editable, ejecutar los cuatro LTI y comprobar
paridad exacta y bytes originales. En ambos formatos, comprueba SID,
IPC, memoria, ACL, alias, recuperación tras caída, egreso IPv4/IPv6,
permiso independiente de red MXC, cambio de proyecto, revocación,
consentimiento e historial y limpieza de procesos y reglas.
Incluye Bind/Lower y Run, Monitor, exportación, cancelación y descarte
de resultados tardíos. D1 acredita reubicación portátil. D2 acredita
instalación por usuario, actualización, rechazo de un archivo ajeno,
desinstalación y preservación de estado externo.

Ejecuta la regresión focal canónica, run_external_tutorials.py en modo
fake-first, revisión independiente, env_check.py, verificación de
imports, check_notes_lifecycle.py y git diff --check. Registra cada
caso E/I, identidades, logs, códigos y limpieza. Mantén separados los
cinco fallos históricos de render matemático y RDX3-RESULT-PROVENANCE-01.
Actualiza el roadmap y confirma localmente. El presupuesto de inferencia
remota y transmisión privada es cero. Los candidatos quedan locales.
Detente tras P1-C.
```

### P1-C · Cierre de la calificación instalada

**25-11-2026 · PASS técnico instalado.** El par
`PyxCybSim-1.2.0-p1-integrated-rc3` se construyó desde
`b4e41a5bba4ee7eb63c56cd2940bdb749597d1ca`. La calificación
preservó F4R RC7, P1 workspace RC1–RC3, A1 RC1 y L7 RC13.
La aceptación del autor queda pendiente.
[Cierre, manifiestos y recibos](../validation/p1_installed_product_qualification.md).

| Puerta | Resultado instalado |
| --- | --- |
| A · Construcción | 0. `build_release_candidate.py` produjo D1 y derivó D2 de su extracción verificada. El inventario cotejó 17 992 archivos y 657 componentes nativos, incluida la adición del broker. `p1c_integrated_rc3_build_212800.log`. |
| B · D1 | 0 y 0. Windows desechable, arranque local, E/I, perfil ordinario y D1 reubicado. `p1c_rc3_d1_ipv4_213452.log` y `p1c_rc3_d1_ipv6_relocated_213828.log`. |
| C · D2 | 0 y 0. Windows desechable, instalación por usuario, actualización desde el fixture anterior y ensayo limpio con acceso de Inicio. E/I, archivo ajeno rechazado y desinstalación con datos externos preservados. `p1c_rc3_d2_ipv4_retention_214416.log` y `p1c_rc3_d2_ipv6_process_handles_215509.log`. |
| D · Seguridad | Ambos formatos. SID separados, journal NTFS, denegación de canarios, relay y MXC con IPv4/IPv6, corte al caer el broker, consentimiento y limpieza. Se conserva el modelo ordinario de lecturas ambientales y escritorio compartido. |

Los cuatro LTI acreditaron 40 CSV idénticos a la referencia tras
Bind/Lower, Run y exportación de los casos E/I. `run_tests.py`
devolvió 0 en dos regresiones focales con 178 y 5 aprobadas. Los
dos tutoriales de `run_external_tutorials.py --mode fake-first`
devolvieron 0. El cierre registra las deselecciones, conserva
por separado los cinco fallos históricos del render matemático
y `RDX3-RESULT-PROVENANCE-01`, y distingue los tutoriales fake-first
de OpenModelica, FMU y R/PKNCA nativos. Las revisiones independientes
cerraron los bloqueos materiales.

P1-C se detuvo tras una fase, con cero turnos remotos nuevos y
cero transmisiones de proyectos privados. El perfil general de
proyectos privados sigue deshabilitado. El piloto requiere que
el autor acepte P1-C y autorice expresamente su propio alcance.

### Prompt de entrada conservado · P1 Private Authenticated Pilot

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta únicamente P1 Private Authenticated Pilot después de que
el autor acepte P1-C y autorice expresamente los campos de este
prompt. El estado preparado mantiene el presupuesto remoto en cero.
La propuesta es un máximo de un turno real en D1. Reutiliza el
worktree de codex/authenticated-product-integration. Lee AGENTS.md,
.github/copilot-instructions.md, doc/guia_operativa_agentes_pyxcybsim.md,
doc/documentation_lifecycle.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
doc/design/codex_authenticated_product_integration_roadmap.md,
doc/operations/release_candidate_windows.md y
doc/validation/p1_installed_product_qualification.md. Conserva
intactos los candidatos y recibos previos.

El autor debe precisar y autorizar estos campos antes de habilitar
la ruta remota o entregar contenido al proveedor:
- La cuenta SIWC designada por alias no secreto, el ID exacto del
  modelo, el esfuerzo y el destino autorizado del proveedor.
- Las rutas exactas de la copia externa de un modelo y su experimento
  asociado, su raíz de proyecto y sus SHA-256. Identifica las raíces
  de lectura y escritura, dependencias, modos de acceso y exclusiones.
- La tarea y los cambios admitidos en esa copia. Autoriza explícitamente
  herramientas, operaciones y destinos. El permiso de red de
  herramientas es independiente del relay y permanece cerrado salvo
  autorización expresa.
- El contenido transmisible. Especifica archivos y rangos, instrucciones,
  prompt-files, metadatos, salidas de herramientas, resultados derivados
  y cualquier otro contexto que deba llegar al proveedor. Todo contenido
  fuera de la lista queda fuera de los POST. Las credenciales quedan
  en Workbench y se usan sólo para autenticar el relay.
- El tope de un turno D1, la tarea exacta del turno y su condición
  de cancelación. Una vez iniciado, el turno consume el cupo aunque
  falle o se cancele. Registra los POST de ese mismo turno y aplica
  la autorización a cada envío. Cualquier nueva ejecución, ampliación
  del alcance o uso de D2 requiere autorización propia.
- Si la autorización cubre la preparación offline de la composición
  SIWC ordinaria y la construcción de un D1 nuevo para este piloto.

Referencia D1. Verifica PyxCybSim-1.2.0-p1-integrated-rc3-portable-win64.zip,
SHA-256 1b840062ac3cc460b5a369c78caa5f312b2f626daf0f883e6cac108925a15847,
y los manifiestos de P1-C. Comprueba rama, limpieza, ascendencia,
fuentes, broker, runtime, esquema y orígenes.

La brecha de composición está en
gui/pyxcybsim_workbench/services/codex_local_runtime.py.
En el código de RC3, InstalledSiwcRuntime usa open_siwc_pilot sin
identidad alterna. LocalCodexRuntime._open rechaza esa identidad
para installed_pilot. En app.py, installed_fixture_binding prepara
la composición ordinaria sintética de loopback. Usa como referencias
las dos composiciones y conserva esa separación en el RC3 calificado.

Si el autor autorizó la preparación offline, limita los cambios a
la admisión explícita en Workbench, la composición SIWC/runtime/relay,
la política del piloto y su validación focal. Mantén las fronteras
Windows, el Scientific Worker, las instrucciones, el consentimiento
y el bloqueo por defecto. Construye con build_release_candidate.py
un D1 de nombre nuevo, registra sus huellas y revisa independencia
de la ruta sintética, control de egreso y autorización por POST. Si
la preparación requerida queda fuera del alcance autorizado, cierra
BLOCKED con la brecha y el cupo intacto.

En el D1 autorizado, ejecuta primero un arranque local y una
comprobación offline con datos sintéticos de rutas, ACL, canarios,
Workbench, los dos SID alternos, relay, WFP, consentimiento,
validación, envío, cancelación y limpieza bajo un usuario estándar
en Windows desechable. Si la admisión falla o el contenido
autorizado no se puede verificar antes del envío, cancela localmente
con el cupo intacto. Para el piloto prepara sólo la copia privada
externa autorizada y sus dependencias. Conserva maestros y payload.

Tras superar esas puertas, inicia sesión con la cuenta autorizada
dentro del invitado y aplica consentimiento específico de Workbench
al proyecto y turno. Ejecuta una vez la tarea aprobada, sin
fallback de modelo, reanudación ni reintento. Verifica herramientas
y edición en la copia dentro del alcance, Bind/Lower y Run por el
worker cuando correspondan y resultados locales. Revoca el
consentimiento, cierra la sesión, verifica procesos, reglas, journal
y cuentas. Registra hashes, comandos, códigos de salida, identidad
pseudonimizada y cantidad de POST. Mantén tokens, cuerpos privados
y contenido del proyecto fuera de los logs.

Usa om_env y tools/agent/run_monitored.py para las sondas instaladas.
Usa tools/agent/run_tests.py --scope sandbox --paths con
tests/test_siwc_pilot_preflight.py, tests/test_codex_installed_pilot.py,
tests/test_codex_siwc.py, tests/test_codex_responses_route.py,
tests/test_codex_windows_boundaries.py y
tests/gui/test_workbench_scientific_worker.py según las rutas
afectadas. Ejecuta git diff --check y tools/agent/check_notes_lifecycle.py.
Edita el roadmap y doc/validation/p1_private_authenticated_pilot.md
para el cierre. Registra evidencia en notes/agent-runs, el presupuesto
consumido y el estado técnico separado de la decisión del autor.
Mantén local cualquier commit autorizado. Descarta D2, habilitación
general, promoción, publicación y A2–A4 del alcance de este piloto.
Detente después del cierre del piloto.
```

### P1 Private Authenticated Pilot · Dictamen D1

**26-11-2026 · BLOCKED en la puerta A.** El autor aceptó P1-C en el
alcance técnico instalado y sintético de RC3 y autorizó este D1
condicionado a superar el preflight. Se reutilizó el worktree
`codex/authenticated-product-integration` en `bfa55ef`. El ZIP
`PyxCybSim-1.2.0-p1-integrated-rc3-portable-win64.zip` conservó el
SHA-256 `1b840062ac3cc460b5a369c78caa5f312b2f626daf0f883e6cac108925a15847`.
Su manifiesto cotejó 17 992 miembros. El broker, Codex 0.167.1,
el runtime opcional y el esquema v2 coincidieron con los pins de P1-C.

Los maestros `models/models_py/two_comp_depot.modelspec` y
`experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`
coincidieron con el worktree y con el ZIP. *Edit as Working Copy*
produjo `TwoCompDepotWorkingCopy` en una raíz del invitado exterior al
payload y al checkout. El experimento cambió sólo
`MODEL.module` a `models.models_py.two_comp_depot_working_copy`.
El [informe de validación](../validation/p1_private_authenticated_pilot.md)
registra las huellas de cada fuente, del módulo y de los manifiestos.
En el perfil ordinario sintético las raíces efectivas comprendieron la
copia y el estado efímero, con el runtime, el payload y una dependencia
sintética en lectura. Las lecturas ambientales y `WinSta0` conservaron
el alcance residual aceptado. Se verificaron las exclusiones nominadas
y la proyección de instrucciones enviada al proveedor de loopback.

Workbench ejecutó Bind/Lower y Run con el SID científico sobre la copia
y verificó `model_resolution.kind=project` y la ruta del módulo generado.
Los cuatro casos IV/DEPOT × 30/100 mg reprodujeron exactamente las tablas
de observaciones, dosis, AUC, Cmax y Tmax del maestro. Los resultados se
verificaron en Monitor y se exportaron fuera del payload. El ensayo
sintético observó herramientas MXC, Python, Git, revisión, cancelación,
Undo en E y Review only en I. El controlador inició el Worker desde
Workbench y cotejó las huellas, la procedencia y la limpieza.

La revisión independiente de solo lectura usó `gpt-6.2-astra` con
esfuerzo `ultra`. Confirmó que la admisión instalada real de RC3
rechaza el actor alterno, crea su propio fixture y carece del vínculo con
la copia y el Worker. El relay comprueba hilo, modelo, lease y forma de
solicitud, pero su decisión carece del contenido que reenviaría. La
interfaz del agente tampoco publica una operación del Worker. La
recuperación necesita una composición explícita en un D1 distinto,
autorización verificable antes de cada POST y una operación científica
acotada del host que preserve el SID científico.

La cuenta y el permiso SIWC, el consentimiento real y el modelo efectivo
quedaron sin calificar. Se solicitó `gpt-6.1-sol` con esfuerzo por defecto
del catálogo en la autorización. Se registraron cero sesiones SIWC
oficiales, reservas, `turn/start` reales y POST remotos, por lo que queda
disponible **1 de 1** turnos. La revocación, el cierre de procesos y la
retirada de grants, filtros y cuentas se acreditaron en la composición
sintética. El cierre documental conserva el candidato original y la
evidencia bajo `notes/agent-runs/2026-11-26/`. Los fallos históricos del
render matemático y `RDX3-RESULT-PROVENANCE-01` conservan registros propios.

La continuación requiere calificar offline un D1 de recuperación
identificado, según las condiciones del prompt de entrada y los
bloqueos de este dictamen. Cualquier ejecución posterior requiere
confirmación del autor. El piloto D2 queda condicionado a un PASS D1
y a su propia autorización.

### P1 D1 · Recuperación de admisión autenticada

La autorización del 26-11-2026 delimita una fase de implementación y
preflight offline. Afecta al launcher instalado, los servicios
SIWC/relay, el consentimiento de Workbench y la conexión entre el
app-server v2 y el Worker. Las declaraciones LTI, el motor y el perfil
P1-A siguen siendo las fuentes de autoridad. El constructor identifica
un D1 distinto con la misma base nativa RC3. El criterio de salida
combina un solo turno sintético, autorización previa de cada POST,
operaciones científicas acotadas y revisión independiente. El
presupuesto remoto durante esta fase es cero.

**26-11-2026 · PASS offline.** La admisión explícita combina el
relay SIWC y el broker ordinario. Vincula una raíz externa
provisionada, dos SID protegidos, la cuenta autorizada y el
modelo con esfuerzo por defecto. Workbench confirma cada cuerpo
por separado antes de escribirlo. El relay verifica la huella
exacta y consulta el lease, el acuse y el alcance activos. Las
operaciones v2 de binding y ejecución abren el Worker científico
y muestran resultados en Monitor.

`PyxCybSim-1.2.0-p1-d1-recovery-rc2` se construyó como D1 desde
`4e3e2be8de1db93d58dc6397d9e394ded8336f21`. SHA-256 del ZIP
`29dc5b0c9f50794c13ae90d2a0a6706eca4e3f81b881942711efd0f6e5b80b27`.
El cotejo independiente verificó el manifiesto y los 17 993
miembros, incluidos los 657 nativos heredados de RC3.

Los dos invitados estándar ejecutaron Codex 0.167.1 con Responses
simulado. Cada positivo tuvo cinco POST y dos llamadas v2
efectivas al Worker. Los diez CSV fueron idénticos a la
referencia LTI P1-C. Hubo rechazo en las negativas de cuenta,
alcance, perfil y modelo. Cancelación, revocación y caída del
broker evitaron escrituras pendientes. Se verificaron Python,
Git, Review only por atribución y Undo en su regresión GUI.
La revisión de solo lectura con `gpt-6.2-astra`, esfuerzo
`ultra`, dio PASS offline de RC2 después de revisar la
correlación del acuse y verificar el archivo congelado. Los
[recibos detallados](../validation/p1_private_authenticated_pilot.md#g-candidatos-y-evidencia-de-recuperación)
identifican los comandos, resultados y límites.

**Cierre de una sola fase.** El turno real sigue disponible.
La continuación requiere confirmación del autor. El login,
catálogo y permiso reales se califican en la puerta siguiente.

### Prompt conservado · Piloto autenticado D1 con la cuenta aprovisionada

Su ejecución queda condicionada al cierre de la puerta de cuenta.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Retoma únicamente P1 Private Authenticated Pilot D1 tras la
confirmación del autor sobre el alcance y el candidato RC2.
Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
doc/design/codex_authenticated_product_integration_roadmap.md,
doc/operations/release_candidate_windows.md,
doc/validation/p1_installed_product_qualification.md y
doc/validation/p1_private_authenticated_pilot.md. Aplica el prompt
de entrada D1 conservado en este roadmap con la vía provisionada
RC2. Usa sólo el worktree codex/authenticated-product-integration.

Verifica el D1 PyxCybSim-1.2.0-p1-d1-recovery-rc2, revisión
4e3e2be8de1db93d58dc6397d9e394ded8336f21, ZIP SHA-256
29dc5b0c9f50794c13ae90d2a0a6706eca4e3f81b881942711efd0f6e5b80b27,
manifiesto, extracción, runtime opcional y Code Mode Host fijado.
Acredita Windows estándar limpio, perfil ordinario y copia externa
del modelo two_comp_depot y del experimento 01_lti_fixed_dose_datasets.
Prepara el marcador de autoridad según el informe de validación.
Confirma huella de cuenta, tarea exacta y su huella, copia, prompts,
SIDs, raíces, archivos protegidos y destinatario antes de habilitar
la admisión. Conserva los originales y los candidatos históricos.

Arranca el Workbench provisionado mediante --codex-siwc-d1. El autor
maneja el login oficial. Verifica cuenta, plan, modelo gpt-6.1-sol,
esfuerzo por defecto del catálogo, perfil e hilo efímero. Verifica
cupo disponible y consentimiento efectivo del autor antes de la
reserva. Usa un único turn/start. Exige revisión local y aprobación
explícita de cada POST del mismo turno. Cancela si un cuerpo carece
de alcance acreditable o cambia la autoridad. Mantén cerrada la
red de herramientas. Conserva recibos saneados, huellas, procedencia,
resultados científicos, diff, recuperación, revocación y limpieza.
Solicita revisión independiente Astra Ultra. Antes del cierre
ejecuta env_check.py, comprobación de imports, check_notes_lifecycle.py
y git diff --check. Actualiza este roadmap y la validación específica.

El turno fallido consume el cupo si hubo posibilidad de transmisión.
El cupo se conserva si los recibos excluyen toda escritura de inferencia.
Cualquier recuperación posterior requiere autorización del autor.
El ciclo termina en D1 con commits locales. Quedan fuera D2,
publicación, promoción, turnos SIWC adicionales y otros proyectos.
```

### P1 D1 · Cierre de la puerta autenticada de Recovery RC2

**26-11-2026 · BLOCKED antes de OAuth.** El autor aceptó el PASS
offline de Recovery RC2 y autorizó su único turno autenticado.
La auditoría de integridad confirmó la revisión de build y el
SHA-256 aceptados. El autor confirmó que carecía de la huella
de la cuenta. Los recibos oficiales consultados acreditan
históricamente login y permiso de plan, con la identidad omitida
de sus proyecciones saneadas. La revisión independiente con
`gpt-6.2-astra`, esfuerzo `ultra`, confirmó el orden de la guarda.

`run_d1_from_authority` exige `account_sha256` en el marcador
administrativo antes de abrir SIWC. `D1Admission.require_account`
vuelve a comparar la identidad validada y exige permiso del plan
antes de habilitar el catálogo del piloto. Los resultados
instalados IPv4/IPv6, las herramientas, la paridad LTI y la
recuperación de RC2 conservan su alcance offline. Esta fase
terminó con cero logins, reservas, `turn/start` y POST de
Responses. Sigue disponible **1 de 1**.

La [propuesta de enrolamiento](../validation/p1_private_authenticated_pilot.md#enrolamiento-inicial-propuesto)
reutiliza el flujo oficial para producir localmente la huella y
mantiene deshabilitada la inferencia. Empezaría por un aprovisionador
independiente del ZIP, previa autorización del autor y verificación
de continuidad de la identidad con la admisión de RC2. Si esa
continuidad requiere código de producto, se califica un candidato
separado. La corrección queda pendiente de autorización. El
renderizador matemático y `RDX3-RESULT-PROVENANCE-01` conservan
sus registros independientes.

### P1 D1 · Primer inicio de sesión SIWC

El autor eligió un único inicio de sesión habitual. La propuesta
histórica de enrolamiento independiente quedó sustituida. El
marcador administrativo fija el perfil Windows y la copia LTI.
Workbench verifica al usuario en SIWC y crea la autoridad de sesión
con el registro validado y el permiso del plan. Los Jobs pendientes
usan un endpoint local sin ruta de salida. La reautenticación
reutiliza el cliente emitido y el identificador de host estable.
El cambio explícito de cuenta recibe su propia autorización. El
usuario selecciona la cuenta y aprueba el proyecto y cada POST.

El nuevo D1 `PyxCybSim-1.2.0-d1-siwc-rc2` se construyó desde
`918b7558e5f2b1b489f6fcc8ac68ebc068f9bc6b`. SHA-256
`0e96d2dee4d589dcd0bfaad4d19f5f5bbe6c12be92120d3ca27c2f0c2014bec0`.
Recovery RC2 permanece congelado. El primer intento de empaquetado
queda como diagnóstico de longitud de ruta. La [validación D1](../validation/p1_private_authenticated_pilot.md#i-primer-inicio-de-sesión-siwc-en-un-solo-flujo)
registra los ensayos, la revisión y el estado del único turno.

**PASS offline.** IPv4 e IPv6 verificaron la transición del
primer inicio, cinco cuerpos aprobados en cada ensayo sintético
y diez tablas LTI idénticas a P1-C. La retirada de Jobs, filtros
y cuentas terminó con inventarios vacíos. Astra Ultra dio PASS
offline tras examinar el ZIP, el delta y los recibos.

**Puerta oficial · BLOCKED antes de OAuth.** El controlador
del único intento rechazó la copia por dos archivos de control
sin seguimiento. El diagnóstico con Python embebido reprodujo
el fallo y verificó la inclusión de esos archivos en el commit
base de la copia. El candidato continúa congelado. El invitado
se cerró con inventario vacío. Hubo cero logins, reservas y POST
remotos. Queda disponible **1 de 1**. Un nuevo lanzamiento del
controlador requiere confirmación explícita del autor.

### P1 D1 · Repetición controlada

La autorización siguiente permitió corregir y repetir la
preparación con prueba de que el turno seguía disponible.
El controlador verificó los siete archivos de la copia
incluidos los controles de configuración y procedencia.
La entrada real halló que RC2 rechazaba el tamaño de
`BUILD-PROVENANCE.json` antes de OAuth. El candidato separado
`PyxCybSim-1.2.0-d1-siwc-rc3` se construyó desde `9ef02fe`
con el ajuste focal y sin cambios de binarios nativos,
maestros ni controles de consentimiento. El informe
conserva los recibos del RC2 y el cotejo del sucesor.
[Validación de la repetición controlada](../validation/p1_private_authenticated_pilot.md#j-repetición-controlada-del-piloto-d1).

**PASS offline para RC3.** El controlador exacto llegó a
**Continue with ChatGPT** y canceló antes de OAuth. La
repetición sintética conservó cinco POST de loopback, cuatro
casos LTI e inventario vacío. Astra Ultra confirmó el
cotejo, la paridad y el cupo íntegro antes de abrir el
invitado oficial.

**26-11-2026 · PARTIAL autenticado.** Dos lanzamientos
terminaron por verificación TLS con prueba de cero despachos.
Tras ajustar el preflight estándar de Windows, el autor inició
sesión y consintió la copia externa. El catálogo ofreció
`gpt-6.1-sol` con `low` predeterminado. Codex aceptó un único
`turn/start`. Tres POST con aprobación individual por
SHA-256 terminaron con HTTP 200 y `response.completed` del
modelo solicitado. El Worker acreditó Bind/Lower.

El recibo carece del terminal del turno de Codex. Quedaron sin
acreditar Run, los cuatro casos con inferencia real, la
exportación y las operaciones de edición y recuperación.
Los cuatro casos LTI y los cinco CSV idénticos a P1-C siguen
acreditados en la prueba sintética. La sesión oficial se revocó,
se retiraron procesos, filtros y cuentas, y el invitado cerró
con inventario vacío. Astra Ultra confirmó el dictamen sobre los
recibos saneados. El cupo D1 queda en **0 de 1**. La fase se
cierra sin reintento, D2 ni promoción.

### P1 D1 · Consentimiento de sesión y diagnóstico del turno

Se conserva el dictamen autenticado histórico **PARTIAL**
con el cupo consumido. Los tres terminales de Responses
precedieron el cierre en unos 3,4 s. Falta evidencia para
atribuir el cierre del worker a una causa concreta. Los
recibos de la nueva composición distinguen el terminal
del proveedor, `turn/completed`, el estado de Qt, las
esperas, las denegaciones, los fallos de herramientas y
la limpieza.

El candidato `PyxCybSim-1.2.0-d1-ux-rc4` establece un
consentimiento de proyecto y sesión para el perfil
ordinario. La vista Codex Agent ofrece revisión por POST
como diagnóstico opcional. El relay autoriza
automáticamente los datos atribuibles al turno y
construye los bytes de salida desde las fuentes
admitidas. Las herramientas dinámicas exponen operaciones
acotadas, incluido el permiso específico para anexar una
nota cuando el autor autorizó sólo lectura. Workbench
conserva la custodia de credenciales y el Worker usa el
SID científico y una ruta sin proveedor.
El sondeo de Qt verifica la finalización del worker
después de recibir el resultado.
[Validación de la recuperación y del consentimiento](../validation/p1_private_authenticated_pilot.md#k-consentimiento-de-sesión-y-recuperación-diagnóstica-de-d1).

**26-11-2026 · PASS offline.** RC4 pasó IPv4 e IPv6 con
Codex 0.167.1 y Responses sintético. Cada invitado
acreditó cinco POST sin diálogo de protocolo, un
consentimiento inicial y finalización de Codex, Qt y
worker. IPv6 añadió una única autorización para el
anexo al README. Los cuatro casos LTI y las cinco
tablas por invitado coinciden con P1-C. Astra Ultra
confirmó el dictamen, la integridad del ZIP y el cierre
de ambos invitados.

#### Autorización propuesta para repetir D1 con UX RC4

Texto para aprobación expresa del autor. El cupo del
ensayo autenticado anterior sigue agotado.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Autorizo exclusivamente un nuevo turn/start autenticado D1 con
PyxCybSim-1.2.0-d1-ux-rc4. Usa el worktree existente de
codex/authenticated-product-integration y lee AGENTS.md,
.github/copilot-instructions.md, el ejecutor de fases, este roadmap
y doc/validation/p1_private_authenticated_pilot.md, sección K.

Verifica el ZIP congelado, fuente 4581913e2261149c0e0abd22e95acdcf852b92d2
y SHA-256 2719c1682a7e92493e095db38149d45dc7972e5a7a2aa25e4ff1af56172d933a.
Reutiliza Codex 0.167.1 y el entorno ordinario calificado. Prepara en
Windows Sandbox limpio una copia externa nueva de TwoCompDepot y su
experimento 01_lti_fixed_dose_datasets, con las mismas raíces y sin
historial. Conserva las fuentes maestras y comprueba las fronteras.

Usa Continue with ChatGPT con intervención del autor. Verifica cuenta,
plan y gpt-6.1-sol con el esfuerzo predeterminado del catálogo antes
de reservar. Detente si falta el modelo autorizado o una comprobación.
Obtén una autorización de proyecto expresa en Workbench. Deja
Review each POST desactivado para el ensayo de UX ordinaria y pide
una decisión concreta cuando la operación amplíe el alcance.

Prepara la instrucción exacta y registra su SHA-256 antes de reservar.
Pide inspeccionar las declaraciones y el módulo de la copia,
validar, ejecutar Bind/Lower y Run con el SID científico, verificar
los cuatro casos, anexar una nota al README si se permite y ejecutar
los checks fijos de Python y Git. Preserva la semántica científica.

Envía un único turn/start y sus continuaciones dentro del alcance.
Interrumpe ante contenido sin procedencia o caducidad de la autoridad.
Conserva recibos saneados por POST, terminales de Responses y Codex,
estado Qt, herramientas, paridad, diff, Review only o recuperación,
revocación y cierre. Solicita revisión independiente Astra Ultra.
Actualiza el roadmap y el informe D1 y ejecuta env_check.py, imports,
check_notes_lifecycle.py y git diff --check. Conserva commits locales.
Sin reintentos, segundo turno, D2, publicación ni promoción a main.
```

### P1 D1 · UX final, vigencia de la conexión y piloto autenticado

La autorización del autor une la entrega de UX y el piloto autenticado
en una fase. La puerta A exige calificación instalada y revisión
independiente. Su PASS habilita la puerta B para un único `turn/start`
nuevo, con inicio de sesión y consentimiento interactivos. El resultado
auténtico histórico conserva **PARTIAL** y su cupo agotado.

El candidato para esta fase es `PyxCybSim-1.2.0-d1-final-rc4`, fuente
`c06f91d669642620d785b9f1dcdb6504cfe41a43` y SHA-256
`009530b060c6ef42e101e3e7e56a75b6e0f0abc14fe37714848a26df15ebe81b`.
El consentimiento compacto conserva el alcance de proyecto y un panel
con su detalle. La revisión de README muestra la operación, el diff y
ambas revisiones. La duración predeterminada de cuatro horas mide
inactividad y admite pasos de media hora. El permiso de proyecto rige
durante una sesión compatible. La opción **Mantener conectado** guarda
el grant renovable bajo el usuario Windows y solicita otro consentimiento
de proyecto al reiniciar. El relay mantiene la inspección automática de
cada POST.

**26-11-2026 · Puerta A PASS offline.** RC4 final superó los ensayos
instalados IPv4 e IPv6, la recuperación de conexión persistente y el
ensayo del lanzador hasta la pantalla anterior a OAuth. Astra Ultra
(`gpt-6.2-astra`, esfuerzo `ultra`) confirmó el candidato y los
recibos saneados. Cada turno sintético completó cinco POST sin
diálogos de protocolo, el trabajo científico y el cierre de Qt y de
los workers.

**26-11-2026 · Puerta B PARTIAL.** Inicio oficial, derecho del plan,
consentimiento y un POST real acreditados. Responses completó ese envío
para `gpt-6.1-sol`, con `low` como esfuerzo seleccionado. La siguiente
petición recibió `scope_denied` del relay antes de salir. Codex
registró RPC `-32600` y Qt cerró con fallo del agente. El filtro de
exportación omitió el subcódigo de admisión de esa continuación.
En B quedaron sin acreditar el trabajo científico, las herramientas
y la edición. El controlador acreditó la integridad de la copia,
revocación y limpieza. La revisión final Astra Ultra confirmó
**PARTIAL** y cupo **0 de 1**.

[Candidato, comprobaciones y dictamen](../validation/p1_private_authenticated_pilot.md#l-ux-final-y-ciclo-de-conexión-de-d1).

### P1 D1 · Recuperación de alcance autenticado

La evidencia del RC4 autenticado sitúa `scope_denied` en la
admisión local de la continuación y conserva RPC `-32600`.
El subcódigo se omitió en el recibo histórico. El RC4 instalado
reprodujo la secuencia con Codex 0.167.1 y Responses sintético.
El fixture registró `siwc_d1_post_opaque_content` y cero
escrituras para la continuación.

`PyxCybSim-1.2.0-d1-scope-rc1`, fuente
`ddf8f8d2e6a980c34ba932a87b72a732ca39c331`, usa el ZIP
SHA-256 `508c07583a4f5ce59ce538bd9245a06f8132ed628b7d238eae5c5a649d6fedd8`.
La política coteja localmente el razonamiento cifrado por procedencia
y retira el sobre del cuerpo saliente. Proyecta el texto y la fase
observados, admite la representación equivalente de un resultado
local y bloquea lotes con identidades de llamada ambiguas. Conserva
la aprobación automática por proyecto y los límites de procedencia,
permisos, hilo, turno, cuenta, modelo, vigencia y revocación.

**26-11-2026 · Puerta A PASS offline.** IPv4 e IPv6 completaron
nueve POST sintéticos cada uno con cero diálogos de protocolo.
Se acreditaron los terminales de Responses y Codex, cierre de Qt
y workers, Bind/Lower, Run y paridad exacta de las cinco tablas
LTI de P1-C por invitado. Astra Ultra confirmó la puerta
instalada, los negativos y el ensayo del lanzador con
`no_dispatch` e inventario vacío.

El cupo de esta recuperación es independiente del histórico
agotado. Habilita un primer turno tras la puerta A. El segundo
queda condicionado a un fallo identificado, una corrección reproducible
y otro PASS offline con revisión independiente.

**26-11-2026 · Primer turno PARTIAL.** SIWC real, permiso del
plan, consentimiento de proyecto y un POST completado con
`gpt-6.1-sol` acreditados. La continuación quedó bloqueada
antes de salir con `siwc_d1_content_tool`. Codex devolvió
RPC `-32600` y el cierre de Qt dejó cero herramientas y cambios
ejecutados. Se acreditaron revocación y limpieza. El intento
consumió uno de los dos turnos de la recuperación.

Astra Ultra localizó la validación de la llamada y confirmó la
incompatibilidad reproducible de RC1 con los metadatos de
llamada directa de Responses. El recibo autenticado conserva
el subcódigo de llamada. El campo exacto que disparó la regla en
el turno queda indeterminado.

**26-11-2026 · Contingencia Scope RC2 PARTIAL.** El candidato
`PyxCybSim-1.2.0-d1-scope-rc2` superó IPv4, IPv6, paridad
LTI, ensayo del lanzador y revisión Astra Ultra. El segundo
turno real acreditó login, plan, consentimiento y un POST
completado. La continuación recibió `siwc_d1_content_tool_fields`
con origen `provider_item`. El recibo sitúa el rechazo en los
campos de la llamada del proveedor antes de evaluar su eco.
Se acreditaron el cierre del worker, revocación y limpieza.
Los dos turnos de la autorización original figuran consumidos.

El autor autorizó un único turno adicional. Su uso conserva
una corrección reproducible, calificación instalada, revisión
independiente y consentimiento para el mismo alcance.

**26-11-2026 · Scope RC3 PASS offline.** El candidato
`PyxCybSim-1.2.0-d1-scope-rc3` parte de
`f16c5c6199f307aa3205848dc1f7f987806d6f5f`.
Su ZIP tiene SHA-256
`b003a24eab13d2195619f4776bffacdcdf7f9dfe63f1eaa2e774a6a28ad39d00`.
RC2 reprodujo la rama de rechazo de `provider_item` con tres
formas de llamada del protocolo fijado. RC3 proyecta desde la
operación visible atribuida al SSE y descarta decoraciones
vacías y un sobre presente solo en el ítem del proveedor.
Un sobre en la continuación del actor sigue bloqueado. Las
pruebas instaladas acreditaron ocho POST por familia, seis
negativos antes de ejecutar herramientas, paridad LTI y
cierre. Astra Ultra confirmó las huellas y el ensayo del
lanzador sin despacho. La puerta deja intacto el turno adicional.

**26-11-2026 · Cierre autenticado PARTIAL.** El primer
lanzamiento de RC3 cerró antes de OAuth con `no_dispatch`.
La reapertura ordenada por el autor usó el mismo ZIP y completó
SIWC, permiso del plan, consentimiento y el primer POST para
`gpt-6.1-sol`. Workbench detectó una clave no admitida en la
llamada de herramienta del SSE (`provider_item`) y bloqueó su
ejecución y la continuación antes de transmitir. El recibo
preserva `siwc_d1_content_tool_fields` y RPC `-32600`.
Qt cerró con fallo del agente y cero cambios. La paridad de
los cuatro casos LTI corresponde a los ensayos offline.
Quedaron acreditados la revocación y el inventario vacío.
El turno adicional quedó `spent`. El cupo acumulado de
la recuperación es **0 de 3**. Astra Ultra verificó el dictamen
final sobre los recibos saneados.

[Diagnóstico, candidato y evidencias](../validation/p1_private_authenticated_pilot.md#m-recuperación-de-alcance-autenticado-d1).

### P1 D1 · Compatibilidad de protocolo y autorización del relay

Fase focal autorizada sobre `78a639a`, con una única fase por ejecución y
cero inferencia remota del producto. Abarca el protocolo Responses HTTP/SSE
de Codex 0.167.1, verificación de procedencia y permisos, diagnósticos, corpus
independiente, ensayos del app-server y calificación D1 sintética IPv4 e IPv6.
La evidencia anterior y el perfil ordinario P1-A conservan su alcance.
[Especificación de interfaces y fronteras](../architecture/codex_d1_responses_protocol.md).

El mandato del autor `P1 Protocol Compatibility and Relay Authorization
Recovery` es el prompt de ejecución de esta fase. Autoriza el refactor
acotado del relay, la sesión y la proyección de diagnóstico, fixtures y
pruebas, un candidato D1 nuevo y commits locales. Las fuentes declarativas
LTI, su módulo de trabajo, el Scientific Worker, el runtime oficial, los
recibos anteriores y las fronteras de Windows son referencias de solo lectura.
El cierre requiere evidencia por invitado, cotejo P1-C, revisión arquitectónica
y final independientes, y el dictamen del alcance offline alcanzado.

**27-11-2026 · PASS offline.** `PyxCybSim-1.2.0-d1-protocol-rc3`,
fuente `a8079ecbb1d4ed189cc7b2065636145514550884`, pasó los ensayos de
Codex 0.167.1 real y el ciclo completo D1 en invitados IPv4 e IPv6.
Cada turno principal completó seis POST con herramientas y terminales de
Responses, Codex y Qt. Las cinco tablas de los cuatro casos LTI
coincidieron con P1-C. La regresión final pasó 530 + 3 pruebas y el
dictamen independiente confirmó el candidato congelado y sus recibos.

El relay vincula la ejecución a un terminal verificado y el egreso a los
bytes construidos por el host. Una continuación que requiere
razonamiento cifrado permanece bloqueada bajo el consentimiento vigente.
El campo responsable en el intento histórico de Scope RC3 sigue
indeterminado. La fase cierra con presupuesto real **0** y requiere
confirmación del autor antes de cualquier fase posterior.
[Evidencia, huellas y revisión](../validation/p1_private_authenticated_pilot.md#n-compatibilidad-de-protocolo-y-autorización-d1).

### Prompt independiente · Un turno autenticado D1 tras autorización nueva

Este prompt queda como registro del alcance validado en Protocol RC3.
La propuesta posterior de este roadmap documenta el candidato con
continuidad cifrada y el consentimiento adicional.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Fase P1 D1 de confirmación autenticada. Usa este prompt solo con una
autorización nueva y explícita del autor para un turno. Conserva los tres
recibos históricos de recuperación consumidos. Lee AGENTS.md,
.github/copilot-instructions.md y
.github/prompts/action-execute-roadmap-phases.prompt.md. Lee esta sección
del roadmap, doc/architecture/codex_d1_responses_protocol.md y la sección N
de doc/validation/p1_private_authenticated_pilot.md. Usa el worktree local
codex/authenticated-product-integration y conserva los candidatos.

Fija PyxCybSim-1.2.0-d1-protocol-rc3, fuente
a8079ecbb1d4ed189cc7b2065636145514550884, ZIP SHA-256
bd0bcdfe0fa439e1043a1416c127294d3cb605a989075be68c9a9bc7ea73fa39.
Verifica inventario, identidad de los módulos, Codex oficial 0.167.1, esquema
v2, broker, cuenta estándar, revocación y perfil ordinario P1-A. Coteja
los dos recibos instalados y las cinco tablas de los cuatro casos con P1-C.
Si cambian bytes de producto, repite la calificación offline afectada.

Antes del despacho, acredita con las fuentes primarias vigentes que el
modelo gpt-6.1-sol con esfuerzo low puede continuar en el contrato
HTTP/SSE SIWC dentro del consentimiento aprobado. Verifica el tratamiento
del razonamiento cifrado stateless. El adaptador bloquea un sobre requerido
por una continuación. Si la evidencia de compatibilidad falta o requiere
ampliar el consentimiento, registra BLOCKED antes de OAuth y de reservar el
turno. La superación de la prueba sintética acredita solo su alcance offline.

Con las puertas anteriores acreditadas, prepara la copia externa canónica
de models/models_py/two_comp_depot.modelspec y
experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec.
Verifica procedencia, módulo generado de la copia, tarea medida, alcance
de herramientas, destino, modelo, esfuerzo, lease y presupuesto. Usa el
lanzador D1 y el SIWC oficial con consentimiento ordinario de sesión.
Dentro del único turno, ejecuta Bind/Lower, Run y las comprobaciones fijas
Python y Git. Realiza el anexo reversible del README con el consentimiento
del autor. Acredita los terminales de Responses, Codex y Qt, el cierre del
worker, la paridad de las cinco tablas, diff y Review only o Undo.

Ante una denegación, conserva los recibos saneados y el estado de consumo
del único turno. Cierra con revocación e inventario vacío. Registra la
clasificación, comandos, códigos, logs y huellas en el roadmap y el piloto.
El alcance de esta autorización futura es D1 y un turno. D2, promoción,
publicación y fases A2–A4 requieren sus propias autorizaciones.
```

## P1 — Continuidad cifrada de Responses en el mismo turno D1

**PASS offline**, 27-11-2026. Se conserva Protocol RC3 y su dictamen. El
candidato `PyxCybSim-1.2.0-d1-reasoning-rc1` usa la fuente `483c065`.
La comprobación instalada IPv4 e IPv6 completó seis POST con tres
sobres distintos distribuidos en dos respuestas y sus continuaciones.
Ambos invitados completaron siete operaciones, los terminales de
Responses, Codex y Qt, el cierre del worker y la paridad byte a byte de
las cinco tablas P1-C. El presupuesto de inferencia real sigue en cero.
[Contrato v2](../architecture/codex_d1_responses_protocol.md#continuidad-cifrada-autorizada) · [Calificación y dictamen](../validation/p1_private_authenticated_pilot.md#o-continuidad-cifrada-d1-con-consentimiento-separado)

### Propuesta para autorizar un único turno D1

La ejecución queda condicionada a una nueva aprobación explícita del autor.

```text
Autorizo un único turno autenticado D1 de confirmación con
PyxCybSim-1.2.0-d1-reasoning-rc1, fuente
483c06585da58ef60280050729bb32106ed53512, ZIP SHA-256
f3f4649e681bca5968aa75041e31ed19e5be1d9152f0ccdf779a4e640f8b552e,
Codex oficial 0.167.1 y el perfil ordinario P1-A. La autorización abarca
un solo turn/start para gpt-6.1-sol con esfuerzo low y las continuaciones
requeridas de ese mismo turno en https://api.openai.com/v1/responses.

Antes de OAuth, si hace falta, y de reservar el turno, coteja la fuente,
los inventarios y huellas del ZIP, del broker, de Codex y del esquema v2,
los dos recibos instalados, la paridad offline P1-C y el contrato SIWC
HTTP/SSE vigente. Usa únicamente SIWC oficial. Confirma
store:false, stream:true, catálogo functions en input.additional_tools,
ausencia de estado referenciado y la regla de continuidad stateless.
Verifica la copia externa canónica de models/models_py/two_comp_depot.modelspec y
experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec,
el módulo generado, la tarea medida y las identidades Windows. Acredita la cuenta y el plan
seleccionados, el lease, el modelo, el esfuerzo y un cupo D1 autorizado
antes del despacho. Si alguna puerta falla, registra BLOCKED sin reservar.

Autorizo las lecturas medidas del proyecto y sus resultados, Bind/Lower
y Run por el Scientific Worker aislado, las comprobaciones fijas de
Python y Git y un anexo reversible al README. Autoriza la retransmisión
al mismo origen OpenAI únicamente de ítems reasoning.encrypted_content
recibidos por TLS autenticado y sellados en un response.completed de
la misma cuenta, modelo, proyecto, hilo y turno. Activa explícitamente
el control separado de Workbench. Conserva el ID, el resumen, el orden
y los bytes opacos cotejados con el eco de Codex. La autorización excluye
descifrado, modificación, registro, ejecución, sobres de otro origen o
turno y contenido opaco de herramientas.

Conserva los diagnósticos saneados. Acredita la retransmisión, los
terminales de Responses, Codex y Qt, el cierre del worker, los cuatro
casos LTI y la paridad de las cinco tablas con P1-C, el diff y Review
only o Undo. Registra el resultado, el consumo y la limpieza. En
ausencia de un sobre cifrado que requiera continuidad, deja esa
confirmación como PARTIAL. Una denegación o PARTIAL cierra el intento
sin repetirlo. Revoca el consentimiento y el lease. El alcance es D1,
sin D2, promoción, publicación ni apertura de otras fases.
```

## P1 — Cierre de la confirmación autenticada de Reasoning RC1

**PARTIAL, 27-11-2026. Cupo nuevo 0 de 1.** El autor aceptó la
calificación offline y autorizó un turno separado. El candidato
`PyxCybSim-1.2.0-d1-reasoning-rc1`, fuente `483c065`, se ejecutó
sin cambios. El turno verificó el login SIWC, el catálogo de la cuenta,
`gpt-6.1-sol` con esfuerzo solicitado `low`, el consentimiento explícito
de razonamiento y el primer POST por TLS autenticado.

El relay denegó una `function_call` entrante con un campo desconocido
de forma `object` antes de observar el terminal de Responses. Codex y Qt
cerraron con `failed`. Quedaron sin acreditar el modelo servido, la
retransmisión cifrada real, las herramientas y la paridad científica
autenticada. Hubo un turno aceptado y un POST, sin reintento. La revocación
y el inventario final se verificaron. El [informe D1](../validation/p1_private_authenticated_pilot.md#p-confirmación-autenticada-de-reasoning-rc1)
documenta los recibos y la revisión independiente.

La corrección y la calificación offline del contrato de entrada de
`function_call` quedan como prerrequisito para plantear otra confirmación.
El alcance se detiene aquí. Cualquier fase nueva requiere autorización
explícita del autor.

## P1 — Recuperación final del protocolo D1 y puerta de ejecución

Fase autorizada desde `7e128a9`, con una sola fase y presupuesto real cero.
Contrastar `function_call` con Responses y Codex 0.167.1. Conservar el
diagnóstico saneado, la distinción entre terminal recibido y entregado
y el rechazo de extensiones sin equivalencia comprobada.

Aplicar la autoridad en las fronteras que pueden importar o ejecutar
Python de proyecto y al despacho de `turn/start`. Cubrir permiso,
revocación y llamadas concurrentes sin impedir edición o análisis
declarativo. Calificar un D1 nuevo con el constructor canónico,
Responses sintético, IPv4 e IPv6, paridad P1-C y revisión independiente.
**PASS offline, 27-11-2026. Consumo real 0.** La fuente
`5c183e01ef57a972a3fa7fc4143e545a7e207244` produjo el candidato
`PyxCybSim-1.2.0-d1-execution-rc1`, ZIP SHA-256
`6e54e5e699f77504bec6bcbce92d989c9c039549308bb21249e05fdd68d7f57d`.
La calificación IPv4 e IPv6 completó Codex y Qt con Responses
sintético, replay cifrado, siete operaciones por turno y cierre
del worker. Las cinco tablas LTI coincidieron byte a byte con P1-C.
Los controles de Run directo, despacho, revocación y pérdida del
broker cerraron de forma segura. La revisión independiente fue favorable.
[Informe D1 y recibos](../validation/p1_private_authenticated_pilot.md#q-recuperación-del-protocolo-y-puerta-de-ejecución-d1).

El contrato v3 admite únicamente el objeto auxiliar cuya equivalencia
confirma el runtime fijado y muestra terminal recibido, admitido y
enviado por separado. El campo del intento autenticado permanece
indeterminado. Reasoning RC1 y sus recibos se conservaron íntegros.
La fase se cierra en este punto.

### Propuesta para un único turno D1 con Execution RC1

**Pendiente de autorización independiente del autor.** La propuesta
comprende un único `turn/start` autenticado con `gpt-6.1-sol` y
esfuerzo `low`. El cupo nuevo se contabilizaría por separado de los
turnos históricos. El único paquete elegible sería el ZIP identificado
arriba, con Codex oficial 0.167.1.

1. Antes de iniciar SIWC, cotejar la fuente y las huellas del ZIP, el
   broker, Codex y el esquema v2, los dos recibos de D1 instalado y
   la paridad P1-C. Confirmar el contrato vigente HTTP/SSE con
   `store: false`, `stream: true` e historial en `input`, el
   catálogo y el ámbito de red y proceso. Preparar una copia externa
   nueva de `models/models_py/two_comp_depot.modelspec` y
   `experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`,
   con el módulo de esa copia y la misma tarea medida que la sección P.
2. Incluir en `d1-authority.json` protegido
   `"turn_requirements":{"effort":"low","replay_reasoning":true,"review_posts":false}`.
   El autor completaría SIWC y aceptaría el consentimiento de proyecto
   y la opción separada de continuidad cifrada, inicialmente
   desmarcada. La puerta común del producto cotejaría las elecciones,
   la tarea exacta, el hilo efímero, MXC, el modelo, el lease y el
   presupuesto antes de la única reserva. Una puerta fallida cerraría
   el intento antes de reservar.
3. El alcance de herramientas comprendería lectura y validación,
   Bind/Lower y Run aislados, Python y Git acotados, exportación LTI y
   anexo reversible a README. El permiso cifrado abarcaría únicamente
   ítems `reasoning.encrypted_content` completados, exactos, recibidos
   por TLS autenticado y correlacionados con el mismo origen oficial,
   cuenta, modelo, proyecto, hilo y turno. El permiso excluye sobres
   arbitrarios, descifrado, registro, contenido opaco de herramientas
   y ampliaciones de permisos.
4. Verificar el resultado atribuido al agente, cinco CSV, diff y
   recuperación. Cotejar el terminal de Responses en las tres
   observaciones, los terminales de Codex y Qt y el cierre del
   worker. Registrar retransmisión solo si ocurrió. Si se
   observara una nueva denegación o no hubiera evidencia de
   continuidad cifrada, cerrar con el resultado que corresponda.
   Una reserva con posible transmisión consumiría el único cupo.
   El alcance tiene cero reintentos y termina con revocación y
   limpieza en D1.

## P1 — Normalización semántica de llamadas D1

Fase offline única desde `a6fa7f0`. El contrato de entrada se acota al
tipo `ResponseItem::FunctionCall` de Codex 0.167.1 y a la autorización
D1 existente. Execution RC1 queda congelado. El relay proyectará los
campos tipados del proveedor antes de entregar SSE y cotejará
`added`, `done` y la salida terminal cuando estas formas estén
presentes. La política de autoridad y la continuidad cifrada conservan
su propia validación.

El incremento se limitó al adaptador, su corpus, pruebas, calificación
y documentación. El comparador con Codex oficial corroboró ocho
variantes en las ramas original y proyectada. La calificación instalada
IPv4 e IPv6 completó siete llamadas por turno, continuidad cifrada,
terminales de Responses, Codex y Qt y cierre del worker. Las cinco
tablas LTI coincidieron byte a byte con P1-C.
[Validación y recibos](../validation/p1_private_authenticated_pilot.md#r-normalización-semántica-de-function_call).

**PASS offline, 27-11-2026. Consumo de inferencia real cero.** La
revisión independiente cerró sin hallazgos materiales para el alcance
ensayado. La identidad del campo real de la sección P permanece
indeterminada. Execution RC1 y los candidatos anteriores se conservaron.
La fase termina aquí. El siguiente paso requiere aprobación del autor.

### Condiciones para autorizar un único D1 con Semantic RC1

Propuesta aprobada para la ejecución única documentada más abajo. Sus condiciones
aplican al candidato `PyxCybSim-1.2.0-d1-semantic-rc1`, fuente
`285b09a32688f64f0a9995c439508bf05c779a6e`, ZIP SHA-256
`4f5639e1f20413cf9e3ac37f98b6f3b967e17b9324814ae09af55f5fe0b84113`.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

P1 D1 — Confirmación autenticada de Semantic RC1

Tras una autorización nueva del autor, ejecuta exactamente un turn/start
en D1 con gpt-6.1-sol y esfuerzo low. Usa solo el ZIP congelado
PyxCybSim-1.2.0-d1-semantic-rc1 de la fuente
285b09a32688f64f0a9995c439508bf05c779a6e y SHA-256
4f5639e1f20413cf9e3ac37f98b6f3b967e17b9324814ae09af55f5fe0b84113.

Reutiliza el worktree codex/authenticated-product-integration. Lee
AGENTS.md, el ejecutor de fases y la sección R de
doc/validation/p1_private_authenticated_pilot.md. Mantén el candidato
en solo lectura. Antes de OAuth y del despacho, coteja el ZIP, los
manifiestos, el broker, Codex 0.167.1, el esquema v2, ambos invitados,
P1-C, el contrato v4 y SIWC HTTP/SSE con store:false y stream:true.
Prepara una copia externa nueva del par canónico TwoCompDepot y
01_lti_fixed_dose_datasets, su módulo generado y la tarea exacta
medida en la sección P. Comprueba las identidades estándar y aisladas,
los permisos efectivos y que el cupo nuevo esté separado de los
recibos históricos. Ante una puerta fallida, cierra sin reservar.

Solo el autor realizará SIWC y aceptará el consentimiento de proyecto.
Comprueba catálogo, plan, modelo y lease antes de reservar. En
d1-authority.json protegido fija effort=low, replay_reasoning=true y
review_posts=false bajo turn_requirements. Exige el opt-in separado de
razonamiento cifrado. Ese permiso cubre solo sobres exactos de la
misma cuenta, proveedor, modelo, proyecto, hilo y turno, recibidos
por TLS autenticado y sellados en una respuesta completada. Conserva
el hilo efímero y las puertas comunes de Run y turn/start.

El alcance de herramientas es lectura y validación, Bind/Lower y Run
aislados, verificaciones acotadas Python y Git, exportación y anexo
reversible a README con diff y Review only o Undo. Verifica las
continuaciones del mismo turno, la retransmisión si ocurre, los
terminales de Responses, Codex y Qt, el cierre de workers y la paridad
de los cinco CSV. Una reserva con posible transmisión consume el
único cupo. Cierra ante denegación o PARTIAL, conserva solo recibos
saneados y revoca y limpia. Cero reintentos. El alcance termina en D1
y comprende solo el informe, la validación y los commits locales.
```

## P1 D1 — Cierre de la confirmación autenticada de Semantic RC1

**PARTIAL autenticado, 27-11-2026. Cupo consumido 1/1.** El candidato
congelado `PyxCybSim-1.2.0-d1-semantic-rc1`, fuente
`285b09a32688f64f0a9995c439508bf05c779a6e`, conservó su SHA-256
`4f5639e1f20413cf9e3ac37f98b6f3b967e17b9324814ae09af55f5fe0b84113`
y su calificación offline. El único invitado Live usó IPv4 y
Codex 0.167.1.

Pasaron SIWC, plan, catálogo, consentimientos y verificación previa de
hilo efímero y esfuerzo `low`. Hubo un `turn/start` y un POST
autorizado por TLS al proveedor oficial, HTTP 200. El relay aplicó
`siwc_d1_content_tool_fields` a un campo desconocido de forma
`object` en una `function_call` entrante. No se observó, admitió ni
entregó un terminal Responses. Codex y Qt terminaron en `failed`.
Quedaron sin acreditar el modelo efectivo, las herramientas, la
continuidad cifrada, la ejecución y la paridad científica autenticadas.
Pasaron revocación, cierre del worker de Workbench y limpieza.
[Informe D1 y recibos](../validation/p1_private_authenticated_pilot.md#s-confirmación-autenticada-de-semantic-rc1)

La revisión independiente corroboró el diagnóstico y el consumo
del único turno. El clasificador de extensiones operativas agrupa
coincidencias de clave, propiedad anidada y discriminante de tipo.
El nombre y la semántica del campo quedan indeterminados. La
confirmación termina aquí con cero reintentos. Para plantear otro
piloto hace falta cerrar offline la distinción diagnóstica y la
compatibilidad demostrable, y obtener una autorización independiente.

## P1 D1 — Conformidad tipada de Responses y calificación offline

Fase única autorizada desde `f5c0501`, con presupuesto de inferencia
real cero. Semantic RC1 queda congelado con su confirmación PARTIAL
y su cupo agotado.

**PASS offline, 27-11-2026.** El contrato v5 separa el tipado y la
proyección de `function_call` de la autoridad de herramientas y
continuaciones. La fuente `c9b7800a587490b49af0749aa8d756c89216983e`
produjo el D1 `PyxCybSim-1.2.0-d1-conformance-rc1`, ZIP SHA-256
`551ade19343d5b779f27f19bc5edb4feee4141586ea1181df933ade626fcd556`.
Pasaron las regresiones, Qt nativa, el comparador con Codex oficial y
la calificación en Windows IPv4 e IPv6. Cada invitado completó seis
POST TLS sintéticos, siete llamadas y cuatro casos LTI. Los cinco
CSV coincidieron byte a byte con P1-C. La revisión independiente
corroboró la compatibilidad, las fronteras y la evidencia científica.
El campo real de Semantic RC1 sigue indeterminado. D1 autenticado
queda pendiente y esta fase se cierra con cero turnos reales.
[Validación y recibos](../validation/p1_private_authenticated_pilot.md#t-conformidad-tipada-de-responses-y-calificación-d1-offline)

### Prompt de ejecución de la fase

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo P1 D1 — Conformidad tipada de Responses y calificación
offline, en doc/design/codex_authenticated_product_integration_roadmap.md.
Aplica AGENTS.md, .github/copilot-instructions.md y
.github/prompts/action-execute-roadmap-phases.prompt.md. Lee el contrato
Responses, el informe D1 y el procedimiento de candidatos Windows.
Verifica el worktree codex/authenticated-product-integration, el cierre
f5c0501, om_env, los orígenes importados y Codex oficial 0.167.1.

Limita los cambios al decodificador y proyector de ítems, el SSE D1,
sus pruebas y corpus, la calificación, el overlay exacto y doc/.
Clasifica function_call mediante el tipado fijado. Valida los campos
operativos y proyecta el SSE antes de entregarlo tras el terminal
admitido. Conserva la autoridad de herramientas, el historial y la
procedencia de razonamiento cifrado. La frontera científica y el
aislamiento Windows de Execution RC1 permanecen como referencias de
solo lectura. Conserva todos los candidatos y recibos históricos.

Contrasta las cargas originales y proyectadas con el app-server
oficial y Responses sintético. Construye un candidato D1 con el
constructor canónico y califícalo en invitados Windows independientes
IPv4 e IPv6, incluidos los controles de autoridad, limpieza y paridad
de cinco CSV con P1-C. Usa env_check.py, run_tests.py, las pruebas Qt
nativas, check_notes_lifecycle.py, los controles de consistencia del
repositorio y git diff --check. Registra versiones, huellas, comandos,
salidas, cobertura y revisión técnica y científica independiente.

Actualiza el contrato, el informe D1 y este roadmap. Registra la
decisión multibackend como ADR, con MB-1 dependiente del PASS autenticado
de D1 y de otra autorización. Difiriere MB-1, MB-2 y MB-3. Solo con
PASS offline, documenta la propuesta para un único turno autenticado.
Conserva la rama local y cierra la fase sin inferencia real, D2,
A2–A4 ni publicación. El autor debe autorizar cualquier fase siguiente.
```

### Decisión de arquitectura posterior a D1

Codex es el backend principal inicial y el agente sigue siendo
opcional. La [ADR de backends agénticos](../decisions/adr_agent_backends.md)
registra MB-1 para la interfaz común, MB-2 para OpenCode offline con
versión fijada y MB-3 para distribución, selección y autenticación.
Los tres incrementos están planificados. MB-1 requiere el PASS
autenticado de Codex D1 y otra autorización del autor. MB-2 depende
de MB-1 y MB-3 de MB-2, cada uno con su propia autorización y
criterios de aceptación.

### Propuesta para un único turno D1 con Conformance RC1

**Autorización utilizada, 27-11-2026.** La propuesta fijó el ZIP
anterior, Codex 0.167.1, `gpt-6.1-sol` y esfuerzo `low`. El prompt
queda como referencia del alcance de la ejecución cerrada.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo P1 D1 — Confirmación autenticada de Conformance RC1,
tras obtener la autorización nueva del autor para un único turn/start
y cero reintentos. Reutiliza el worktree codex/authenticated-product-integration.
Lee AGENTS.md, .github/copilot-instructions.md,
.github/prompts/action-execute-roadmap-phases.prompt.md, la propuesta de
este roadmap y las secciones S y T de
doc/validation/p1_private_authenticated_pilot.md. El alcance editable
de cierre es el informe D1 y el roadmap. Los recibos históricos,
el candidato y las fuentes científicas son referencias de solo lectura.

Usa exclusivamente PyxCybSim-1.2.0-d1-conformance-rc1, fuente
c9b7800a587490b49af0749aa8d756c89216983e, ZIP SHA-256
551ade19343d5b779f27f19bc5edb4feee4141586ea1181df933ade626fcd556.
Reconcilia el inventario, las huellas del ZIP, broker, runtime y esquema
v2 de la sección T, ambas calificaciones sintéticas y la paridad P1-C.
Prepara un controlador nuevo en notes/agent-runs con el arnés histórico
de la sección S como referencia de solo lectura. Mide las entradas,
actualiza sus pins exclusivamente para el candidato y contrato v5,
y prueba su admisión en modo Rehearsal sin credencial ni despacho.

Usa una copia externa nueva de models/models_py/two_comp_depot.modelspec y
experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec
con el módulo generado asociado a la copia. Reusa la tarea medida
de la sección S, live-task.txt con SHA-256
01ee2947e8d30ee9e0ea7e077e4655d8cb16fd5d4ac48e3d1e58e7ec8b8d1ec2.
Comprueba Git limpio, identidades, MXC, DACL, broker, red y autoridad
previa al OAuth y al despacho. Cualquier precondición fallida cierra
sin reservar. Separa el nuevo cupo de los recibos históricos.

Solo el autor completa SIWC y acepta el consentimiento de ese proyecto
y la edición acotada de README. El consentimiento de continuidad
cifrada es independiente e inicialmente desmarcado. En el manifiesto
protegido d1-authority.json fija turn_requirements con effort=low,
replay_reasoning=true y review_posts=false. Verifica catálogo y plan
de la cuenta, modelo gpt-6.1-sol, lease, hilo efímero y tarea medida
antes de armar el único despacho. Usa HTTP/SSE con store=false,
stream=true e historial atestiguado del mismo turno.

Exige evidencia de TLS, modelo efectivo, terminal Responses observado,
admitido y escrito, terminales Codex y Qt, continuaciones y replay
cifrado exacto cuando sea emitido. Acredita las tres lecturas, Bind/Lower
y Run aislados, cierre de workers, cuatro casos LTI y cinco CSV byte a
byte frente a P1-C, Python y Git fijos y un anexo autorizado a README
con diff y Review only o Undo según atribución. Registra PASS, PARTIAL
o BLOCKED según la evidencia y conserva solo recibos saneados. Una
reserva con posible transmisión consume el cupo. Ante denegación,
cierra el intento, revoca y limpia sin reintentar.

Ejecuta env_check.py, las comprobaciones de origen, el auditor de recibos
y paridad P1-C, check_notes_lifecycle.py y git diff --check. Cierra solo
con commits locales. La autorización termina en D1. MB-1, MB-2, MB-3,
D2, A2–A4 y la publicación quedan fuera de esta fase.
```

## P1 D1 — Cierre de la confirmación autenticada de Conformance RC1

**PARTIAL autenticado, 27-11-2026. Cupo consumido 1/1.** Rehearsal cerró
sin reserva ni despacho. El único invitado Live verificó SIWC,
catálogo, plan, lease, los consentimientos del autor y el despacho
de `gpt-6.1-sol` con esfuerzo solicitado `low`. El único POST se
escribió por TLS verificado y obtuvo HTTP 200.

El relay v5 detuvo la respuesta por
`siwc_d1_content_tool_private_metadata` en una `function_call` entrante.
El objeto `internal_chat_message_metadata_passthrough` incluyó al
menos una opción que el tipo fijado reconoce con un valor no nulo.
La opción exacta y su valor permanecen indeterminados. Responses
quedó sin terminal observado, admitido ni entregado. Codex y Qt
cerraron en `failed`. Las herramientas, la ejecución científica y la
continuidad cifrada quedaron sin ejercicio autenticado. Revocación y
limpieza verificadas. [Informe y recibos](../validation/p1_private_authenticated_pilot.md#u-confirmación-autenticada-de-conformance-rc1)

La fase termina con cero reintentos. Conformance RC1 conserva su PASS
offline y su ZIP congelado. Una nueva fase requeriría autorización del
autor. El diagnóstico offline de las opciones de atribución reconocidas
es el punto de partida para una eventual recuperación. MB-1 sigue
condicionado al PASS autenticado y a una autorización posterior.

## P1 D1 — Política del relay y metadatos internos de Responses

Fase offline autorizada desde `fbee8f1`, con una sola fase y cero
inferencia real. El PARTIAL de Conformance RC1 identifica atribución
poblada en una llamada del proveedor. La decisión del autor es
canonicalizar esa atribución según el contrato de Codex 0.167.1 y
verificar la operación y su autoridad por las puertas de D1.

Editar la frontera Responses, sus pruebas y corpus, el overlay
exacto y la documentación. Usar el arnés de invitados y los recibos
históricos como referencias de solo lectura. Contrastar las cargas
originales y proyectadas con el binario oficial por TLS sintético.
Calificar un sucesor D1 en Windows IPv4 e IPv6 con regresión
canónica, Qt nativa, paridad P1-C y revisión independiente.
Conservar el Scientific Worker, MXC, WFP, el consentimiento separado
de continuidad cifrada y los candidatos y recibos previos.

Registrar el dictamen y, si pasa offline, preparar una nueva
propuesta de confirmación sometida a otra autorización. El alcance
se detiene en D1, sin OAuth, D2, MB-1 a MB-3, A2–A4 ni publicación.

**PASS offline, 27-11-2026. D1 autenticado pendiente.** Metadata RC1
completó la comparación con Codex 0.167.1 y el recorrido instalado
por TLS sintético en dos invitados Windows independientes. En ambos
se acreditaron siete llamadas, seis POST, cierre de los workers y
paridad P1-C. Los controles de autorización y limpieza pasaron.
La revisión independiente emitió PASS offline. Se preservaron las
fuentes científicas, candidatos y recibos anteriores. El presupuesto
real de esta fase quedó en cero.
[Calificación y recibos](../validation/p1_private_authenticated_pilot.md#v-política-de-metadatos-internos-y-metadata-rc1-offline)

### Propuesta para un único turno D1 con Metadata RC1

La puerta exige PASS offline documentado y autorización posterior
independiente del autor. El intento autenticado de Conformance RC1
permanece PARTIAL y consumido. El presupuesto para esta fase offline
es cero. La propuesta sirve para una ejecución posterior.

- **Candidato y admisión.** Usar `PyxCybSim-1.2.0-d1-metadata-rc1`,
  fuente `45e25315363aacbe8c3e6d1b5be9019eb71f8b2b` y ZIP SHA-256
  `eddd1ac3676ca24e22a796e1682872542525f9a597aea83767ee9bb34d77093d`.
  Verificar el inventario, Codex oficial 0.167.1, esquema v2, broker,
  huellas, ambos recibos offline y paridad P1-C de la sección V.
  Copiar el arnés de la sección U a una campaña nueva, con pins v6.
  Exigir Rehearsal sin credenciales ni red, con cero reservas,
  turnos y POST, antes de habilitar Live.
- **Proyecto y tarea.** Usar una copia externa nueva de
  `models/models_py/two_comp_depot.modelspec` y
  `experiments/tutorial/specchap/01_lti_fixed_dose_datasets.experimentspec`,
  con módulo asociado y Git limpio. Usar `live-task.txt` ya medido,
  SHA-256
  `01ee2947e8d30ee9e0ea7e077e4655d8cb16fd5d4ac48e3d1e58e7ec8b8d1ec2`,
  para lecturas, validación, Bind/Lower, Run, Python, Git, exportación
  y un anexo acotado a README.
- **Autoridad y cupo.** El autor realiza SIWC y acepta proyecto,
  anexo y el control separado de continuidad cifrada, inicialmente
  desmarcado. Medir cuenta, catálogo y plan, modelo `gpt-6.1-sol`,
  esfuerzo `low`, SID, DACL, broker, MXC, WFP, lease e hilo efímero.
  Usar `d1-authority.json` protegido con consentimiento de replay
  verificable y `review_posts=false`. Conservar autorización automática
  del relay. Abrir un testigo de host para un único `turn/start` y sus
  continuaciones. Cualquier puerta previa fallida cierra sin reserva.
  Una reserva con posible transmisión consume el cupo. Cero reintentos.
- **Evidencia y cierre.** Acreditar cuenta, modelo efectivo, TLS,
  terminales Responses observado, admitido y entregado, Codex y Qt.
  Registrar categorías saneadas de atribución y operación. Conservar
  la continuidad legítima de `reasoning.encrypted_content` completado
  y correlacionado dentro del turno, byte a byte si lo emite el
  proveedor. Exigir cierre del Scientific Worker, cuatro casos LTI,
  cinco CSV idénticos a P1-C, Python y Git, diff y Review only o Undo
  según atribución. Conservar recibos saneados, revocar y verificar
  limpieza en cualquier resultado. Cerrar localmente y devolver
  PASS, PARTIAL o BLOCKED al autor para su decisión.

## P1 D1 — Cierre de la confirmación autenticada de Metadata RC1

**PARTIAL autenticado, 27-11-2026. Cupo consumido 1/1.** Rehearsal
cerró con cero reservas, turnos y POST. El único Live acreditó SIWC,
consentimientos separados, `gpt-6.1-sol` y esfuerzo solicitado `low`.
Siete de ocho POST por TLS completaron los terminales y acreditaron
siete llamadas con atribución canonicalizada por v6. Las operaciones
incluyeron Bind/Lower y Run aislados, cuatro casos LTI, cinco CSV
idénticos a P1-C, Python, Git y un anexo a README con diff y
Review only.

El octavo POST obtuvo HTTP 200 y se bloqueó por
`siwc_d1_content_unknown_fields` en un `message` del proveedor.
La clave y su posición en el mensaje siguen indeterminadas.
Responses quedó sin terminal observado, admitido ni entregado en
ese POST. Codex y Qt cerraron en `failed`. El replay real quedó
sin ejercicio verificable. Pasaron revocación y limpieza final.
[Dictamen, comandos y recibos](../validation/p1_private_authenticated_pilot.md#w-confirmación-autenticada-de-metadata-rc1)

Metadata RC1 conserva su calificación offline, fuente y ZIP
congelados. La fase termina sin reintentos. Una eventual revisión
offline del tipado de `ResponseItem::Message` y de sus bloques
`output_text` queda a decisión del autor. D1 autenticado sigue
sin PASS y MB-1 conserva esa dependencia.

## P1 D1 — Conformidad integral de ResponseItem y mensajes finales

Fase de recuperación offline autorizada desde `fae5247`, con una
sola fase y presupuesto real cero. La evidencia de la sección W
confirma siete operaciones auténticas y un bloqueo de forma en
`message`. La clave y su ubicación efectiva permanecen indeterminadas.

El alcance editable comprende decodificación, SSE, historial, recibos
saneados, pruebas, overlay exacto y documentación. El contrato v7
aplica una proyección basada en los tipos Rust de Codex 0.167.1 a
mensajes, bloques, razonamiento y herramientas admitidas. Sella por
separado la autorización de las operaciones y la de continuidad.
Preserva las fuentes y fronteras científicas, Windows y los
artefactos históricos de Metadata RC1.

La puerta offline exige comparación con el app-server oficial, un
sucesor congelado y dos invitados Windows independientes. Cada invitado
debe completar las siete operaciones y el octavo POST con texto final,
deltas y terminales Responses, Codex y Qt. Calificar replay sintético,
controles adversarios, cuatro casos LTI, cinco CSV P1-C, revisión y
limpieza. Un PASS offline admite documentar una propuesta posterior,
sujeta a autorización independiente. Esta fase cierra en D1.

**PASS offline, 27-11-2026.** Items RC1 completó ocho POST por TLS
sintético en IPv4 e IPv6, incluida la entrega del mensaje final a
Qt. Pasaron los siete efectos autorizados, el replay sintético,
cuatro casos LTI, cinco CSV idénticos a P1-C y la limpieza.
Se preservaron Metadata RC1 y sus recibos históricos.
[Calificación, recibos y revisión](../validation/p1_private_authenticated_pilot.md#x-conformidad-integral-de-responseitem-y-calificación-de-items-rc1)

### Propuesta para un único turno D1 con Items RC1

La ejecución queda condicionada al PASS offline de Items RC1 y a
una autorización nueva del autor. Metadata RC1 conserva su intento
PARTIAL y consumido. Esta propuesta cubre una sola fase en modo
`stop_after_each_phase`, con un único `turn/start`, sus
continuaciones y cero reintentos.

- **Admisión.** Usar exclusivamente `PyxCybSim-1.2.0-d1-items-rc1`,
  fuente `6ed711073bc94274c05c607749f5d0d59448c0d3`, ZIP SHA-256
  `4458f247696c7c23b0e9be2365a016d9b199ca2f9bc419422a25e51dbaa435ff`,
  contrato v7 y Codex 0.167.1. Revalidar huellas, inventario,
  esquema v2, broker, cambios acotados y ambos recibos offline
  con paridad P1-C. Reusar una copia nueva del arnés de la
  sección W, fijar los pins v7 y separar el nuevo cupo de todos los
  recibos históricos. Exigir Rehearsal con insumos idénticos, red
  desactivada, cero credenciales, reservas, turnos y POST.
- **Proyecto.** Preparar la copia externa nueva de TwoCompDepot/LTI
  con módulo asociado y Git limpio. Usar la tarea medida
  `live-task.txt`, SHA-256
  `01ee2947e8d30ee9e0ea7e077e4655d8cb16fd5d4ac48e3d1e58e7ec8b8d1ec2`.
  Autorizar las tres lecturas, Bind/Lower, Run, Python, Git,
  exportación y un único anexo acotado a README.
- **Puerta del autor.** El autor realiza SIWC y acepta proyecto,
  anexo y continuidad cifrada por separado, con el control
  de replay inicialmente desmarcado. Verificar plan, catálogo,
  lease, MXC, broker, SID/DACL y modelo `gpt-6.1-sol` con esfuerzo
  `low`. Mantener hilo efímero, `review_posts=false` y aprobación
  automática del relay. Cualquier precondición fallida cierra
  antes de reservar. Una reserva con posible transmisión consume
  el único cupo.
- **Evidencia.** Acreditar TLS, modelo efectivo, todas las
  continuaciones, mensaje final completo y terminales de Responses,
  Codex y Qt. Reproducir cuatro casos LTI y cinco CSV iguales byte
  a byte a P1-C. Verificar cierre de Scientific Worker, Python,
  Git y README con diff y Review only o Undo. Registrar por separado
  el replay de sobres auténticos del mismo turno si el proveedor los
  emite. Cerrar con recibos saneados, revocación, inventario vacío,
  revisión independiente y commits locales del informe y roadmap.
  Devolver el dictamen al autor para la siguiente decisión.

## P1 D1 — Cierre de la confirmación autenticada de Items RC1

**PARTIAL autenticado, 27-11-2026. Cupo consumido 1/1.** Después
de Rehearsal con cero reservas, turnos y POST, el único Live
acreditó SIWC, los consentimientos separados, `gpt-6.1-sol` y
esfuerzo solicitado `low`. Se completaron ocho POST por TLS
verificado y sus terminales Responses. El octavo entregó al
app-server el mensaje de fase `final_answer` bajo v7. Pasaron
las siete operaciones, Bind/Lower y Run aislados, cuatro casos
LTI, cinco CSV idénticos a P1-C, Python, Git y la revisión del
único anexo de README.

El cliente registró `stdio_incoming_overflow` en `turn_events`
al terminar el octavo POST. No quedó acreditado el terminal
de Codex ni el texto completo visible en Qt. Qt registró
`agent_failed`. Los sellados no incluyeron sobres cifrados.
Pasaron revocación, cierre de workers e inventario vacío.
[Dictamen, comandos y recibos](../validation/p1_private_authenticated_pilot.md#y-confirmación-autenticada-de-items-rc1)

El ZIP de Items RC1 y su PASS offline se conservan. La fase
termina sin reintentos. La posible siguiente fase queda a
decisión del autor y se limitaría a reproducir y calificar
offline la presión de entrada JSONL al entregar una respuesta
larga, conservando correlación, límites y cancelación. D1
autenticado sigue sin PASS y MB-1 conserva esa dependencia.

## P1 D1 — Recuperación del transporte JSONL y cierre de turno

La fase offline autorizada parte del cierre de Items RC1 `069ed68`.
El [contrato de transporte](../architecture/codex_jsonl_transport.md)
define contrapresión, límites por entradas y bytes, correlación, ACK de
cancelación y entrega íntegra a Workbench. Responses v7 y la autoridad de
las operaciones D1 se preservan. La aceptación exige repetir el recorrido
instalado de ocho POST en dos invitados Windows independientes, con
presión de eventos en el octavo, terminales acreditados de Responses y
Codex, estado `completed` de Qt y cotejo del texto final y de la paridad
científica P1-C. El presupuesto de OAuth e inferencia para la fase es cero.

**PASS offline, 27-11-2026.** Candidato
`PyxCybSim-1.2.0-d1-jsonl-rc2`, fuente
`be712a525061a19a65a1c3db42d255d4ac90b938`, ZIP SHA-256
`c5276317fb385a19e3371eab42791f9ab7bbba46f93ac071b8bb0f740c1112b3`.
Los dos invitados Windows independientes IPv4 e IPv6 completaron
ocho POST por TLS sintético, siete operaciones, terminales de Responses,
Codex y Qt, cierre de los workers y paridad P1-C de los cinco CSV.
El último mensaje atravesó 960 deltas SSE y se mostró íntegro una vez
en Qt. El límite de 64 entradas se mantuvo. El dictamen autenticado de
Items RC1 sigue siendo PARTIAL, con su cupo consumido.
[Informe, límites, comandos y recibos](../validation/p1_private_authenticated_pilot.md#z-recuperación-offline-del-transporte-jsonl-de-codex)

### Propuesta de confirmación autenticada para JSONL RC2

La ejecución exige autorización independiente del autor. La propuesta
cubre una fase en modo `stop_after_each_phase`, con un único
`turn/start` nuevo, las continuaciones del mismo turno y cero reintentos.

- **Admisión.** Usar el ZIP, fuente y SHA-256 indicados arriba, junto
  con Codex oficial 0.167.1, esquema v2, contrato Responses v7 e
  invariantes de transporte. Cotejar manifiestos, runtime, broker,
  identidades Windows, evidencias IPv4/IPv6 y paridad P1-C. Exigir
  Rehearsal previo con los mismos insumos, red externa desactivada y
  cero credenciales, reservas, turnos y POST. Cualquier fallo previo
  cierra la fase antes de reservar.
- **Proyecto y ajustes.** Preparar una copia externa nueva del par
  TwoCompDepot/LTI y usar `live-task.txt`, SHA-256
  `01ee2947e8d30ee9e0ea7e077e4655d8cb16fd5d4ac48e3d1e58e7ec8b8d1ec2`.
  Autorizar las tres lecturas, Bind/Lower, Run, Python, Git, exportación y
  un único anexo de README. Mantener `gpt-6.1-sol`, esfuerzo `low`,
  hilo efímero, `review_posts=false`, autorización automática del relay
  y alcance medido.
- **Consentimientos.** El autor realiza SIWC y aprueba proyecto,
  edición y continuidad cifrada por separado. El control de
  retransmisión empieza desmarcado y se limita a sobres completados,
  auténticos y correlacionados dentro del turno con consentimiento
  expreso. Una reserva con posible transmisión consume el cupo.
- **Evidencia y cierre.** Acreditar modelo, TLS, continuaciones, las
  tres capas terminales y el texto final visible por cotejo local
  saneado. Registrar los contadores JSONL, la entrega y el replay
  auténtico si el proveedor lo emite. Exigir ambas operaciones aisladas
  y su cierre, cuatro casos LTI, cinco CSV idénticos a P1-C,
  comprobaciones Python y Git, README, diff y Review only o Undo según
  atribución. Cerrar con recibos, revocación, inventario vacío, revisión
  independiente y commits locales. Presentar el dictamen al autor.

### Rehearsal de JSONL RC2 cerrado

**PASS de admisión, 27-11-2026.** El recibo `d1-rehearsal-v4-5e732295`
acredita `no_dispatch`, con cero OAuth, reservas, turnos y POST.
La integridad del D1 portátil y los recibos offline IPv4/IPv6 se
verificaron. Los controles complementarios acreditaron retención
antes de autorizar y cancelación a los 97 s bajo presión. La
[validación AA](../validation/p1_private_authenticated_pilot.md#aa-rehearsal-de-confirmación-de-jsonl-rc2)
separa los tres niveles de evidencia. La
[ADR multibackend](../decisions/adr_agent_backends.md) ya registra MB-1,
MB-2 y MB-3 con sus dependencias y autorizaciones pendientes.

#### Puerta Live pendiente de autorización expresa

La fase siguiente queda preparada con la propuesta anterior. Solo una
autorización expresa habilita `run-live-guest.ps1 -Mode Live` del
arnés `notes/agent-runs/2026-11-27/p1-d1-jsonl-rc2-confirmation`,
SHA-256 del runner
`bd5fa284a30dd5041c33695bb8059f4a965239b7b756e3b24870f2fb8d8afb85`.
El runner exige la identidad del candidato, el recibo cerrado de
Rehearsal con insumos idénticos y ausencia de otra intención Live de
esta campaña. Usar el modo `stop_after_each_phase`, máximo una fase,
el modelo `gpt-6.1-sol` y esfuerzo `low`. El cupo propuesto es un
`turn/start` con continuaciones correlacionadas del mismo turno y
cero reintentos. La preparación actual mantiene ese cupo sin autorizar.

Detenerse antes de reservar si cambian el insumo, el protocolo, el
modelo, el aislamiento, el lease o el consentimiento. El autor realiza
SIWC personalmente y acepta por separado proyecto, edición de README
y continuidad cifrada, con el último control inicialmente desmarcado.
Después de una posible transmisión, el cupo queda consumido ante
cualquier resultado. Detener el turno ante denegación, pérdida de
autoridad, terminal incoherente, vencimiento del transporte o
cancelación. Cancelar el trabajo activo, revocar los consentimientos,
cerrar sesión y retirar el perfil efímero del navegador, cerrar Jobs y
workers, retirar broker, WFP y cuentas y confirmar inventario vacío.
Conservar solo los recibos saneados previstos.

- **PASS.** Autoridad verificada, recorrido autenticado completo,
  terminales congruentes en Responses, JSONL y Qt, texto final exacto,
  paridad de los cinco CSV, cambios dentro del ámbito y limpieza
  verificada. Si se ofrecen sobres auténticos que requieren
  continuación, acreditar su retransmisión correlacionada. Si el
  proveedor no los emite, registrar ese control como no ejercitado.
- **PARTIAL.** Cupo consumido, evidencia útil y limpieza acreditada,
  con al menos una condición de PASS pendiente.
- **FAILED.** Admisión fallida con cero despacho, ejecución sin
  resultado útil, presupuesto indeterminado o limpieza sin acreditar.
  Una reserva con posible transmisión conserva el cupo consumido.

### Admisión Live detenida el 28-11-2026

**FAILED de admisión, sin lanzamiento y con cupo consumido 0/1.**
Tras la autorización del autor se cotejó nuevamente el Rehearsal
cerrado. El arnés ensayado omite `app-server-jsonl-flow`, requerido por
el auditor de Live. También recorta el final del texto en el cotejo
Qt. Se detuvo antes de abrir SIWC o Windows Sandbox. El
[informe AB](../validation/p1_private_authenticated_pilot.md#ab-admisión-live-de-jsonl-rc2-detenida-antes-del-lanzamiento)
conserva el diagnóstico y los recibos.

La próxima fase que puede autorizarse es preparar la evidencia de
Live con el mismo JSONL RC2, en modo `stop_after_each_phase`, máximo
una fase y presupuesto OAuth e inferencia cero. Leer el informe AB,
la validación AA, el contrato Responses v7 y el contrato de transporte
JSONL. Usar una copia separada del arnés. Proyectar solo los contadores
JSONL tipados necesarios, detectar pérdidas de terminal y cotejar
el texto completo, incluidos espacios y saltos finales, sin conservar
su contenido. Validar recolector y auditor juntos con datos sintéticos,
incluidos recuento erróneo, terminal ausente y texto truncado. Ejecutar
un único Rehearsal canónico con los insumos corregidos y acreditar
`no_dispatch` e inventario vacío. Mantener congelado el candidato y
detenerse antes de Live para presentar el dictamen al autor.

### Arnés corregido y Rehearsal cerrado el 28-11-2026

**PASS de admisión sin despacho.** El Rehearsal
`d1-rehearsal-v4-4f460883` confirmó los insumos corregidos y el
inventario vacío. Los controles sintéticos cubrieron la exportación de
contadores JSONL y la comparación exacta del texto Qt. El
[informe AC](../validation/p1_private_authenticated_pilot.md#ac-rehearsal-con-el-arnés-de-evidencia-jsonl-corregido)
registra comandos, resultados y huellas. El candidato JSONL RC2
y su fuente `be712a5` conservan la identidad congelada.

La siguiente fase, cuando el autor la autorice expresamente, es la
confirmación D1 de un único `turn/start` y cero reintentos, en modo
`stop_after_each_phase` y máximo una fase. Aplicar la propuesta de
confirmación para JSONL RC2, sus consentimientos y criterios de cierre.
Usar el runner `run-live-guest.ps1 -Mode Live` de
`notes/agent-runs/2026-11-28/p1-d1-jsonl-rc2-receipt-confirmation`
con el Rehearsal de esa misma carpeta y los mismos insumos.
Verificar la huella del auditor y del recolector en el informe AC
antes del lanzamiento. Mantener Codex 0.167.1, `gpt-6.1-sol`, `low`,
el D1 portátil y el presupuesto diferenciado. La fase offline terminó
con cero OAuth e inferencia real.

### Confirmación autenticada de JSONL RC2 cerrada

**PASS autenticado, 28-11-2026. Cupo consumido 1/1.** El único Live
autorizado de `d1-live-v4-dc9ba818` acreditó `gpt-6.1-sol`, esfuerzo
solicitado `low`, ocho POST TLS, siete operaciones, terminales
Responses/Codex/Qt, coincidencia exacta del texto, cuatro casos LTI y
cinco CSV idénticos a P1-C. Se verificaron ambos cierres de Scientific
Worker, Python, Git, README con diff y `Review only`, revocación e
inventario vacío. La continuidad cifrada fue consentida y quedó como
`not_exercised` porque el proveedor no emitió sobres. Consultar el
[dictamen y los recibos AD](../validation/p1_private_authenticated_pilot.md#ad-confirmación-autenticada-de-jsonl-rc2).

La ejecución se detuvo tras D1. La condición de PASS autenticado de la
ADR multibackend queda acreditada. MB-1 requiere una autorización
posterior y MB-2 y MB-3 mantienen sus dependencias. D2, A2–A4,
publicación y promoción siguen fuera de esta ejecución.

## P1 D1 — DONE · AUTHOR APPROVED

**Cierre efectivo el 28-11-2026 (Europe/Madrid).** El autor acepta el
PASS autenticado de la baseline funcional D1
`PyxCybSim-1.2.0-d1-jsonl-rc2`, fuente
`be712a525061a19a65a1c3db42d255d4ac90b938`, ZIP SHA-256
`c5276317fb385a19e3371eab42791f9ab7bbba46f93ac071b8bb0f740c1112b3`.
Se distinguen el ZIP congelado, el commit fuente, el cierre de la
ejecución `1cfa0c6` y la aceptación formal de esta sección.
[Identidad, matriz de evidencia y recibos](../validation/p1_private_authenticated_pilot.md#ae-cierre-formal-de-p1-d1)

El ámbito aceptado es Workbench con Codex app-server 0.167.1,
Responses v7, `gpt-6.1-sol` y esfuerzo solicitado `low` en el
proyecto TwoCompDepot/LTI autorizado. Se acreditaron ocho POST de un
turno, siete operaciones, terminales Responses/Codex/Qt, texto final
exacto, cuatro casos IV/DEPOT a 30/100 mg, cinco CSV idénticos a P1-C,
README con diff y `Review only`, cierre de workers, revocación y
limpieza. El cupo consumido queda en 1/1. La revisión independiente
confirmó los recibos del alcance observado. La retransmisión cifrada
Live quedó sin ejercicio con el consentimiento separado acreditado.
[Live AD](../validation/p1_private_authenticated_pilot.md#ad-confirmación-autenticada-de-jsonl-rc2)

### Cadena de candidatos y decisiones conservadas

| Hito | Dictamen o decisión |
| --- | --- |
| Recovery, Scope y Protocol RC3 | Se preservan los diagnósticos de admisión, alcance y contrato anteriores. [Recuperación F](../validation/p1_private_authenticated_pilot.md#f-recuperación-de-admisión-d1) · [Protocolo N](../validation/p1_private_authenticated_pilot.md#n-compatibilidad-de-protocolo-y-autorización-d1) |
| Reasoning RC1 y Execution RC1 | Consentimiento cifrado separado y recuperación del protocolo y del control de ejecución. [Reasoning P](../validation/p1_private_authenticated_pilot.md#p-confirmación-autenticada-de-reasoning-rc1) · [Execution Q](../validation/p1_private_authenticated_pilot.md#q-recuperación-del-protocolo-y-puerta-de-ejecución-d1) |
| Semantic RC1 y Conformance RC1 | PARTIAL autenticado en ambos, con denegaciones distintas de campos y metadatos de `function_call` en el primer POST. [Semantic S](../validation/p1_private_authenticated_pilot.md#s-confirmación-autenticada-de-semantic-rc1) · [Conformance U](../validation/p1_private_authenticated_pilot.md#u-confirmación-autenticada-de-conformance-rc1) |
| Metadata RC1 e Items RC1 | PARTIAL autenticado en ambos. Metadata denegó un campo en `message` del octavo POST. Items completó Responses y ciencia con fallo posterior de transporte JSONL. [Metadata W](../validation/p1_private_authenticated_pilot.md#w-confirmación-autenticada-de-metadata-rc1) · [Items Y](../validation/p1_private_authenticated_pilot.md#y-confirmación-autenticada-de-items-rc1) |
| JSONL RC1 preliminar y JSONL RC2 offline | El candidato preliminar se retuvo al cambiar la fuente durante el empaquetado. JSONL RC2 pasó la calificación sintética instalada IPv4 e IPv6. [Validación Z](../validation/p1_private_authenticated_pilot.md#z-recuperación-offline-del-transporte-jsonl-de-codex) |
| JSONL RC2, Rehearsal y Live | Rehearsal inicial sin despacho, bloqueo de admisión del arnés, segundo Rehearsal con el arnés corregido sin despacho y único Live PASS bajo autorización expresa. [Admisión AB](../validation/p1_private_authenticated_pilot.md#ab-admisión-live-de-jsonl-rc2-detenida-antes-del-lanzamiento) · [Rehearsal AC](../validation/p1_private_authenticated_pilot.md#ac-rehearsal-con-el-arnés-de-evidencia-jsonl-corregido) · [Live AD](../validation/p1_private_authenticated_pilot.md#ad-confirmación-autenticada-de-jsonl-rc2) |

### Regresiones obligatorias y puerta posterior

- Preservar el contrato Codex 0.167.1, SSE Responses v7, los límites
  de JSONL, contrapresión, orden de eventos, agrupamiento exclusivo
  de deltas contiguos compatibles, correlación de llamadas y
  terminales, coincidencia exacta en Qt, cancelación y vencimiento
  sin huérfanos. [Contrato JSONL](../architecture/codex_jsonl_transport.md)
- Preservar autorización previa a toda ejecución, SIWC, ámbitos de
  proyecto y edición, consentimiento cifrado independiente, leases,
  Jobs, broker, identidades y aislamiento Windows y revocación total.
  [Contrato Responses](../architecture/codex_d1_responses_protocol.md)
- Preservar aislamiento científico, integridad de fuentes maestras,
  Bind/Lower y Run, paridad de cuatro casos LTI y cinco CSV con P1-C,
  revisión de cambios y funcionamiento de PyxCybSim sin agente.
  Toda modificación futura de estos contratos debe identificarse y
  pasar las regresiones correspondientes al alcance afectado.

El autor acepta los límites registrados en la matriz de cierre.
Se difieren la retransmisión cifrada con un proveedor que emita
sobres durante Live y la cobertura de formatos, herramientas, modelos
y experimentos fuera del trayecto observado. La ventana operativa
de hasta 100 s bajo presión permanece como límite y regresión. La
baseline es funcional D1 y su dictamen de distribución pública
queda pendiente.

La siguiente puerta propuesta es continuar la integración de Codex
desde esta baseline con alcance y autorización nuevos. Esta fase
termina en D1. D2, A2–A4, publicación y promoción quedan sin iniciar.
El hito D1 satisface la dependencia de aceptación en la
[ADR multibackend](../decisions/adr_agent_backends.md). MB-1, MB-2 y
MB-3 mantienen sus puertas propias y quedan diferidos.

## P1 D2-A — Corrección del inventario y calificación offline del instalador por usuario

**P1 D2-A — DONE · AUTHOR APPROVED, 28-11-2026.**
El autor acepta el PASS técnico offline del instalador
`PyxCybSim-1.2.0-p1-d2-jsonl-offline-rc1`, SHA-256
`749c312003dff0ccd5c8611fd07f920d158dd376d4af3e08fe94bf7d5dddaa9e`,
para el alcance instalado y sintético acreditado en IPv4 e IPv6.

Depende del cierre formal D1 en `8914391`. El ZIP JSONL RC2 contiene
17 993 rutas de compatibilidad para 18 000 miembros del manifiesto.
El sucesor `PyxCybSim-1.2.0-p1-d2-jsonl-offline-rc1`, fuente
`f5eb587`, regeneró el inventario y la procedencia. Los 17 998
miembros restantes coinciden con D1. Los invitados D2 actualizado
IPv4 y limpio IPv6 acreditaron la reinstalación, la desinstalación,
la retención, el trayecto TLS sintético con terminales congruentes y
la paridad P1-C. Ambos cerraron con inventario vacío y revisión
independiente favorable. Se conservan la salida 1 del constructor y
la del primer invitado IPv4. La sonda en ruta corta y la repetición
IPv4 con el arnés corregido conservan sus propios recibos de salida 0.
[Comandos, huellas y matriz instalada](../validation/p1_d2_offline_qualification.md).

La ejecución terminó con presupuesto remoto consumido cero. P1 O-D
queda pendiente de autorización independiente.

### Prompt ejecutado de P1 D2-A

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta exclusivamente P1 D2-A — Corrección del inventario y calificación
offline del instalador por usuario, registrada en
doc/design/codex_authenticated_product_integration_roadmap.md, apartado
«P1 D2-A». Aplica .github/prompts/action-execute-roadmap-phases.prompt.md.
Si el apartado falta o difiere del alcance aprobado, detente.

Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md, doc/documentation_lifecycle.md,
.github/prompts/flow-study.prompt.md y .github/prompts/flow-datasets.prompt.md.
Los dos últimos rigen la regresión científica de solo lectura.
Usa el worktree codex/authenticated-product-integration. Verifica
limpieza, HEAD y ascendencia desde 89143919fa3282bf292aa2286832b59936a76c98
y comprueba el origen de core en om_env antes de importar o probar.

Editables
- Nueva política packaging/p1_d2_jsonl_overlay.json.
- tests/test_documentary_repackaging.py, regresión focal de inventario.
- Este apartado del roadmap y nuevo informe
  doc/validation/p1_d2_offline_qualification.md.
- Copias nuevas de arnés y auditor en notes/agent-runs y un directorio
  nuevo para el par de artefactos generado en dist/candidates.

Contexto de solo lectura
- doc/operations/release_candidate_windows.md,
  doc/validation/p1_installed_product_qualification.md,
  doc/validation/p1_private_authenticated_pilot.md, secciones Z y AA–AE,
  doc/architecture/codex_d1_responses_protocol.md,
  doc/architecture/codex_jsonl_transport.md y doc/decisions/adr_agent_backends.md.
- tools/agent/build_release_candidate.py, tools/agent/repackage_portable.py,
  packaging/build_portable.py, packaging/pyxcybsim_workbench.iss,
  packaging/verify_payload_equivalence.py y packaging/d2_installer_checks.py.
- notes/agent-runs/2026-11-25/p1-c-run-guest.ps1 y
  notes/agent-runs/2026-11-27/p1-d1-jsonl-qualification/. Conserva los
  recibos originales F4R, P1-C y D1, y los maestros y cinco CSV P1-C.

1. Coteja PyxCybSim-1.2.0-d1-jsonl-rc2, fuente
   be712a525061a19a65a1c3db42d255d4ac90b938, ZIP SHA-256
   c5276317fb385a19e3371eab42791f9ab7bbba46f93ac071b8bb0f740c1112b3.
   Confirma 17 993/18 000 dentro del ZIP e identifica las siete rutas.
2. Define el overlay documental sobre ese D1. Usa la regeneración
   existente del inventario. El delta permitido es D2-PAYLOAD-PATHS.txt
   y BUILD-PROVENANCE.json. Coteja los demás miembros byte a byte.
   Comprueba igualdad exacta entre archivos instalables e inventario,
   con equivalencias Windows, duplicados y exclusiones documentadas.
   Prueba rutas omitidas y ajenas. Detente BLOCKED ante cualquier delta
   de payload imprevisto.
3. Desde fuente limpia con cambios locales autorizados registrados,
   vincula $PyxD2Iscc al ISCC 6 verificado y construye el par:

   conda run --no-capture-output -n om_env python tools/agent/build_release_candidate.py --candidate PyxCybSim-1.2.0-p1-d2-jsonl-offline-rc1 --repackage-from dist/candidates/PyxCybSim-1.2.0-d1-jsonl-rc2 --overlay-policy packaging/p1_d2_jsonl_overlay.json --iscc "$PyxD2Iscc"

   Conserva versión, AppId, instalación per-user y Codex 0.167.1
   opcional. Registra huellas, inventario, avisos y equivalencia.
4. Usa run_monitored.py y copias de los arneses originales vinculadas a
   D2 offline y al candidato exacto. Califica IPv4 actualizado desde
   el fixture 1.1.99 de P1 workspace RC3 de P1-C e IPv6 limpio. Prueba
   Inicio sin Codex, HKCU, orígenes embebidos, runtime opcional,
   reinstalación sobre sí mismo, archivo ajeno, desinstalación, retención
   y equivalencia antes y después.
5. Repite el corpus TLS de Z con ocho POST sintéticos, siete operaciones,
   960 deltas y cotejo literal de terminales Responses/Codex/Qt y texto.
   Conserva frame 65, 90 + 10 s e interrupción a 97 s con
   test_codex_jsonl_flow.py y callback_window_probe.py de AA, esta
   última bajo run_monitored.py. Incluye autorización previa, replay
   condicionado, terminal inválido, pérdida de lease, caída de broker y
   descarte tardío. Verifica cierre de workers, cuatro casos LTI, cinco
   CSV idénticos a P1-C, maestros intactos, diff, Review only, Undo y
   conflicto mediante sus casos respectivos.
6. Pide revisión independiente local. Registra comandos, salidas, logs,
   huellas, orígenes, equivalencia, recibos Inno, seguridad, paridad,
   revocación y limpieza de procesos, Jobs, broker, filtros, cuentas e
   invitados. Revalida el ZIP D1 y deja el worktree limpio.

Validación con el prefijo conda run --no-capture-output -n om_env python
- tools/agent/env_check.py y comprobación canónica de importación.
- tools/agent/run_tests.py --scope sandbox --paths
  tests/test_documentary_repackaging.py tests/test_release_candidate.py
  tests/test_d2_installer_contract.py tests/test_installation_tree_boundary.py
  tests/test_release_compliance.py.
- tools/agent/run_tests.py --scope sandbox --paths
  tests/test_codex_jsonl_flow.py tests/test_codex_protocol_conformance.py
  tests/test_codex_responses_route.py tests/test_codex_d1_recovery.py
  tests/test_codex_windows_boundaries.py.
- En ejecución nativa separada, fija PYXCYBSIM_A1_CODEX_EXE al binario
  verificado y usa tools/agent/run_tests.py --scope sandbox --paths
  tests/test_codex_siwc_native_wire.py tests/gui/test_workbench_codex_native.py
  tests/gui/test_workbench_codex_connection.py
  tests/gui/test_workbench_workspace_agent.py
  tests/gui/test_workbench_scientific_worker.py. Registra cada skip.
- tools/agent/manage_prompt_projection.py --check,
  tools/agent/check_notes_lifecycle.py y git diff --check.
Interpreta las listas multilínea como argumentos. Usa audit_guest.py,
audit_projections.py y compare_export.py de Z en la copia operativa,
con recibos y rutas D2 verificados.

Presupuesto cero para OAuth, SIWC, inferencia real y transmisiones
privadas. Solo Windows desechable y proveedor sintético de loopback.
Excluye P1 O-D, P1 O-I, Rehearsal de Live, confirmación autenticada,
cambios de runtime o ciencia, A2–A4, MB-1 a MB-3, promoción y publicación.

PASS exige inventario exacto, delta justificado, matriz instalada completa,
paridad, seguridad, recibos trazables, revisión independiente favorable,
limpieza de ambos invitados y worktree limpio. PARTIAL exige evidencia
íntegra de lo completado y limpieza demostrada. BLOCKED ante delta
imprevisto, puerta material incumplida o evidencia no verificable.
Documenta solo esta fase y su informe, realiza los commits locales
autorizados y detente para decisión del autor. No inicies P1 O-D.
```

## P1 O-D — Rectificación del diseño para Codex como agente general

**Diseño anterior rechazado y sustituido por decisión del autor el 29-11-2026.**
El diseño y el prompt P1 O-I registrados en `1094a04` se conservan como
antecedente histórico. Ese prompt queda retirado como entrada de ejecución.
El diseño reformulado queda **DONE · AUTHOR APPROVED — 29-11-2026**.
[Diseño vigente propuesto](codex_general_workbench_integration.md) ·
[Diseño histórico](../archive/codex_ordinary_installed_admission.md).

Codex es un backend opcional de propósito general en D1 y D2. La ruta
ordinaria usa el app-server nativo, la elección de proyecto, cuenta,
proveedor y modelo, y las políticas soportadas de sandbox y aprobación.
Se admite una instalación existente o provisión por usuario autorizada.
La ejecución conserva lectura, edición, shell, Python, Git, pruebas y
herramientas nativas. Bind/Lower, Run, resultados y runtimes científicos
son capacidades adicionales. La arquitectura ordinaria puede funcionar
sin copia operativa administrativa, tres SID ni broker privilegiado.
El perfil reforzado conserva su carácter optativo y evidencia propia.

La operación ordinaria admite tareas largas y continuaciones con
contrapresión y memoria acotada. Los 210 s, 8 POST, 12 llamadas y
32 ítems del diseño anterior no se aplican como cuotas ordinarias.
Las ventanas RPC y de recuperación protegen el transporte. Modelo,
proveedor, runtime y Windows conservan sus límites reales. El relay
SIWC/Responses v7 y los controles medidos siguen vigentes para los
trayectos que los usan. D1 autenticado `8914391` y D2-A sintético
`77a73fa` permanecen aceptados por sus propios alcances.

## P1 O-I — Propuesta de implementación incremental

**O-I1 — DONE · AUTHOR APPROVED, 29-11-2026, sobre `2400f88`.**
La suite nativa de Codex 0.167.1 con Windows MXC y proveedor
sintético dio 5 PASS. El turno general duró 221,50 s y completó
21 POST, 20 resultados de herramientas y 44 ítems. Las regresiones
focales dieron 209 PASS y la revisión independiente fue favorable.
Cada incremento posterior exige autorización independiente.
[Registro O-I1](../validation/p1_oi1_general_codex_offline.md).

**O-I2 — DONE · AUTHOR APPROVED, 29-11-2026, sobre `bb6fd18`.**
Codex 0.167.1 recuperó el mismo hilo tras reiniciar el
proceso en Windows MXC. La prueba conservó historial, modelo y esfuerzo
con dos turnos sintéticos. 297 regresiones ampliadas y seis casos de
la suite nativa dieron PASS. La revisión independiente fue favorable.
[Registro O-I2](../validation/p1_oi2_native_session_offline.md).

**O-I3 — DONE · AUTHOR APPROVED, 29-11-2026.** El autor aceptó
el alcance offline del cierre `e356dcd`. Candidato
`PyxCybSim-1.2.0-p1-oi3-native-rc1`.
D1 y D2 arrancaron sin Codex. Se acreditó la provisión local
opcional, la reapertura tras trasladar D1 y la continuidad
tras actualizar y reinstalar D2. Los turnos largos duraron
239,78 s y 240,47 s, respectivamente. La revisión independiente
fue favorable y los inventarios finales quedaron vacíos.
[Registro O-I3](../validation/p1_oi3_installed_native_codex.md).

**O-I4 — DONE · AUTHOR APPROVED, 29-11-2026.** El autor aceptó el
alcance offline del cierre `7762fa8`. Workbench registró herramientas científicas en el
app-server oficial 0.167.1. Un turno mixto de 15 POST combinó
herramientas generales y científicas. Se verificaron los cuatro
casos LTI y cinco CSV idénticos a P1-C, el caso no lineal TMDD,
cancelación y la política `untrusted`. La revisión independiente
fue favorable para el trayecto sintético con Windows MXC.
[Registro O-I4](../validation/p1_oi4_native_scientific_tools.md).

El autor mantuvo abierta la incidencia del render matemático positivo en
desarrollo. Autorizó una intervención focal que compara `7762fa8`
y `e356dcd` en `om_env`, instrumenta la primera etapa fallida y permite
una reparación acotada tras demostrar la causa. La aceptación de O-I4
abarca la integración científica y deja esta intervención como dictamen
separado. OAuth e inferencia remota tienen presupuesto cero.

**Render matemático en desarrollo — DONE · AUTHOR APPROVED.**
El autor aceptó la recuperación registrada en `470263d` y `80b8fa1`.
Ambos commits reprodujeron el rechazo de V8 upstream 14.4.258.23.
La aplicación del overlay ya fijado de V8 15.7.112.43 e ICU 78.2
en `om_env` recuperó el render. Pasaron los controles de aislamiento,
las repeticiones Qt seriales y la regresión sintética O-I4.
La revisión independiente fue favorable. Las suites Qt solapadas
conservan su evidencia de esperas agotadas.
[Registro del render matemático](../validation/p1_math_development_recovery.md).

| Incremento | Alcance y dependencias | Aceptación y evidencia |
| --- | --- | --- |
| **O-I1 · App-server general y aprobaciones nativas offline** | Tras aceptar el diseño. Añadir composición ordinaria para un Codex existente verificado, desde el panel Workbench, con proyecto y perfil explícitos. Reusar stdio v2, eventos, diff y cancelar. Adaptar la UI a las solicitudes tipadas de aprobación. Habilitar el proveedor sintético para calificar la ruta sin credenciales reales. | Lectura, edición de varios archivos ajenos al caso LTI, shell, Python, Git y pruebas bajo los permisos nativos. Aceptar, denegar y cancelar una aprobación con efectos comprobables. Acreditar un turno de más de 210 s con progreso y carga sintética superior a 8 POST, 12 llamadas y 32 ítems en la rama de ensayo que los produzca, con control y terminales íntegros. La ausencia de runtime mantiene Workbench local. |
| **O-I2 · Sesión, cuenta y selección nativas** | Tras O-I1. Exponer apertura y reanudación de hilos, proveedor configurado, modelo y estado de autenticación del app-server. Completar persistencia y asociaciones de ámbito. Implementar inicialmente contra fixtures los métodos de cuenta admitidos por la versión. | Reapertura compatible, rechazo o nueva sesión ante cambio de raíz, cuenta, proveedor o permisos, y errores de catálogo/plan representados. Credenciales gestionadas por el mecanismo elegido, sin secretos en UI, log ni contexto. Conservar explícita la elegibilidad por ruta antes de autenticación real. |
| **O-I3 · Provisión opcional y calificación instalada D1/D2** | Tras O-I2. Detectar runtime compatible, ofrecer provisión verificable por usuario y congelar un sucesor con el builder canónico. Mantener los artefactos históricos. | Arranque D1 reubicado y D2 por usuario con y sin Codex. Cotejar orígenes y huellas, instalación limpia, actualización, reinstalación, retirada y conservación de estado. Calificar agentes, permisos, cierre y carga larga con proveedor sintético, con evidencias Windows IPv4/IPv6 que correspondan al trayecto probado. |
| **O-I4 · Capacidades científicas adicionales** | Sobre O-I1 aceptado. Integrar herramientas nativas registradas que invoquen las APIs, Worker y Monitor existentes. La entrega del agente general no depende de este incremento. | Una misma sesión puede usar herramientas generales y solicitar Bind/Lower y Run. Paridad de cuatro casos y cinco CSV como prueba de regresión, con un caso fuera del fixture D1 para cubrir otro ámbito. Verificar cancelación, negativas científicas, procedencia, resultados y uso local si el proveedor carece de herramientas registradas. Modelica/FMU real conserva su puerta propia. |

Superficies editables y validación focal previstas para los incrementos
siguientes. Cada autorización fijará la lista definitiva.

- **O-I2.** Cliente `core/llm/codex_agent.py`, conexión
  `gui/pyxcybsim_workbench/services/codex_connection.py` y diálogos
  `gui/pyxcybsim_workbench/widgets/codex_connection_dialogs.py`. Verificar
  el contrato de cuenta e hilo del esquema v2 fijado y conservar los
  servicios SIWC como referencia histórica. Probar asociaciones,
  reconexión, catálogo y privacidad con `tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_agent.py tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_workspace_agent.py`.
- **O-I3.** Composición `gui/pyxcybsim_workbench/app.py` y
  `gui/pyxcybsim_workbench/services/codex_local_runtime.py`,
  `packaging/pyxcybsim_workbench.iss` y arnés
  `packaging/installed_provider_qualification.py` si requieren cambios.
  Usar `tools/agent/build_release_candidate.py` según el
  [procedimiento de release](../operations/release_candidate_windows.md)
  y el [recibo D2-A](../validation/p1_d2_offline_qualification.md).
  Ejecutar `tools/agent/run_tests.py --scope sandbox --paths tests/test_release_candidate.py tests/test_installed_provider_qualification.py tests/gui/test_workbench_codex_native.py`.
  Repetir la calificación en invitados desechables para el nuevo
  candidato. Contrastar inventario, AppId por usuario y retención.
- **O-I4.** Registro en el adaptador Codex y capa de servicios de
  Workbench en torno a
  `gui/pyxcybsim_workbench/services/scientific_worker.py` y
  `gui/pyxcybsim_workbench/services/scientific_result_wire.py`.
  Leer los contratos científicos y las referencias P1-C como solo
  lectura. Ejecutar `tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_scientific_worker.py tests/gui/test_workbench_scientific_results.py tests/gui/test_workbench_workspace_agent.py`.
  Cotejar los hashes de los CSV del caso de paridad y confirmar que
  el producto conserva shell, edición y ejecución general cuando
  el registro de herramientas científicas no esté disponible.

Ejecutar los wrappers con `conda run --no-capture-output -n om_env python`.
Los contratos de piloto, los modelos, los manifiestos históricos y los
artefactos aceptados se consultan como fuentes de solo lectura.
Cada incremento cierra PASS con evidencia propia de su alcance.
Una cobertura incompleta es PARTIAL. La pérdida de integridad, el
cruce de autoridad o la regresión de un contrato requerido detienen
la fase como BLOCKED.

Tras la calificación instalada offline, **D2-R** exige otro permiso de
ejecución y un Rehearsal del candidato exacto con red externa deshabilitada.
**D2-L** y cualquier calificación autenticada del sucesor D1 requieren
autoridad y presupuesto independientes, con el proveedor, cuenta, modalidad,
capacidad y contenido aprobados. Evalúan la ruta de producto seleccionada.
Ningún resultado histórico transfiere esa autorización. MB-1, MB-2 y MB-3
continúan diferidos según la [ADR](../decisions/adr_agent_backends.md).

### Roadmap execution handoff

El ejecutor es `.github/prompts/action-execute-roadmap-phases.prompt.md`.
El modo por defecto es `stop_after_each_phase`. El de planificación
es de diseño y documentación. La continuación automática exige el
ejecutor y el modo explícito `auto_continue_until_blocked`, fuera de
la propuesta de una fase. El autor aceptó O-I4 y autorizó únicamente el
diagnóstico y recuperación focal del render matemático, cerrado con
PASS técnico local. D2-R requiere autorización separada.

#### Prompt propuesto para P1 O-I1

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo P1 O-I1 — App-server general y aprobaciones nativas offline,
apartado «P1 O-I — Propuesta de implementación incremental» del roadmap
doc/design/codex_authenticated_product_integration_roadmap.md. Usa
.github/prompts/action-execute-roadmap-phases.prompt.md. Antes de editar
comprueba que el autor aceptó el diseño reformulado y autorizó O-I1.
La aprobación de baselines y cualquier prompt del commit 1094a04 carecen
de autoridad para O-I1.

Lee AGENTS.md, .github/copilot-instructions.md y
doc/guia_operativa_agentes_pyxcybsim.md. Usa el worktree
codex/authenticated-product-integration y verifica los orígenes en om_env.

Editables previstos
- core/llm/codex_agent.py y, si la disociación entre lector, aprobación
  y GUI lo exige, core/llm/_codex_stdio.py.
- gui/pyxcybsim_workbench/app.py, main_window.py,
  services/codex_local_runtime.py y widgets/assistant_workspace_agent.py.
- Las pruebas focales citadas abajo, con casos nuevos en esos archivos.
  Roadmap e informe de validación para el cierre autorizado.

Lee como contexto doc/design/codex_general_workbench_integration.md,
doc/architecture/codex_jsonl_transport.md, los informes D1 y D2-A,
el esquema local de Codex 0.167.1, los servicios existentes de revisión
y cancelación y los puntos de entrada A1, SIWC y D1. Mantén intactas las
rutas y artefactos de los pilotos aceptados.

1. Añade composición nativa explícita, opcional y solo offline para la
   calificación. Abre un Codex existente verificado, muestra estado y
   vincula la raíz. El arranque sin agente conserva Workbench completo.
2. Separa la lista de RPC admitidos de lo que puede hacer el agente.
   Transmite políticas y respuestas de aprobación nativas y muestra
   el alcance efectivo. Corrige la denegación sistemática en la nueva
   ruta. Conserva A1 y D1. Usa provider sintético de loopback autorizado.
   Preserva la futura elección explícita entre autenticación de Codex y
   SIWC de PyxCybSim cuando ambas vías estén calificadas. Las aprobaciones
   corresponden al runtime nativo, sin listas de herramientas ni
   confirmaciones de ejecución adicionales de Workbench.
3. Conecta el panel al ciclo del turno y a herramientas generales.
   Acredita lectura, edición de varios archivos, shell, Python, Git
   y pruebas en un proyecto sintético sin LTI. Verifica diff, Review only
   y Undo solo con atribución. Acredita aprobación, denegación,
   cancelación, concurrencia y recuperación con terminal exacto.
4. Acredita progreso largo y espera de aprobación sin aplicar la duración
   total ni los contadores del piloto al turno general. Conserva framing,
   contrapresión, correlación, cancelación y terminales. Califica el caso
   sintético con carga superior a los topes retirados y sus negativos.

Validación futura con el prefijo conda run --no-capture-output -n om_env python
- tools/agent/env_check.py y control canónico de orígenes.
- tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_agent.py
  tests/test_codex_jsonl_flow.py tests/test_a1_codex_offline_transport.py
  tests/test_codex_d1_recovery.py tests/gui/test_workbench_workspace_agent.py.
- tools/agent/run_tests.py --scope sandbox --paths
  tests/gui/test_workbench_codex_native.py con PYXCYBSIM_A1_CODEX_EXE
  apuntando al binario verificado. Registrar los skips.
- tools/agent/check_notes_lifecycle.py y git diff --check.
- Los artefactos, recibos y corpus de los ensayos históricos son de solo
  lectura. En la ruta de prueba registra comandos, exit codes, transporte,
  efectos, cortes y limpieza por separado.

Cupo real cero. O-I1 usa un proveedor sintético. Las fases de cuenta,
provisión, empaquetado, ciencia especializada, Live y multibackend
conservan sus puertas propias. PASS exige recorrido general efectivo,
negativos de autoridad, estabilidad de transporte y limpieza.
PARTIAL conserva qué resultados se acreditaron y qué falta.
BLOCKED ante degradación silenciosa, efectos fuera de permiso,
pérdida de integridad o incumplimiento de la dependencia. Detente tras
O-I1 para revisión y autorización posterior. Sin promoción ni publicación.
```

#### Prompt propuesto para P1 O-I2

**Handoff ejecutado.** La aceptación del alcance calificado de
O-I1 y la autorización de O-I2 constan en `a16fd0a`.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo P1 O-I2 — Sesión, cuenta y selección nativas, si el
autor ha aceptado el alcance calificado de O-I1 y autorizado O-I2.
Usa el apartado «P1 O-I — Propuesta de implementación incremental»
de doc/design/codex_authenticated_product_integration_roadmap.md y
.github/prompts/action-execute-roadmap-phases.prompt.md. Lee AGENTS.md,
.github/copilot-instructions.md y doc/guia_operativa_agentes_pyxcybsim.md.

Editables previstos: core/llm/codex_agent.py,
gui/pyxcybsim_workbench/services/codex_connection.py,
gui/pyxcybsim_workbench/widgets/codex_connection_dialogs.py y
gui/pyxcybsim_workbench/widgets/assistant_workspace_agent.py para
presentar el estado. Usa tests/test_codex_agent.py,
tests/gui/test_workbench_codex_connection.py y
tests/gui/test_workbench_workspace_agent.py para los casos focales.
El roadmap y el informe de validación son editables para el cierre.

Contexto de solo lectura: doc/design/codex_general_workbench_integration.md,
doc/validation/p1_oi1_general_codex_offline.md,
schema app-server v2 de 0.167.1 y servicios de pilotos D1 y SIWC.
Conserva los artefactos, recibos y contratos aceptados.

1. Con fixtures, expón los estados de cuenta y los parámetros de modelo,
   proveedor y política que estén respaldados por el esquema fijado.
   Distingue autorización de cuenta, hilo y turno. Mantén la elección
   explícita de autenticación administrada por Codex o por SIWC cuando
   estén calificadas. Las rutas carecen de sustitución automática.
2. Vincula y valida el hilo y su reapertura contra raíz, runtime,
   proveedor, cuenta y política. Implementa un diagnóstico claro y
   permite un hilo nuevo por decisión explícita si el anterior no es
   reutilizable. Conserva historial y cambios del usuario.
3. Acredita sesión nueva y compatible, identidad incompatible, cuenta
   ausente, modelo no elegible, fallo de catálogo y reconexión con
   proveedor sintético. Verifica que la proyección de estado no contiene
   secretos y que permanecen las aprobaciones y ejecución de O-I1.

Validación prevista:
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_codex_agent.py tests/gui/test_workbench_codex_connection.py tests/gui/test_workbench_workspace_agent.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check

Usa fixtures exclusivamente. Presupuesto de autenticación y despacho
remoto cero. Excluye aprovisionamiento, calificación instalada, ciencia
especializada, D2-L, promoción, publicación y multibackend. PASS requiere
asociación, reapertura, negativos y revisión independiente comprobados.
PARTIAL conserva la evidencia incompleta. BLOCKED ante cruce de
autoridad, degradación silenciosa o regresión del contrato.
Detente tras este incremento para decisión del autor.
```

#### Prompt propuesto para P1 O-I3

**Handoff ejecutado.** La aceptación de O-I2 y la autorización
de O-I3 en Windows desechable constan en `0ff20b0`.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo P1 O-I3 — Provisión opcional y calificación instalada
D1/D2 tras aceptación expresa de O-I2 y autorización de O-I3.
Usa doc/design/codex_authenticated_product_integration_roadmap.md y
.github/prompts/action-execute-roadmap-phases.prompt.md. Lee AGENTS.md,
.github/copilot-instructions.md y doc/guia_operativa_agentes_pyxcybsim.md.

Editables previstos: gui/pyxcybsim_workbench/app.py,
gui/pyxcybsim_workbench/services/codex_local_runtime.py,
packaging/pyxcybsim_workbench.iss y
packaging/installed_provider_qualification.py si se precisan cambios.
Las pruebas focales de release e instalación y el informe pueden
ampliarse en su ámbito. Actualiza el roadmap con el cierre.

Fuentes de solo lectura: diseño Codex general, informes O-I1, O-I2,
D1 y D2-A, doc/operations/release_candidate_windows.md, manifests,
huellas y artefactos históricos. Mantén el AppId por usuario y la
distinción de autenticación administrada por Codex y SIWC.

1. Admite detección de runtime existente compatible y provisión
   opcional autorizada por el usuario. Verifica procedencia,
   ejecutable, dependencias y avisos sin requerir una instalación
   administrativa de Workbench. El producto funciona sin Codex.
2. Genera un candidato sucesor con tools/agent/build_release_candidate.py
   conforme al procedimiento Windows. Registra fuente, manifiestos,
   huellas y criterio de verificación del runtime. Preserva el
   instalador y el ZIP históricos.
3. Califica D1 reubicado y D2 por usuario, instalación limpia,
   actualización, reinstalación, retirada y conservación del estado.
   Usa invitados Windows desechables y proveedor sintético local.
   Comprueba orígenes, inventario, políticas nativas, aprobaciones,
   transporte prolongado, sesiones y continuidad de O-I1/O-I2.

Validación prevista:
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_release_candidate.py tests/test_installed_provider_qualification.py tests/gui/test_workbench_codex_native.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check

Presupuesto de OAuth e inferencia remota cero. D2-R, D2-L,
herramientas científicas especializadas, promoción, publicación
y multibackend siguen fuera de alcance. PASS requiere ambos
formatos, evidencia del estado conservado y revisión independiente.
PARTIAL conserva cobertura incompleta. BLOCKED ante cambios fuera
del alcance, degradación silenciosa o fallo de integridad.
Detente al cierre de O-I3 para decisión del autor.
```

#### Prompt propuesto para P1 O-I4

**Handoff ejecutado.** La aceptación de O-I3 y la autorización
de O-I4 constan en `cc98e78`.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo P1 O-I4 — Capacidades científicas adicionales,
tras la aceptación del alcance de O-I3 y autorización de O-I4.
Usa doc/design/codex_authenticated_product_integration_roadmap.md y
.github/prompts/action-execute-roadmap-phases.prompt.md. Lee AGENTS.md,
.github/copilot-instructions.md y doc/guia_operativa_agentes_pyxcybsim.md.

Editables previstos: core/llm/codex_agent.py y la capa de servicios de
Workbench que integra gui/pyxcybsim_workbench/services/scientific_worker.py
y gui/pyxcybsim_workbench/services/scientific_result_wire.py.
Pruebas focales de Worker, resultados y Workspace Agent, roadmap e informe.
Contexto de solo lectura: contrato v2 de Codex 0.167.1, diseño O-D,
recibos O-I1/O-I2/O-I3 y P1-C, modelos y semántica científica.

1. Registra herramientas científicas nativas optativas cuando el runtime
   y el proveedor sintético admitan el contrato. Conserva las herramientas
   generales, políticas, aprobación y sesiones de O-I1 a O-I3.
2. Invoca servicios vigentes de Bind/Lower y Run y presenta resultados
   mediante el Worker, Monitor y wire vigentes. Verifica procedencia,
   cancelación, errores científicos y disponibilidad parcial de registro.
3. Acredita herramientas generales y científicas en una misma sesión
   sintética, paridad de cuatro casos y cinco CSV y un caso fuera del
   fixture D1. Verifica funcionamiento local sin herramientas registradas.

Validación prevista:
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_scientific_worker.py tests/gui/test_workbench_scientific_results.py tests/gui/test_workbench_workspace_agent.py
conda run --no-capture-output -n om_env python tools/agent/check_notes_lifecycle.py
git diff --check

Presupuesto de OAuth e inferencia remota cero. D2-R, D2-L,
Modelica/FMU real, promoción, publicación y multibackend siguen fuera.
PASS exige paridad, ejecución general preservada, negativos,
recibos y revisión independiente. PARTIAL conserva las pruebas
acreditadas. BLOCKED ante cruce de autoridad o cambios científicos.
Detente al cierre de O-I4 para decisión del autor.
```

#### Prompt propuesto para P1 D2-R

**Resultado histórico de `31e7245` · BLOCKED en admisión de producto.**
El autor eligió autenticación
administrada por Codex. El sucesor congelado
`PyxCybSim-1.2.0-p1-d2r-oi4-offline-rc1` incluye O-I4. El instalador
tiene SHA-256 `0bb7709b923f651f73b0055dd857916bc20f46b0b91c26611fae5cda6f8c6ab1`.
Workbench ofrece la entrada nativa sintética. La entrada ordinaria
para la vía seleccionada requiere autorización de implementación
independiente. El app-server oficial pasó el control de componente
sin despacho. El sucesor pasó los controles sintéticos de ciencia
en D2 y de render matemático con usuario estándar. La propuesta de
calificación autenticada queda en el
[registro D2-R](../validation/p1_d2r_native_admission.md).

El autor autorizó después una implementación focal de la entrada
ordinaria administrada por Codex y la repetición offline de D2-R.
Su contrato y sus recibos se registran en la
[calificación Codex-managed](../validation/p1_d2r_codex_managed.md).
La fuente y los artefactos de `31e7245` siguen siendo referencias
históricas. D2-L requiere autorización independiente.

**Resultado de la repetición · PASS técnico offline, 29-11-2026.**
El candidato `PyxCybSim-1.2.0-p1-d2r-managed-rc2`, fuente
`cefd8f1`, pasó el Rehearsal por la composición instalada
administrada por Codex. El SHA-256 del instalador D2 es
`cbd9a30ddb80f525bc28d90d36be261bcb832a6f2da6ae4478ef9b5b8f0f04c0`.
D1 reubicado y D2 mostraron la cuenta ausente, consultaron sin
renovación y bloquearon login y logout en la frontera RPC.
La matriz sintética separada acreditó herramientas, ciencia,
continuidad y retención de hilos tras desinstalar. El informe
conserva los fallos de RC1 y las comprobaciones de RC2.
**AUTHOR APPROVED** sobre `f18e58c` para el alcance offline acreditado.
La [preparación de D2-L](../validation/p1_d2l_preflight.md)
queda para decisión del autor.

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta solo P1 D2-R — Rehearsal instalado D2 sin despacho.
Lee doc/design/codex_authenticated_product_integration_roadmap.md,
.github/prompts/action-execute-roadmap-phases.prompt.md, AGENTS.md,
.github/copilot-instructions.md y doc/guia_operativa_agentes_pyxcybsim.md.
Requiere aprobación de este alcance y selección expresa del autor de la
ruta futura de autenticación. Si falta una decisión, detente en admisión.

Candidato base, de solo lectura:
dist/candidates/PyxCybSim-1.2.0-p1-oi3-native-rc1/
PyxCybSim-1.2.0-p1-oi3-native-rc1-installer-win64.exe,
SHA-256 a3b791d96b0019ccf86d81919890dd9ff1e183ac90593bebc507bfe46099ae15.
Runtime oficial Codex 0.167.1. Solo lectura: candidatos, fuentes, historial de
D1 y D2-A e informes O-I3 y O-I4. Editables: estado D2-R de este roadmap
y su informe de validación y política de packaging para el sucesor.
Congela el sucesor con build_release_candidate.py y verifica su runtime
matemático instalado frente al lock. Conserva arnés y evidencia en
notes/agent-runs. La ciencia instalada usa proveedor de loopback y
recibos separados de la sesión Rehearsal sin despacho.

1. Comprueba candidato, procedencia, AppId por usuario, cuenta y permisos
   previstos sin abrir ni autenticar una cuenta real. Contrasta la
   composición instalada con el informe p1_oi3_installed_native_codex.md.
   La ruta simulada debe corresponder a la elección del autor, sin
   sustituir autenticación administrada por Codex por SIWC ni al revés.
2. Usa Windows Sandbox desechable con red externa deshabilitada. Reutiliza
   los controles de instalación y de no despacho del arnés documentado,
   con tools/agent/run_monitored.py. Antes de admisión comprueba que el
   arnés no contiene una trayectoria alcanzable de login, reserva o
   despacho. Si la ruta elegida carece de este control, declara BLOCKED.
3. Registra resultado no_dispatch, eventos y contadores a cero, huellas,
   orígenes instalados, inventario final y revisión independiente.
   Valida con tools/agent/env_check.py, tools/agent/check_notes_lifecycle.py
   y git diff --check. Conserva los recibos y commits locales.

PASS exige instalación exacta, correspondencia de ruta, no_dispatch,
evidencia completa y limpieza. PARTIAL conserva la cobertura obtenida
si falta un control no vinculante. BLOCKED ante divergencia, ausencia
de garantía de no despacho o efecto inesperado.
Presupuesto de OAuth e inferencia remota cero. Cero reservas, turn/start
y POST en Rehearsal. Conserva las fuentes de producto y los candidatos
históricos. D2-L y multibackend requieren autorización independiente.
Detente tras el dictamen para aceptación del autor.
```

#### P1 D2-L offline · Reintentos nativos, uso e interrupción

El autor reformuló la recuperación de D2-L como una sola fase offline.
Su alcance incluye reintentos nativos configurables, telemetría de uso y
control de interrupción. Codex conserva la autenticación y la inferencia.
**AUTHOR APPROVED offline · 30-11-2026.** El candidato
`PyxCybSim-1.2.0-p1-d2l-offline-rc2`, fuente `726ab90`,
pasó las regresiones y los dos carriles de Windows Sandbox. El autor
aceptó el alcance acreditado en el cierre local `d12c132`. La
calificación y la identidad constan en el
[informe offline](../validation/p1_d2l_usage_interrupt.md). D2-R, D1 y
D2-A conservan sus dictámenes y medios. OAuth e inferencia remota a cero.

#### Prompt ejecutable para P1 D2-L Live

**PARTIAL · 30-11-2026.** El único turno autorizado llegó a
`completed` en Workbench y produjo el README esperado. El comando
congelado de `unittest` falló al importar el test con el Python
embebido. Codex aplicó la parada solicitada antes del diff y
Bind/Lower. El diagnóstico local reprodujo el fallo y verificó la
alternativa de descubrimiento explícito. Sesión cerrada e inventario
de invitados vacío. [Dictamen y recibos de Live](../validation/p1_d2l_live.md).
El prompt de abajo conserva el alcance del turno ya consumido.
Una repetición y la mejora del indicador de actividad solicitada por
el autor requieren autorizaciones independientes.

**Recuperación offline · AUTHOR APPROVED · 30-11-2026.** El autor
aceptó el PASS técnico del cierre local `3c0ae22`. El nuevo texto
`tests/fixtures/d2l_recovery/task.txt` tiene SHA-256
`71d2857e6a14884acf6636af65e0e843a8372142442ea2fe6ee139ecb5645441`.
RC2 instalado reprodujo el fallo anterior y pasó el descubrimiento
explícito, Git, Bind/Lower y el terminal en la secuencia sintética.
Se conserva RC2 y el historial anterior. [Adenda y recibos](../validation/p1_d2l_live.md#adenda-de-recuperación-offline--30-11-2026).
El [diseño UX global](workbench_global_ux_1_3.md) quedó validado como
diseño. La [implementación del lote 1](../pyxcybsim_workbench_ux_stabilization_backlog.md#prompt-siguiente-recomendado--lote-1-estado-visual-de-codex-agent)
requiere autorización propia.
Para una repetición Live, volver a exigir autorización de candidato,
cuenta, modelo, esfuerzo y tarea corregida, Rehearsal previo,
confirmación explícita de envío, un único `turn/start`, y recogida del
`Local turn receipt`, efectos, uso, logout y limpieza. El prompt
histórico que sigue y su tarea original identifican el turno ya consumido.

El autor reformuló el criterio de admisión en P1 D2-L offline.
El brazo Live requiere autorización independiente. Conserva
la [preparación y el fixture congelado](../validation/p1_d2l_preflight.md)
y aplica el [informe del sucesor](../validation/p1_d2l_usage_interrupt.md).

```text
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Fase única P1 D2-L Live — calificación autenticada de D2 Codex-managed.
Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md,
.github/prompts/action-execute-roadmap-phases.prompt.md,
doc/design/codex_authenticated_product_integration_roadmap.md,
doc/validation/p1_d2r_codex_managed.md,
doc/validation/p1_d2l_preflight.md y doc/validation/p1_d2l_usage_interrupt.md.
Trabaja en codex/authenticated-product-integration. Son editables el
estado Live de este roadmap, doc/validation/p1_d2l_live.md y sus recibos
locales en notes/agent-runs. Producto, medios, manifiestos, fuentes
científicas, fixture y evidencias previas son de solo lectura.

0. Exige un PASS offline del sucesor y autorización independiente del autor.
   Registra cuenta y ámbito por alias, proveedor integrado openai, modelo,
   esfuerzo, política de reintentos nativa elegida, método de cierre o
   revocación y presupuesto explícito del ensayo. Propuesta gpt-6.1-sol
   con low, condicionada al catálogo real. Se propone un solo login y una
   única instrucción, con continuaciones y reintentos internos permitidos por
   la política elegida. Incluye la consulta autenticada de catálogo y
   uso en el consentimiento de cuenta previo al login. Confirma que
   el autor aprueba tratamiento de rutas,
   texto, fragmentos, diff y salidas sintéticas necesarias según el preflight.
   Si falta autorización o compatibilidad, detén la admisión como BLOCKED.

1. Coteja el instalador D2 congelado, su SHA-256, fuente, manifiestos, el
   fixture y la tarea según las tablas de los informes. Usa exclusivamente
   dist/candidates/PyxCybSim-1.2.0-p1-d2l-offline-rc2/PyxCybSim-1.2.0-p1-d2l-offline-rc2-installer-win64.exe,
   SHA-256 a2b866ad8dc6215922625555e15e6aeeccc8a3d6d38cbf76b290fd1bfba2b8cd,
   fuente 726ab902b041d9bf09b1e22f47775a9411c7ca75. Usa un invitado
   Windows estándar desechable y un perfil limpio con conectividad
   explícitamente autorizada. Instala en C:\D2L\Product y prepara
   C:\D2L\project con Git local sin remotos, checkout ajeno ni datos privados.
   Comprueba orígenes embebidos y el binario oficial 0.167.1 en
   C:\D2L\Codex\codex.exe.

2. Abre Workbench instalado mediante PyxCybSim-Workbench.cmd
   --project-root C:\D2L\project --codex-managed
   --codex-runtime C:\D2L\Codex\codex.exe --codex-sandbox workspace-write
   --codex-approval on-request --codex-review-path README.md --codex-science.
   Usa --codex-retries native o finite según la elección autorizada.
   Verifica la selección configurada, el proveedor integrado, MXC y los permisos
   pyxcybsim-managed. Consulta account/read con refreshToken:false.
   El autor inicia un único login en Workbench y lo completa en el
   navegador oficial. Confirma cuenta y ámbito. Usa model/list para
   elegir el modelo y esfuerzo aprobados. Si falta alguno, cierra sin turno.

3. Antes de enviar, presenta el texto exacto de la tarea preflight con
   SHA-256 66df8d5142b114a951d857147ffc6deb7759a4435f8ed46ba72af2fcd9db8af7.
   Requiere la confirmación explícita del autor para ese despacho. En hilo
   efímero nuevo, pulsa una sola vez y conserva su turn/start correlacionado
   con el hilo y el turno. Las continuaciones y los reintentos internos
   corresponden a Codex con la política elegida. Workbench no repite el
   envío ni inicia otro turno. Conserva las aprobaciones nativas.
   Si el autor decide detener el turno, usa el botón Interrupt directamente y
   espera el terminal oficial sin introducir otra instrucción.

4. Registra el terminal de Codex, Local turn receipt de Qt y la entrega final.
   Distingue modelo elegido, modelo de sesión y reroute si el runtime los
   informa. Registra efectos observables, diff, salidas de Python y Git,
   Bind/Lower, procedencia y ausencia de operaciones pendientes. Acredita
   el test mediante su salida observable y Git mediante su diff cotejado.
   Si se exige un exitCode exacto, usa solo metadatos nativos observados
   por un método autorizado. El resumen del modelo no lo acredita.
   Registra
   uso antes, durante y después solo cuando el proveedor comunique datos.
   Identifica datos previos o ausentes. Un contador de POST, un relay y
   terminales HTTPS independientes quedan fuera de la calificación.
   Excluye credenciales, URL de OAuth, cuerpos HTTP e identidades personales
   de los recibos. Registra resultados fallidos o incompletos tal como ocurran.

5. Cierra sesión y verifica cuenta ausente sin refresh. Si falla logout,
   usa la revocación autorizada previamente y registra el resultado.
   Cierra Workbench, navegador, procesos y el invitado. Coteja medios y fixture,
   confirma ausencia de residuos y conserva la evidencia admisible.

Aplica PASS, PARTIAL o BLOCKED según doc/validation/p1_d2l_usage_interrupt.md.
Valida con tools/agent/env_check.py, tools/agent/check_notes_lifecycle.py
y git diff --check. Conserva códigos de salida y logs. Realiza solo commits
locales. Excluye cambio de proveedor, segundo turno, SIWC, D1 Live,
promoción a main, multibackend y publicación. Detente tras el dictamen.
```
