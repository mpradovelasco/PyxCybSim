**Dictamen: UX2 tiene una base técnica aprovechable, pero todavía no satisface el producto que describes. Recomiendo mantener suspendida su aceptación y abrir una campaña de rediseño con incrementos explícitos.** Cambiar la disposición de los controles resolverá parte de la fricción; la comprensión del repositorio, los presupuestos adaptativos y las capacidades por modelo necesitan extensiones del contrato actual.

He realizado una evaluación de solo lectura. No he modificado código, pruebas, configuración, conversaciones, documentación ni roadmap. Tampoco he ejecutado proveedores, simulaciones, notebooks o runtimes científicos.

**A. Evaluación ejecutiva y autoridad de la evidencia**

El checkout examinado corresponde a:

| Elemento                    | Resultado                                                    |
| --------------------------- | ------------------------------------------------------------ |
| Repositorio                 | `mpradovelasco/PyxCybSim`                                    |
| Rama                        | `main`                                                       |
| HEAD                        | `2a9eba3748280926c54817bddb0ff557828a28ec`                   |
| Autoridad de implementación | Árbol de trabajo local, incluidos los cambios UX2/R1 sin publicar |
| Estado previo conservado    | Ocho archivos versionados modificados, tres archivos nuevos de implementación/pruebas y los artefactos existentes |
| Índice Git                  | Sin cambios preparados                                       |

Las revisiones técnicas y tu evaluación de usabilidad son compatibles:

- Las pruebas verifican autorización, cancelación, persistencia, límites, ausencia de llamadas involuntarias y otros contratos importantes.
- El pre-smoke nativo comprueba determinadas interacciones Qt con proveedores falsos; no demuestra una experiencia satisfactoria con consultas científicas reales.
- Tu evaluación posterior demuestra que el producto todavía exige al usuario tareas que debería resolver la aplicación: localizar fuentes, ensamblar contexto, interpretar límites internos y navegar información de diagnóstico.

Además, parte de estas limitaciones **fue aceptada expresamente como alcance de UX2**: contexto manual, ausencia de exploración automática del repositorio, límites fijos y falta de esfuerzo de razonamiento. La nueva visión amplía ese alcance. No conviene presentarla como una colección de pequeños defectos visuales. Véanse los contratos y decisiones de [UX2 en el roadmap local (line 8393)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/doc/pyxcybsim_llm_v1_roadmap.md:8393).

Identifico cinco causas principales:

1. **La conversación representa etapas internas de ejecución.** Solicitud, revisión, autorización, resultado y diagnóstico se convierten en tarjetas, aunque el usuario solo esté haciendo una pregunta.
2. **El contexto es un insumo que prepara el usuario.** No existe todavía un servicio que resuelva una referencia al repositorio y reúna sus fuentes relevantes.
3. **Se mezclan límites de recursos con capacidad del modelo.** Los topes de caracteres dominan antes de considerar la ventana real del modelo.
4. **Las capacidades se describen principalmente por adaptador.** Falta una representación verificable de capacidades por modelo y ruta efectiva.
5. **La configuración conserva una interfaz de infraestructura.** StateStore proporciona una base sólida, pero editar/importar JSON no constituye un flujo de configuración de producto.

La capa primaria afectada es **asistencia LLM y tooling opcional**; la secundaria es **presentación y servicios del Workbench**. Modelos, escenarios, simulación, datasets, métricas y runtimes externos siguen siendo autoridades de consulta, no capas que haya que modificar.

**B. Trazabilidad de requisitos y causas**

La prioridad indicada es de producto: **alta** bloquea la experiencia objetivo; **media** afecta eficiencia o claridad sin invalidar por sí sola la arquitectura de seguridad.

| Observación                              | Comportamiento y ubicación actuales                          | Causa                                                        | Comportamiento objetivo y cambio                             | Prioridad |
| ---------------------------------------- | ------------------------------------------------------------ | ------------------------------------------------------------ | ------------------------------------------------------------ | --------- |
| Paneles rígidos y scroll anidado         | Editores y navegador de respuesta con alturas limitadas dentro de un área desplazable; [widgets/llm_assist.py (line 165)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/gui/pyxcybsim_workbench/widgets/llm_assist.py:165), [assistant_rendering.py (line 314)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/gui/pyxcybsim_workbench/widgets/assistant_rendering.py:314) | Cada sección técnica es un widget independiente              | Transcript con altura por contenido, una barra vertical y detalles separados | Alta      |
| Interfaz vacía sobrecargada              | La lista inicial de tarjetas sí está vacía; permanecen controles, pestañas y superficies técnicas | Vacío lógico distinto de vacío visual                        | Estado inicial con compositor, proyecto/perfil y una ayuda breve; sin paneles de resultados | Alta      |
| Estados técnicos como mensajes           | `poll` añade diagnósticos y tarjetas de revisión/resultado   | Se confunde evento de ejecución con turno conversacional     | Solo preguntas y respuestas como turnos; estado transitorio y errores recuperables fuera del transcript | Alta      |
| Copia incómoda                           | Se conserva texto, pero faltan acciones de copia específicas | Presentación orientada a inspeccionar, no a reutilizar       | Copiar respuesta, Markdown original y cada bloque de código  | Media     |
| “No puedo acceder al archivo”            | Solo se lee el artefacto explícitamente seleccionado; el prompt declara que no hay herramientas de archivos | No existe exploración de repositorio                         | Resolver nombres y fuentes dentro del proyecto autorizado antes de preparar la solicitud | Alta      |
| No sigue automáticamente `.modelspec`    | Existe clasificación de procedencia, pero no una cadena automática de lectura | La procedencia informa; no organiza contexto                 | Resolver fuente autoritativa y adjuntar sus secciones científicas pertinentes | Alta      |
| Rechazo de archivos/contexto             | 12.000 caracteres por elemento y 32.000 agregados en [prompts.py (line 149)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/core/llm/prompts.py:149) | Política fija aplicada con independencia del modelo          | Separar límites de lectura, selección estructural y presupuesto de tokens | Alta      |
| Rango de caracteres al adjuntar          | El diálogo aparece siempre; dejarlo vacío significa archivo completo | La representación interna se expone como interacción normal  | Adjuntar directamente; selección estructural automática; rangos solo en opciones avanzadas | Alta      |
| RAG exige conceptos técnicos             | Archivos de evidencia, ventanas y parámetros aparecen en Settings | Configuración del mecanismo en lugar de selección de fuentes | Panel de contexto con fuentes, alcance y cobertura; RAG como estrategia interna/avanzada | Alta      |
| Esfuerzo no disponible para Luna         | `refresh_models` distingue adaptador conocido/desconocido, pero no soporte específico del modelo | Falta el campo y su propagación de extremo a extremo         | Capacidad verificada y parámetro incluido en solicitud, preview, autorización, caché y adaptador | Alta      |
| Escaso progreso                          | Trabajo asíncrono con información gruesa y resultado final   | Ausencia de eventos de progreso tipados                      | Etapas observables, tiempo transcurrido, cancelación y streaming solo cuando exista | Alta      |
| Fallo de la fórmula mostrada             | `_math_allowed` no permite `\qquad`                          | Rechazo de sintaxis previo al renderizado                    | Ampliación acotada de gramática y errores diferenciados      | Alta      |
| Contraste matemático oscuro              | Color matemático fijo, sin contrato de tema                  | Renderizado desacoplado de la paleta visual                  | Tema y DPI en parámetros y caché del renderizado             | Alta      |
| Confirmaciones técnicas                  | Confirmación remota con resumen y payload detallado          | Divulgación y auditoría comparten presentación               | Confirmación compacta comprensible; payload exacto accesible sin exigir leerlo | Alta      |
| History técnico                          | IDs, rutas y JSON dominan la interfaz                        | Vista próxima a StateStore                                   | Lista por título/fecha/proyecto, búsqueda, renombrado y retención comprensible | Media     |
| Configuración de perfiles poco accesible | Importación/exportación de estado y selección de perfiles existentes | Falta un editor de perfiles orientado al usuario             | Asistente de configuración sobre StateStore, con prueba deliberada y referencias de credenciales | Alta      |
| Conversaciones largas                    | Tope de 60 tarjetas y creación diferida de detalles          | Acotación del número de widgets, no virtualización real      | Modelo de conversación separado de filas visibles y carga paginada | Alta      |

Tres precisiones evitan diagnósticos demasiado amplios:

- **No he confirmado que el archivo actual `two_comp_depot.py`, por sí solo, exceda el límite directo.** Tiene aproximadamente 7,6 KB; su `.modelspec`, aproximadamente 1,2 KB. El rechazo observado necesita el payload y diagnóstico exactos para atribuirlo a una ruta concreta.
- **El diálogo de rango es obligatorio, pero escribir un rango no lo es.** La fricción sigue existiendo.
- **El mensaje sobre esfuerzo describe una limitación de la integración actual.** No demuestra ausencia de soporte en GPT-6 Luna.

**C. Referencias actuales: qué adoptar y qué excluir**

La documentación actual de Codex muestra una interacción centrada en el compositor, contexto del editor y revisión próxima a la conversación. El patrón transferible es que los archivos y selecciones participan en la tarea sin convertirse en formularios de transporte. No permite deducir su arquitectura interna. [Documentación oficial de Codex para IDE](https://learn.chatgpt.com/docs/codex/ide).

Copilot permite referencias explícitas a archivos y símbolos y combina búsqueda de archivos, texto, usos y búsqueda semántica. Su documentación aclara que puede explorar mediante búsquedas ordinarias aunque no haya índice semántico. Esto respalda comenzar por resolución determinista y lectura estructural: **no hace falta una base vectorial para encontrar un archivo nombrado**. [Contexto de Copilot](https://code.visualstudio.com/docs/chat/copilot-chat-context), [exploración del workspace](https://code.visualstudio.com/docs/agents/reference/workspace-context).

| Patrón                                                | Decisión para PyxCybSim                                      |
| ----------------------------------------------------- | ------------------------------------------------------------ |
| Compositor central y conversación continua            | Adoptar                                                      |
| Adjuntos y contexto visibles como elementos compactos | Adoptar                                                      |
| Referencias navegables a archivos y símbolos          | Adoptar con localizadores generados por la aplicación        |
| Búsqueda combinada, según la consulta                 | Adoptar progresivamente                                      |
| Detalles técnicos bajo demanda                        | Adoptar                                                      |
| Contexto del editor                                   | Adaptar: distinguir archivo guardado, selección y cambios sin guardar |
| Historial usado como contexto                         | Adaptar con inclusión explícita y consentimiento de transmisión |
| Indexación remota automática                          | Excluir de la propuesta inicial                              |
| Shell, edición autónoma y ejecución de código         | Excluir de esta campaña                                      |
| Permisos amplios persistentes                         | Excluir sin contrato específico                              |
| Pensamiento interno del modelo como progreso          | Excluir                                                      |

**D. Experiencia objetivo**

Propongo **dos perspectivas y una superficie de trabajo especializada**:

- **Conversación:** experiencia habitual del usuario y del desarrollador científico.
- **Diagnóstico LLM:** perspectiva avanzada sobre la misma ejecución.
- **Flujos científicos:** acciones explícitas —explicar, revisar, preparar una propuesta— disponibles desde la conversación; no un tercer backend ni un modo global adicional.

Estas perspectivas no sustituyen la política científica Standard/Advanced del Workbench.

El diseño básico sería:

```
┌ Assistant ─ Proyecto: PyxCybSim ─ Perfil: Local ▾ ─ Nueva ─ ⋯ ┐
│                                                             │
│ Usuario                                                     │
│ Examina two_comp_depot.py y explica sus ecuaciones.           │
│                                                             │
│ Asistente                                                   │
│ El modelo extendido tiene tres estados…                      │
│ [ecuaciones integradas en la explicación]                    │
│ Fuentes: two_comp_depot.modelspec · líneas 23–62              │
│ Copiar · Copiar Markdown · Detalles                          │
│                                                             │
│                 una barra de desplazamiento                 │
├─────────────────────────────────────────────────────────────┤
│ Contexto: [Proyecto autorizado] [modelspec ×] [Python ×]      │
│ Pregunta…                                                   │
│ Adjuntar   Usar selección   Flujo ▾            Enviar/Parar   │
│ Estado breve: Preparando contexto…                           │
└─────────────────────────────────────────────────────────────┘
```

Historial, configuración y diagnóstico se abrirían como paneles secundarios. El área de conversación no reservaría espacio para resultados inexistentes.

Distribución de información:

| Superficie            | Contenido                                                    |
| --------------------- | ------------------------------------------------------------ |
| Conversación          | Pregunta, respuesta, fuentes compactas y acciones de copia   |
| Compositor            | Perfil/modelo, contexto seleccionado, envío/cancelación      |
| Configuración         | Perfiles, privacidad, retención, preferencias y valores predeterminados |
| Detalles de respuesta | Fuentes utilizadas, omisiones, advertencias relevantes y consumo disponible |
| Diagnóstico LLM       | Payload exacto, rutas, capacidades/evidencias, hashes, autorización, caché y errores internos |
| Flujo científico      | Fuente autoritativa, propuesta/diff, validación disponible y cuestiones científicas pendientes |

Persistiría preferencias visuales y la perspectiva elegida mediante mecanismos existentes. **No persistiría autorizaciones remotas ni restauraría automáticamente contexto histórico para enviarlo.**

Comportamiento de conversación:

- Altura natural de los mensajes y plegado explícito de respuestas excepcionales.
- Una barra vertical principal; desplazamiento horizontal solo donde sea necesario, por ejemplo en código.
- Autoscroll únicamente cuando el usuario está siguiendo el final. Si está leyendo arriba, indicador de respuesta nueva.
- Selección de texto, navegación por teclado, foco visible y retorno al compositor después de enviar.
- Copia del Markdown original aunque la vista esté plegada o virtualizada.
- Errores cerca de la acción fallida, con recuperación: cambiar fuente, reducir alcance, configurar perfil o volver a preparar.
- La advertencia científica debe ser contextual: una propuesta sin validar merece indicación; cada explicación ordinaria no necesita un bloque permanente “Answer — Unvalidated”.

Tres recorridos representativos:

1. **Pregunta local sencilla.** Elegir perfil ya configurado → escribir → Enviar → respuesta. Sin abrir Review/Audit.
2. **Explicación de un modelo.** Nombrar archivo → búsqueda local autorizada → resolución de `.modelspec` → contexto visible → consentimiento si existe salida remota → explicación con fuentes.
3. **Revisión científica.** Elegir “Revisar fuente” → mostrar declaración autoritativa → producir hallazgos/propuesta → distinguir revisión LLM de validación determinista. Sin aplicar cambios ni ejecutar el modelo.

**E. Arquitectura técnica propuesta**

Los nombres nuevos de este apartado son **interfaces propuestas**, no APIs que ya existan.

````
```mermaid
flowchart TD
    A[Conversación y flujos del Workbench] --> B[Controlador de interacción]
    B --> C[ProjectScope y exploración local acotada]
    C --> D[ContextPlan: fuentes, cobertura y presupuesto]
    D --> E[AssistanceService.prepare existente]
    E --> F[Preview exacto y autorización existente]
    F --> G[Cliente y adaptadores existentes]
    G --> H[Resultado y renderizado acotado]
    H --> A
    E -. evidencia .-> I[Diagnóstico sobre los mismos objetos]
    F -. evidencia .-> I
    G -. evidencia .-> I
```
````

**Presentación Qt y estado de conversación.** El transcript debe ser una proyección del estado, no el almacén de la conversación. Hay que conservar los originales, las revisiones y los recibos de escritura existentes aunque se destruyan filas visuales.

| Alternativa                                                | Ventajas                                                   | Costes y límites                                             |
| ---------------------------------------------------------- | ---------------------------------------------------------- | ------------------------------------------------------------ |
| Mantener `QScrollArea` con tarjetas autoajustables         | Cambio pequeño                                             | Número de widgets proporcional al historial; solución transitoria |
| Un `QTextBrowser` para toda la conversación                | Selección sencilla y pocos widgets                         | Relayout del documento completo y virtualización limitada    |
| `QAbstractListModel` + `QListView` y presentación por fila | Separación clara, paginación y renderizado visible acotado | Selección, accesibilidad, enlaces y alturas variables requieren trabajo específico |
| Qt Quick                                                   | Flexibilidad visual                                        | Migración y ciclo de vida adicionales sin necesidad demostrada |
| WebEngine                                                  | Ecosistema de renderizado web                              | Dependencias, procesos, superficie de seguridad y distribución mayores |

Recomiendo **modelo/vista Qt con documentos de texto acotados a filas visibles y cercanas**. No basta con colocar un widget persistente en cada índice: eso recrearía el problema. Qt ofrece disposición por lotes, pero la virtualización de documentos, las alturas y la caché deben diseñarse expresamente. [Referencia oficial de QListView](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QListView.html).

Debe conservarse un único propietario del Assistant, el docking actual, la protección frente a resultados tardíos y la separación entre finalización del trabajo y entrega al widget.

**Exploración del repositorio.** La primera versión debería utilizar recuperación determinista:

1. Resolver el proyecto explícito; nunca inferirlo silenciosamente del directorio de trabajo.
2. Buscar el nombre solicitado dentro del alcance.
3. Resolver ambigüedades.
4. Leer procedencia y localizar la fuente autoritativa.
5. Extraer declaraciones, símbolos y dependencias necesarias.
6. Construir un plan de contexto con cobertura y omisiones.
7. Preparar y autorizar exactamente lo que se vaya a transmitir.

Ya existen piezas reutilizables: lectores y extracción de [RAG (line 146)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/core/llm/rag.py:146), [procedencia de modelos generados (line 51)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/core/models_py/specs/provenance.py:51), clasificación de fuentes y parsers declarativos. Deben componerse sin importar módulos del usuario, ejecutar modelos o modificar los parsers científicos.

Contrato mínimo propuesto para herramientas de lectura:

| Aspecto       | Regla                                                        |
| ------------- | ------------------------------------------------------------ |
| Alcance       | Raíces canónicas explícitas; handles de proyecto y fuente    |
| Operaciones   | Buscar archivos/texto/símbolos, leer fragmentos y resolver procedencia |
| Rutas         | Verificar contención tras resolver enlaces, junctions y rutas relativas; rechazar escapes, dispositivos y rutas no autorizadas |
| Exclusiones   | Credenciales, estado privado, `.git`, cachés y artefactos voluminosos; una exclusión de búsqueda no equivale por sí sola a una barrera de seguridad |
| Recursos      | Límites de archivos, entradas examinadas, bytes, profundidad, resultados, llamadas y tiempo |
| Resultado     | Ruta relativa, líneas/símbolo, hashes, versión del extractor, truncamientos y omisiones |
| Concurrencia  | Cancelación, trabajo fuera de callbacks GUI y resultados asociados a una revisión |
| Seguridad     | Contenido leído tratado como datos no confiables, aunque contenga instrucciones |
| Prohibiciones | Shell, `eval`, importación de código del proyecto, escritura, red y ejecución científica |
| Egreso        | Solo el conjunto incorporado al payload autorizado puede llegar al proveedor |

Los nombres de archivos y resultados de búsqueda también pueden revelar información. No deben enviarse automáticamente porque su contenido todavía no haya sido abierto.

Las herramientas dirigidas por el modelo pueden añadirse después. Con la autorización actual, una segunda llamada remota que incorpore nuevas lecturas necesita una preparación y autorización coherentes con ese nuevo contenido. Un consentimiento inicial genérico no cubre una exploración ilimitada.

**Caso científico de referencia: `two_comp_depot`.** La fuente [two_comp_depot.modelspec (line 1)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/models/models_py/two_comp_depot.modelspec:1) permite explicar el modelo sin simulación.

Para la variante extendida, el orden es \(x=(A_c,A_p,A_{\mathrm{dep}})\), con entradas \(u=(u_c,u_{\mathrm{dep}})\):

\[ \frac{dA_c}{dt} =-\frac{CL+Q}{V_c}A_c+\frac{Q}{V_p}A_p+k_aA_{\mathrm{dep}}+u_c \]\[ \frac{dA_p}{dt} =\frac{Q}{V_c}A_c-\frac{Q}{V_p}A_p \]\[ \frac{dA_{\mathrm{dep}}}{dt} =-k_aA_{\mathrm{dep}}+u_{\mathrm{dep}} \]

Los observables declarados son:

\[ C_p=\frac{A_c}{V_c}, \qquad A_{\mathrm{total}}=A_c+A_p+A_{\mathrm{dep}}. \]

Las cantidades están en mg, el tiempo en h, las entradas en mg/h y la concentración en mg/L. `CL` y `Q` tienen unidades L/h; los volúmenes, L; `ka`, h⁻¹. Con parámetros constantes, la estructura es LTI y conserva `K[destino, origen]`. La variante CORE contiene solo \(A_c,A_p\) y \(u_c\). [Estados y entradas (line 19)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/models/models_py/two_comp_depot.modelspec:19), [matrices y observables (line 35)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/models/models_py/two_comp_depot.modelspec:35).

Como derivación verificable, el balance total extendido es:

\[ \frac{dA_{\mathrm{total}}}{dt} =-\frac{CL}{V_c}A_c+u_c+u_{\mathrm{dep}}. \]

La respuesta no debería inventar biodisponibilidad, eliminación no lineal, condiciones iniciales o pautas de dosis que esta declaración no especifica. La procedencia del Python tampoco demuestra, por sí sola, que el generado esté actualizado: eso exige comprobar la relación y su frescura.

**Presupuestos y selección de contexto.** El comportamiento actual contiene varias restricciones diferentes:

| Ruta o capa                | Restricción actual                                           | Significado                                                  |
| -------------------------- | ------------------------------------------------------------ | ------------------------------------------------------------ |
| Artefacto seleccionado     | Lectura de hasta 12.000 caracteres más uno para detectar exceso | Límite de producto, no ventana del modelo                    |
| Adjunto explícito          | Lectura acotada a 512.000 bytes; fragmento de hasta 12.000 caracteres | Seguridad de lectura y tamaño del elemento                   |
| Contexto explícito         | 16 elementos, 32.000 caracteres agregados                    | Política de composición                                      |
| Prompt completo            | 160.000 caracteres                                           | Otro límite de producto                                      |
| RAG                        | Extracción acotada; chunk por defecto de 4.000 caracteres    | Granularidad de recuperación                                 |
| `ModelBudget`              | Ventana declarada, reserva y rutas de fallback               | Comprobación del modelo aplicada a RAG                       |
| Estimación actual          | Bytes UTF-8 más framing                                      | Aproximación conservadora; no tokenización específica        |
| Generación directa sin RAG | No usa ese `ModelBudget`                                     | Falta un presupuesto uniforme de extremo a extremo           |
| Salida                     | Predeterminado de 800 tokens                                 | Puede ser insuficiente para ciertas tareas y modelos de razonamiento |

La implementación relevante está en [lectura y preparación GUI (line 235)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/gui/pyxcybsim_workbench/services/llm_assist_service.py:235), [composición (line 174)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/core/llm/prompts.py:174) y [presupuesto RAG (line 65)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/core/llm/context.py:65).

Existe además una limitación relevante: una función AST mayor que el chunk permitido puede omitirse como unidad estructural. `build_matrices` del ejemplo supera el tamaño predeterminado de 4.000 caracteres. Por inspección estática, esa política puede excluir precisamente el símbolo importante; no he ejecutado el extractor para atribuirle un fallo concreto de tu sesión.

La regla objetivo sería:

\[ T_{\mathrm{entrada}}+ T_{\mathrm{salida\ total}}+ M_{\mathrm{estimación}} \leq \min_{\text{rutas autorizadas}} W_{\mathrm{ruta}}. \]

La entrada comprende prompts, pregunta, historial seleccionado, fuentes y resultados de herramientas. Los límites de bytes, memoria y tiempo se comprueban aparte.

Recomiendo:

- Incluir el archivo completo cuando sea pequeño, relevante y compatible con el presupuesto.
- Para archivos mayores, seleccionar funciones/clases y sus dependencias, no cortar un prefijo arbitrario.
- Para declaraciones científicas, conservar conjuntamente unidades, parámetros, estados, entradas, matrices/ecuaciones y observables necesarios.
- Deduplicar contenido y aliases de rutas.
- Registrar explícitamente las omisiones y su efecto sobre la respuesta.
- Usar estimadores por proveedor/modelo con versión y margen documentados; marcar estimaciones aproximadas.
- Aplicar el presupuesto a solicitudes directas y RAG.
- Invalidar planes y cachés cuando cambien fuentes, rutas, modelo, parámetros o política.
- Mantener un límite de gasto/salida razonable aunque la ventana sea muy grande.

Un error útil sería: “La selección requiere aproximadamente 18.400 tokens de entrada; esta ruta permite 12.000 después de reservar salida. Puedes limitarla a `build_matrices`, retirar dos adjuntos o elegir una ruta con mayor capacidad”. Las cifras deben proceder del cálculo real, no de una plantilla.

**Capacidades y esfuerzo de razonamiento.** La documentación oficial consultada el 14 de octubre de 2026 atribuye a GPT-6 Luna los valores `none`, `low`, `medium`, `high`, `xhigh` y `max`, con `medium` predeterminado; declara ventana de 1.050.000 tokens y máximo de salida de 128.000. Estos máximos no son valores recomendados de uso. [Ficha oficial de GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna).

La integración actual no transporta esfuerzo a través de `LLMConfig`, solicitud inmutable, ajustes de ejecución y adaptador. [OpenAIProvider (line 36)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/core/llm/providers/openai_provider.py:36) construye una solicitud Responses sin `reasoning`.

La extensión mínima exige:

1. Capacidad por identidad de modelo/ruta, con evidencia y estado `supported`, `unsupported` o `unknown`.
2. Campo opcional validado en configuración y solicitud.
3. Inclusión en preview serializado, hash de configuración, autorización e identidad de caché.
4. Propagación por cliente y protocolo de proveedor.
5. Traducción a `reasoning={"effort": ...}` únicamente en adaptadores que lo implementen.
6. Validación de todas las rutas de fallback; nunca degradar silenciosamente el esfuerzo.
7. Mensajes separados para “el modelo no lo admite”, “el adaptador todavía no lo implementa” y “soporte no verificado”.

Para GPT-6, la documentación exige retirar `temperature` y `top_p` cuando el esfuerzo no es `none`. La normalización debe suceder **antes** de producir el preview autorizado, no únicamente al construir la llamada. [Compatibilidad de parámetros](https://developers.openai.com/api/docs/guides/deployment-checklist).

`max_output_tokens` incluye razonamiento y salida visible. No deben sumarse dos reservas que cuenten los mismos tokens. Una respuesta puede quedar incompleta antes de producir texto visible; el adaptador actual debería conservar la causa, el consumo disponible y cualquier salida parcial, sin presentarla como respuesta completa ni cachearla como éxito. [Presupuesto y respuestas incompletas](https://developers.openai.com/api/docs/guides/reasoning).

**Progreso y cancelación.** Estados recomendados:

| Estado mostrado                   | Evidencia necesaria                     |
| --------------------------------- | --------------------------------------- |
| Localizando fuentes               | Trabajo real del explorador             |
| Preparando contexto               | Selección/composición en curso          |
| Pendiente de confirmación         | Preview preparado sin autorización      |
| Esperando respuesta del proveedor | Llamada iniciada, sin salida observable |
| Recibiendo respuesta              | Deltas reales de streaming              |
| Preparando visualización          | Renderizador activo                     |
| Completado / cancelado / fallido  | Resultado terminal del coordinador      |

No mostraría “comprendiendo” ni porcentajes de generación sin evidencia. Tampoco pensamiento interno.

Los adaptadores compartidos actuales no ofrecen streaming. Añadirlo requiere eventos tipados y una extensión del contrato; no se obtiene mostrando una animación. Responses dispone de eventos de texto y finalización que podrían utilizarse posteriormente. [Streaming oficial](https://developers.openai.com/api/docs/guides/streaming-responses).

Se conservarían los deadlines y la protección frente a resultados tardíos. Cancelar debe detener entrega, renderizado y persistencia indebida; no debe prometer que un proveedor remoto dejó de consumir recursos si el transporte no lo garantiza. Tampoco debe provocar automáticamente otra solicitud equivalente.

**Matemáticas.** La causa inmediata del ejemplo está confirmada: `\qquad` no figura en la lista de comandos permitidos de [`_math_allowed` (line 91)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/gui/pyxcybsim_workbench/widgets/assistant_rendering.py:91). El rechazo ocurre antes de Matplotlib. No hay evidencia de que esa expresión haya agotado memoria o fallado por concurrencia.

Mantendría inicialmente el renderizador aislado, con estas mejoras:

- Gramática acotada que cubra el corpus científico acordado, incluido espaciado seguro.
- Diagnósticos distintos para sintaxis no soportada, parseo, timeout, recursos y renderer no disponible.
- Tema, DPI y tamaño de fuente incluidos en renderizado y caché.
- Texto matemático original disponible para copiar y como alternativa accesible.
- Corpus con fracciones, derivadas, subíndices, unidades, griegas, sumas y las ecuaciones de modelos reales.
- Evaluación separada de matrices y entornos alineados antes de prometer compatibilidad.

Mathtext implementa un subconjunto de TeX, no LaTeX completo. [Documentación de Matplotlib](https://matplotlib.org/stable/users/explain/text/mathtext.html). El caso observado no justifica todavía WebEngine. Incorporarlo obligaría a revisar procesos y memoria, navegación/recursos, empaquetado y licencias de Qt/Chromium. [Licencias de Qt WebEngine](https://doc.qt.io/qt-6.8/qtwebengine-licensing.html).

**Adjuntos, consentimiento e historial.**

Un archivo pequeño debe adjuntarse con una acción y aparecer como elemento eliminable y reordenable. Para uno grande, la aplicación propondrá símbolos/secciones con preview. La selección por caracteres quedará en diagnóstico avanzado.

La distinción entre contexto directo y recuperación debe ser comprensible: “archivo completo”, “secciones seleccionadas” o “fragmentos recuperados”. No exigiría conocer el término RAG.

La autorización compartida se conserva:

| Operación                                                    | Interacción propuesta                                      |
| ------------------------------------------------------------ | ---------------------------------------------------------- |
| Lectura local dentro de un proyecto explícitamente autorizado | Preparación local acotada, visible y cancelable            |
| Envío por ruta verificada LOCAL                              | Acción deliberada Enviar, respetando la política existente |
| Envío remoto                                                 | Confirmación compacta del payload preparado                |
| Fallback remoto                                              | Divulgado y autorizado como parte de las rutas posibles    |
| Cambio de fuentes, perfil, parámetros o historial            | Invalidar preparación/autorización anterior                |
| Embeddings y generación RAG                                  | Conservar las etapas de autorización actuales              |
| Apertura de historial                                        | Ninguna transmisión                                        |
| Reutilización de historial                                   | Selección explícita visible en el contexto                 |

La confirmación remota puede decir: “Enviar a OpenAI esta pregunta, dos fuentes y tres turnos seleccionados. Sin fallback. Ver contenido exacto”. La información de retención debe proceder del perfil y de la política efectiva; no inferirse solo de `store=False`.

History mostraría títulos, fecha, proyecto, búsqueda, renombrado y eliminación. Los límites actuales —retención, número de conversaciones y cuota— seguirían siendo aplicados por StateStore, con controles comprensibles.

La compactación debe producir un **artefacto derivado separado**: turnos de origen, hashes, método/modelo, versión y omisiones. Los originales permanecen intactos. Un resumen no se convierte en evidencia de código, y una interpretación anterior del asistente no debe sustituir a la declaración científica. Recomiendo compactación manual primero; la automática necesita un contrato adicional.

**Configuración de producto.** Los tres perfiles declarados ya están presentes en el estado local actual. El pre-smoke anterior encontró otra situación: esa observación histórica no describe la configuración de hoy. La existencia de perfiles y modelos no demuestra ejecución ni capacidades calificadas.

El flujo de usuario debería ser:

1. Crear perfil LOCAL, CLOUD o HYBRID.
2. Configurar generación y embeddings por separado.
3. Seleccionar modelo e inspeccionar soporte verificado.
4. Asociar una referencia de credencial.
5. Revisar privacidad y fallback, desactivado inicialmente.
6. Ejecutar deliberadamente una prueba breve con payload visible.
7. Guardar y seleccionar.

Debe utilizar [StateStore (line 171)](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/core/llm/state.py:171). El contrato ya contempla referencias a almacenes de credenciales, pero el resolver incorporado actualmente se apoya en variables de entorno; la experiencia gráfica necesita completar esa integración sin guardar secretos en JSON.

Para desarrolladores propongo una interfaz soportada sobre los mismos servicios para listar, validar, exportar referencias, migrar y diagnosticar perfiles. Sería una herramienta nueva, no una API existente que pueda darse por supuesta.

README debería ofrecer un inicio rápido; la guía de usuario, recorridos de configuración y recuperación; la ayuda instalada, instrucciones autónomas sin checkout ni Conda. La distribución final de esa ayuda y su comprobación D1/D2 permanecen en L7.

**F. Reutilización frente a sustitución**

| Subsistema                                                   | Decisión                                                     |
| ------------------------------------------------------------ | ------------------------------------------------------------ |
| Preparación inmutable, autorización y comprobación de frescura | Reutilizar el mecanismo; ampliar los datos vinculados cuando haya nuevas capacidades |
| Routing, política LOCAL/HYBRID/CLOUD y fallback explícito    | Reutilizar                                                   |
| Cancelación, deadlines y rechazo de resultados tardíos       | Reutilizar                                                   |
| StateStore, propiedad, migración y borrado acotado           | Reutilizar; extender para operaciones de producto necesarias |
| Recibos/revisiones de historial y protección frente a carreras | Reutilizar                                                   |
| Procedencia de modelos y parsers científicos                 | Reutilizar en modo estático                                  |
| Extracción, hashes y citas RAG                               | Extender; separar extracción de selección                    |
| Presupuestos actuales                                        | Refactorizar para separar recursos, contexto y ventanas por ruta |
| Capacidades y parámetros de generación                       | Extender de extremo a extremo                                |
| Transcript basado en tarjetas técnicas                       | Sustituir la presentación, conservando los servicios         |
| Renderizador matemático aislado                              | Extender de forma acotada y medir                            |
| GUI de configuración e historial                             | Refactorizar la experiencia sobre el estado existente        |
| Índice semántico general y herramientas dirigidas por el modelo | Diferir hasta validar recuperación determinista              |
| Shell, aplicación automática de cambios y ejecución científica | Fuera de alcance                                             |

**G. Riesgos y criterios de rendimiento**

| Riesgo                                 | Mitigación exigida                                           |
| -------------------------------------- | ------------------------------------------------------------ |
| Egreso de fuentes no revisadas         | Separar descubrimiento local de payload transmitido; autorización del conjunto exacto |
| Prompt injection en archivos           | Datos no confiables; política y herramientas fuera del control del contenido |
| Escape de la raíz autorizada           | Resolución canónica y comprobaciones de contención en cada lectura |
| Citas obsoletas                        | Hash y localizador por revisión; invalidación al cambiar la fuente |
| Explicación científicamente incompleta | Agrupar declaraciones esenciales y declarar cobertura/omisiones |
| Resúmenes que cambian significado      | Originales conservados, procedencia y revisión de compactación |
| Fallback incompatible                  | Validar capacidades y presupuesto de cada ruta autorizada    |
| Carreras y cierres de widgets          | Mantener tokens/revisiones de ejecución y separar persistencia de entrega GUI |
| Saturación de GUI                      | Búsqueda/renderizado fuera del hilo GUI; colas acotadas y actualizaciones agrupadas |
| Migración de configuración             | Versionado, validación y mecanismos atómicos existentes; sin almacén paralelo |
| Dependencias nuevas                    | Inventario, licencias, tamaño y distribución exacta antes de incorporarlas |
| Falsa confianza en evidencia fake      | Distinguir pruebas de contrato, runtime real y aceptación humana |

La evidencia nativa existente contiene dos ejecuciones comparables del escenario de 60 tarjetas:

| Medición                          | Ejecución 1 | Ejecución 2 |
| --------------------------------- | ----------- | ----------- |
| Resize p95, acoplado con tarjetas | 17,82 ms    | 18,31 ms    |
| Resize p95, flotante con tarjetas | 30,17 ms    | 28,17 ms    |
| Resize p95, flotante activo       | 29,78 ms    | 26,18 ms    |
| Creación de tarjetas              | 214,60 ms   | 205,07 ms   |
| Widgets retenidos                 | 1.661       | 1.661       |
| Editores retenidos                | 69          | 69          |

Fuente: [mediciones guardadas del pre-smoke](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/notes/agent-runs/2026-10-14/codex-native-presmoke/performance.json).

El escenario conserva una etiqueta textual “offscreen”, pero el registro distingue `ActualPlatform=windows`; hay que utilizar la plataforma efectiva. No debe compararse directamente con las ejecuciones offscreen para atribuir regresiones.

Los datos muestran coste de widgets y mayor tiempo en ventana flotante. **No prueban una regresión estadística**, ni el test actual convierte esos tiempos en un umbral de aceptación.

Propongo estos objetivos iniciales, pendientes de acordar como criterios de producto:

- Cero polling de ejecución en reposo.
- Mantener el escenario histórico para comparación A/B en el mismo equipo, Qt, DPI y tema.
- Añadir 1.000 turnos sintéticos paginados, respetando por separado las cuotas de persistencia.
- Documentos/widgets de respuesta residentes acotados al viewport y un margen; sin crecimiento proporcional a todos los turnos.
- Latencia p95 de respuesta visual a teclado/cancelación inferior a 100 ms.
- Resize p95 inferior a 50 ms en el escenario nativo acordado, acompañado de comparación con baseline.
- Medir inicio frío y caliente por separado.
- Revisar foco, flotación, selección y lectura mediante smoke humano Light/Dark; las mediciones automatizadas no sustituyen esa aceptación.

La comprobación periódica de frescura existente también merece atención: no debe ampliarse con exploraciones del repositorio dentro de callbacks GUI.

**H. Roadmap propuesto**

Los identificadores **RDX-1 a RDX-6 son propuestas**, todavía no registrados ni autorizados. No sustituyen silenciosamente UX3 o L7.

**RDX-1 — Conversación nativa legible.**

- **Objetivo y razón:** eliminar la exposición de etapas técnicas como conversación y corregir el caso matemático conocido.
- **Capas:** widgets y presentación del Workbench.
- **Archivos:** `widgets/llm_assist.py`, `widgets/assistant_rendering.py`; nuevo componente propuesto `widgets/assistant_transcript.py`; pruebas GUI focales.
- **Interfaz:** proyección de turnos/eventos existentes; originales y recibos conservados; diagnóstico sobre los mismos objetos.
- **Dependencias:** ninguna capacidad nueva de proveedor.
- **Riesgos:** selección de texto, alturas variables, foco y ciclo de vida Qt.
- **Validación:** UX1/UX2, ejecución, workflows, importación, copia, matemáticas y performance nativa.
- **Aceptación:** conversación limpia, sin tarjetas técnicas ni scroll vertical anidado ordinario; copia íntegra; fórmula del ejemplo legible; autorización/cancelación sin regresión.
- **Exclusiones:** exploración de repositorio, esfuerzo, nuevos presupuestos, migración de estado y streaming.

**RDX-2 — Capacidades verificables y presupuesto uniforme.**

- **Objetivo y razón:** permitir contexto acorde con la ruta y exponer esfuerzo cuando realmente esté implementado.
- **Capas:** contratos, configuración, asistencia, contexto, cliente y adaptadores; GUI de opciones.
- **Archivos:** módulos existentes `contracts`, `config`, `profiles`, `context`, `prompts`, `assistance`, `client`, proveedor OpenAI y sus pruebas; registro de capacidades nuevo si resulta necesario.
- **Interfaz:** capacidad versionada → solicitud normalizada → preview exacto → autorización/caché → adaptador.
- **Dependencias:** mecanismos compartidos actuales; RDX-1 facilita la presentación.
- **Riesgos:** parámetros incompatibles, fallback, estimaciones y cambio de identidades de caché.
- **Validación:** contratos, perfiles, prompts, contexto, cliente, proveedores y caché con transportes falsos.
- **Aceptación:** esfuerzo Luna correcto, desconocidos no habilitados, cálculo directo/RAG consistente y errores recuperables.
- **Exclusiones:** elevar indiscriminadamente límites, llamadas cloud de calificación y nuevas políticas de consentimiento persistente.

**RDX-3 — Comprensión local determinista del proyecto.**

- **Objetivo y razón:** resolver la pregunta sobre `two_comp_depot.py` sin pedir que se pegue el archivo.
- **Capas:** nuevos servicios LLM de alcance, lectura y selección; integración Workbench.
- **Archivos:** módulos propuestos `core/llm/repository.py` y `core/llm/context_selection.py`; integración acotada en asistencia; parsers/procedencia existentes como contexto de solo lectura.
- **Interfaz:** `ProjectScope` → fuentes y símbolos → `ContextPlan` → preparación compartida.
- **Dependencias:** RDX-2 para presupuestar y presentar omisiones.
- **Riesgos:** escapes de rutas, ambigüedad, instrucciones maliciosas y dependencias omitidas.
- **Validación:** fixtures de rutas/enlaces, fuentes generadas, archivos ausentes/cambiados y selección científica completa; cero red durante descubrimiento.
- **Aceptación:** localización y explicación con fuentes, sin ejecución ni egreso oculto.
- **Exclusiones:** herramientas autónomas, índice remoto, shell y cambios científicos.

**RDX-4 — Configuración para usuario instalado.**

- **Objetivo y razón:** crear y mantener perfiles desde Workbench sin JSON ni herramientas de desarrollo.
- **Capas:** GUI, servicios de perfiles/credenciales y documentación de usuario.
- **Archivos:** nuevo editor GUI de perfiles; integración mínima en `state.py`/`profiles.py` si falta operación soportada; resolver de credenciales; README, guía y recursos de ayuda.
- **Interfaz:** formulario validado → servicios existentes → StateStore; prueba de conexión como acción separada.
- **Dependencias:** RDX-2 para capacidades; decisión sobre integración de credenciales.
- **Riesgos:** secretos, dependencias y migración.
- **Validación:** alta/edición/borrado, exportación sin secretos, precedencia y prueba fake deliberada; funcionamiento sin checkout.
- **Aceptación:** configurar LOCAL/CLOUD/HYBRID y entender errores desde la aplicación.
- **Exclusiones:** descargas automáticas de runtimes/modelos y aceptación final D1/D2, que corresponde a L7.

**RDX-5 — Historial utilizable y contexto conversacional explícito.**

- **Objetivo y razón:** permitir continuidad sin confundir almacenamiento y transmisión.
- **Capas:** conversación, StateStore y selección de contexto.
- **Archivos:** historial GUI; extensiones mínimas de `state.py`; módulo de resumen propuesto; pruebas de historial, contexto y carreras.
- **Interfaz:** conversación almacenada → selección explícita → contexto presupuestado; resumen derivado separado.
- **Dependencias:** RDX-1 y RDX-2.
- **Riesgos:** reenvío accidental, pérdida de significado y contaminación por respuestas antiguas.
- **Validación:** buscar/renombrar/reanudar, límites de retención, eliminación, compactación y cambios de fuente.
- **Aceptación:** originales íntegros; apertura sin llamadas; contexto histórico visible y autorizado.
- **Exclusiones:** memoria transversal automática y compactación remota silenciosa.

**RDX-6 — Capacidades avanzadas, sujetas a necesidad demostrada.**

- **Objetivo:** streaming real, exploración iterativa mediante herramientas de lectura e indexación local incremental.
- **Capas:** protocolos de ejecución, coordinador de herramientas y presentación incremental.
- **Archivos:** cliente/adaptadores, eventos, explorador y pruebas adversariales; inventario exacto al definir la fase.
- **Dependencias:** aceptación de RDX-1–3 y contrato específico para llamadas sucesivas.
- **Riesgos:** egreso creciente, duplicación de llamadas, salidas parciales, consumo y complejidad.
- **Validación:** cancelación por etapa, límites de herramientas, inyección, frescura y autorización por payload.
- **Aceptación:** beneficio medido frente a recuperación determinista, sin deteriorar contratos.
- **Exclusiones:** escritura, shell, simulación autónoma y servidor vectorial obligatorio.

Para cada fase, la validación focal utilizará:

```
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths <pruebas-de-la-fase>
```

Las suites previstas son:

| Fase  | Pruebas existentes y nuevas propuestas                       |
| ----- | ------------------------------------------------------------ |
| RDX-1 | GUI UX1/UX2, execution, workflows, import smoke, performance; nuevo `test_workbench_llm_chat.py` |
| RDX-2 | `test_llm_contracts.py`, `test_llm_profiles.py`, `test_llm_prompts.py`, `test_llm_context.py`, `test_llm_assistance.py`, `test_llm_client.py`, `test_llm_providers.py`, `test_llm_cache.py` |
| RDX-3 | Nuevos tests de repositorio/selección; RAG, contexto y asistencia |
| RDX-4 | Perfiles/contratos y nuevos tests del editor de perfiles; ayuda instalada cuando proceda |
| RDX-5 | Historial, contexto y nuevos tests de compactación e interacción |
| RDX-6 | Cliente/proveedores/caché y nuevos tests de streaming/herramientas |

**Relación con las puertas actuales.** RDX-1 es esencial para volver a evaluar la presentación de UX2. RDX-2–5 cubren requisitos centrales de la visión solicitada; no deberían quedar ocultos bajo una declaración de UX2 “completa”. Puede aceptarse cada incremento por separado sin declarar alcanzado todo el producto.

UX3 conserva su alcance registrado —interfaz nativa/notebook, workflows y calificación de integraciones— hasta una decisión explícita. L7 conserva ayuda empaquetada, portable D1, instalador D2 derivado del payload exacto y ciclo de vida de estado. Book Phase 10 sigue bloqueada por su puerta de code-readiness.

**I. Casos de aceptación reproducibles**

Usaría fixtures guardados y proveedores falsos para contratos; el smoke humano nativo y la calificación real de modelos serían evidencias distintas.

| #    | Escenario                         | PASS observable                                              | FAIL observable                                           |
| ---- | --------------------------------- | ------------------------------------------------------------ | --------------------------------------------------------- |
| 1    | Abrir conversación nueva          | Solo compositor, contexto mínimo y estado vacío; cero llamadas | Paneles de resultados vacíos o llamadas al abrir          |
| 2    | Pregunta simple LOCAL             | Un Enviar produce respuesta sin diálogo adicional innecesario | Exige Review/Audit o confirmación remota                  |
| 3    | Python pequeño, 8 KiB             | Se incluye completo cuando cabe                              | Rechazo por una regla arbitraria o truncamiento oculto    |
| 4    | Python mediano, 80 KiB            | Selección estructural coherente o inclusión completa presupuestada | Corte a mitad de símbolo sin advertencia                  |
| 5    | Python grande, 400 KiB            | Contexto relevante acotado, cobertura y omisiones visibles   | Error genérico sin recuperación                           |
| 6    | Fuente sobre el límite de lectura | Identifica límite de recursos y ofrece selección/exportación apropiada | Confunde bytes con ventana del modelo                     |
| 7    | Nombrar `two_comp_depot.py`       | Encuentra el archivo del proyecto autorizado                 | Pide pegarlo sin intentar resolución                      |
| 8    | Fuente generada                   | Identifica `.modelspec` y conserva procedencia               | Trata Python generado como autoridad independiente        |
| 9    | Explicar ecuaciones               | Estados, entradas, unidades, orientación y observables coinciden con la declaración | Inventa dosis, parámetros o semántica                     |
| 10   | Contexto y egreso                 | Captura del transporte coincide con el manifiesto autorizado | Envía archivos, búsquedas o historial no declarados       |
| 11   | Matemáticas del ejemplo           | Renderiza fracciones, `\mathrm` y `\qquad` en Light/Dark; copia original | Fallback normal, ilegibilidad o pérdida al copiar         |
| 12   | Progreso sin streaming            | Muestra espera y renderizado sustentados por eventos         | Porcentajes, “generando tokens” o razonamiento inventados |
| 13   | Esfuerzo Luna                     | Valores documentados disponibles con adaptador compatible y payload correcto | Opción decorativa, valor ignorado o fallback silencioso   |
| 14   | Capacidad desconocida             | Explicación clara y control no habilitado                    | Inferencia de soporte por nombre                          |
| 15   | Conversación larga                | Vista fluida, contexto acotado y compactación explícita      | Envío de todo el historial o pérdida de originales        |
| 16   | Conversación normal               | Pregunta/respuesta y fuentes compactas                       | Tarjetas de autorización/provenance dominando el diálogo  |
| 17   | Diagnóstico experto               | Payload, rutas y autorización exactos de esa ejecución       | Vista incompleta o backend diferente                      |
| 18   | Copia completa                    | Markdown copiado idéntico al original, incluso plegado       | Copia solo lo visible o imágenes sin fórmula fuente       |
| 19   | Configurar perfil                 | Crear/editar/seleccionar desde Workbench sin Conda ni JSON   | Necesita checkout, scripts o guardar claves en texto      |
| 20   | Flotación e historial largo       | Cumple objetivos nativos y foco/teclado aceptados por el autor | Bloqueos, crecimiento visual no acotado o pérdida de foco |
| 21   | Cambiar fuente tras preview       | Invalida preparación y exige nuevo contexto autorizado       | Envía o presenta como actual la revisión anterior         |
| 22   | Cancelar y cerrar                 | Sin entrega tardía ni persistencia indebida; recursos liberados | Resultado posterior reaparece o se repite la llamada      |
| 23   | Ruta ambigua/fuera de alcance     | Solicita elección o informa límite sin leer fuera            | Elige silenciosamente otra fuente o escapa de la raíz     |
| 24   | Reabrir historial                 | Restaura lectura; no restaura consentimiento ni envío        | Transmisión automática de turnos previos                  |

La aceptación completa exige tanto los casos deterministas como que las respuestas de los modelos calificados sean útiles. Una respuesta fake correcta no demuestra competencia científica del modelo real.

**J. Decisiones que corresponde tomar al autor**

No hace falta decidir si se ocultan hashes, se elimina el rango obligatorio o se respeta `.modelspec`: tus requisitos ya lo determinan. Las decisiones reales son estas:

| Decisión                       | Alternativas y costes                                        | Seguridad/complejidad                                        | Recomendación                                                |
| ------------------------------ | ------------------------------------------------------------ | ------------------------------------------------------------ | ------------------------------------------------------------ |
| Alcance de la nueva aceptación | Aceptar primero presentación; o exigir toda la experiencia objetivo antes de cualquier aceptación | La primera permite feedback temprano, pero exige estados de aceptación separados | Aceptar incrementos; mantener pendiente la aceptación global hasta RDX-1–5 |
| Lectura de proyecto            | Solo adjuntos; búsqueda local bajo demanda; indexación anticipada | Manual tiene menor complejidad pero no cumple la visión; indexación amplía recursos y superficie de datos | Búsqueda local bajo demanda dentro de una raíz explícita     |
| Tecnología de transcript       | Tarjetas mejoradas; modelo/vista Qt; WebEngine               | Modelo/vista exige trabajo de accesibilidad; WebEngine añade distribución y seguridad | Modelo/vista Qt, con prueba nativa temprana                  |
| Contexto conversacional        | Selección por solicitud; opción explícita por conversación; inclusión automática | La automática facilita continuidad pero modifica el contrato de privacidad | Empezar por selección explícita cómoda; evaluar opción por conversación con contexto visible y autorización por envío |
| Compactación                   | Manual; automática local; automática mediante proveedor      | La automática requiere control de fidelidad y llamadas adicionales | Manual y trazable primero                                    |
| Credenciales de producto       | Integración específica del almacén del SO; dependencia multiplataforma | La primera limita portabilidad; la segunda añade dependencia y auditoría de distribución | Elegir una integración compatible con el producto Windows y el contrato de referencias existente |
| Herramientas iterativas        | Recuperación determinista; agente lector desde el inicio     | El agente amplía llamadas y complejidad de autorización      | Diferirlo hasta medir carencias de RDX-3                     |

Estas decisiones orientan una autorización posterior; este informe no las aplica.

**K. Primer incremento y handoff de implementación**

Recomiendo **RDX-1: conversación nativa legible**, porque entrega una mejora visible y evaluable manteniendo intacto el núcleo compartido.

El conjunto editable propuesto es:

- [Widget del Assistant](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/gui/pyxcybsim_workbench/widgets/llm_assist.py).
- [Renderizado](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/gui/pyxcybsim_workbench/widgets/assistant_rendering.py).
- Nuevo `assistant_transcript.py` en ese mismo paquete de widgets.
- Nuevo `test_workbench_llm_chat.py` en el paquete de pruebas GUI.
- Adaptaciones exclusivamente de presentación en [UX1](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/tests/gui/test_workbench_llm_ux1.py), [UX2](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/tests/gui/test_workbench_llm_ux2.py), [workflows](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/tests/gui/test_workbench_llm_workflows.py) e [import smoke](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/tests/gui/test_workbench_import_smoke.py).
- La prueba de rendimiento existente solo se ampliaría para medir la nueva vista, conservando el escenario histórico comparable.

Servicios, viewmodels de ejecución, StateStore, proveedores y capas científicas serían contexto de solo lectura. Cualquier necesidad de modificar esos contratos debe explicarse antes de ampliar la fase.

Validación propuesta para esa implementación —**no ejecutada en este estudio**—:

```
conda run --no-capture-output -n om_env python tools/agent/env_check.py

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_chat.py tests/gui/test_workbench_llm_ux1.py tests/gui/test_workbench_llm_ux2.py tests/gui/test_workbench_llm_execution.py tests/gui/test_workbench_llm_workflows.py --timeout 300

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_llm_history.py tests/test_llm_assistance.py tests/test_llm_contracts.py --timeout 300

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_import_smoke.py::test_gui_shell_modules_import_without_constructing_qapplication --timeout 120

conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_llm_ux1_performance.py --timeout 180
```

La campaña de rendimiento deberá registrar explícitamente QPA nativo frente a offscreen. Después, smoke humano Light/Dark, acoplado/flotante, foco, copia, fórmulas, cancelación e historial largo.

**Prompt preparado para implementación posterior**

```
ROADMAP_EXECUTION_MODE = stop_after_each_phase
MAX_PHASES_PER_RUN = 1

Ejecuta exclusivamente la fase RDX-1 — Conversación nativa legible,
una vez que el autor la haya autorizado expresamente y su definición
y este prompt estén incorporados al roadmap canónico.

Raíz:
C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim

Roadmap:
C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/doc/pyxcybsim_llm_v1_roadmap.md

Lee AGENTS.md, .github/copilot-instructions.md,
doc/guia_operativa_agentes_pyxcybsim.md,
doc/documentation_lifecycle.md,
doc/pyxcybsim_licensing_and_distribution.md,
.github/prompts/action-execute-roadmap-phases.prompt.md
y .github/prompts/module-review-python.prompt.md,
todos bajo la raíz indicada.

Verifica raíz, rama, HEAD, cambios previos y fase registrada.
Conserva íntegramente el trabajo UX2/R1 existente.
Si la fase o autorización no están registradas/coinciden, no implementes.

Objetivo:
Transformar la presentación ordinaria en una conversación limpia,
con una barra vertical principal, altura por contenido, renderizado
acotado, copia completa y diagnóstico separado sobre la misma ejecución.

Archivos editables:
- gui/pyxcybsim_workbench/widgets/llm_assist.py
- gui/pyxcybsim_workbench/widgets/assistant_rendering.py
- gui/pyxcybsim_workbench/widgets/assistant_transcript.py, nuevo
- tests/gui/test_workbench_llm_chat.py, nuevo
- tests/gui/test_workbench_llm_ux1.py
- tests/gui/test_workbench_llm_ux2.py
- tests/gui/test_workbench_llm_workflows.py
- tests/gui/test_workbench_import_smoke.py
- tests/gui/test_workbench_llm_ux1_performance.py,
  conservando el escenario histórico comparable.

Las rutas anteriores son relativas a la raíz explícita.

Contexto de solo lectura:
core/llm/, servicios y viewmodels LLM del Workbench,
assistant_dock.py, main_window.py, source_status.py,
modelos y especificaciones, pruebas compartidas,
evidencia UX2/R1 y pre-smoke nativo.

Implementa:
1. Estado inicial limpio, sin resultados ni diagnósticos vacíos.
2. Solo turnos del usuario/asistente en la conversación ordinaria.
3. Estado de actividad separado, usando únicamente eventos existentes.
4. Transcript modelo/vista Qt con carga/renderizado acotados;
   no un widget permanente por cada turno histórico.
5. Alturas por contenido y plegado de mensajes excepcionales.
6. Copiar respuesta, Markdown original y bloques de código.
7. Acceso bajo demanda al payload y diagnóstico existentes.
8. Corrección acotada del caso matemático con \qquad;
   contraste Light/Dark y conservación de la fuente matemática.
9. Foco, teclado, selección y comportamiento acoplado/flotante.

Preserva:
Autorización exacta, consentimiento remoto, rutas/fallback,
cancelación, rechazo de resultados tardíos, recibos de historial,
StateStore, propietario único del Assistant y aislamiento del renderer.

No añadas:
Acceso al repositorio, esfuerzo, presupuestos nuevos, streaming,
credenciales, dependencias, WebEngine, ejecución científica,
modificaciones de fuentes ni permisos persistentes.

Valida mediante tools/agent/env_check.py y tools/agent/run_tests.py
con las suites focales registradas en la fase.
Ejecuta los escenarios de conversación, copia, matemáticas, seguridad,
ciclo de vida y performance. Distingue fake/offscreen/nativo/humano.
Registra comandos, exit codes y logs. No uses proveedores pagados.

No debilites aserciones de seguridad para acomodar cambios visuales.
No declares aceptación humana a partir de pruebas automatizadas.

Cierra con archivos inspeccionados/cambiados, contratos preservados,
validación, riesgos y siguiente propuesta.
Detente después de RDX-1.
No marques UX2 AUTHOR APPROVED.
No inicies UX3, L7 ni Book Phase 10.
No hagas stage, commit ni push.
```

**Roadmap execution handoff.** El ejecutor recomendado es [action-execute-roadmap-phases.prompt.md](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/.github/prompts/action-execute-roadmap-phases.prompt.md), en modo `stop_after_each_phase`, con máximo una fase. El prompt anterior se entrega aquí para revisión; **no está escrito en el roadmap y no constituye autorización**. La incorporación al roadmap y la implementación requieren una instrucción posterior del autor. La continuación automática requeriría además el modo explícito correspondiente.

**Evidencia y cierre de esta evaluación**

Se inspeccionaron las instrucciones y prompts indicados; contratos y cierres del roadmap; política de documentación/distribución; módulos relevantes de configuración, contratos, perfiles, cliente, proveedores, prompts, contexto, RAG, asistencia y estado; servicios, viewmodels, widgets y renderizado del Workbench; pruebas LLM/GUI; wrappers; procedencia y declaración de `two_comp_depot`; y evidencia guardada de UX2/R1 y pre-smoke.

El [reporte de pre-smoke](C:/DesarrolloyDatos/Areas/ProyectosNoFinanciados/SciSimulationIDE/PyxCybSim/notes/agent-runs/2026-10-14/codex-native-presmoke/REPORT.txt) y los logs examinados son **evidencia histórica**, no validaciones repetidas por esta tarea. El log focal inspeccionado registra 40 pruebas aprobadas, 73 deseleccionadas y exit code 0. El pre-smoke empleó proveedores falsos y dejó limitaciones de activación/foco nativo; no acredita llamadas reales ni aceptación del autor.

La validación realizada aquí fue estática. `git diff --check` terminó con **exit code 0**, con el aviso de conversión CRLF/LF del roadmap existente. No se creó un log nuevo de ejecución ni se alteró el estado previo del repositorio.

**Archivos cambiados por esta tarea: ninguno. UX2 permanece sin aceptación del autor. La ejecución se detiene aquí.**