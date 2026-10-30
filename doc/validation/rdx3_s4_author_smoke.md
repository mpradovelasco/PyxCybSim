# RDX3 S4 — Protocolo de smoke del autor

Fecha: 2026-10-30. **S4-UX1: AUTHOR SMOKE PENDING. Ejecutar después de la
revisión independiente de la corrección UX1.** El autor inició el smoke S4 y
detectó problemas de usabilidad; esta revisión prepara su repetición y no registra
aceptación funcional ni publicación.
Véase el [informe técnico](rdx3_s4_integrated_qualification.md).

## Inicio reproducible

Desde PowerShell, en el checkout principal y con el mismo `om_env`, ejecutar:

```powershell
Set-Location -LiteralPath 'C:\DesarrolloyDatos\Areas\ProyectosNoFinanciados\SciSimulationIDE\PyxCybSim'
& 'C:\Users\usuario\anaconda3\Scripts\conda.exe' run --no-capture-output -n om_env python tools/agent/run_monitored.py --label s4ux1_author_smoke --review-after 300 --expected-max-duration 1800 --hard-timeout 1920 -- python tools/agent/rdx3_source_smoke.py --session-root notes/agent-runs/2026-10-30/s4-author-smoke-ux1-v1 --launch --seconds 1800
```

El comando abre **la ventana principal real de Workbench**, con el proyecto
sintético `notes/agent-runs/2026-10-30/s4-author-smoke-ux1-v1/project`. Inyecta
únicamente el servicio/proveedor falso mediante las interfaces existentes;
Sources, Preview, consentimiento, cliente, caché, workflows y GUI son los reales.
No usa credenciales ni realiza HTTP, embeddings, kernels o simulaciones.
La ruta visual `https://fixture.invalid` representa una ruta remota falsa para
probar el consentimiento; no es un destino de red operativo.

La configuración, caché, historial y `private-layout.ini` quedan bajo ese
directorio de sesión. El arnés toma snapshots nativos de QSettings antes y
después y exige `QT_SETTINGS_GUARD=UNCHANGED`. Cerrar la ventana termina el
comando; a los 30 minutos se solicita su cierre. No abrir proyectos privados
ni cambiar el perfil del arnés. Para una repetición totalmente nueva usar
otro nombre de sesión, por ejemplo `s4-author-smoke-ux1-v2`; no borrar evidencias
del primer smoke S4.
El relanzamiento conserva ediciones de archivos existentes y repone únicamente
archivos sintéticos ausentes: hacer los casos de ausencia sin relanzar.

## Qué significa cada estado

Resaltar una fila solo permite verla. Marcar su casilla la selecciona para la
próxima pregunta. **Read locally** lee el archivo guardado; no lo añade a Memory
ni lo envía. **Included in current Preview** aparece después de preparar la
petición. **Sent · See Audit** exige evidencia de una operación; no certifica
entrega remota completa. Los contadores de la parte superior distinguen estos
pasos. Desmarcar excluye el archivo e invalida Preview, conservando la lectura
local anterior. Memory es una función independiente.

La lista principal y el panel inferior se separan mediante una barra que puede
arrastrarse. Abajo, **Saved text** muestra el texto legible, **Related files** las
sugerencias y **Technical details** los hashes, extensiones, omisiones y políticas
de descubrimiento. Las rutas largas se pueden desplazar horizontalmente y ver
completas en la ayuda al pasar el puntero.

## Recorrido (aproximadamente 15 minutos)

Registrar cada fila como PASS / FAIL / NOT RUN; no convertir NOT RUN en PASS.
Los nombres entre comillas corresponden a controles comprobados en la aplicación.

| Paso y acción | Resultado esperado |
|---|---|
| 1. Abrir Assistant con `Ctrl+Alt+A`. Elegir **Details / settings → Sources…**, pulsar **Discover**. | Aparece una lista amplia, el proyecto y los contadores. Todos los archivos están sin marcar. Los límites y el alcance incompleto se consultan en **Technical details → Discovery policy**. Ajustar la barra entre lista y detalle; comprobar comodidad a la escala de pantalla propia. |
| 2. Filtrar `core/original.py`, resaltar la fila y luego marcarla con Espacio. Pulsar **Read locally**. | Resaltada: Not selected, ningún contenido leído. Marcada: Selected · Not read; Review in question está deshabilitado y se pide lectura explícita. Tras leer: Read locally · Ready for Preview; el texto aparece primero en **Saved text**, sin hashes por delante. Sent y Memory siguen en cero. No se ejecuta el `raise`. La evidencia contractual está en Technical details. |
| 3. Borrar el filtro. Abrir **Related files**, resaltar INTERNAL `core.related` y pulsar **Select related file (no read)**. | Se marca `core/related.py`, sigue sin leer y la indicación pide Read locally. Related files dispone del panel inferior completo, ampliable arrastrando la barra. No se lee automáticamente. UNKNOWN `unknown_s4_dependency` es informativo y no bloquea el análisis. Desmarcar related para continuar solo con original. |
| 4. Pulsar **Review in question**, escribir una pregunta breve y pulsar **Review / Preview** junto al resumen Sources de la pregunta. | Se vuelve a Conversation con foco en la pregunta. El resumen distingue Sources de Memory. Sin pregunta escrita no se inventa una. Review / Preview abre **Review / Audit → Exact preview** mediante la preparación existente, sin consentimiento ni envío automático. Sources muestra Included in current Preview y contador 1; Sent sigue 0. El contexto contiene original, sin `RELATED_BODY_S4`. |
| 5. Desde Conversation pulsar **Send**, inspeccionar la confirmación y elegir **Do not send**. Preparar otra vez y confirmar con **Send this request**, exclusivamente en este arnés falso. | Al declinar: pregunta conservada, Preview caducado, contador In Preview vuelve a 0, ningún nuevo archivo `fake-inputs/payload-*.json`. Al confirmar: respuesta `S4 FAKE`, entrada falsa nueva sin red. Sources muestra Sent · See Audit; Audit conserva los metadatos de operación y `delivery_not_attested`. |
| 6. Comparar `arguments.user` del JSON falso con `serialized_messages.user` de Exact preview (decodificando el JSON), y los fragmentos/omisiones. Inspeccionar **Last result details / Execution records**. | Mismo texto realmente utilizado. `user_sha256` es el hash de esos argumentos; no es un recibo de entrega. Al repetir exactamente una preparación con caché, puede aparecer `cache_reuse_no_new_dispatch`: no debe inventarse una nueva transmisión. Una pregunta de seguimiento cambia el diálogo y puede impedir un cache hit. |
| 7. Cancelar la preparación pendiente. En Sources desmarcar original y leer, de uno en uno, `models/source.modelspec`, `experiments/run.experimentspec`, `models/derived.py`, `experiments/saved.ipynb` y `core/broken.py`. Usar Review in question y Review / Preview. | Se ve el tipo comprensible antes del texto: modelo/experimento declarativo, Python derivado o notebook guardado. La autoridad y frescura exactas siguen en Technical details. Notebook conserva celdas guardadas; `OMITTED_OUTPUT_S4` se omite. Python inválido sigue legible. No se ejecuta nada. Desmarcar cada fuente anterior. Probar también dos fuentes marcadas y leídas: un único Preview con ambas; desmarcar una invalida ese Preview. |
| 8. Solo original marcado y leído: preparar Preview. Desde un editor guardar un cambio pequeño en `project/core/original.py`. Intentar confirmar el Preview anterior. | El control de vigencia lo rechaza, no aumenta el número de entradas falsas y se elimina la inclusión del Preview vigente. No se promete vigilancia instantánea: se comprueba al preparar/usar. Cancelar, volver a Sources, Read locally y preparar: revisión nueva, hash visible bajo demanda. |
| 9. Leer `core/unavailable.py`, preparar y renombrarlo a `unavailable.py.hold` con el editor/gestor de archivos. Intentar usar el Preview anterior. Cancelar, volver a Sources y pulsar **Recheck files**. | Rechazo sin envío ni sustituto; estado comprensible Unavailable · Restore access · Read again, con UNAVAILABLE exacto en Technical details. Restaurar el nombre, Read locally y preparar: recuperación. UNKNOWN del paso 3 sigue siendo una sugerencia informativa, no un permiso. |
| 10. Dejar original en Sources y en Conversation seleccionar Task **Explain**; elegir ese mismo original como fuente del workflow mediante **Choose source / destination…**. Preparar/Send. Repetir como Question adjuntando original con **Attach…**. | Ambas duplicaciones Sources/target y Sources/attachment se rechazan con `source_context_overlap_or_unverifiable_choose_one`, sin nuevo archivo falso. Quitar un canal explícitamente y reintentar. Para Explain/Review válido usar `core/target.py` como target y original en Sources: resultado y sección **Provenance / diagnostics** de Audit contienen evidencia Sources. |
| 11. Usar Tab/Shift+Tab, Espacio en candidatos y botones; salir de Sources con Alt+Left. Durante una preparación pulsar Cancel. Enfocar Assistant, pulsar Escape y reabrir con Ctrl+Alt+A. | Controles accesibles, sin envío por navegar; petición cancelada, UI utilizable al reabrir, sin resultado tardío presentado como completado. Valorar legibilidad y foco a la escala de pantalla del autor. |
| 12. Cerrar la ventana principal. | Comando termina exit 0; snapshots `qsettings-before.json`/`qsettings-after.json` iguales y log `QT_SETTINGS_GUARD=UNCHANGED`. |

El envío falso de Explain/Review acredita integración, no calidad de análisis
científico. La matriz automatizada comprueba cache hit y cancelaciones/reintentos
deterministas; este recorrido humano no debe forzar esas condiciones mediante
cambios de política o proveedores reales. No modificar QSettings ni credenciales.

## Registro y decisión

Guardar una copia cumplimentada bajo el directorio de sesión con: SHA revisado
(`git rev-parse HEAD`), fecha, escala/resolución, comando, log, pasos PASS/FAIL/
NOT RUN y nombres de entradas falsas relevantes. Para una incidencia registrar
el paso, selección exacta, cambio de archivo, acción, resultado esperado/observado,
diagnóstico literal y una captura si ayuda. Conservar los archivos sintéticos
modificados para reproducirla. No adjuntar datos privados.

La decisión del autor debe indicar explícitamente **AUTHOR SMOKE PASS** o
**AUTHOR SMOKE FAIL**, sus límites y el SHA probado. Ni el ejecutor técnico ni
el proveedor falso pueden conceder esa aceptación. C3 permanece **OPEN /
UNIMPLEMENTED / NOT WAIVED**; publicación y promoción a main requieren autoridad
separada.
