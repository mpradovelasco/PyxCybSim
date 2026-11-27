# Frontera de Responses del piloto D1

## Autoridad y evidencia de partida

El contrato `d1-responses/codex-0.167.1/v7` cubre el relay administrado del piloto D1, con Responses HTTP en streaming y el app-server oficial por stdio. Protocol RC3, Reasoning RC1, Execution RC1, Semantic RC1, Conformance RC1 y Metadata RC1 conservan sus recibos históricos en `v1` a `v6`, respectivamente. El tag anotado `rust-v0.167.1` apunta al commit `0a94398fa60c4fac0e7659e4213a0a36e613dd46`. Las declaraciones científicas, el módulo generado, los servicios del Scientific Worker y las fronteras de proceso, escritorio y red conservan sus contratos. [Release de Codex](https://github.com/openai/codex/releases/tag/rust-v0.167.1) · [Límites SIWC](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) · [Configuración SIWC de app-server](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server)

Semantic RC1 registró `siwc_d1_content_tool_fields` para un campo adicional indeterminado. Conformance RC1 registró `siwc_d1_content_tool_private_metadata` para una opción poblada de `internal_chat_message_metadata_passthrough`. La opción, su valor y su relación con el caso anterior permanecen indeterminados. La política v6 del autor separa los campos operativos de la atribución interna en cada posición del protocolo. Una llamada autorizable admite atribución poblada que el tipo fijado puede decodificar. La atribución se descarta de la llamada canónica. [Recibo v4](../validation/p1_private_authenticated_pilot.md#s-confirmación-autenticada-de-semantic-rc1) · [Recibo v5](../validation/p1_private_authenticated_pilot.md#u-confirmación-autenticada-de-conformance-rc1)

Metadata RC1 completó siete operaciones auténticas. En el octavo POST
rechazó un objeto desconocido en `message` durante `output_item.done`.
La traza permite dos posiciones, la envoltura del mensaje y un bloque
`output_text`. La clave, el valor y la posición efectiva siguen
indeterminados. V7 aplica una política común a los ítems admitidos.
[Recibo v6](../validation/p1_private_authenticated_pilot.md#w-confirmación-autenticada-de-metadata-rc1)

## Interfaces y fronteras

La entrega posterior al app-server y a Workbench sigue el
[contrato de transporte JSONL y cierre de turno](codex_jsonl_transport.md).

| Frontera | Entrada | Resultado y autoridad |
| --- | --- | --- |
| Decodificación | SSE incremental con límites de tiempo y tamaño y JSON UTF-8 sin claves repetidas | El relay correlaciona respuesta, índice de ítem cuando esté presente, modelo y petición. Comprueba profundidad, escalares y framing aunque parte del contenido se descarte después. |
| Semántica | Ítems de Responses y ecos del actor | Clasifica mensaje, razonamiento, llamada, resultado, referencia y variantes sin soporte. Valida los campos que tienen significado para Codex fijado o para Responses D1. Los deltas de progreso carecen de autoridad. |
| Proyección para Codex | Ítem de proveedor interpretado | Proyecta las posiciones definidas por los tipos Rust y conserva las señales Responses que D1 usa para acreditar el cierre. Aplica la misma proyección en `added`, `done` e inventarios. |
| Capacidades | Llamada directa visible, nombre, `call_id`, argumentos tipados y resultado del actor | Solo las capacidades del consentimiento D1 pueden reservarse. El RPC v2 acredita hilo, turno, tool, argumentos y llamada. El host cruza el RPC con la respuesta verificada, reclama la llamada una vez y registra su propio resultado. La ejecución conserva las comprobaciones de lease, proyecto, revisión medida, broker y worker separado. |
| Continuación | Prefijo de la petición previa, nuevos ítems completados y resultados locales | El prefijo se coteja íntegro en la vista de ecos tipados. La extensión conserva el orden atestiguado, las identidades exigidas, el texto, las anotaciones transmisibles y el resultado exacto de cada llamada. El POST se deriva de guía y tarea locales, ítems autorizados y resultados propios. |
| Egreso | Bytes construidos por el host | El ledger emite un permiso de un uso ligado a los bytes que construye. El relay coteja el permiso antes de conectar y lo consume bajo la autoridad del turno al escribir. El digest verifica integridad y la revisión opcional. El destino, cuenta, proveedor, modelo, esfuerzo, proyecto, hilo, turno, lease y revocación siguen sujetos a la autoridad de sesión. |
| Entrega y observación | Eventos SSE y terminal correlacionado | El relay retiene los eventos desde la primera llamada o delta de texto hasta admitir el terminal bajo la autoridad activa. Solamente libera llamadas autorizadas. La traza distingue terminal observado, admitido y escrito, y emite clasificadores fijos sin valores descartados. |

Codex interpreta los ítems finalizados en el evento `response.output_item.done`. Puede activar la ejecución nativa desde ese evento, mientras que `item/tool/call` pertenece a la ruta de herramientas dinámicas. Un filtro que actúe únicamente en ese RPC deja las herramientas nativas fuera del filtro de D1. El perfil ordinario de Workbench conserva su propia mediación MXC para las herramientas generales. La habilitación D1 conserva su catálogo acotado, con las operaciones de lectura, Bind/Lower, Run, anexo de README y comprobaciones fijas de Python y Git. [Decodificador SSE fijado](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/codex-api/src/sse/responses.rs#L376-L446) · [Despacho de `OutputItemDone`](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/stream_events_utils.rs#L316-L363) · [Esquema de llamada v2](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/app-server-protocol/schema/json/DynamicToolCallParams.json)

## Clasificación y decisiones

| Familia | Admisión y equivalencia | Límites |
| --- | --- | --- |
| Llamada de función | `name`, `call_id` y JSON de argumentos visibles. La ausencia, `null` y los valores documentados de caller directo y ejecución síncrona representan el mismo alcance. `id` identifica el ítem de Responses y `call_id` el enlace con el resultado y RPC. Codex puede generar el ID de ítem ausente o vacío. | Caller programático, asincronía, namespace operativo, argumentos cifrados poblados, estado final incompleto e ítems ejecutables fuera del catálogo quedan cerrados. Se cotejan IDs presentes y se rechaza la reutilización de `call_id` en el historial vivo. |
| Resultado de función | Texto o bloque único `input_text` equivalente al texto exacto del resultado creado por el host. El nombre opcional, cuando esté presente, debe corroborar la herramienta. | Se deniegan resultados del proveedor, resultados huérfanos, otro `call_id`, contenido de imagen/archivo y sustituciones. Codex registra los ítems del proveedor y después drena los resultados en orden de llamada. |
| Asistente | Conserva identidad, rol asistente, texto ordenado y fase `commentary`, `partial_answer` o `final_answer`. Ausencia y `null` dejan la fase sin especificar. Conserva `annotations` y `logprobs` presentes, incluidos arrays vacíos y elementos estructurados. | Las referencias remotas, adjuntos y sobres dentro de arrays reconocidos se pueden conservar en el resultado local. Cuando haría falta otro POST, bloquean antes de entregar herramientas. Los bloques multimedia, roles ajenos y variantes no tipadas quedan fuera de D1. |
| Razonamiento | Conserva el resumen visible. El permiso separado de v2 admite la retransmisión del sobre atestiguado y su identidad exacta en el mismo turno. | La ausencia de consentimiento, la falta de evidencia TLS y de terminal, el ID no preservable y el contenido privado poblado cierran la continuación. Un terminal sin continuación puede conservarse como resultado local. |
| Metadatos y extensiones | La proyección descarta propiedades ignoradas en la envoltura y en los bloques tipados. La atribución de `function_call` mantiene la proyección v6. En texto y razonamiento se conserva la atribución reconocida en la vista local de Codex. | La atribución entrante no acredita autoridad D1. El cliente personalizado descarta esa atribución en su POST, y el host construye su propia continuación. La validación de egreso examina los campos que se transmitirían. |

### Proyección común, texto e historial

Decodificación, proyección y autorización se comprueban por separado.
Un objeto adicional en una posición que Serde ignora se descarta tras
validar los límites de JSON. Las mismas claves dentro de
`annotations` o `logprobs` quedan en una posición consumida como
`Vec<Value>`. Se compara y conserva su estructura, distinguiendo
booleanos de números y evitando el redondeo de decimales. Un eco
con datos consumidos distintos del ítem atestiguado se deniega.
El contexto inicial de guía y tarea conserva sus reglas de admisión.
[Tipos de ítem y contenido](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/protocol/src/models.rs#L883-L912)

Para `message`, la ausencia de una fase conserva el fallback de Codex.
`response.output_text.delta` se vincula al mensaje abierto y,
cuando están presentes, a los IDs e índices suministrados por Responses.
El orden de bloques y el texto aplanado que vería Codex se cotejan
contra el mensaje completado. Un cierre de texto declarado y el inventario
terminal se cotejan por separado. Los snapshots incompletos conservan
ítems inertes proyectados y su estado diagnóstico. El sideband de
Responses conserva su contrato, incluidas señales de seguridad.
[SSE fijado](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/codex-api/src/sse/responses.rs#L376-L546)

En `message` y `reasoning`, el app-server puede conservar
`turn_id`, tiempo y atribución de contenido en su historial local.
Se preservan las opciones tipadas y se deja a Serde aplicar sus
defaults internos. D1 usa un hilo efímero y su propio hilo, turno,
revisión y permisos medidos. La atribución de Responses queda fuera de
estas pruebas de autoridad y del POST. Los estados Responses explícitos
de razonamiento se comprueban antes de sellar un sobre. El texto privado
se conserva localmente y su replay sigue fuera del alcance concedido.
[Tipos fijados](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/protocol/src/models.rs#L1003-L1116) · [Cliente fijado](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/client.rs#L1086-L1123)

La llamada con un sobre auxiliar del proveedor y argumentos completos en claro puede interpretarse según la operación visible cuando Codex descarta ese sobre para este proveedor. En un eco del actor el sobre de una llamada queda fuera de alcance. El permiso de v2 cubre exclusivamente `reasoning.encrypted_content` y se define abajo. [Tipos y pruebas de serialización fijados](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/protocol/src/models.rs#L1060-L1204) · [Preparación del POST en Codex](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/client.rs#L1050-L1167) · [Continuidad de herramientas](https://developers.openai.com/api/docs/guides/function-calling)

### Objeto auxiliar y diagnóstico de entrada

Responses documenta `type`, `id`, `name`, `call_id`, `arguments`, `status`,
`namespace`, `async` y `caller` para `function_call`. El tipo fijado de
Codex contempla además `encrypted_content`, `encrypted_function_args` e
`internal_chat_message_metadata_passthrough`. Para esta atribución
Serde admite ausencia, `null`, objeto y secuencia posicional de hasta
cuatro opciones. `turn_id` admite string y `create_time` número,
ambos opcionales. `content_item_kinds` y `content_item_metadata`
aplican `DefaultOnError` al valor completo de la opción. Serde ignora
`cell_id`, `executed_tool_calls`, `tool_calls_complete` y propiedades
adicionales. La proyección verifica el contenedor y los tipos cuyo
error impediría deserializar la llamada. Descarta toda la atribución,
incluidos los valores que Serde leería o trataría con su valor por
defecto. Se aplican los límites generales de bytes, profundidad, UTF-8
y JSON sin campos repetidos antes de esta transformación.
[Responses Create](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Tipos fijados](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/protocol/src/models.rs#L1003-L1042) · [Cliente fijado](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/client.rs#L1086-L1123)

### Proyección tipada de function_call

Desde v6, el relay construye el ítem SSE a partir de los campos de
`ResponseItem::FunctionCall` que conserva D1. Conserva el ID presente,
`call_id` y la cadena literal de argumentos. `caller`
y `async` se verifican antes de omitirlos porque Rust no los consume.
Una propiedad adicional de una llamada puede contener cualquier valor
JSON bien formado dentro de los límites. Una coincidencia anidada de
`caller`, `arguments` o `type: function_call` queda dentro de la
propiedad que Serde descarta. Los mismos campos en su posición operativa
se validan. La proyección alimenta el SSE y la correlación. El ledger
retiene una representación independiente con el nombre, `call_id` y
argumentos validados, y construye el historial desde esa evidencia y los
resultados locales. En el eco de una `function_call` se aplica el
mismo descarte a la vista previa al control de contenido transmisible
y al prefijo del historial. El egreso se construye desde el ledger,
con su validación independiente de bytes y procedencia.
[Tipo fijado](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/protocol/src/models.rs#L1134-L1158) · [Router fijado](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/tools/router.rs#L271-L305)

`ResponseFunctionToolCall` de openai-python confirma los campos
operativos de Responses y su modelo base permite propiedades adicionales.
El adaptador OpenCode separa variantes tipadas de ítems y de eventos.
Ambos aportan contexto de interoperabilidad. La equivalencia que usa D1
se demuestra con el deserializador SSE y el router de Codex fijado.
[ResponseFunctionToolCall](https://github.com/openai/openai-python/blob/main/src/openai/types/responses/response_function_tool_call.py)
· [BaseModel](https://github.com/openai/openai-python/blob/main/src/openai/_models.py)
· [Adaptador OpenCode](https://github.com/anomalyco/opencode/blob/740bd1d732fc857957f3d3ea1f1ce2c682d9b18e/packages/ai/src/protocols/open-responses.ts)

Una versión distinta de Codex requiere verificar otra vez el
deserializador, el router y la continuidad antes de admitirla. Una
variante que altere el tipado, la identidad, la autoridad o la
correlación permanece bloqueada hasta demostrar su equivalencia.

El relay comprueba la correlación de entrada de `added`, los eventos
de argumentos y `done`. Un argumento parcial debe ser un prefijo del
final y un cierre de argumentos debe coincidir literalmente. El relay
preserva los índices y el orden, y exige que el ID suministrado en
`added` se conserve en `done`. Al contrastar `response.completed.output`
también coteja la cadena literal, las identidades y los datos opacos
tipados. Las variantes nulas y vacías admitidas para opciones conservan
las equivalencias ya acreditadas. La retención se mide en bytes SSE
recibidos, incluido el framing, y además rigen los límites de evento,
profundidad y tiempo. Un fallo o un cierre incompleto descarta lo
retenido y excluye las llamadas del snapshot que recibe Codex.
[Eventos de argumentos](https://developers.openai.com/api/reference/resources/responses/streaming-events#response-function-call-arguments-delta) · [Decodificador fijado](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/codex-api/src/sse/responses.rs#L376-L546)

El [corpus independiente](../../tests/fixtures/codex_d1_function_call_extensions.json)
incluye objetos, arrays, cadenas, números, booleanos y nulos con claves
generadas en ejecución. Incluye textos y estructuras que parecen
declaraciones operativas en posiciones que Serde ignora. La prueba diferencial ejecuta
el binario fijado con Responses sintético, en una rama con la carga
original y otra con la proyección D1, ambas por TLS en loopback. Mantiene el mismo perfil, herramienta
inerte, esfuerzo e hilo efímero. Compara las llamadas por `call_id`,
las continuaciones anteriores al proyector de egreso y los terminales.
Los IDs explícitos se confrontan literalmente. Los IDs generados de
resultado se verifican por su correspondencia estable y única con
`call_id`. Ambas rutas atraviesan la deserialización real de
`ResponseItem` en `output_item.added` y `output_item.done`. Los
controles negativos en posiciones operativas y de correlación verifican
ausencia de efectos y de continuaciones.
[Prueba diferencial](../../tests/test_codex_siwc_native_wire.py)

Las notificaciones experimentales de ítem registrado en las pruebas
confirman qué opciones del original lee Rust y qué sello local se
crea en la rama proyectada. El piloto D1 usa hilo efímero. Codex
elimina la atribución al reconstruir el POST para el proveedor
personalizado y sus herramientas dinámicas se registran con
`NativeReview::Disabled`. El router solo retiene el ítem completo
para revisión nativa cuando una herramienta la requiere. Las llamadas
nativas carecen de la autorización de catálogo de D1.
[Registro de historial](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/session/mod.rs#L3718-L3759)
· [Proveedor personalizado](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/client.rs#L1086-L1115)
· [Registro de herramientas](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/tools/registry.rs#L477-L490)

La traza de llamadas registra fase, posición, decodificación, presencia y
proyección de atribución y validación de catálogo por
`d1-function-item`. `relay-finished` cuenta los ítems finalizados
escritos al socket, además de sus estados de terminal. El RPC registra
aparte la admisión o denegación de la herramienta. Los diagnósticos
conservan categorías, posiciones y cantidades acotadas, sin claves
adicionales, valores ni cuerpos. El exportador conserva las etiquetas
fijas del contrato v3 únicamente al leer recibos de esa versión.

`provider_terminal` indica un terminal SSE observado en los bytes
recibidos. Después de una denegación se inspecciona el resto del bloque
ya leído solo para clasificar terminales. `accepted_terminal` indica que
el relay validó el terminal y `terminal` que terminó de escribirlo a
Codex. Si el terminal estaba en bytes que no se llegaron a leer, su
recepción queda indeterminada. El terminal de app-server y el resultado
Qt tienen recibos propios.

### Puertas comunes de ejecución

El resolver de modelos en `core` adquiere el rol de ejecución local
antes de descubrir o importar módulos, incluso cuando hay caché. La
reserva del rol de host de credenciales usa el mismo bloqueo. El host
autenticado conserva la edición y la inspección declarativa. Bind/Lower
y Run usan el Scientific Worker bajo la identidad aislada medida.

La ruta de ciencia toma un carril exclusivo, valida el consentimiento y
el lease actuales, y registra su señal de revocación antes de abrir la
sesión. Para una herramienta del agente también exige el RPC correlacionado
y consume una apertura por `call_id`. El runtime comprueba identidad,
broker, proyecto y permiso. El despacho coteja una instantánea inmutable
de los argumentos y los insumos fijados. El Job de Windows vigila el
consentimiento y el lease junto con el broker durante el comando. Los
resultados están sujetos a una última comprobación. El lease de la ruta
local de ciencia se comprueba sin solicitar renovación al proveedor.

El modo instalado de confirmación lee `turn_requirements` del manifiesto
protegido `d1-authority.json`. Verifica el esfuerzo, el carácter efímero
del hilo y las dos elecciones de proyecto, retransmisión cifrada y
revisión por POST. La puerta de `turn/start` es la misma si el botón,
Ctrl+Enter o el controlador originan la solicitud. Comprueba MXC, la
tarea exacta, los ajustes, el lease y la autoridad de proyecto antes de
reservar, y mantiene la autoridad hasta escribir el RPC. Las sesiones
de preflight y ciencia carecen del permiso de despacho. Tras reservar,
un resultado incierto del transporte conserva el cupo consumido.

## Calificación requerida

El transporte HTTP fijado elimina los IDs legacy sin prefijo del eco. El
relay conserva la procedencia del ID observado y exige identidad exacta para
los IDs con prefijo. En el POST conserva el ID observado en todo razonamiento
que puede continuar, como exige Responses. La identidad de llamada se
conserva siempre mediante `call_id`. Los valores nulo, vacío y `functions`
del namespace corresponden al mismo router directo en Responses. El RPC v2
verifica la identidad del handler registrado según su propio esquema. Un
terminal con `end_turn=false` puede autorizar una extensión atestiguada sin
herramientas. [Normalización de IDs](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/client.rs#L1175-L1184) · [Pruebas de namespace](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/tools/router_tests.rs#L340-L381)

La correlación de modelo comprueba las cabeceras HTTP del proveedor, las
cabeceras dentro del SSE y el modelo del terminal antes de sellar. Los
escalares Unicode y el límite de contenedores de serde se comprueban al
decodificar, incluso en valores auxiliares. Así un terminal malformado a
ojos de Codex queda fuera de la evidencia que habilita llamadas.
[Lectura del modelo y procesamiento SSE](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/codex-api/src/sse/responses.rs)

El recibo de D1 distingue el terminal reconocido del proveedor
(`provider_terminal`) del terminal entregado (`terminal`). Un fallo de
autoridad al sellar se atribuye al proveedor entrante y registra
`siwc_d1_stream_terminal_authority`, junto con el estado de conexión y
escritura que ya tenía esa petición.

El corpus independiente alimenta las pruebas de contrato y de app-server real mediante el proveedor sintético existente. Las mutaciones cambian una propiedad a la vez y verifican la presencia o ausencia de ejecución y escrituras. Las trazas se escriben en el punto de decisión y su exportación proyecta diagnósticos permitidos aun cuando el último registro esté incompleto. Los ensayos D1 usan un candidato nuevo, invitados IPv4 e IPv6 independientes, la copia de trabajo LTI y las cinco tablas de P1-C. Los recibos se vinculan al código, esquema, binario y ZIP concretos.

| Contrato | Positivo representativo | Negativo representativo | Referencia principal |
| --- | --- | --- | --- |
| SSE, orden y terminal | CRLF partido entre lecturas, deltas, varios índices, snapshot terminal equivalente y `end_turn=false` | JSON repetido, truncado o ilegible en serde, índices conflictivos, estado y salida discordantes, modelos de cabecera y terminal cruzados | [Eventos Responses](https://developers.openai.com/api/docs/guides/streaming-responses) · [SSE fijado](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/codex-api/src/sse/responses.rs) |
| Llamada, alias y argumentos | Identidades opcionales, caller directo, variantes vacías y nulas, namespaces equivalentes, orden JSON alternativo, atribución válida poblada | Caller programático, asincronía activa, namespace operativo, nombre o argumentos ajenos, identidad reutilizada, argumentos cifrados poblados o atribución que Serde rechaza | [Responses Create](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Tipos fijados](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/protocol/src/models.rs) |
| Texto y razonamiento | Comentario, fase ausente, texto final tras ocho POST, anotaciones estructuradas, resumen identificado y sobres completados con consentimiento | Cambio de fase, texto, ID, orden, valor tipado o bytes del sobre, recurso en metadata con continuación, razonamiento ajeno o incompleto | [Corpus de mensajes](../../tests/fixtures/codex_d1_message_fields.json) · [Preparación del historial](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/client.rs#L1050-L1184) |
| Herramienta y continuidad | Varios RPC dinámicos, coincidencia por `call_id`, respuesta textual o bloque unitario, resultados en el orden que Codex registra | Resultado huérfano o sustituido, nombre opcional en conflicto, referencia, intento de ejecutar una llamada nativa fuera de D1 | [Esquema de respuestas v2](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/app-server-protocol/schema/json/DynamicToolCallResponse.json) · [Drenaje de resultados](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/session/turn.rs#L2684-L2705) |
| Sesión y egreso | Tarea y guía medidas, prefijo JSON íntegro, permiso de un uso, progreso con consentimiento de sesión | Petición reconstruida con un digest propio, otro proyecto/cuenta/hilo, cambio de historial, revocación y corte antes de escribir | [Límites SIWC](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) · [Corpus independiente](../../tests/fixtures/codex_responses_0_167_1.json) |

El corpus se usa en las pruebas de componente, en el proveedor de la prueba
nativa y en el controlador de invitados. El fichero define las muestras y
mutaciones de Responses. Los scripts verifican separadamente el resultado del
RPC v2, la proyección de continuidad y el contenido recibido en el loopback.
La [calificación del piloto](../validation/p1_private_authenticated_pilot.md#n-compatibilidad-de-protocolo-y-autorización-d1) identifica la fuente y los recibos.

## Continuidad cifrada autorizada

SIWC sobre HTTP exige `store: false`, `stream: true` y el contexto
necesario en `input`. Para continuar a partir de una respuesta que contiene
razonamiento cifrado, Responses requiere el ítem completado con su sobre.
El API puede incluirlo aunque se omita `include`. La fuente es
`response.output_item.done`, ya que el sobre de `output_item.added` puede
estar incompleto. Codex 0.167.1 conserva el sobre de `Reasoning` al
construir el historial para el proveedor personalizado, pide el valor
legacy en `include` y elimina los IDs legacy sin prefijo. Un terminal
local que no requiere otro POST carece de necesidad de replay.
[SIWC](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) · [Responses Create](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Razonamiento stateless](https://developers.openai.com/api/docs/guides/reasoning#preserve-reasoning-without-stored-responses) · [Cliente HTTP fijado](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/client.rs#L1086-L1184).

El relay declara el catálogo local al inicio de `input` en un único
`additional_tools` de desarrollador, agrupado bajo el namespace
`functions`. Esa forma cumple el requisito de SIWC y sigue Responses Lite
del cliente fijado. El host construye ese catálogo de las mismas cinco
operaciones medidas y descarta las declaraciones que le entrega el actor.
[Construcción de Responses Lite](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/client.rs#L1047-L1085) · [Agrupación de herramientas fijada](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/tools/src/tool_spec.rs#L95-L140) · [SIWC](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations).

| Frontera | Condición para la retransmisión |
| --- | --- |
| Consentimiento | El control separado de Workbench nace desmarcado. La elección pertenece a la sesión de proyecto, cuenta y modelo activos y solo se usa en un turno D1 efímero. Las capacidades de herramientas siguen su propio catálogo y comprobaciones. |
| Origen | El relay comprueba TLS con verificación de cadena y nombre para el origen fijo de Responses. La respuesta se vincula al permiso de escritura de un uso del POST corriente. Identidad de respuesta e inventario se cotejan al completar el SSE bajo la misma autoridad activa. |
| Ítem | Se conservan `type`, `id` estable, `summary` ordenado y `encrypted_content` exacto. El actor debe devolver el mismo ítem en su posición. Solo se normalizan metadatos opcionales cuya equivalencia admite Codex, como el estado completado de salida y el campo `content` vacío. El texto de razonamiento privado poblado queda fuera de alcance. |
| Historial | El contexto conserva los ítems atestiguados en el orden de Codex y los resultados locales que les siguen. Cada continuación puede incluir los sobres ya autorizados del mismo turno. Un turno nuevo, revocado o cerrado pierde sus pruebas de procedencia. |
| Egreso | El host reconstruye el cuerpo a partir del ledger y verifica otra vez la autoridad de sesión y el par TLS justo antes de escribir. Un hash comprueba integridad del POST. La procedencia depende de la conexión autenticada, la correlación y el cotejo exacto. |
| Observación | El diagnóstico registra cantidades, decisión, verificación TLS y reglas de denegación. El recibo de aprobación omite el digest de los POST con sobres. La revisión manual muestra una vista con los sobres ocultos y mantiene en memoria el digest del cuerpo exacto para verificar la decisión. |

El límite total de bytes del POST sigue aplicándose al historial cifrado.
TLS autentica el origen y protege el transporte. El significado y el
contenido del sobre siguen bajo la responsabilidad de Responses. Workbench
trabaja con el valor UTF-8 como dato opaco y mantiene las evidencias de
replay en memoria del turno. El cierre retira sus referencias, con las
limitaciones de la memoria de proceso y los riesgos residuales de Windows
ya aceptados.

El [corpus de continuidad cifrada](../../tests/fixtures/codex_d1_reasoning_replay.json)
fija los ítems finalizados, sus bytes, un fragmento parcial distinto y
las secuencias esperadas de IDs por POST. La CA desechable pertenece
solo a los contextos SSL de las pruebas en loopback. Las pruebas
rechazan certificado no confiable, nombre incorrecto, cifrado sin
verificación, HTTP en claro, revocación entre handshake y escritura,
terminal discordante y sobres sin atribución.
