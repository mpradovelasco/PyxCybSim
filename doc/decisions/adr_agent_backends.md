# ADR · Backends agénticos opcionales en PyxCybSim

Decisión aceptada por el autor el 27-11-2026. Codex es el backend inicial
y D1 autenticado tiene prioridad. El agente es opcional. Workbench seguirá
permitiendo el trabajo científico con la opción «Sin backend agéntico».
El [roadmap de integración](../design/codex_authenticated_product_integration_roadmap.md)
mantiene el orden y las puertas de autorización.

PyxCybSim conserva la autoridad sobre el proyecto, los consentimientos,
las operaciones científicas y la revisión de cambios. Cada adaptador
conserva el protocolo nativo y registra su propia procedencia. Los
consentimientos y el alcance efectivo se comprueban por backend y
proyecto. El contrato de Codex D1 sigue en su
[frontera Responses](../architecture/codex_d1_responses_protocol.md).

## MB-1 · Arquitectura común

Planificado. El PASS autenticado de Codex D1 y la aceptación del autor
quedaron acreditados el 28-11-2026. La implementación requiere una
autorización posterior. [Baseline funcional D1](../design/codex_authenticated_product_integration_roadmap.md#p1-d1--done--author-approved)

Definir una interfaz pequeña para capacidades, sesiones, eventos,
herramientas, permisos, cancelación, errores, procedencia y resultados.
La interfaz representa las operaciones de PyxCybSim y permite que cada
adaptador mantenga su semántica de sesión y eventos. Su aceptación exige
conservar la experiencia de Codex y la operación sin agente, demostrar
el despacho mediado de Bind/Lower y Run, y preservar edición, diff,
Review only y Undo con atribución verificable.

Usar la evidencia, las pruebas y las regresiones de D1 para detectar
capacidades comunes y preservar la autoridad de PyxCybSim. Los
contratos de Codex para Responses, JSONL, SIWC y el app-server
pertenecen a su adaptador. Su incorporación a la interfaz común
requiere comprobar la necesidad compartida con los demás backends.

## MB-2 · OpenCode offline

Planificado, con implementación pendiente de autorización. Depende de
MB-1 aceptado. OpenCode será el primer adaptador adicional. Seleccionar
una versión fijada y su API soportada. La primera calificación usa
proveedores sintéticos o locales y ámbitos propios para credenciales,
historial y consentimientos.

La aceptación exige verificar sesiones, mensajes, eventos de ejecución,
herramientas, autorización, cancelación, diff y recuperación. El candidato
debe demostrar aislamiento de procesos, archivos y red en Windows,
revocación, limpieza y uso autorizado del Scientific Worker. Identificar
los binarios y dependencias distribuidos, sus licencias y avisos.
[API de OpenCode](https://opencode.ai/docs/build/client)
· [Licencia del repositorio de OpenCode](https://github.com/anomalyco/opencode/blob/dev/LICENSE)

## MB-3 · Distribución, selección y autenticación

Planificado, con implementación pendiente de autorización. Depende de
MB-2 aceptado. El instalador ofrecerá «Sin backend agéntico», «Codex»
y «OpenCode». Para cada backend ofrecerá detectar una instalación
compatible o aprovisionar opcionalmente una versión compatible, previa
aceptación del usuario y verificación de integridad. Workbench permitirá
cambiar el backend posteriormente con su propia admisión de sesión y
consentimiento.

La aceptación exige calificar D1 y D2 por separado, incluida la
operación sin agente. Para cada backend y modalidad se revisarán
instalación, actualización, licencias y avisos, sesiones, modelos,
proveedores, credenciales, autenticación, cancelación y límites de
permisos. OpenCode requiere evidencia propia para cada garantía de
autenticación, confinamiento y egreso.

## Licencias y condiciones del servicio

PyxCybSim conserva BSD-3-Clause. El repositorio de Codex 0.167.1
declara Apache-2.0 y el repositorio de OpenCode declara MIT. La decisión
sobre redistribución se toma para cada artefacto concreto, incluidos
sus componentes, avisos y obligaciones.
[PyxCybSim](../../LICENSE)
· [Codex 0.167.1](https://github.com/openai/codex/blob/rust-v0.167.1/LICENSE)
· [OpenCode](https://github.com/anomalyco/opencode/blob/dev/LICENSE)

El uso de ChatGPT a través de SIWC está sujeto a las condiciones del
servicio aplicables a la cuenta, con su propia elegibilidad y límites.
La autenticación y cualquier habilitación de proveedores se califican
por separado de las licencias de software.
[Condiciones de OpenAI](https://openai.com/policies/)
· [Límites de SIWC para proyectos de código abierto](https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations)
