# Transporte JSONL y entrega del turno de Codex

## Alcance

El transporte une el stdio v2 del app-server oficial Codex 0.167.1,
el controlador RPC, la sesión y el consumidor de Workbench. La autoridad
sobre capacidades, proyecto, consentimiento y continuidad permanece en
el [contrato Responses v7](codex_d1_responses_protocol.md) y los servicios
de ejecución. La misma capa JSONL admite el transporte local A1 y los
comandos explícitos del host.

El recibo autenticado de Items RC1 acredita ocho terminales de Responses
y la entrega de `final_answer` al app-server. El antiguo lector abortó con
`stdio_incoming_overflow` al intentar encolar un frame decodificado con
las 64 plazas ocupadas. El fallo impedía recibir incluso lo ya encolado.
El recibo histórico no identificó ese frame, el ritmo de los hilos ni si
Codex ya había emitido su terminal. La reproducción sintética detiene al
consumidor, llena las 64 plazas y reproduce el fallo en el frame 65, con
la respuesta RPC y el terminal aún pendientes. La retención de eventos
hasta el terminal Responses permite ráfagas legítimas. Qt tenía además
una cola separada que descartaba eventos al llenarse y recortaba entradas
a 4096 caracteres. [Recibo histórico](../validation/p1_private_authenticated_pilot.md#y-confirmación-autenticada-de-items-rc1)

## Framing, contrapresión y orden

- Cada frame se decodifica una vez según el contrato JSONL. Se conservan
  los límites de UTF-8, JSON y 256 KiB por frame. La entrada y el inventario
  de notificaciones durante RPC tienen cada uno 64 entradas y un
  presupuesto de 8 MiB de bytes JSONL originales. Estos presupuestos miden
  el material admitido. Los objetos Python y el almacenamiento del pipe
  tienen su propio coste. La cola de escritura y las solicitudes RPC
  pendientes conservan 16 plazas cada una.
- El lector deja de leer mientras espera capacidad. El plazo ordinario
  es de 10 s por frame. Durante `item/tool/call` se reserva la ventana
  de servicio de hasta 90 s desde su inicio y hasta 10 s adicionales
  para reanudar el drenaje. El callback usa sus plazos propios y trabaja
  con los servicios locales, sin depender del lector JSONL. La
  contrapresión se propaga al pipe. Mantiene una sola
  lectura pendiente. Al superar ese plazo declara
  `stdio_backpressure_deadline` y el controlador cierra el intercambio.
  EOF limpio marca la entrada y deja drenar todos los frames admitidos.
  El cierre explícito despierta al lector. La parada del peer cierra los
  pipes antes de esperarlos.
- Solo se agrupan deltas contiguos `item/agentMessage/delta` del esquema
  fijado con la misma tupla hilo, turno e ítem. Se concatenan los
  fragmentos literales y se imputa su peso original al lote, hasta 256 KiB.
  Un cambio de identidad o cualquier otro frame cierra el lote, incluidas
  respuestas RPC y solicitudes del servidor en ambas etapas. Las fases de
  salida se conservan en los eventos del ítem y en Responses v7.
- Las solicitudes del servidor, las respuestas RPC, las aprobaciones,
  los errores, los estados, los resultados y los terminales se procesan
  sin agrupación ni descarte en el transporte. Un controlador extrae en
  orden. Ejecuta callbacks fuera del lector y responde por el escritor
  independiente. Durante un turno activo, la solicitud de interrupción
  mantiene el consumo de notificaciones hasta el ACK, con plazo de 5 s
  dentro del plazo del turno. Si aparece primero el terminal, se retiene
  ese evento mientras se acredita el ACK. El transporte no reenvía
  solicitudes ni repite operaciones. Un RPC genérico cuyo consumidor no
  acepta notificaciones y que agota el inventario acotado falla
  explícitamente con `stdio_notification_overflow`.
- La sesión correlaciona hilo y turno antes de entregar eventos. Conserva
  el terminal en orden causal tras los eventos del mismo turno y prioriza
  su presentación frente al backlog de interfaz. En A1, el flujo de
  comandos conserva los deltas binarios, el indicador de límite, el ACK
  de terminación y el resultado RPC según su protocolo.

## Entrega a Workbench y diagnóstico

Workbench conserva el texto del turno por hilo, turno e ítem, en orden
de aparición y hasta 64 ítems y 2 MiB de texto e identidades UTF-8.
Concilia los deltas con `item/completed` y el `agentMessage` del resumen
`turn/completed` cuando está disponible. Un duplicado idéntico es
idempotente y un final contradictorio o un texto sin acreditar impide
un resultado `completed`. Qt publica una instantánea coalescida y
actualiza el texto antes de presentar el resultado. El recorte del
historial solo se aplica entre turnos. La cola de interfaz puede
reducir etiquetas de progreso de `item/started` y copias de actividad
de `item/started`, `item/completed` y de `item/commandExecution/outputDelta`
o `item/fileChange/outputDelta` del panel local. Esas copias no son el
resultado ni la atribución. La revisión de cambios y las decisiones del
controlador consumen sus eventos originales. La cola separada de control
y la entrega del resultado tienen límites explícitos. Si el control se
agota se señaliza el límite, se cancela y el turno falla.

`app-server-jsonl-flow` registra solo categorías fijas y cantidades,
bytes, intervalo de lectura, ocupación actual y máxima, agrupaciones,
esperas, edad máxima en cola, tiempo máximo de callback y terminales
decodificados, encolados y extraídos. La correlación y el resultado de
Codex se acreditan por separado. `d1-workbench-output` registra tamaño
máximo, ítems, actualizaciones, finales y presión de presentación. La
proyección de evidencia permite exclusivamente estos campos acotados.
