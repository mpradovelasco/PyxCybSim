# PB01.B · Esquema de clasificación

Cada fila de [findings-classification.tsv](findings-classification.tsv) clasifica un ID de la [recuperación aceptada](findings-recovery.tsv). La secuencia de autoridad es decisión explícita del autor, definición científica o contrato de arquitectura, declaración/fuente/test versionado, ejecución u oráculo original, acta aceptada y resumen o diseño histórico. El complemento RC5 aporta comprobaciones de custodia y recibos, con el alcance registrado por miembro. [Suplemento RC5](RC5-supplement.md)

Las tablas usan UTF-8 y tabuladores. Las listas controladas se separan por comas. `NONE` indica ausencia de clasificaciones secundarias o capas relacionadas. `UNKNOWN` indica que falta información para delimitar un ámbito. `UNDETERMINED` indica que las hipótesis siguen abiertas con este expediente. `NOT APPLICABLE` indica que el eje carece de objeto, por ejemplo, el mecanismo de fallo de una retirada documental. El fundamento y los límites explican cada decisión. Las modalidades de A se copian literalmente como pares de ID y clase. Un modo cualificado históricamente queda vinculado al recibo y a su revisión.

## Registros

| Registro | Clave y campos |
| --- | --- |
| `findings-classification.tsv` | `id`, `original`, `titulo`, `campana`, `area`, `revision`, `artefacto` y `fuentes` retienen los campos homónimos de A. `recuento_A`, `clasificacion_original`, `disposicion_original`, `ultimo_estado_historico` y `relaciones_historicas` preservan su significado histórico y su texto. |
| `findings-classification.tsv` | `naturaleza` es exclusiva. `secundarias`, `manifestacion`, `capa_causal`, `capas_relacionadas`, `contexto` y `contrato` describen términos independientes. Una capa causal concreta con estado INDICIO_LOCALIZADO indica una hipótesis respaldada y localizada. |
| `findings-classification.tsv` | `evidencias_A`, `evidencias_RC5`, `modalidades`, `precision_modal` y `fuentes_RC5` permiten rastrear la prueba y su medio. `observacion`, `expectativa`, `infraccion`, `causalidad`, `disponibilidad` y `alcance_evidencia` son ejes independientes. `limite_evidencia_A` conserva la brecha de A. `nota_RC5` diferencia el aporte y sus límites. |
| `findings-classification.tsv` | `consecuencia_observada`, `consecuencia_potencial` y `aplicabilidad` describen efectos históricos, riesgos condicionales y condiciones de A. `fundamento` justifica naturaleza y ejes. `relaciones_B` tipifica vínculos conservando `relaciones_historicas`. |
| `findings-classification.tsv` | `elegibilidad` y `autoridad_compromiso` describen una disposición provisional. `estado_implementacion_actual` se conserva en todos los registros. `pregunta_abierta_A` reproduce la incertidumbre original y `pregunta_PB01_C` referencia la verificación propuesta. |
| `classification-matrix.tsv` | Clave `dimension,categoria`. `cantidad` cuenta IDs. Para cada dimensión exclusiva el denominador es 109. En `secundarias` y `contexto` el denominador sigue siendo 109 y una fila puede aportar en varias categorías. Las categorías sin registros y NONE se omiten en la matriz. |
| `reconciliation-questions.tsv` | Clave `pregunta_id`, con un `hallazgo` exacto. Conserva fuentes de A, revisión, medio, contrato, procedimiento histórico, evidencias originales y RC5, brecha original y referencias suplementarias. `criterio_propuesto` identifica el foco y condición de decisión. `oraculo_o_control` documenta el control independiente, el contractual o la decisión aplicable. |

## Vocabulario

### naturaleza

| Valor | Uso |
| --- | --- |
| DEFECTO_CIENTIFICO | Contradicción establecida con una definición, invariante o referencia científica en un caso histórico. |
| DEFECTO_NUMERICO | Problema demostrado de integración, aproximación o propagación numérica. |
| DEFECTO_DIMENSIONAL | Incumplimiento de una equivalencia o conversión de unidades. |
| DEFECTO_EVENTOS | Incumplimiento de semántica de entrada, administración o evento. |
| DEFECTO_API | Violación funcional o de API en el caso probado. |
| DEFECTO_DECLARATIVO | Incumplimiento localizado en parser, IR, validación, lowering o generación de una declaración. |
| DEFECTO_DATOS_METRICAS_EXPORTACION | Defecto establecido en dataset, cálculo o intercambio. |
| DEFECTO_TUTORIAL | Fallo del caso distribuido o referencia del ejemplo, con oráculo en ese artefacto. |
| DEFECTO_UI | Infracción establecida de la interacción o presentación del producto. Disponible para futuras clasificaciones con contrato y oráculo. |
| FALLO_PRUEBA | Aserción histórica fallida con atribución de producto pendiente. |
| BRECHA_REGRESION | Falta de un control persistente o de su identificación y cobertura. |
| BRECHA_CALIFICACION | Falta de evidencia de una combinación, plataforma, artefacto o recorrido. |
| EMPAQUETADO | Diferencia de disponibilidad de componente o dependencia por medio. Su obligación contractual se evalúa aparte. |
| ENTORNO_RUNTIME | Condiciones del entorno, herramienta externa o compatibilidad efectiva. |
| CONTRATO_CIENTIFICO | Una definición, dominio, estimador, tolerancia o garantía necesita delimitarse. |
| LIMITACION_DOCUMENTADA | Comportamiento o capacidad acotada según el contrato histórico. |
| FUERA_DE_SOPORTE | Exclusión explícita del subconjunto admitido. |
| RESTRICCION_ACEPTADA | Condición de producto o de entrega ya aceptada en su ámbito. |
| INTEGRIDAD_PERMISOS | Identidad, integridad de fuente, atribución, consentimiento o permiso efectivo. |
| CUSTODIA | Preservación, localizadores, recibos o procedencia de calificación. |
| MEJORA | Oportunidad respaldada por una observación cuyo cambio requeriría decidir alcance. |
| DIFERIDO | Aplazamiento o cuestión residual expresamente documentada. La autoridad de compromiso indica su alcance. |
| PROPUESTA | Diseño o extensión sin autorización específica encontrada. |
| RESUELTO | Cierre histórico con alcance y referencia preservados. |
| RETIRADO | Propuesta retirada, rechazada, excluida o superada por decisión explícita. |
| OBSERVACION | Control, contraejemplo o comportamiento establecido que sirve de referencia. |

`secundarias` comparte este vocabulario y puede indicar el dominio histórico de un asunto resuelto o retirado. El rótulo de la naturaleza primaria y los seis ejes delimitan qué se ha demostrado. La existencia de una brecha de calificación o de un residuo en un diseño no implica una obligación de entrega.

### manifestacion

| Valor | Capa |
| --- | --- |
| FUNDAMENTOS | Matemática y fundamentos científicos. |
| DECLARACION_MODELO | Modelos y datos declarativos autoritativos. |
| DECLARACION_EXPERIMENTO | Declaración y contrato de experimento. |
| PARSER_IR | Parser y representación intermedia. |
| VALIDACION | Validación de forma, dominio, dimensiones y referencia. |
| LOWERING | Traducción hacia las especificaciones ejecutables. |
| CODEGEN | Generación de artefactos y scaffolds. |
| INSTANCIACION | Instanciación del modelo o ensamblaje. |
| ESCENARIOS | Escenario, pauta y eventos de administración. |
| COMPILACION_AGRUPACION | Compilación de entradas y agrupamiento. |
| MOTORES | Propagación, tiempo, ZOH y estado en motores. |
| ESTUDIOS_POBLACION | Estudios, sweep, población y caso. |
| DATASETS | Producción y significado de datos y observables. |
| METRICAS_NCA | Métricas estructurales, muestrales y análisis no compartimental. |
| EXPORTACION | Formatos, manifiestos y artefactos de intercambio. |
| ADAPTADORES_EXTERNOS | Driver, runtime externo y outcome bridge. |
| WORKBENCH_SERVICIOS | Servicios y estado interno de Workbench. |
| WORKBENCH_PRESENTACION | Widgets, accesibilidad e interacción. |
| ASISTENCIA_AGENTE | Asistencia LLM, agentes, operación tipada y permiso. |
| DISTRIBUCION | Artefacto, dependencias, instalación y calificación de medios. |
| OPERACIONES | Arnés, entornos, preservación y tooling. |
| PRUEBAS | Cobertura y descubrimiento de pruebas persistentes. |
| TUTORIALES | Cuadernos y ejemplos distribuidos. |
| DOCUMENTACION | Autoridades editoriales, registros y decisiones de campaña. |
| UNKNOWN | El expediente carece de información para delimitar una capa. |

`capa_causal` admite estas capas y además `UNDETERMINED` y `NOT APPLICABLE`. En casos externos, ADAPTADORES_EXTERNOS puede denotar una frontera de ejecución o un componente upstream. El fundamento y el contexto nombran al actor cuando la evidencia lo permite. `capas_relacionadas` usa las capas concretas de esta tabla.

### contexto

| Valor | Ámbito |
| --- | --- |
| NATIVO | Ciencia o herramienta en checkout/entorno de desarrollo. |
| PORTATIL | Artefacto portátil identificado. |
| INSTALADO | Artefacto instalado identificado. |
| OFFSCREEN | Qt fuera de pantalla. |
| ESCRITORIO_VISIBLE | Observación de escritorio real. |
| OM_REAL | OpenModelica real. |
| FMU_REAL | Runtime FMU real. |
| R_REAL | R/PKNCA real, con paso interno alcanzado según el recibo. |
| FAKE_FIRST | Sustituto, arnés inyectado o simulación de driver. |
| SINTETICO | Datos, proveedor o tarea sintéticos según el localizador. |
| AUTENTICADO | Proveedor o agente autenticado históricamente. |
| DOCUMENTAL | Inspección, oráculo escrito, manifiesto, diseño o decisión. |

### observacion

| Valor | Criterio |
| --- | --- |
| ESTABLECIDA | La observación, ejecución o decisión específica se puede sostener con la evidencia citada. |
| DOCUMENTADA_PARCIAL | El resultado se conoce por acta o extracto y faltan datos primarios importantes para acotarlo. |
| UNDETERMINED | La observación permanece indeterminada. |

### expectativa

| Valor | Criterio |
| --- | --- |
| ESTABLECIDA | Definición, invariante o expectativa con autoridad identificada para el caso. |
| ASERCION_HISTORICA | Expectativa del nodo recuperado, con alcance contractual del producto por determinar. |
| ALCANCE_DOCUMENTADO | Límite, objetivo o comportamiento descrito históricamente, con su ámbito. |
| UNDETERMINED | Falta adjudicar la expectativa aun para ese caso. |
| NOT APPLICABLE | El registro carece de expectativa de comportamiento. |

### infraccion

| Valor | Criterio |
| --- | --- |
| ESTABLECIDA | La salida histórica contradice un contrato o invariante identificado para el caso. |
| SIN_INFRACCION_EN_EL_CASO | El caso observado concuerda con su control o límite documentado. |
| UNDETERMINED | La discrepancia, autoridad o alcance contractual del producto requiere contraste. |
| NOT APPLICABLE | El registro documenta una decisión o una falta de cobertura, sin adjudicación de infracción. |

### causalidad

| Valor | Criterio |
| --- | --- |
| MECANISMO_HISTORICO_DELIMITADO | Evidencia y fuente/contraste aíslan el mecanismo local. Cualquier generalización exige otra evidencia. |
| INDICIO_LOCALIZADO | El expediente acota un área, condición o correlación sin establecer el mecanismo completo. |
| UNDETERMINED | Falta aislar la causa. |
| NOT APPLICABLE | El registro no requiere un mecanismo de fallo, por ejemplo, un control o una decisión voluntaria. |

### disponibilidad

| Valor | Criterio |
| --- | --- |
| EVIDENCIA_REFERENCIADA_ACCESIBLE | Las referencias citadas permiten consultar lo necesario para la afirmación acotada, sea acta, original o control. |
| ACCESO_PARCIAL | Falta un recibo, medición, contraparte o granularidad relevante. |
| SOPORTE_DOCUMENTAL | La evidencia sustantiva de la afirmación es el documento o decisión. |
| COMPLEMENTO_RC5_SELECTIVO | Un recibo localizado aporta soporte. Se conservan el soporte original y las limitaciones del suplemento. |

### alcance_evidencia

| Valor | Criterio |
| --- | --- |
| CASO_HISTORICO | Un fixture, nodo o configuración identificados. El alcance queda circunscrito a ellos. |
| CONTROLES_DELIMITADOS | Controles positivo/negativo, otros medios o derivaciones en el dominio identificado. |
| ALCANCE_DE_LA_DECISION | Ámbito de una exclusión, disposición, brecha o definición documental. |

### elegibilidad

| Valor | Disposición provisional |
| --- | --- |
| CORRECCION | Potencial implementación correctiva. |
| INVESTIGACION | Potencial investigación científica. |
| CALIFICACION | Potencial campaña de calificación. |
| REGRESION | Potencial ampliación de cobertura de regresión. |
| DOCUMENTACION | Potencial mejora de documentación, presentación o diagnóstico. |
| DISTRIBUCION | Potencial corrección de distribución, condicionada al contrato del medio. |
| OPERACIONES | Potencial mejora operativa. |
| LIMITACION | Limitación o decisión aceptada para consideración del autor. |
| DIFERIMIENTO | Aplazamiento registrado con autoridad de la decisión o del alcance aceptado. |
| PROPUESTA | Propuesta sin aprobación. |
| REFERENCIA | Referencia histórica o custodia sin una acción nueva establecida. |
| RECONCILIAR | PB01.C debe resolver la elegibilidad. |

### autoridad_compromiso

| Valor | Criterio |
| --- | --- |
| APLAZAMIENTO_RATIFICADO_AUTOR | Decisión explícita que ratifica el aplazamiento, como D1–D7. |
| DIFERIMIENTO_DEL_ALCANCE_ACEPTADO | Exclusión o aplazamiento dentro de una autoridad de alcance aprobada. |
| PREVISION_EN_DISENO | Deuda/posibilidad documentada cuya entrega no tiene decisión explícita identificada. |
| PROPUESTA_NO_AUTORIZADA | Hipótesis o propuesta propia sin fase autorizada. |
| NOT APPLICABLE | El registro no representa un compromiso. |

### relaciones_B

| Valor | Criterio |
| --- | --- |
| INVARIANTE_COMPARTIDO | Existe una definición o propiedad común. |
| AREA_RELACIONADA | Comparten una capa o superficie con algún efecto comprobable. |
| POSIBLE_CAUSA_COMUN | Hipótesis de mecanismo compartido, abierta. |
| CONTEXTO_RELACIONADO | Relación contextual sin atribución causal. |
| MISMO_INCIDENTE_HISTORICO | Manifestaciones distintas de la incidencia original. |
| POSIBLE_DUPLICADO | Posible solapamiento de compromiso por reconciliar. |
| ANTECEDENTE | Cambio o decisión anterior. |
| MANTENIMIENTO_CERRADO_RELACIONADO | Cambio histórico aceptado asociado a una nueva observación o un límite abierto. |
| CALIFICACION_COMPARTIDA | Un criterio del mismo alcance de calificación requiere delimitarse en conjunto. |
| DEPENDENCIA_POSIBLE | Una decisión o capacidad posterior puede depender de otra. |
| PRUEBAS_INDEPENDIENTES | Los fixtures y oráculos deben conservarse por separado. |

## Reglas de interpretación

- La observación, la expectativa, la infracción y la causalidad se adjudican en campos distintos. Por ejemplo, F0038 conserva altura 183 frente a 195, expectativa del test e infracción del producto por determinar. En F0005 el cero de una prueba de error esperado acredita la reproducción del TypeError.
- Una modalidad se preserva aun si la prueba es limitada. `precision_modal` distingue referencia analítica, oráculo numérico independiente, inspección de fuente, prueba, fake-first, datos sintéticos, Qt offscreen o visible, medio y autenticación. Un mismo recibo puede combinar modalidades. La clase A se conserva incluso cuando un detalle del recibo acota su interpretación.
- `evidencias_RC5` contiene sólo recibos asociados explícitamente en el suplemento. `fuentes_RC5` añade sus fuentes y el manifiesto común. Para F0087 este último es la autoridad de localización. El estado histórico de A no se recalcula por acceso al nuevo localizador.
- La incertidumbre de causalidad no limita el recuento de hechos observados. Cuando no aplica el eje se explica el tipo de caso, alcance, decisión o control en `fundamento`. Existe una pregunta concreta de reconciliación incluso para referencias cerradas, para comprobar identidad y evitar reaperturas por semejanza.
- PB01.B deja `CURRENT IMPLEMENTATION STATUS — NOT YET RECONCILED` en los 109 registros. Las verificaciones propuestas requieren PB01.C y su autorización. La elegibilidad carece de prioridad, orden y compromiso de entrega.
