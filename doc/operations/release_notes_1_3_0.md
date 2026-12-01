# PyxCybSim 1.3.0

Fecha de versión **1 de diciembre de 2026** (`2026-12-01`). Esta fecha identifica
la versión del producto. La construcción y la publicación tienen fechas propias.

## Workbench

- Apertura de proyectos externos, navegación y recuperación del estado de
  sesión conforme a los recorridos validados. La ayuda describe los menús,
  diagnósticos y operaciones disponibles.
- Source comprueba el contenido y la identidad de archivos ordinarios sobre
  NTFS fijo local de Windows, conserva el borrador ante conflictos y protege
  fuentes generadas y recursos instalados. Las operaciones de Review y Undo
  están sujetas a la atribución y a la revisión verificada del archivo.
- Monitor conserva el último resultado válido y permite seguir exportándolo
  tras un fallo, un resultado parcial o una cancelación posterior. Experiment
  conserva el diagnóstico del intento más reciente.
- Los notebooks admiten navegación, edición y ejecución explícita de celdas
  con un kernel persistente. El guardado del notebook, el estado del kernel
  y la exportación de resultados se gestionan por separado.

## Asistencia y ejecución científica

- Codex Agent es opcional. Con la integración disponible, admite tareas
  generales de proyecto, herramientas de shell, Python y Git, y revisión de
  cambios. El flujo gestionado por Codex y la ruta SIWC conservan contratos
  propios.
- Los formatos Windows D1 y D2 se construyen sin el runtime de Codex. Workbench
  puede usarse de forma autónoma. Obtén Codex 0.167.1 para Windows con sus
  auxiliares oficiales y abre **Codex › Optional Codex runtime…** para
  examinarlo o seleccionar su ejecutable. D2 informa de la disponibilidad
  durante la instalación. Puedes añadir el runtime más tarde sin reinstalar
  PyxCybSim. [Distribución oficial de Codex 0.167.1](https://github.com/openai/codex/releases/tag/rust-v0.167.1)
- Codex Agent puede usar seis operaciones científicas de PyxCybSim:
  descubrimiento, inspección, validación, Bind/Lower, ejecución y consulta de
  resultados. Su uso depende del contexto del proyecto y de los permisos
  aplicables.
- La regresión científica acreditó cuatro casos LTI con cinco CSV idénticos
  a la referencia P1-C y el caso TMDD `DynamicNonlinearBaseline` con sus dos
  métricas. La evidencia de ejecución externa incluye casos representativos
  de OpenModelica y FMU mediante el runner y el recorrido declarativo.

## Requisitos opcionales y límites

- La ejecución de celdas requiere un entorno Jupyter compatible. Abrir,
  navegar o restaurar un notebook conserva el carácter explícito de la ejecución.
- OpenModelica y FMU requieren sus runtimes compatibles. La calificación de
  OpenModelica detectó sensibilidad a rutas profundas en Windows. El carril
  paralelo queda pendiente de calificación.
- En Source, la ventana temporal entre renombres, la recuperación y los
  sistemas de archivos cubiertos se detallan en el
  [informe de integridad de Source](../validation/workbench_source_integrity_b1.md).
  La durabilidad frente a pérdida de alimentación queda fuera de lo acreditado.
- La evidencia autenticada D2-L Live corresponde al candidato histórico
  D2-L RC2. Los límites de observación del modelo efectivo y de Undo se recogen
  en el [informe D2-L Live](../validation/p1_d2l_c2_3_live.md).

La calificación instalada de los candidatos finales D1 portátil y D2 por
usuario, incluida la transición desde un D2 genuino de 1.2.0, corresponde a la
Puerta F. Los casos, las modalidades de prueba y sus límites se documentan en
el [informe de regresión integrada](../validation/pyxcybsim_1_3_gate_d.md).
