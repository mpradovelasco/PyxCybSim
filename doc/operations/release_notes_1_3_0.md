# PyxCybSim 1.3.0

Fecha de versión **1 de diciembre de 2026** (`2026-12-01`). Esta fecha identifica
la versión del producto. La construcción y la publicación tienen fechas propias.
PyxCybSim se distribuye gratuitamente bajo BSD-3-Clause, que permite el uso
comercial. Los componentes de terceros conservan sus propios términos.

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
- Workbench mantiene perfiles de asistencia para HTTP local, OpenAI, Gemini y
  Groq. La disponibilidad de cada ruta depende de su configuración, sus SDK
  o servicios y los permisos aplicables. Codex-managed usa su integración
  externa. La cobertura de SIWC corresponde a los pilotos y pruebas que
  especifica la documentación.
- Workbench admite modelos declarativos `.modelspec` y experimentos
  `.experimentspec`. Un experimento 1.2 puede resolver el modelo de un paquete
  Modelica de proyecto y producir trayectorias, datasets y exportaciones en
  los recorridos calificados.
- La regresión científica acreditó cuatro casos LTI con cinco CSV idénticos
  a la referencia P1-C y el caso TMDD `DynamicNonlinearBaseline` con sus dos
  métricas. La evidencia de ejecución externa incluye casos representativos
  de OpenModelica y FMU mediante el runner y el recorrido declarativo.

## Requisitos opcionales y límites

- La ejecución de celdas requiere un entorno Jupyter compatible. Abrir,
  navegar o restaurar un notebook conserva el carácter explícito de la ejecución.
- Para compilar o ejecutar modelos directamente con OpenModelica, instala
  una versión compatible de OpenModelica y las bibliotecas del modelo.
  Los medios incluyen FMPy para ejecutar FMU compatibles con Windows de
  64 bits. El FMU debe incluir código o binarios utilizables en la máquina
  y satisfacer sus propios requisitos. Se verificaron casos FMI 2.0 y
  OpenModelica reales en ambos medios. OpenModelica es sensible a rutas
  profundas en Windows. El carril paralelo queda pendiente de calificación.
  Consulta [los requisitos de runtimes](../../INSTALL-TOOLCHAINS.md).
- En Source, la ventana temporal entre renombres, la recuperación y los
  sistemas de archivos cubiertos se detallan en el
  [informe de integridad de Source](../validation/workbench_source_integrity_b1.md).
  La durabilidad frente a pérdida de alimentación queda fuera de lo acreditado.
- Codex-managed se comprobó con casos sintéticos locales en ambos medios y
  con un turno autenticado en D2 RC5. La cobertura histórica de D2-L RC2 y
  los límites de observación del modelo efectivo y de Undo tienen sus
  propios recibos. [Calificación instalada](../validation/pyxcybsim_1_3_gate_f.md)

## Instalación y transición desde 1.2.0

Descarga el ZIP portátil D1 o el instalador D2 para Windows x64, junto con
el ZIP `SOURCE` y `SHA256SUMS.txt`. Compara el SHA-256 del medio elegido
con la línea del mismo nombre en el archivo de sumas. PowerShell permite
calcularlo con `Get-FileHash -Algorithm SHA256 <archivo>`. Consulta
`THIRD_PARTY_NOTICES.md` y las guías de sustitución incluidas en el producto.
El ZIP `SOURCE` reúne las fuentes correspondientes, las licencias y las
instrucciones de reconstrucción.

- **D1 portátil.** Extrae el ZIP completo en una carpeta nueva con permiso
  de escritura, mantén su estructura y abre `PyxCybSim-Workbench.cmd`.
- **D2 por usuario.** Ejecuta el instalador y abre PyxCybSim Workbench desde
  el menú Inicio. El instalador se entrega sin firma Authenticode. Windows
  puede mostrar un aviso de SmartScreen o bloquear el archivo según la
  política del equipo. Verifica la procedencia y el SHA-256 antes de ejecutarlo.
- **Desde 1.2.0 L7 RC13.** Cierra Workbench y conserva una copia verificada
  de proyectos, fuentes, resultados, perfiles, personas, historial y demás
  datos locales que quieras conservar. Traslada fuera de la raíz de la
  aplicación cualquier archivo propio que guardaste allí. Desinstala 1.2.0
  y realiza una instalación limpia de 1.3.0 con la raíz de destino libre.
  Abre el proyecto explícitamente y verifica el acceso a los datos antes
  de retirar la copia de seguridad. La actualización directa desde RC13
  queda fuera del procedimiento soportado.
