# Frontera de Responses del piloto D1

## Autoridad y evidencia de partida

El contrato `d1-responses/codex-0.167.1/v1` cubre el relay administrado del piloto D1, con Responses HTTP en streaming y el app-server oficial por stdio. El tag anotado `rust-v0.167.1` apunta al commit `0a94398fa60c4fac0e7659e4213a0a36e613dd46`. Las declaraciones científicas, el módulo generado, los servicios del Scientific Worker y las fronteras de proceso, escritorio y red conservan sus contratos. [Release de Codex](https://github.com/openai/codex/releases/tag/rust-v0.167.1) · [Límites SIWC](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations) · [Configuración SIWC de app-server](https://developers.openai.com/siwc/token-sharing-open-source/codex-app-server)

El último recibo autenticado de Scope RC3 sitúa `siwc_d1_content_tool_fields` en `provider_item` tras un primer `response.completed`. `_conversation_item` mezclaba la clasificación del formato de entrada, la decisión sobre argumentos de proyecto y la reconstrucción del historial. También se usaba al llegar `item/tool/call`, después de que Codex ya hubiera recibido los eventos del proveedor. La lista de campos mezclaba Shapes de Responses, campos que Rust descarta y campos que Rust conserva. El nombre y el tipo del campo real quedaron indeterminados. Las variantes del corpus únicamente prueban sus propios casos. [Recibo de Scope RC3](../validation/p1_private_authenticated_pilot.md#m-recuperación-de-alcance-autenticado-d1)

## Interfaces y fronteras

| Frontera | Entrada | Resultado y autoridad |
| --- | --- | --- |
| Transporte | SSE incremental con límites de tiempo y tamaño, JSON UTF-8 sin claves repetidas, eventos parciales y terminales | El relay correlaciona respuesta, índice de ítem cuando esté presente, modelo y petición. Los deltas de progreso carecen de autoridad. El relay retiene el primer evento ejecutable y los siguientes hasta verificar `response.completed`, incluido el inventario de salida cuando el proveedor lo suministra. |
| Protocolo | Ítems finalizados del proveedor y ecos del actor | Clasificación pura de mensaje, razonamiento, llamada, resultado, referencia o variante sin soporte. Las representaciones equivalentes tienen la misma proyección. Una denegación identifica dirección, familia, regla y tipo estructural con vocabulario fijo. |
| Capacidades | Llamada directa visible, nombre, `call_id`, argumentos tipados y resultado del actor | Solo las capacidades del consentimiento D1 pueden reservarse. El RPC v2 acredita hilo, turno, tool, argumentos y llamada. El host cruza el RPC con la respuesta verificada, reclama la llamada una vez y registra su propio resultado. La ejecución conserva las comprobaciones de lease, proyecto, revisión medida, broker y worker separado. |
| Continuación | Prefijo de la petición previa, nuevos ítems completados y resultados locales | El prefijo se coteja íntegro. La extensión conserva el orden atestiguado por Codex, las identidades de llamada y el texto exacto de cada resultado. El POST se deriva de guía y tarea locales, ítems autorizados y resultados propios. |
| Egreso | Bytes construidos por el host | El ledger emite un permiso de un uso ligado a los bytes que construye. El relay coteja el permiso antes de conectar y lo consume bajo la autoridad del turno al escribir. El digest verifica integridad y la revisión opcional. El destino, cuenta, proveedor, modelo, esfuerzo, proyecto, hilo, turno, lease y revocación siguen sujetos a la autoridad de sesión. |

Codex interpreta los ítems finalizados en el evento `response.output_item.done`. Puede activar la ejecución nativa desde ese evento, mientras que `item/tool/call` pertenece a la ruta de herramientas dinámicas. Un filtro que actúe únicamente en ese RPC deja las herramientas nativas fuera del filtro de D1. El perfil ordinario de Workbench conserva su propia mediación MXC para las herramientas generales. La habilitación D1 conserva su catálogo acotado, con las operaciones de lectura, Bind/Lower, Run, anexo de README y comprobaciones fijas de Python y Git. [Decodificador SSE fijado](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/codex-api/src/sse/responses.rs#L376-L446) · [Despacho de `OutputItemDone`](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/stream_events_utils.rs#L316-L363) · [Esquema de llamada v2](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/app-server-protocol/schema/json/DynamicToolCallParams.json)

## Clasificación y decisiones

| Familia | Admisión y equivalencia | Límites |
| --- | --- | --- |
| Llamada de función | `name`, `call_id` y JSON de argumentos visibles. La ausencia, `null` y los valores documentados de caller directo y ejecución síncrona representan el mismo alcance. `id` identifica el ítem de Responses y `call_id` el enlace con el resultado y RPC. Codex puede generar el ID de ítem ausente o vacío. | Caller programático, asincronía, namespace operativo, argumentos cifrados poblados, estado final incompleto e ítems ejecutables fuera del catálogo quedan cerrados. Se cotejan IDs presentes y se rechaza la reutilización de `call_id` en el historial vivo. |
| Resultado de función | Texto o bloque único `input_text` equivalente al texto exacto del resultado creado por el host. El nombre opcional, cuando esté presente, debe corroborar la herramienta. | Se deniegan resultados del proveedor, resultados huérfanos, otro `call_id`, contenido de imagen/archivo y sustituciones. Codex registra los ítems del proveedor y después drena los resultados en orden de llamada. |
| Asistente | Conserva texto visible y fase `commentary`, `partial_answer` o `final_answer`. Ausencia y `null` dejan la fase sin especificar. Los arrays vacíos de anotaciones y logprobs no añaden contexto. | Las anotaciones pobladas, el replay opaco y otros bloques requieren contrato de transformación propio para una continuación. |
| Razonamiento | Conserva el resumen visible. El contenido de razonamiento y su sobre se clasifican de forma explícita. | El contrato stateless exige el sobre para reproducir el razonamiento que lo contiene. El consentimiento D1 vigente excluye el egreso opaco. Si el turno exige continuar con ese ítem, se deniega con causa específica. Un terminal sin continuación puede conservarse como resultado local. |
| Metadatos y extensiones | Las formas vacías que Rust serializa y elimina para este proveedor se normalizan cuando su vacío está acreditado. | Metadatos con atribución, referencias, variables ambientales y campos desconocidos se clasifican sin valores y quedan fuera de la proyección. El campo desconocido se comunica por familia y tipo estructural. |

La llamada con un sobre auxiliar del proveedor y argumentos completos en claro puede interpretarse según la operación visible cuando Codex descarta ese sobre para este proveedor. En un eco del actor el sobre queda fuera de alcance. Las razones para preservar `reasoning.encrypted_content` son distintas: el cliente fijado conserva el campo en el historial, el proveedor lo documenta para la continuidad stateless y el consentimiento actual carece de esa autorización. El bloqueo explícito reemplaza la retirada silenciosa del sobre de razonamiento. [Tipos y pruebas de serialización fijados](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/protocol/src/models.rs#L1060-L1204) · [Preparación del POST en Codex](https://github.com/openai/codex/blob/0a94398fa60c4fac0e7659e4213a0a36e613dd46/codex-rs/core/src/client.rs#L1050-L1167) · [Responses create](https://developers.openai.com/api/reference/resources/responses/methods/create) · [Responses retrieve](https://developers.openai.com/api/reference/resources/responses/methods/retrieve) · [Continuidad de razonamiento](https://developers.openai.com/api/docs/guides/reasoning#preserve-reasoning-without-stored-responses) · [Continuidad de herramientas](https://developers.openai.com/api/docs/guides/function-calling)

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

El corpus independiente alimenta las pruebas de contrato y de app-server real mediante el proveedor sintético existente. Las mutaciones cambian una propiedad a la vez y verifican la presencia o ausencia de ejecución y escrituras. Las trazas se escriben en el punto de decisión y su exportación proyecta diagnósticos permitidos aun cuando el último registro esté incompleto. Los ensayos D1 usan un candidato nuevo, invitados IPv4 e IPv6 independientes, la copia de trabajo LTI y las cinco tablas de P1-C. Los recibos se vinculan al código, esquema, binario y ZIP concretos.
