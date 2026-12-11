# PB01.D · Decisiones para revisión del autor

PB01.C se aceptó en `161ecadd877645e5c9dcb01863d5c63617c95554`. La autorización de PB01.D cubre evaluación y propuesta. CDEC-01 permite preparar una corrección de dominios legacy. CDEC-02 caracteriza garantías por escala, dominio y tolerancia. CDEC-03 pide evidencia antes de fijar comparabilidad y semántica temporal. Cada puerta pendiente revisa acciones futuras dentro de esos límites. [Decisiones aceptadas C2](contract-decisions.md)

## Antes de autorizar PB01.E

### PB01-DG01 · Ratificar el núcleo correctivo y sus límites

**Propuesta.** Dar precedencia a I01 para R197/R208, conservar I02 independiente y preparar I03 desde el inicio. Mantener I04 condicionado al contrato, e incluir I05/I06 e I07 como mantenimiento focal compatible. Confirmar separación de los invariantes de cada variante de R208 y el dueño de la fuente distribuida. La decisión selecciona qué se convierte en roadmap ejecutable en PB01.E. La ejecución de cada futura fase conserva una autorización propia.

### PB01-DG02 · Seleccionar investigación y calificación para el roadmap

**Propuesta.** Incluir I08/I09 como investigaciones con salida de contrato, y el guard I25 cuando se instrumenten. Incluir sólo las calificaciones que sustenten una promesa de producto identificada. Considerar primero el diagnóstico de rutas OM si se requiere ese carril. Seleccionar explícitamente entre las brechas de D2, R embebido, cancelación, backend FMI, lector y otros medios. El resto puede constar como condicionado o remitido a su dueño. La falta de la instalación, runtime o escritorio calificado limita su futura ejecución y deja viable la planificación de mantenimiento.

## Puertas de diseño o evidencia en el futuro roadmap

### PB01-DG03 · R249, política terminal y migración

**Propuesta.** Aprobar el resultado de I03 antes de I04. Definir admisibilidad del cero final, frontera de integración, fit, continuidad y significado del estimando, incluyendo rechazo explícito cuando proceda. Determinar diagnóstico, compatibilidad válida y cómo se comparan o reanalizan resultados de estudios si cambia el valor. Preservar el rechazo estricto M1/M2, rutas finitas, estructurales y VCLz con CLz suministrado. Mantener interpretación del cero sin imputación ni BLOQ automático. Es un bloqueo de implementación de I04. PB01.E puede planificar la puerta sin resolverla.

### PB01-DG04 · R171, garantía que requiere una cola

**Propuesta.** Decidir si se necesita sólo explicar aplicabilidad y tolerancias o también un criterio explícito de error, signo o balance para estados/observables por escala. Si alguna aplicación requiere un método preservador de positividad, delimitar su dominio y referencia antes de proponerlo. Mantener el modelo matemático, las garantías actuales del método y la evidencia experimental por separado. Mantenimiento de R170 conserva independencia.

### PB01-DG05 · R224/R225, dos decisiones de datos y un alcance de procedencia

**Propuesta.** Por cada formato, decidir si el contrato exige coordenada común, conversión con factores/units declarados, separación o rechazo/diagnóstico de dimensiones y bases incompatibles. En decisión independiente, fijar consulta fuera de rango, tiempo de procedencia del dato retenido y qué horizonte/interpolante define un extremo. Si se amplía consumo de resultados manuales, decidir qué garantía de autoría y runtime debe mostrar cada tabla. Mantener ventanas, metadatos y reglas actuales hasta identificar las decisiones por medio.

### PB01-DG06 · Elegibilidad de las investigaciones Qt

**Propuesta.** Aceptar los seis nodos de tema y el nodo geométrico como alcance de investigación de I08/I09. Antes de promover a corrección, validar si el contrato de presentación/fixture sigue vigente, atribuir causa y preservar las aserciones relevantes. Para una copia temporal se exige conftest y guard efectivo con evidencia. Las tres no reproducciones quedan en seguimiento. Si reaparecen, conservar revisión Qt, backend, geometría y contrastes originales.

### PB01-DG11 · Lado de una discontinuidad

**Propuesta.** Si un análisis depende de evaluar exactamente en el evento, acordar quién define y declara el lado entre backend, resultado, dataset y estimador. Decidir qué metadatos y política de duplicados necesita ese consumidor. Post-jump nativo y el resultado puntual comprobado de OM tienen fuentes independientes. Una política particular se puede diferir si ningún flujo a planificar requiere el lado.

## Decisiones de producto y publicación

### PB01-DG07 · Promesas de soporte y recursos por medio

**Propuesta.** Elegir qué pares producto/runtime y qué configuraciones se desean afirmar. D2 XLSX exige la instancia 1.3.0 exacta y escritura/relectura funcional. Rscript y R embebido conservan sus propios ámbitos. OpenModelica debe declarar rutas, versión y clase; FMI confirma backend; cancelación exige sesión activa propia y lector exige interacción real. Si se cambia distribuidor, firma, build, componentes o filesystem, aplicar sus puertas vigentes. Los recibos reutilizados se citan por artefacto. Instalación, rebuild, nuevas ejecuciones reales y publicación requieren autorización propia.

### PB01-DG10 · Comunicación interina para PyxCybSim 1.3.0

**Propuesta.** Autorizar, si interesa, un aviso focal de cantidad/soporte y revisar resultados previos sólo si se usaron las rutas y condiciones identificadas. Considerar nota adicional para R170/R249 y aclaraciones de flujo R236/R40/R202. El aviso debe citar el tag, distinguir fuente de calificación de producto y declarar las alternativas verificadas en casos concretos. Un futuro correctivo requiere gates científicos, de producto y de publicación. La propuesta se detalla por destinatario en el informe. [Implicaciones para 1.3.0](PB01-D-prioritization.md#implicaciones-para-pyxcybsim-130)

## Decisiones que pueden quedar en sus dueños

### PB01-DG08 · Ampliación de calificación de asistencia

**Propuesta.** Mantener LLM V1 y SIWC como autoridades para proveedores, permisos, configuración, consentimiento y modalidad. Elegir sólo ampliaciones asociadas a un soporte que se quiera prestar. Mantener L0 y fases posteriores con autorización separada, los límites del producto y el retiro C3/RDX3. Una prueba autenticada necesitaría candidato, cuenta, datos, presupuesto y alcance expresos.

### PB01-DG09 · Biblioteca, DB y capacidades estratégicas

**Propuesta.** Mantener cerrado el diseño ya aceptado y conservar Phase 18 tras verificación de APIs reales del backend. Decidir si se aprueba un roadmap de backend con custodia, acceso, clonación y estudios reproducibles. Evaluar por separado estimación de población, optimización/diseño, capacidades Workbench posteriores, binding externo, extensiones de DSL y reconsideración de D1–D7. Distinguir las exclusiones científicas ratificadas de los diferimientos reconsiderables. La falta de un backend o de autorización de capacidades excluye esa ejecución y permite planificar la corrección focal.
