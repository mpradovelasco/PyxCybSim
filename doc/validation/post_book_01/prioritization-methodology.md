# PB01.D · Método de evaluación y priorización

## Unidad de análisis y evidencia

La unidad de evaluación es cada ID original PB01-F. Su disposición viene de la columna `disposicion_C2` del registro integrado. La naturaleza técnica viene de B y conserva su contexto histórico. ID y verificación permiten acceder al historial completo en recuperación, clasificación y reconciliación y llegar a los recibos de C2. Las tres observaciones incidentales usan PB01-INC y se cuentan aparte. Los 255 vínculos aceptados sirven para detectar causas, controles y requisitos relacionados. Cero vínculos se convierten en duplicados por compartir un candidato. [Registro final C2](findings-reconciliation-final.tsv) · [Relaciones](reconciliation-relationships.tsv) · [Evidencia empírica](empirical-evidence-register.tsv)

Para cada caso se lee el comportamiento vigente, el contrato, el alcance probado y sus límites antes de evaluar consecuencias. El registro individual conserva aplicabilidad, detectabilidad, alternativa verificada o su ausencia, y la incertidumbre que limita la decisión. Las rutas de control, histórica y actual se vinculan por identidad y modalidad. `UNKNOWN` en prevalencia significa que carecemos de telemetría o de una muestra representativa de uso. La casuística de laboratorio establece posibilidad real dentro del fixture, con frecuencia de campo desconocida. [Evaluación individual](findings-prioritization.tsv)

| Dimensión | Criterio de juicio |
| --- | --- |
| Científica | `ALTO` si la consecuencia establecida o plausible puede alterar dosis, causalidad, estados, magnitudes, estimando o conclusión científica. `MEDIO` si compromete comparabilidad o reproducibilidad acotada. `BAJO` si la consecuencia científica es indirecta. Indicar en aplicabilidad qué se midió y en incertidumbre dónde el impacto sigue siendo potencial. |
| Funcional | `ALTO` para bloqueo de un flujo soportado, pérdida de acceso o salida sustancialmente incorrecta. `MEDIO` para degradación, limitación con flujo alternativo o cobertura de regresión relevante. `BAJO` para impacto de presentación o uso indirecto. Valorar si un rechazo temprano o una alternativa verificable permiten continuar. |
| Operativa | `ALTO` si la combinación afecta integridad, propiedad, ejecución fiable, accesibilidad efectiva o confianza en el medio. `MEDIO` para diagnóstico, observabilidad, configuración o calificación focal. `BAJO` para coste operativo indirecto. En una restricción aceptada, el nivel describe la consecuencia de perder la protección. |
| Exposición | Rutas, soportes, origen de datos, reloj, formato y contexto verificados. El expediente identifica errores silenciosos, rechazo explícito y controles posibles, sin deducir tasas de ocurrencia. |
| Evidencia | `EMPIRICA_DIRECTA` para la observación medida con recibo, incluso cuando es negativa o estrecha. `MIXTA_ACOTADA` combina una rama medida/histórica con brecha, ejecución parcial o identidad diferente. `ESTATICA_CORROBORADA` identifica contrato/implementación con controles anteriores. `DOCUMENTAL` se apoya en una decisión, diseño, acta o alcance aceptado. La fuerza no determina por sí sola el impacto. |
| Incertidumbre | Separar alcance actual, causalidad, promesa todavía sin definir y recurso necesario para calificación. Un hueco puede cambiar el siguiente tipo de acción sin reducir su consecuencia potencial. |
| Riesgo y alcance | Riesgo `ALTO/MEDIO/BAJO` en compatibilidad, regresión o efectos de estado. `FOCAL` para dueño local y contrato acotado, `ACOTADO_ENTRE_CAPAS` para responsabilidad de frontera explícito entre capas o capas más producto, `SUSTANCIAL` para combinaciones/proveedores que requieren varias pruebas o artefactos, `ESTRATEGICO_MULTICAMPANA` cuando depende de compromisos e infraestructuras de otros planes. Son estimaciones relativas sin horas, versiones ni fecha de entrega. |
| Valores no aplicables | `NOT APPLICABLE` en impacto, riesgo o alcance cuando la categoría de acción o la dimensión carece de aplicación al caso. `UNDETERMINED` indica que el efecto o alcance de una eventual intervención no se puede estimar con los comparadores disponibles. `NONE` indica ausencia de vínculo de planificación, no ausencia de evidencia. |

## Regla de prioridad

1. Asegurar masa/dosis, unidades físicas y causalidad cuando la ruta entrega un resultado incorrecto sin rechazo y el error material tiene oráculo independiente. Repetir un control de área por sí solo resulta insuficiente para una infusión retrasada.
2. Valorar después el error demostrado de estado, estimando o flujo soportado. Los defectos temporales de evento y de dominio de cola reciben valoración alta. La política científica pendiente afecta el orden de ejecución de la corrección, aunque su prioridad científica siga siendo alta.
3. Para aserciones fallidas cuyo contrato o responsabilidad está por establecer, priorizar investigación focal. Mantener el estado observado y su identidad, y usar una calificación adicional sólo si la afirmación depende de un medio, runtime o proveedor.
4. Si el mismo resultado falla por causas distintas, coordinar sólo el límite y oráculo compartidos. Si dos manifestaciones comparten mecanismo, preservar cada requisito independiente. La disponibilidad del recurso y el riesgo de regresión gobiernan la secuencia concreta.
5. Conservar cierres, límites aceptados, deferrals y dueños existentes. Proponer revisión sólo si la promesa o la evidencia cambia. En alcance comparable, un caso silencioso con difícil detección obtiene precedencia sobre un fallo explícito con alternativa comprobada. El coste preliminar informa coordinación una vez protegidos los invariantes.

| Urgencia | Uso |
| --- | --- |
| `CRITICA_CIENTIFICA` | Error silencioso demostrado de cantidad administrada o causalidad en los fixtures R197/R208. |
| `ALTA` | Estado o estimando comprometido, bloqueo de flujo soportado, o aclaración/calificación necesaria para una afirmación de alto impacto, delimitada por el tipo de la fila. |
| `MEDIA` | Diagnóstico, mantenimiento focal de regresión, mejora o calificación que admite coordinación sin desviar los invariantes de mayor riesgo. |
| `BAJA` | Seguimiento acotado, idealmente activado por recurrencia o necesidad concreta de ampliar soporte. |
| `DIFERIDA_DECISION` | El caso permanece en su autoridad o condicionado a una decisión de alcance/producto, aunque su impacto potencial sea importante. |
| `REFERENCIA_HISTORICA` | Control o antecedente cerrado, retirado o reconciliado que se preserva en futuros cambios. |

No se aplica un score ponderado. El desempate depende del daño demostrable, de la alternativa y del alcance que el autor elija calificar. Por ejemplo, con compromiso explícito de accesibilidad en una entrega, I16 sube en el orden de calificación. Con un objetivo de medir colas pequeñas, I18 se vuelve requisito de esa garantía. Las dos decisiones cambiarían el orden de esos carriles, sin alterar los errores de cantidad/onset reproducidos. La metodología permite mantener más de una secuencia válida cuando recursos y superficies no compiten.

## Consolidación y contabilidad

- Familia 1 abarca corrección científica y numérica. Familia 2 abarca corrección funcional y mantenimiento de regresión. Familia 3 abarca calificación y robustez operativa. Familia 4 abarca contratos y consolidación arquitectónica. Familia 5 abarca evolución y compromisos estratégicos.
- Se asigna una familia primaria por hallazgo. Las secundarias permiten encontrar impactos transversales. El campo `candidatos` recoge el vínculo, incluso cuando el ID sólo aporta un control histórico. Mandan el tipo, la elegibilidad y el límite de cada fila al definir qué cambio se consideraría.
- Un PB01-I es un objeto de planificación de ámbito y dueño coherentes. Puede ser corrección, diseño, investigación, calificación, mejora, control previo o derivación a un dueño existente. El conteo por familia usa la primaria. Candidatos y observaciones incidentales se cuentan una vez y las referencias cruzadas conservan el sentido de cada intervención.
- `CONTROL_PROTEGIDO` conserva contrato o evidencia y puede vincularse como regresión. `SEGUIMIENTO_ACOTADO` se activa si cambia la relevancia o se consigue el comparador. `REFERENCIA_HISTORICA`, `SIN_AUTORIZACION` y `DIFERIMIENTO_VIGENTE` quedan fuera de la propuesta de implementación. `AUTORIDAD_EXISTENTE` y `COMPROMISO_CON_PUERTA` conservan la autoridad previa. La preparación de contrato y un hallazgo elegible de calificación tienen puertas propias.
- Un arco dirigido va del antecedente al objeto dependiente. `BLOQUEA_IMPLEMENTACION` y `BLOQUEA_VERIFICACION_EN_ALCANCE` son puertas para el alcance explícito del arco. Los tipos de regresión compartida, orden preferente, coordinación e independencia son informativos. La dependencia arquitectónica puede ser de un contrato vigente o de un recurso todavía ausente. El verificador revisa ciclos usando sólo arcos bloqueantes.
- La agenda futura distingue prioridad de secuencia. R249 conserva prioridad alta, con diseño y ratificación previos a implementación. Una raíz corta válida habilita un futuro ensayo OM acotado aunque todavía exista deuda en rutas profundas. La primera repetición instrumental Qt requiere una comprobación de aislamiento, que se puede cumplir con el arnés actual.

[Matriz de recuentos](prioritization-matrix.tsv) · [Candidatos](candidate-interventions.tsv) · [Dependencias tipadas](intervention-dependencies.tsv) · [Decisiones pendientes](planning-decisions.md)
