# Usar el Assistant

Abre **Assistant** desde la barra del Workbench o con **Ctrl+Alt+A**.
Usa **Dock / Undock Assistant** para acoplar o separar el panel. Puedes
abrir varios turnos en una conversación o cambiar entre conversaciones
activas con **Conversations**. **F1** ofrece ayuda sobre la página actual.
Esta guía está en **Help → Workbench Help → Assistant**. Consulta las
[instrucciones de inicio del Workbench](launch.md).

## Hacer una pregunta

1. Selecciona **Question**, el perfil y el modelo. En **Assistant settings**
   puedes elegir la **Persona** y, en los ajustes avanzados de contexto,
   añadir instrucciones de sistema para la solicitud. El asistente registra
   la procedencia de estas instrucciones. Para elegir las rutas y guardar
   los cambios persistentes, abre **Manage LLM profiles**.
2. Escribe la pregunta. Adjunta evidencia solo si corresponde. Pulsa
   **Prepare / Review** y abre **Context Preview** para leer los fragmentos,
   las tablas y las omisiones. Consulta **Exact Preview** para revisar el
   contenido serializado, los pasos, los destinos y el presupuesto efectivo.
   Ambas vistas corresponden a la misma preparación.
3. Pulsa **Send**. En una etapa remota, revisa el destino y autoriza el
   envío mostrado o elige **Do not send**. Cambiar el perfil, el modelo
   o la evidencia exige preparar de nuevo. Al terminar, revisa la ruta
   efectiva y los registros en **Review / Audit**.

La generación produce respuestas. Los *embeddings* convierten textos o
consultas en vectores para recuperar evidencia. Configura cada operación
con su propio proveedor, modelo y ruta. **LOCAL** usa un servidor de
confianza en tu equipo o red privada. **CLOUD** usa rutas remotas.
**HYBRID** combina una operación local y una remota. La aplicación
evalúa las políticas de usuario, proyecto y perfil y solicita autorización
para las etapas remotas aplicables. Los servidores y modelos se configuran
por separado. Algunos proveedores requieren un SDK opcional.
Consulta [LLM profiles](assistant-profiles.md) y la
[guía de credenciales](provider-credentials-worktrees.md).

## Fuentes, resultados y documentos

- **Sources** permite seleccionar archivos del proyecto y leerlos con
  **Read locally**. Comprueba qué fragmentos llegaron al Preview.
  Puedes seleccionar evidencia explícita para RAG en **Show advanced context /
  RAG settings**. Revisa por separado **Build index**, **Embed query** y
  el envío de generación. Consulta los fragmentos recuperados, sus
  referencias y las omisiones antes de enviar.
- Para comentar un resultado ya calculado, selecciona la tabla en
  **Monitor** y pulsa **Add to Assistant Sources**. En **Sources** también
  puedes usar **Attach dataset…** para adjuntar un CSV, TSV o un registro
  externo compatible. **Declare unit…** permite registrar una unidad como
  declaración del usuario. Revisa las filas y campos admitidos en
  **Context Preview**. Distingue metadatos registrados, declaraciones del
  usuario, inferencias justificadas y datos de origen desconocidos. Una
  captura o huella de un archivo acredita el contenido leído. Para atribuirlo
  a una ejecución histórica hace falta evidencia del productor. Si el origen
  es parcial, conserva esa incertidumbre al interpretar el resultado.
  Consulta [Results in the Monitor](monitor.md).
- **Research** requiere permiso separado para las consultas públicas y para
  las recuperaciones que queden fuera del permiso concedido. Revisa qué
  términos salen y a qué destino. Tras descargar un PDF público, elige las
  páginas físicas, pulsa **Extract selected pages** y confirma qué texto
  quieres añadir. Visualizar una página solo permite inspeccionarla. Una
  página de imagen puede carecer de texto extraíble. El lector carece de
  OCR. Comprueba las páginas incluidas y omitidas antes del envío al modelo.
  Consulta [Assistant page workflows](assistant-workflows.md).

## Explicar, revisar y proponer cambios

En **Standard**, selecciona una fuente guardada `.modelspec` o
`.experimentspec` para explicar, revisar o refinar. Para crear una
propuesta, elige un destino nuevo. En **Advanced** puedes trabajar además
con Python o notebooks de tu propiedad. Para crear o refinar estos últimos,
confirma la propiedad en **Assistant settings**. Cuando el artefacto es un
derivado protegido, trabaja sobre su declaración o, si procede, crea una
copia independiente con **Detach Copy** en Advanced. Consulta los flujos
[Standard](standard-workflow.md) y [Advanced](advanced-workflow.md).

Lee el candidato, el diff, los diagnósticos y el estado de la fuente
guardada. Si la fuente cambió, prepara una revisión nueva. Las
comprobaciones locales del candidato son estáticas y se vinculan a su
huella. Verifica el *binding*, el comportamiento numérico y la
interpretación científica con las acciones explícitas y validadores
correspondientes. La respuesta del modelo es una propuesta para revisión
humana. El Assistant carece de aplicación automática, ejecución de
herramientas y simulación autónoma.

## Usar el mismo Assistant en Python e IPython

Para la distribución Windows, abre PowerShell y ejecuta
`& "<carpeta de PyxCybSim>\python\python.exe"` para Python, o añade
`-m IPython` para abrir el intérprete interactivo incluido. Si usas otro
intérprete o un kernel propio, instala allí PyxCybSim con la opción
`llm-native` y selecciona ese entorno. Jupyter AI queda fuera de estas
interfaces; IPython funciona en la terminal. Un perfil guardado se
comparte cuando los procesos usan el mismo estado de usuario.

En Python, selecciona un ID de perfil local ya configurado. Puedes pasar el
directorio absoluto de un proyecto existente con `project_root` al crear
`NativeAssistant`. La revisión se hace antes de ejecutar.

```python
from core.llm.ipython import NativeAssistant

assistant = NativeAssistant()
request = assistant.request("¿Qué supuestos conviene comprobar?",
                            profile_id="mi-perfil-local")
prepared = assistant.prepare(request)
print(assistant.review(prepared))
```

Tras revisar una solicitud local y decidir enviarla, ejecuta:

```python
authorization = assistant.authorize(prepared, explicit_action=True)
result = assistant.execute(prepared, authorization)
print(result.result.answer)
print(result.result.provenance)
```

Para una ruta remota, revisa la solicitud exacta con
`assistant.review(prepared, exact=True)` y pasa
`remote_egress_confirmed=True` a `authorize` únicamente si apruebas ese
envío. `assistant.cancel()` invalida la preparación.

En IPython, registra la extensión en la sesión y prepara una pregunta:

```ipython
%load_ext core.llm.ipython
%pyxllm selections
%pyxllm prepare --profile mi-perfil-local ¿Qué supuestos conviene comprobar?
%pyxllm preview
%pyxllm preview --exact
```

Copia el comando de envío que muestra `preview` para esa huella cuando
apruebes la solicitud. Añade `--confirm-remote` solo para los destinos
remotos mostrados y autorizados. Usa `%pyxllm result` para ver el resultado
y `%pyxllm cancel` para invalidar la preparación. El cuerpo de una
celda `%%pyxllm` es texto literal. Para asociar un proyecto explícito en
IPython, sigue la [guía de credenciales](provider-credentials-worktrees.md).

## Privacidad, memoria y recuperación

- El estado de usuario reside en `%LOCALAPPDATA%\PyxCybSim\llm` y la
  configuración asociada al proyecto en `<proyecto>\.pyxcybsim\llm`.
  El historial guardado es optativo. La conversación activa, su resumen
  y los permisos temporales pertenecen a la sesión. Traer mensajes de
  otras conversaciones o reutilizar **Scientific Memory** requiere
  selección explícita. Revisa su contenido, procedencia y vigencia.
- **Local state management** permite inspeccionar o exportar configuración
  con referencias de credenciales y revisar el borrado de un ámbito de
  caché, índice o configuración. Las operaciones locales conservan su
  ámbito de usuario o proyecto. Revocar autorización, limpiar la caché y
  eliminar registros en un proveedor son operaciones independientes.
- Si falla el envío, consulta **Review / Audit** y
  [Diagnostics and logs](diagnostics-logs.md). Tras corregir una
  credencial, un SDK, el endpoint, el modelo o un límite, prepara otra
  solicitud. **Cancel** invalida la operación, descarta entregas tardías
  y permite revisar o recuperar el borrador que corresponda. El
  destinatario puede haber recibido lo que ya salió del equipo.
- El Workbench renderiza fórmulas compatibles sin conexión. Si una
  expresión queda fuera del subconjunto admitido o el renderizador falla,
  aparece su texto de origen. Conserva y revisa la notación original,
  las unidades y los valores antes de usar una interpretación científica.

## Para seguir leyendo

Consulta el [inicio de Workbench](start-here.md) para las tareas del
proyecto y el libro independiente de PyxCybSim (*PyxCybSim book*) para
los métodos científicos.
