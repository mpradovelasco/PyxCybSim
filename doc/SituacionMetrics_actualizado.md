# Situación de Metrics y LLM en PyxCybSim
## Actualización centrada en el cierre de PK Metrics y en la preparación del trabajo del agente

**Fecha:** 27 de septiembre de 2026.  
**Prioridad:** Metrics → LLM → revisión global del libro → cierre de publicación.  
**Estado del documento:** situación técnica y científica, inventario de pendientes y base de planificación. **No es una autorización para implementar ni sustituye un roadmap canónico del repositorio.**

Esta versión actualiza `SituacionMetrics.md` incorporando las aclaraciones del autor y la revisión de `experiments/VdStudy`. La corrección principal respecto al primer diagnóstico es:

> **La dirección de entrada ya está implementada mediante `B`, `j` y `u`. La ampliación pendiente es admitir explícitamente un observable escalar general `C` en las funciones públicas pertinentes de `ltimetrics.py`, conservando la ruta actual `V1`/`Vc` + `central_idx`.**

Los nombres de funciones nuevas y las fases de software indicados a continuación son **propuestas**, no APIs existentes ni decisiones de interfaz ya aprobadas. El agente debe cerrar sus contratos antes de programarlas.

---

## 0. Fuentes, alcance y lectura del documento

### 0.1 Autoridades y revisión de referencia

| Dominio | Fuente de referencia | Qué establece |
| --- | --- | --- |
| Código, interfaces, tests y orquestación | `mpradovelasco/PyxCybSim`, `main` en `55274ecb26fd014d613247626991a2a9f339ac55` | Comportamiento implementado y rutas actuales. |
| Manuscrito del libro y figuras | `mpradovelasco/simulation_books`, `main` en `2ef59687dcd9659049fcc7bfafd726a084f4e5dc` | Fuentes físicas bajo `pyxcybsim/`; no confundirlas con el enlace local `book/`. |
| Marco científico de las métricas | `doc/CybSimPKMetrics.pdf`, revisión de entrada de 116 páginas (identidad histórica; revisión canónica actual indicada al final) | Definiciones, derivaciones, casos particulares, NCA y la parte MLMA que queda excluida de esta implementación. |
| Desarrollo científico ya utilizado | `doc/MainRevisitingVd.pdf`, 38 páginas, aportado por el autor | Manuscrito *A new insight in PK distribution volume metrics, Vss and Vz: theory and in-silico study*. En revisión por pares según el autor. |
| Documento que se actualiza | `SituacionMetrics.md` | Situación inicial de Metrics/LLM y propuesta de secuencia hasta publicación. |
| Decisiones de alcance | Aclaraciones del autor en esta conversación | Dos módulos de métricas, exclusión de MLMA, prioridad MRT y R, y DB/optimización después de la primera versión del libro. |

Los dos HEAD anteriores se han vuelto a consultar al preparar esta actualización. El agente deberá consultar los HEAD vigentes al iniciar su tarea y registrar cualquier diferencia. Los enlaces de referencia del final están fijados a las revisiones de esta actualización.

Las referencias `[SW…]`, `[EXP…]`, `[DOC…]` y `[LL…]` remiten a archivos del repositorio. Las referencias **F1** y **F2** remiten a los PDF anteriores, identificados también por SHA-256 al final. Sus rutas canónicas dentro del repositorio son `doc/CybSimPKMetrics.pdf` (F1) y `doc/MainRevisitingVd.pdf` (F2).

**Nivel de evidencia:** revisión estática de fuentes, contratos y notebooks; contraste con los documentos científicos y con la revisión previa. No se han reejecutado las simulaciones de VdStudy, la suite de tests, R/PKNCA, proveedores LLM ni los builds del libro para producir este archivo. Los estados PASS de roadmaps son estados registrados, no nuevas ejecuciones de esta actualización.

### 0.2 Decisiones del autor que deben preservarse

1. **Todas las PK metrics estructurales/matriciales LTI se mantienen en `core/metrics/ltimetrics.py`.** La organización puede hacerse por secciones, helpers y nombres; no crear `accumulation.py`, `acc.py`, un módulo separado de MRT ni otro módulo de producción para cada familia.
2. **Los estimadores sobre perfiles muestreados se organizan en `core/metrics/moments.py`.** Deben diferenciar NCA, semi-NCA y comprobaciones basadas en estados simulados.
3. **MLMA es exclusivo de CybSim y no se implementará en PyxCybSim.** No trasladar componentes Modelica, conectores, mecanismos de seguimiento regional ni controles de ejecución de S1.4 de F1.
4. El próximo trabajo científico se articula en **un artículo sobre MRT y otro sobre R**, apoyados en F1 y en la experiencia del artículo Vss/Vz.
5. Base de datos, optimización dinámica y estimación/optimización poblacional quedan **después de la primera versión del libro**. No son prerrequisitos de MRT, R ni LLM.

Estas decisiones no autorizan a cambiar automáticamente un roadmap del repositorio. Su reconciliación documental debe quedar registrada cuando se abra el trabajo canónico.

### 0.3 Cómo interpretar el inventario

**Existente** significa que se ha identificado código; no equivale a cobertura completa de toda la teoría. **Parcial** distingue capacidad interna, adaptación declarativa o especialización central de una API pública general. **Propuesta** identifica trabajo todavía no implementado. **Pendiente de contrato** señala que no debe copiarse una fórmula o publicarse una firma antes de resolver sus supuestos.

---

## 1. Estado del roadmap del libro

La autoridad operativa sigue siendo `doc/docsource_extension_external_layer.md`. Su estado actualizado reconoce el cierre de Phase 7, Phase 7L y Phase 8; las secciones históricas de ese mismo archivo no deben reinterpretarse como pendientes actuales. [DOC1]

| Fase del libro | Situación registrada | Dependencia relevante |
| --- | --- | --- |
| 7 / 7L | PASS / COMPLETE; aceptación del autor de la parte correspondiente | User Guide, Workbench, figuras y adaptación de formato. No reabrir globalmente. |
| 8 | PASS / COMPLETE | Resultados y tutoriales. Preservar su evidencia aceptada. |
| 9 | NOT STARTED; confirmación de code readiness del autor requerida | Cierre del capítulo de métricas contra código, tests y contratos científicos actualizados. |
| 10 | Planificada, no iniciada; condicionada al estado del código LLM | Reconciliar el capítulo LLM con la capacidad realmente entregada. |
| 11 | Planificada, no iniciada | Revisión editorial y visual del libro completo después de las fases previas. |
| 12 | Planificada, no iniciada | Cierre reproducible de la primera versión, con autorización específica. |

La campaña de software **PK Metrics Completion** debe preceder al cierre editorial de Phase 9. La campaña LLM precederá a Phase 10. No utilizar una fase editorial para introducir silenciosamente nuevas capacidades científicas.

La «versión 1 del libro» no obliga a numerar el paquete Python como `1.0.0`: son identidades de release distintas.

---

## 2. Metrics: situación corregida y arquitectura que se conserva

### 2.1 Base implementada

`ltimetrics.py` contiene AUC/AUMC por resolventes, Vss, Vz, CL, CLz, reducciones mamilares y detección de flip-flop. `moments.py` contiene `moment`, `auc`, `aumc`, `CL_moments`, `Vss_moments` y `VCLz_moments`, con tratamiento de colas y diagnósticos en las rutas que los admiten. No todas las funciones públicas exponen las mismas opciones. [SW1] [SW2]

| Bloque | Situación útil para planificar |
| --- | --- |
| Vss/Vz y CL/CLz | Implementados para la interfaz de observación central; la generalidad en la entrada ya existe. Preservar los experimentos de referencia. |
| AUC/AUMC | Implementados tanto matricialmente como sobre muestras; precisar normalización, intervalo, cola y unidades en cada ruta. |
| MRT | Disponible como cantidad intermedia o cálculo de adaptadores, pero falta la separación pública y explícita de MRT sistémico y observable. |
| R y R̄ | Pendientes como APIs de métricas. Se implementarán dentro de los dos módulos existentes. |
| Bioavailability | Existe el uso de F conocida; no equivale a una API que estime Fabs/Frel. |
| Dosage prescription | Aplicación posterior de las métricas, no parte automática de su implementación. |

### 2.2 La entrada b ya está soportada: no rediseñarla como si faltase

La realización utilizada es

$$
\dot A(t)=KA(t)+Bu(t),\qquad y(t)=CA(t),
$$

con `K[destino, origen] = k_{origen→destino}`. En las funciones que usan `_u_direction`, `j` selecciona una columna de `B` o `u` combina sus columnas. Los índices públicos de canal son **1-based**. [SW1]

$$
b_{\mathrm{eff}}=B\hat u.
$$

Cuando se proporciona `u`, el helper actual lo normaliza por su norma euclídea. Cuando se proporciona `j`, construye el selector del canal. La validación exige **exactamente uno de `u` y `j`**: si se utiliza `u`, hay que indicar `j=None` porque el valor por defecto de las funciones habituales es `j=1`.

La dirección normalizada por cantidad que aparece en la teoría puede escribirse, si el denominador es positivo, como

$$
b=\frac{b_{\mathrm{eff}}}{\mathbf1^\mathsf T b_{\mathrm{eff}}},
\qquad \mathbf1^\mathsf T b=1.
$$

**No cambiar silenciosamente la normalización actual.** En cocientes homogéneos, como Vss y el MRT correctamente normalizado, la escala común se cancela. En AUC/AUMC considerados por separado la escala sí importa: una respuesta a un impulso de canales normalizados no es necesariamente la respuesta a una unidad de cantidad efectivamente introducida en el subsistema. CL también debe conservar el numerador de dosis efectiva que utiliza su contrato.

La notación `u` de estas funciones de métrica representa una **dirección de mezcla**, no una trayectoria temporal arbitraria de administración. Si R o MRT necesitan una forma temporal del input, su representación se diseñará explícitamente sin reinterpretar ese argumento existente.

### 2.3 C está presente, pero no como argumento público general de esas métricas

El modelo expone proyecciones en `mats.meta["Cs"]`. Los notebooks utilizan esas filas para formar perfiles, por ejemplo `A @ Cs["D_c"].T`. Eso no significa que `Vss_general_matrix` o `Vz_no_flipflop_matrix` reciban esas filas. [EXP1] [EXP2] [EXP3]

En la interfaz actual de `ltimetrics.py`, el observable se construye internamente como

$$
C=\frac{1}{V_1}e_c^\mathsf T
$$

a partir de `V1`/`Vc` y `central_idx`. El propio encabezado distingue «sistema y entrada generales» de «observable C arbitrario». `_sanitize_KBC(K, B=None, C=None)` ya puede comprobar dimensiones de C, pero eso no constituye una API pública que lo acepte. [SW1]

`central_idx` selecciona una coordenada observada; no permite expresar por sí solo un observable compuesto. Las fórmulas mamilares tienen, además, sus restricciones estructurales propias: no basta cambiar el índice para generalizarlas.

**Trabajo pendiente acotado:** admitir un C escalar explícito en las funciones generales pertinentes, manteniendo las llamadas actuales. La ampliación debe resolver entradas ambiguas: qué ocurre si se suministran simultáneamente C y V1/Vc, cómo se distinguen valores por defecto de selecciones explícitas y qué metadatos de observable se conservan. No queda aprobada aquí una firma concreta.

Para Vss, Vz y CL, C debe tener la interpretación de concentración pertinente. Un observable de cantidad o de flujo puede ser adecuado para un momento temporal, pero no convierte automáticamente un cociente en un volumen o un clearance.

### 2.4 Qué se hizo en VdStudy y qué debe conservarse

| Notebook | Observable utilizado en las métricas del estudio | Tratamiento de la entrada / utilidad para la campaña |
| --- | --- | --- |
| `Vdis_LTIStraubeFull.ipynb` | Concentración central de fármaco libre, `D_c`; el total se conserva para comparación de perfiles | Entrada core central. Referencia con y sin eliminación del complejo. [EXP1] |
| `Vdis_BjornssonFull.ipynb` | Concentración central `Cp` | Core central y selección de depots activos por ruta para el comportamiento terminal EV. [EXP3] |
| `Vdis_LTIStraubeLymphFull.ipynb` | Sigue siendo concentración central libre, no concentración linfática | Entrada efectiva local en `Lymph`, comparación con la central y diagnóstico NCA/matriz. Es la evidencia principal de b no central. [EXP2] |
| `Vdis_LTIStraubeLymphStrVal.ipynb` | Observables obtenidos de `Cs`; métricas referidas a la concentración central | Comprobaciones estructurales, core/extended y rutas. Es complementario al estudio completo. [EXP4] |

En el estudio linfático, el core tiene los estados `("D_c", "DR_c", "D_p", "Lymph")`; `Depot` se añade en extended. El `Bcore` del modelo permanece central. El notebook crea localmente `Bcore_lymph_input` con `_unit_input_to_state(..., "Lymph")` y utiliza esa dirección en Vss y CL. [EXP2]

La referencia denominada `IV_lymph_reference` es un **bolo instantáneo en Lymph**, no un IV central convencional. El notebook conserva `B_override=Bcore_lymph_input` y comprueba las matrices resultantes. Un detalle que el agente debe respetar: en esa ejecución concreta el bolo se aplica mediante **A0** y el input continuo es cero; `B_override` no administra por sí mismo la dosis. Los `DoseEvent` de esa construcción documentan la dosis y la ruta, y no deben aplicarse otra vez. [EXP2]

En flip-flop, `CLz_general_matrix` recibe `ka` y la dirección hacia Lymph para calcular el clearance del **core forzado**, excluyendo el depot de la cantidad del subsistema. `Vz_flipflop_matrix` obtiene la dirección de acoplamiento del depot seleccionado a partir de la matriz extendida. No sustituir estas construcciones por `CLz = ka * Vz` cuando sigue entrando fármaco desde el depot. [SW1] [EXP2]

También existen en el notebook linfático funciones locales que reciben K, B y C:

- `_standard_vss_nca_formula_from_matrix`: obtiene AUC, AUMC y el valor continuo de la fórmula NCA para la entrada considerada.
- `_vss_all_amount_exact_from_matrix`: obtiene la razón entre área de cantidad total y área del observable.
- `_vss_all_amount_sampled_with_tail`: comparación basada en estados muestreados y una cola calculada con K; **no es NCA puramente observacional**.

Son antecedentes útiles, no implementaciones públicas generales ya terminadas: las dos primeras seleccionan la primera columna de B y la llamada del estudio construye C central. No constituyen evidencia de pruebas con todo C arbitrario o con toda combinación multicanal. [EXP2]

**Consecuencia para el agente:** recuperar estos antecedentes para evitar duplicar trabajo, pero no modificar parámetros, observables, entradas, datasets ni resultados del artículo Vd como efecto lateral de añadir MRT/R. Las comprobaciones nuevas deben mantener identificable la referencia previa.

---

## 3. Inventario métrica por métrica

Las tablas separan capacidad existente y ampliaciones. Se basan en `ltimetrics.py`, `moments.py`, los exports y los adaptadores, contrastados con F1/F2. **No se propone implementar una función distinta por cada ecuación del documento.** Una misma API puede cubrir varias reducciones o regímenes si el contrato es explícito. [SW1] [SW2] [SW3] [SW4] [SW5]

### 3.1 Funciones existentes de ltimetrics.py: conservar y ampliar donde corresponda

| Familia | Función existente | Pendiente concreto | Relación con los artículos |
| --- | --- | --- | --- |
| AUC/AUMC del impulso | `AUC_AUMC_impulse_matrix` | C explícito; documentar dosis/normalización y unidades. No alterar el comportamiento legado sin decisión. | Base de MRT, R y comprobaciones de NCA. |
| Vss | `Vss_general_matrix`, `Vss_channel_matrix` | C explícito en la superficie general; mantener B/j/u y wrappers compatibles. | Continuidad de Vd; vínculo con MRT verdadero. |
| Vss mamilar | `Vss_mamillary_pure`, `Vss_mamillary_padm`, `Vss_mamillary_padm_weighted`, `Vss_mamillary_pelim` | Conservar restricciones y verificar coherencia con la fórmula general. No convertirlas en fórmulas de C compuesto. | Casos de control, no nueva familia científica. |
| Vz intrínseco | `Vz_no_flipflop_matrix` | C explícito; revisar contrato de modo terminal simple, observable y efectivamente excitado cuando corresponda. | Continuidad de Vd; diagnóstico de límites de half-life. |
| Vz flip-flop | `Vz_flipflop_matrix` | C compatible con core/extended y máscara del depot. Documentar limitaciones de selección del depot controlador y de empates. | Conservar la interpretación del artículo Vd. |
| CL global/de exposición | `CL_general_matrix` | C explícito y mantenimiento de dosis efectiva y dirección de entrada. | Base del vínculo CL–Vss–MRT y de bioavailability. |
| CLz | `CLz_general_matrix` | C explícito, preservando las ramas intrínseca y forzada por ka con B/j/u. | No confundir con CL ni con una eliminación extendida que incluya el depot. |
| Pareja de clearances | `clearances_general_matrix` | Propagar coherentemente el contrato de C y el de la rama terminal. | Wrapper, no algoritmo nuevo. |
| Diagnóstico flip-flop | `detect_flipflop_matrix` | Preservar unidades, depots activos y la procedencia de la tasa devuelta. | Reutilizable; no confundir diagnóstico estructural con ajuste NCA. |

La existencia en `ltimetrics.py`, la reexportación en `core.metrics` y la exposición en `core.api` no son equivalentes. En particular, la función mamilar ponderada se importa directamente desde `ltimetrics` en VdStudy, y `core.api` no reexporta toda la superficie disponible en `core.metrics`. El cierre debe decidir qué pasa a ser API pública estable, no exportarlo todo indiscriminadamente. [SW3] [SW4] [EXP2]

### 3.2 Capacidades nuevas propuestas en ltimetrics.py

| ID | Métrica/capacidad | Nombre de trabajo, pendiente de aprobación | Alcance y restricción principal | Prioridad |
| --- | --- | --- | --- | --- |
| LT-01 | MRT verdadero del subsistema | `MRT_system_matrix` | Integral de cantidad por cantidad efectivamente introducida; no requiere C de concentración. | Nuclear: artículo MRT. |
| LT-02 | MRT del observable para impulso | `MRT_observable_matrix` | Cociente AUMC/AUC con C y b explícitos; no etiquetarlo automáticamente como MRT verdadero. | Nuclear: artículo MRT. |
| LT-03 | Momentos por intervalo / exposición de primera dosis | Extensión o helper común de momentos matriciales | Necesario para AUC de 0 a τ; utilizar la misma normalización de entrada. No necesita otra familia pública completa. | Base de artículo R. |
| LT-04 | Acumulación media de exposición R̄ | `Rbar_matrix` | Razón de exposiciones; empezar con contratos exactos de bolo y extender a las formas de administración acordadas. | Nuclear: artículo R. |
| LT-05 | Acumulación a fase fija R(t) | `R_matrix` | Respuesta periódica frente a primera dosis en la misma fase; extremos y denominador cero explícitos. | Nuclear: artículo R. |
| LT-06 | Tasa terminal y half-life | `lambda_z_matrix`; half-life como derivado | No basta publicar el helper privado sin validar estabilidad, modos no observables/no excitados y degeneración. | Soporte de MRT/R. |
| LT-07 | Volumen instantáneo | `Vd_state` | Cantidad total del subsistema / concentración declarada, sobre estados suministrados. No lanzar simulaciones. | Cierre auxiliar de cobertura Vd. |
| LT-08 | Volumen inicial Vd(0+) | `Vc_general_matrix` o nombre inicial más preciso | La igualdad con Vc físico requiere entrada y observación compatibles. Denominador inicial puede ser cero. | Secundaria; decidir necesidad pública. |
| LT-09 | Clearance instantáneo | `CLinst_state` | Eliminación del subsistema / concentración; el flujo de entrada no debe confundirse con eliminación. | Auxiliar para interpretación de MRT/Vd. |
| LT-10 | Cociente de exposiciones entre rutas | `Frel_matrix` | Cociente de ganancias normalizado por dosis; solo es Frel si se justifican las condiciones de comparación. | Después de MRT/R. |
| LT-11 | Fabs a partir de referencia/estructura | `Fabs_matrix` | Requiere definir frontera, cantidad de referencia y qué información identifica F. No copiar Eq. (240). | Gate científico propio. |

Los sufijos `_state` se proponen únicamente para distinguir métricas que requieren un estado de las exclusivamente estructurales. **También estas funciones residirían en `ltimetrics.py`.** No se ha aprobado todavía esa nomenclatura.

### 3.3 Funciones existentes y pendientes en moments.py

| ID | Métrica/capacidad | Estado y nombre de trabajo | Condiciones que debe fijar el contrato |
| --- | --- | --- | --- |
| NC-01 | Momento de orden entero | Existe `moment` | Intervalo realmente observado, origen temporal, cola y unidades. No asumir que incorpora todas las opciones adaptativas de CL/Vss. |
| NC-02 | AUC/AUMC | Existen `auc`, `aumc` | Preservar política de integración; compartir un ajuste terminal coherente cuando se calcule su cociente. |
| NC-03 | Integración sobre [a,b] | Propuesta `auc_interval` o extensión de `moment` | Recorte e interpolación coherentes cuando a/b no sean muestras; no inventar datos fuera de cobertura. |
| NC-04 | MRT observable | Propuesta `MRTy_moments` | AUMC/AUC con diagnósticos; separar valor de intervalo finito y extrapolado a infinito. |
| NC-05 | Tiempo medio de entrada | Propuesta `MRT_input_moments` | Primer momento de la tasa efectiva de entrada; no inferirlo de la mera etiqueta IV/EV. |
| NC-06 | MRT observable corregido por input | Salida/modo de NC-04, no necesariamente otra función | Restar MRTu solo bajo las hipótesis de descomposición que se hayan declarado. |
| NC-07 | MRT desde cantidad total muestreada | Propuesta `MRT_system_moments` | Referencia in-silico si se suministra Atot y dosis efectiva; no llamarla NCA plasmática ni MLMA. |
| NC-08 | CL | Existe `CL_moments` | Distinguir F conocida, CL aparente y comparación entre rutas; preservar opciones y diagnósticos existentes. |
| NC-09 | Vss por momentos | Existe `Vss_moments` | Reutilizar el núcleo de MRT cuando esté aprobado; preservar contrato de retornos. La interpretación estructural requiere hipótesis adicionales. |
| NC-10 | Vz convencional de NCA | Propuesta opcional `Vz_moments` | Diferenciar el estimador convencional CL/λz del Vz estructural; no aplicarlo como corrección FF. Evitar duplicación innecesaria de APIs. |
| NC-11 | Vz semi-NCA | Existe `VCLz_moments` | Mantener CLz externo, mismo observable IV/EV, corrección del depot y fallback explícito. No recalcular CLz desde AUC. |
| NC-12 | λz, intercepto y half-life | Posible API pública a partir de funcionalidad privada | Retornar ventana, calidad, procedencia y criterios de no estimabilidad. No garantizar que λz estimada sea eliminación sistémica. |
| NC-13 | R̄ desde una dosis | Propuesta `Rbar_moments` | AUC de 0 a infinito / AUC de 0 a τ bajo superposición LTI y repetición de la misma administración. |
| NC-14 | R̄ directamente observada | Otro modo de NC-13 | AUC del ciclo estacionario / AUC del primer ciclo; el estado estacionario debe estar justificado. No exige sustituirlo por la predicción single-dose. |
| NC-15 | R(t), pico y valle | Propuesta `R_moments` o `R_from_profiles` | Separar fase fija, cociente de máximos y cociente de mínimos; no son intercambiables. Elegir una nomenclatura, no crear aliases innecesarios. |
| NC-16 | Aproximación terminal de acumulación | Helper/modo específico, por decidir | No usarla como método por defecto ni confundirla con R̄ exacta de exposición. Depende de input y predominio modal. |
| NC-17 | Frel | Propuesta `Frel_moments` | AUC, dosis, rutas, observable y condiciones de clearance comparables. Frel no está limitada necesariamente a 1. |
| NC-18 | Fabs | Propuesta `Fabs_moments` | Referencia con F conocida o CL independientemente justificado; informar no identificabilidad. |
| NC-19 | Vc desde concentración inicial | Opcional; nombre por decidir | Necesita política de estimación de c(0+). No es simplemente un momento ni debe usarse el intercepto terminal como concentración inicial. |

No es obligatorio convertir todas las filas auxiliares en funciones públicas para cerrar los artículos. M0 debe distinguir **API necesaria, helper interno, diagnóstico y capacidad pospuesta**.

### 3.4 Lo que no entra por defecto

S1.4 de F1 documenta MLMA y sus implementaciones CybSim: queda fuera de PyxCybSim por decisión del autor. S1.5 documenta prescripción de D, τ y loading dose: se conserva como aplicación científica futura, no como autorización para implementar optimización de régimen.

Un cálculo regional exacto que pudiera formularse únicamente con K y magnitudes explícitas no es automáticamente MLMA, pero tampoco queda aprobado por analogía. Si se desea, debe delimitarse en un contrato específico; no transferir toda S1.4 bajo otro nombre.

---

## 4. MRT: primer objetivo científico y de implementación

### 4.1 Convenciones de trabajo que debe cerrar M0

F1 distingue tiempo de residencia verdadero y cociente de momentos del observable en S1.1.2, S1.3.2 y apéndice A. F2 muestra por qué los momentos de concentración dejan de recuperar el Vss estructural cuando no se justifican las hipótesis necesarias, especialmente en el escenario linfático.

Para formalizar la implementación, se propone trabajar inicialmente con estados de **cantidad de fármaco equivalentes y sumables**, K compartimental Metzler y Hurwitz, sin síntesis interna, y una entrada no negativa en dirección fija. Las pérdidas por las fronteras del subsistema deben estar declaradas. No trasladar la suma de estados a modelos con unidades o especies no sumables.

Sea

$$
G=-K^{-1},\qquad \mathbf1^\mathsf T b=1.
$$

Las expresiones de trabajo, sujetas a trazabilidad y aprobación en M0, son:

| Objeto | Expresión | Interpretación |
| --- | --- | --- |
| MRT sistémico del impulso | $MRT_{\mathrm{sys}}(b)=\mathbf1^\mathsf T G b$ | Permanencia media en el subsistema antes de salir de él, bajo las hipótesis de balance anteriores. |
| MRT observable del impulso | $MRT_{y,\mathrm{sys}}(C,b)=CG^2b/(CGb)$ | Centro temporal del perfil del observable. No es en general el tiempo de permanencia molecular en la región observada. |
| MRT observable del perfil | $MRT_y=M_1[y]/M_0[y]$ | Incluye la forma temporal de administración cuando se mide desde el origen del experimento. |
| Tiempo medio de input | $MRT_u=M_1[q]/M_0[q]$ | q es la tasa escalar efectiva de entrada con un origen temporal explícito. |

Para un b efectivo no normalizado, el MRT sistémico debe dividirse por $\mathbf1^\mathsf T b_{\mathrm{eff}}$. No usar el resultado sin esa división como tiempo de residencia normalizado.

La descomposición

$$
MRT_y=MRT_{y,\mathrm{sys}}+MRT_u
$$

se utilizará con el contrato de convolución escalar y dirección fija. **No generalizarla automáticamente a canales con formas temporales distintas:** en ese caso el peso temporal que contribuye al observable puede depender del canal y de C. M0 debe decidir si ese caso se cubre o se rechaza explícitamente.

### 4.2 Precisión importante respecto a los resúmenes anteriores

Debe distinguirse entre estas dos afirmaciones:

1. La identidad con el **MRT verdadero**, usando CL global de exposición y el mismo b/C.
2. La sustitución de ese MRT verdadero por **AUMC de concentración / AUC de concentración**.

Bajo las definiciones y supuestos de 4.1,

$$
CL^{(C)}(b)=\frac{1}{CGb},\qquad
V_{ss}^{(C)}(b)=\frac{\mathbf1^\mathsf T Gb}{CGb},
$$

por lo que, directamente,

$$
V_{ss}^{(C)}(b)=CL^{(C)}(b)\,MRT_{\mathrm{sys}}(b).
$$

**Esta deducción algebraica no requiere eliminación exclusivamente central.** Lo que no puede hacerse en general es sustituir $MRT_{\mathrm{sys}}$ por $MRT_{y,\mathrm{sys}}$. La proporcionalidad entre eliminación total y observable es una condición suficiente para esa identificación; el caso clásico es eliminación y observación centrales. Una coincidencia numérica aislada no demuestra la condición estructural.

Esta es una precisión de esta actualización sobre la formulación abreviada de conversaciones previas, no una modificación silenciosa de F1 o F2. Debe reconciliarse expresamente en M0 con la notación de ambos documentos. No introducir en tests una afirmación general «Vss = CL × MRT verdadero falla con eliminación periférica».

La fila escalar que representa eliminación total es

$$
\ell^\mathsf T=-\mathbf1^\mathsf T K,
\qquad r_e(t)=\ell^\mathsf T A(t).
$$

No identificar sin comprobar dimensiones un observable escalar con la matriz completa `-K`.

### 4.3 Deuda concreta del código

`Vss_moments` devuelve una cantidad denominada `MRTsys`, calculada a partir de AUMC/AUC y, cuando corresponde, de la corrección de infusión. La nueva API debe hacer explícito cuándo es un MRT observable corregido y cuándo admite interpretación sistémica. No renombrar ni reordenar retornos públicos sin plan de compatibilidad. [SW2]

El adaptador declarativo `mrt_matrix` calcula el cociente entre AUMC y AUC de la respuesta impulsional central. La ruta dinámica `mrt_moments` utiliza un cociente sobre integración trapezoidal del perfil disponible. No deben describirse ambos simplemente como «MRT verdadero autónomo implementado». [SW5]

La implementación de MRT deberá conservar la procedencia de cada estimación: tipo de observable, subsistema, entrada, ventana, corrección temporal, cola, unidades y diagnóstico. Si un perfil comienza después de la administración, no debe presentarse la integración desde la primera muestra como una integral completa desde cero sin una política explícita.

---

## 5. R: segundo objetivo científico y de implementación

### 5.1 Las dos métricas fundamentales

F1, S1.1.3 y S1.3.3, distingue

$$
\bar R=\frac{\int_0^\tau y_{ss}(t)\,dt}{\int_0^\tau y_{sd}(t)\,dt},
\qquad
R(t)=\frac{y_{ss}(t)}{y_{sd}(t)}.
$$

Para una misma administración repetida, bajo superposición LTI y convergencia de las integrales,

$$
\int_0^\tau y_{ss}(t)\,dt=\int_0^\infty y_{sd}(t)\,dt.
$$

La predicción single-dose de R̄ es, por tanto, distinta en procedencia de su medida directa con un ciclo estacionario. No trasladar la igualdad a una dinámica no lineal solo porque existan datos muestreados.

Para un bolo por ciclo en dirección b, con $E_\tau=e^{K\tau}$, las expresiones de trabajo son

$$
\bar R=\frac{CGb}{CG(I-E_\tau)b},
\qquad
R(t)=\frac{Ce^{Kt}(I-E_\tau)^{-1}b}{Ce^{Kt}b}.
$$

Se utilizarán sistemas lineales y exponenciales matriciales; no exigir diagonalización para el algoritmo general. Las reducciones espectrales sirven para interpretación y validación, con sus propios supuestos.

### 5.2 Fase, máximos, mínimos y límites

Una precisión respecto a la clasificación abreviada anterior: el cociente de máximos

$$
R_{\mathrm{peak}}=\frac{\max_{t\in I} y_{ss}(t)}{\max_{t\in I} y_{sd}(t)}
$$

**no es en general R(t) evaluado en un único tmax**, porque los máximos de ambos perfiles pueden ocurrir en momentos distintos. Del mismo modo, un mínimo del ciclo no debe confundirse sin más con el valle predosis. Pueden ser resultados de una misma API, pero deben ser métricas identificadas de manera distinta. F1 Eq. (215) motiva esta distinción.

El contrato deberá especificar $0^+$ y $\tau^-$, fase de referencia, orden de eventos y qué sucede cuando el denominador sea cero. En una administración no instantánea, un R(t) no definido o divergente al inicio no debe transformarse silenciosamente en cero, uno ni un valor limitado artificialmente.

Tampoco R̄ es la media aritmética de R(t). Donde esté definida la razón,

$$
\bar R=\frac{\int_0^\tau R(t)y_{sd}(t)\,dt}{\int_0^\tau y_{sd}(t)\,dt}.
$$

Esta relación es una deducción de las definiciones y debe utilizarse para evitar confundir ambos tipos de promedio.

### 5.3 Alcance de las formas de administración

El artículo R debe distinguir bolo, infusión rectangular, depot de primer orden y entradas de duración finita al depot, según el alcance finalmente aprobado. Las extensiones lineales pueden representarse matricialmente, pero la elección core/extended y el observable deben ser explícitos.

Una forma de dosis individual cuya contribución persista más allá de τ no puede truncarse a un ciclo para simplificar la implementación. La convolución causal de la primera dosis y la respuesta periódica deben conservar el input completo. No trasladar a `ltimetrics.py` la compilación de regímenes, el parsing de `.experimentspec` ni la lógica del notebook: la métrica recibe una representación matemática ya acordada.

La aproximación basada en $1/(1-e^{-\lambda_z\tau})$ es un objeto diferente de la R̄ exacta general. Debe llevar su etiqueta, su régimen de validez y sus factores de input. No habilitar aproximaciones automáticas ni declarar una jerarquía universal entre R̄, pico y valle.

---

## 6. Bioavailability y dosage prescription

### 6.1 F conocida no equivale a F estimada

`CL_moments(..., bioavailability=F)` implementa la escala $F D/AUC_\infty$, y `Vss_moments` propaga F. Los tests existentes cubren parte de esta conducta. Esto debe conservarse; no hace falta volver a implementar ese multiplicador. [SW2]

Con F desconocida, un resultado calculado con dosis nominal debe identificarse como aparente cuando corresponda. El valor por defecto `F=1` no demuestra biodisponibilidad completa.

### 6.2 Próximo alcance propuesto

Priorizar Frel/Fabs convencional con dosis y referencia explícitas. Bajo condiciones que permitan la comparación de clearance, observable y disposición:

$$
F_{\mathrm{test}}=F_{\mathrm{ref}}
\frac{AUC_{\mathrm{test}}D_{\mathrm{ref}}}{AUC_{\mathrm{ref}}D_{\mathrm{test}}}.
$$

El equivalente matricial utiliza las ganancias de exposición de las realizaciones/entradas comparadas. **Un cociente de ganancias no debe llamarse automáticamente biodisponibilidad** cuando al cambiar b también cambia el clearance de exposición relevante.

`Fabs = CL × AUC / D` requiere CL independientemente justificado y una frontera de sistema consistente. Calcular CL a partir de esa misma dosis/AUC no identifica F: únicamente devuelve una identidad circular.

La bioavailability regional con recirculación, síntesis o conteo de visitas no queda incluida por la existencia de una fórmula de exposición. MLMA permanece excluido. La Eq. (240) de F1 requiere revisión específica antes de proponer una implementación matricial de Fabs.

### 6.3 Prescripción y loading dose

S1.5 de F1 debe quedar inventariada, pero no convierte la campaña en un optimizador de D/τ. La relación `loading dose = R × maintenance dose` no debe convertirse en regla general: depende del objetivo y del modelo. Mantener este bloque como puente a la futura capa de diseño/optimización, sin crear ahora un módulo nuevo ni introducir lógica de prescripción en los estimadores NCA.

---

## 7. Registro de cuestiones científicas que deben resolverse antes de codificar

Este registro recoge observaciones de la revisión, no cambios aplicados al documento científico ni resultados nuevos de una campaña de validación. M0 debe volver a localizar cada ecuación en la copia que use el autor, documentar la derivación y resolver su disposición.

| ID | Fuente / cuestión | Observación y tratamiento requerido |
| --- | --- | --- |
| Q-01 | F1, pp. 39–40, Eqs. (221), (223), (225), (227) | Las formas matriciales de (223)/(225) muestran `I - exp(-K τ)`, mientras la serie geométrica y (227) llevan `I - exp(K τ)`. Con K estable, la formulación a contrastar es `(I - exp(K τ))^{-1}`. No copiar el signo incorrecto al código. |
| Q-02 | F1, pp. 36–37, Eq. (210) y texto asociado | La expansión mostrada corresponde a `τ/MRTy` pequeño, no al régimen contrario. Para la respuesta monoexponencial, τ grande lleva R̄ a 1. Revisar conjuntamente las hipótesis del apartado, no solo una desigualdad. |
| Q-03 | F1, p. 44, Eqs. (239)–(240) | Si C selecciona cantidad y B es un mapeo adimensional, `C(-K^{-1})B` tiene dimensión temporal; no es por sí solo Fabs. Además, ocupación media y cantidad acumulada de primer paso son objetos distintos. Rehacer el contrato dimensional y de balance. |
| Q-04 | F1/F2 y notación de MRT | Separar MRT verdadero, observable e input; distinguir la identidad algebraica CL × MRT verdadero de su estimación por momentos de concentración. Véase 4.2. |
| Q-05 | F1, Eq. (215), y R(t) | Distinguir cociente de extremos de cociente a fase fija, y valle predosis de mínimo del ciclo. |
| Q-06 | Aproximaciones MRT–R | No convertir `R̄ ≈ MRT/τ` en una identidad LTI general. Revisar qué MRT interviene y las restricciones de entrada, observación y predominio modal. |
| Q-07 | F1, pp. 67–68, ejemplos de infusión | Recalcular los ejemplos numéricos y sus factores de input antes de usarlos como valores esperados de tests. La revisión anterior no cerró esa validación. |

Las incidencias Q-01–Q-03 se han contrastado también con páginas renderizadas de F1; no dependen solamente de extracción de texto. Ninguna modificación de F1/F2 está incluida en esta entrega.

---

## 8. Integración, compatibilidad y validación

### 8.1 Capa propietaria de la matemática

La ruta objetivo es

```text
.modelspec / modelo → matrices y observables
.experimentspec → validación / binding / lowering → ejecución → datasets
matrices / perfiles explícitos → ltimetrics.py o moments.py → artefactos de métricas
```

`core/scenarios/experiment_specs/metrics.py` debe adaptar contratos y construir artefactos, no convertirse en una segunda implementación independiente de MRT/R. Hoy contiene cálculos in-line de MRT y una ruta dinámica con integración trapezoidal. [SW5]

**Centralizar no autoriza a cambiar el método científico.** La integración trapezoidal de una ruta declarativa no puede sustituirse automáticamente por LULD, ni una integral finita por extrapolación infinita, al pasar a llamar un helper. El agente debe preservar el comportamiento o proponer una evolución explícita, documentada y probada.

El string declarativo `mrt_matrix` tampoco debe cambiar silenciosamente de MRT observable a MRT verdadero. M0 debe elegir una estrategia compatible: nombres nuevos, opciones explícitas o migración documentada. La aceptación sintáctica de un tipo de métrica no demuestra que todas las rutas/backend/opciones lo ejecuten.

### 8.2 Contratos transversales obligatorios

| Contrato | Comprobación necesaria |
| --- | --- |
| Subsistema y cantidad | Estados sumables, core/extended, depots excluidos/incluidos y pérdidas por la frontera. |
| Entrada | B/j/u conservados, dosis efectiva diferenciada de nominal, sin doble contabilizar F ni repetir eventos aplicados como A0. |
| Observable | C escalar, dimensiones/unidades e identidad libre/total, plasma/sangre/tisular. C central explícito debe reproducir la interfaz antigua. |
| Estabilidad y espectro | Hurwitz cuando sea requisito; modo terminal real/simple y accesible a la medición; degeneración y empates no resueltos mediante defaults ocultos. |
| Unidades | No asumir que retirar Pint realiza conversiones; K y ka deben estar en unidades temporales coherentes. Definir política de resultados numéricos y cantidades. |
| Muestreo y eventos | Ventanas, origen de tiempo, puntos 0−/0+, τ−/τ+, orden de eventos y coincidencia temporal. |
| Cola NCA | Ajuste único/coherente para AUC/AUMC, fracción extrapolada, sensibilidad y no estimabilidad. |
| Resultados | Valor + significado + método + límites + procedencia; no confundir fallback o aproximación con identificación. |
| API | Compatibilidad de firmas, defaults, tuplas y exports; no generar aliases o módulos sin necesidad. |

No exigir a los valores LTI calculados mediante álgebra matricial que coincidan bit a bit con integraciones numéricas de perfiles: las tolerancias se justifican por el problema y el método. Tampoco utilizar el mismo helper como única referencia del test que pretende verificarlo.

### 8.3 Matriz mínima de validación propuesta

| Familia | Casos positivos | Casos límite / negativos |
| --- | --- | --- |
| C y b | C central explícito frente a legado; selector de otro estado; C compuesto admisible; canal j frente a combinación equivalente; entrada linfática | Dimensiones incompatibles, selección ambigua, dosis efectiva nula, observación sin señal, unidades incompatibles. |
| MRT | Monocompartimental; entrada central/no central; eliminación central/periférica; integral de Atot; cociente de momentos del observable; infusión y depot | Sistema no estable, momentos no finitos, colas no estimables, tiempo de entrada desconocido, multicanal temporal fuera de contrato. |
| R | Bolo mono y multicompartimental; C general; infusión; depots/FF; cotejo entre fórmula matricial y respuesta periódica independiente | τ no positivo, denominador inicial cero, falta de estacionariedad, soporte de entrada más largo que τ, empates de modos. |
| F | F conocida usada una sola vez; comparación con referencia; unidades/dosis normalizadas | Ausencia de referencia, diferencias de disposición/observable, inferencia circular y confusión regional. |
| Integración | Python directo y `.experimentspec`; artefactos y unidades; continuidad de VdStudy | Declaraciones aceptadas pero no ejecutables, cambio inadvertido de integración/cola, dataset o firma. |

La primera batería será de Python/matrices/perfiles y no necesita OpenModelica. El contraste R/PKNCA se ejecuta con su preflight y se registra por separado. No convertir un runtime opcional ausente en un defecto de la matemática ni contabilizar un test omitido como validación real.

### 8.4 Herramientas y evidencia

Usar `AGENTS.md`, las instrucciones base y los wrappers de `tools/agent/`. Los comandos siguientes son **propuestos para la futura campaña**, no ejecuciones realizadas en esta actualización. [OPS1] [OPS2] [OPS3]

```powershell
conda run --no-capture-output -n om_env python tools/agent/env_check.py
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/test_ltimetrics_terminal_mode.py tests/test_moments_extended.py tests/test_experiment_spec_metrics.py
conda run --no-capture-output -n om_env python tools/agent/preflight_runtime.py r pknca
```

La selección anterior es una **base focal existente**, no cobertura suficiente de las futuras APIs. Añadir los tests nuevos de C, MRT, R y F acordados en el roadmap, así como los tests actuales de colas/bolos/DSL relevantes. Verificar rutas y opciones al iniciar la campaña. La validación sandbox de alcance completo debe programarse cuando corresponda al cambio.

Las ejecuciones de los notebooks del artículo se planificarán con `tools/agent/run_notebook.py` y su inspección previa; no ejecutarlos con escritura in-place durante M0 ni sobrescribir resultados aceptados sin autorización. Registrar comando exacto, exit code, log, revisión, entorno y condiciones omitidas. No se fija aquí un número esperado de tests ni un PASS anticipado.

---

## 9. Artículos MRT y R: relación con el desarrollo de software

| Trabajo | Pregunta científica propuesta | Entrega software que debería apoyar |
| --- | --- | --- |
| Artículo MRT | Qué mide cada MRT, influencia de C/b, papel de eliminación periférica y condiciones de identificación a partir de concentración | MRT sistémico y observable diferenciados; tratamiento del input; comparaciones exactas/muestreadas/NCA y compatibilidad de C. |
| Artículo R | Diferencias entre R̄ y R(t), fases/picos/valles, forma de administración y límites de aproximaciones basadas en MRT/λz | R̄ y R exactos, estimadores muestreados, diagnósticos de estacionariedad y aproximaciones identificadas como tales. |

El artículo Vd ya proporciona modelos, experimentos y una estrategia de contraste. Reutilizarlos como punto de partida no demuestra automáticamente la validez de MRT/R ni la novedad publicable de todas las proposiciones: esas partes deben desarrollarse y revisarse expresamente.

No es requisito que ambos artículos hayan completado revisión por pares antes del release, salvo nueva decisión del autor. Sí es requisito que las capacidades que se anuncien en software/libro tengan contrato y evidencia adecuados. La campaña no debe prometer «todas las PK metrics» sin cerrar el inventario y declarar sus exclusiones.

---

## 10. Secuencia propuesta de PK Metrics Completion

Para conservar continuidad con el documento original se mantienen M0–M4 y se explicita una ampliación acotada **M0C**. Estos identificadores son locales a esta propuesta: no son las fases del roadmap del libro.

| Etapa propuesta | Alcance | Entrega / criterio de paso |
| --- | --- | --- |
| **M0 — Auditoría científica y contratos** | F1/F2, código y VdStudy; resolver Q-01–Q-07; fijar alcance, nombres, semántica de C/b y MRT/R/NCA | Documento de contratos y matriz de trazabilidad aceptados por el autor. **Sin código, tests, notebooks ni resultados modificados.** |
| **M0C — C explícito compatible** | Ampliación en `ltimetrics.py`, helpers internos y tests; sin rediseñar B/j/u | Igualdad del camino legado y C central explícito, más pruebas de C general y rechazo de ambigüedad. Preservación de Vd. |
| **M1 — MRT** | APIs de `ltimetrics.py` y `moments.py`, input y metadatos; adaptación declarativa acordada | Separación demostrada entre MRT sistémico/observable y estimador NCA; documentación técnica y ejemplos reproducibles. |
| **M2 — Acumulación** | R̄ y R, formas de administración acordadas, estimadores y diagnósticos | Referencias exactas y muestreadas; pico/valle/fase diferenciados; límites y aproximaciones bajo control. |
| **M3 — Bioavailability y auxiliares** | Frel/Fabs de alcance aprobado; Vd/CLinst/Vc u otros auxiliares que M0 haya incluido | No identificabilidad explícita; coherencia de dosis/observables; nada de MLMA ni optimización de régimen. |
| **M4 — Integración y code readiness** | Exports, DSL, datasets de métricas, regresiones, ejemplos y trazabilidad | Evidencia focal y transversal suficiente; pendientes y exclusiones cerrados; confirmación del autor para iniciar Phase 9 del libro. |

La adaptación de `.experimentspec` no tiene por qué esperar enteramente a M4: los contratos necesarios deben cerrarse en M0 y las pruebas acompañar a cada capacidad. M4 integra y verifica, no compensa retrospectivamente un diseño científico ambiguo.

**Primer trabajo recomendado:** M0. El primer cambio de implementación propuesto, una vez aprobado M0, es M0C. La aceptación de este documento no equivale a autorizar automáticamente esa implementación.

---

## 11. LLM: situación conservada para abordar después de Metrics

### 11.1 Base existente y alcance real

`core/llm/` contiene `LLMConfig`, `LLMClient`, cachés, un protocolo de proveedor, adaptadores para OpenAI/Gemini/Groq/HTTP local y un RAG inicial. Hay separación de proveedor/endpoint de generación y embeddings, pruebas smoke locales y el notebook `experiments/tests/Using_llms.ipynb`. [LL1] [LL2] [LL3] [LL4]

Esto es una base de integración, **no evidencia de funcionamiento actual de todas las APIs externas**. Las capacidades de embeddings no son uniformes entre proveedores. Los smoke tests pueden omitirse por falta de endpoints/modelos; su existencia no equivale a ejecución real.

`core/llm/ai_helper.py` conserva la integración experimental con AI Navigator y utilidades de notebook. Su relación con `LLMClient/providers` debe auditarse antes de retirarlo o consolidarlo, incluyendo imports y uso en notebooks. No borrarlo únicamente por considerarlo legado. [LL5]

El servicio `gui/pyxcybsim_workbench/services/llm_assist_service.py` ensambla prompts y planifica drafts revisables. Declara explícitamente `provider_execution=false` y proveedor deshabilitado: no genera hoy una respuesta LLM real por esa ruta. Construir el comando de preflight tampoco significa ejecutarlo. [LL6]

### 11.2 Objetivo propuesto de LLM V1

Mantener como propuesta de producto:

```text
selección de contexto → preflight → llamada explícita al proveedor
→ respuesta con procedencia → revisión humana
```

El proveedor no será propietario de las ecuaciones, los solvers, la validación científica ni los datasets. No añadir por defecto edición automática, ejecución de código generado, simulación autónoma o componentes de IA dentro de la dinámica de los modelos.

| Subfase propuesta | Resultado |
| --- | --- |
| L0 | Contrato de asistencia, datos enviados, responsabilidades y no-objetivos. |
| L1 | Consolidación de `LLMClient/providers` como camino principal, con capacidades explícitas. |
| L2 | Adaptación/aislamiento del legado `ai_helper.py`, preservando compatibilidad necesaria. |
| L3 | RAG con fragmentación, identidad de fuentes y límites de contexto; no atribuir a la respuesta evidencia no recuperada. |
| L4 | Ejecución explícita desde Workbench tras preflight y consentimiento/configuración adecuados. |
| L5 | Respuesta revisable con proveedor, modelo, contexto y procedencia; sin aplicación automática. |
| L6 | Tests con proveedor falso y evidencia real separada, local/remota solo cuando esté disponible y autorizada. |
| L7 | Configuración, dependencias opcionales, caché, privacidad y documentación; code readiness antes de Phase 10. |

Revisar `.pkmetrics_llm_cache`, `jupyter-ai==3.0.0b9` y la necesidad efectiva de dependencias de notebook en el camino Workbench. Son elementos del estado registrado, no recomendaciones de versiones actuales de servicios externos. No cambiarlos todavía dentro de la campaña Metrics. [LL1] [SW6]

La campaña LLM deberá comprobar claves de caché y procedencia, cancelación/errores, límites de uso y tratamiento de secretos. No registrar credenciales ni enviar automáticamente datos que no formen parte del contexto aprobado. Estas son tareas de diseño futuras, no garantías del código actual.

---

## 12. Base de datos y desarrollos posteriores

Phase 17 del Workbench produjo un diseño de backend DB, documentado en `doc/pyxcybsim_database_backend_design.md`, no una implementación de persistencia. El meta-roadmap mantiene Phase 18 como browser/viewmodels de DB y exige una API backend real antes de la integración. [DOC2] [DOC3]

La decisión del autor sitúa DB después de la primera versión del libro. **Propuesta de reconciliación:** registrar en la autoridad operativa correspondiente `DEFERRED — POST-V1 BY AUTHOR DECISION` cuando se autorice la actualización. No afirmar que ese cambio ya se ha aplicado al repositorio.

Conservar el diseño PostgreSQL-first y la procedencia de parámetros/estudios. No añadir dependencias DB para facilitar métricas o RAG. Las áreas de estimación poblacional, optimización/diseño y otros desarrollos posteriores requieren una campaña propia. La simulación de cohortes/Monte Carlo ya utilizada en VdStudy no debe confundirse con estimación u optimización poblacional implementada.

---

## 13. Detalles adicionales para publicar proyecto y libro

### 13.1 Correspondencia libro–código

Cerrar `simulation_books/pyxcybsim/chapters/08_pk_metrics.tex` desde el alcance realmente implementado y después `13_llm_support.tex` desde la capacidad LLM entregada. La referencia antigua a un `acc.py` en desarrollo no debe resolverse creando ese módulo: debe retirarse o reemplazarse por la organización real en los dos módulos existentes. [BOOK1] [BOOK2]

Phase 11 mantiene una revisión global y defectos gráficos ya inventariados. Los identificadores históricos Fig. 1.1, 3.1, 4.1 y 7.2 deben localizarse por fuente/label y numeración actual, no editarse ciegamente por su número. Phase 12 exige builders, procedencia y QA visual; acabar Metrics/LLM no cierra esas puertas. [DOC1]

Desde la carpeta física `simulation_books/pyxcybsim/`, los comandos registrados para el libro son:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1 -Clean -Release
```

Son comandos para el momento de cierre correspondiente, no ejecutados en esta actualización. No debilitar los guards ni tratar placeholders o referencias sin resolver como aceptables para declarar release.

### 13.2 Identidad de versión y distribución

En la revisión de referencia, `pyproject.toml` declara `1.2.0` y `core/__init__.py` declara `1.0.0`. Debe establecerse una única autoridad de versión del software y alinear las superficies que la muestran. Esto es higiene de release; no autoriza un cambio de versión dentro de M0. [SW6] [SW7]

Revisar el estado de distribución y los ítems pendientes de `doc/pyxcybsim_licensing_and_distribution.md`. El registro histórico de auditoría y su `BLOCKING_UNRESOLVED = 0` no sustituyen la revisión del payload final ni la lista de obligaciones/revisión que mantiene ese documento. Esta actualización no declara conformidad legal ni reabre decisiones de licencia ya tomadas. [DOC4]

La distribución portable/installer deberá volver a verificarse cuando las capacidades o dependencias de la entrega cambien. No asumir que la aceptación de una build anterior cubre el código futuro de Metrics/LLM.

---

## 14. Entrega al agente y siguiente acción

### 14.1 Insumos que debe tener disponibles

El agente necesita este documento, acceso al código y libros vivos y copias identificables de F1/F2. Si carece de una fuente científica o no encuentra una ruta, debe declararlo. No rellenar el hueco con la memoria de una conversación ni con un bundle del código si GitHub está accesible.

Antes de actuar, debe leer las autoridades operativas vigentes: `AGENTS.md`, `.github/copilot-instructions.md`, `doc/guia_operativa_agentes_pyxcybsim.md` y la guía de prompts. Para planificación de Metrics, los prompts identificados son `.github/prompts/action-plan-roadmap.prompt.md` y `.github/prompts/flow-metrics-lti.prompt.md`; añadir el de NCA/PKNCA cuando el alcance lo requiera. [OPS1] [OPS2] [OPS3]

### 14.2 Encargo inicial sugerido: M0, solo documentación y contratos

> Revalida la situación de PK Metrics contra los HEAD actuales de PyxCybSim y simulation_books, y lee CybSimPKMetrics y MainRevisitingVd. Usa este documento como contexto de situación, no como autorización de implementación. Conserva B/j/u y su normalización; diseña la admisión explícita de C sin romper las llamadas centrales. No crees nuevos módulos de métricas y no implementes MLMA.
>
> Entrega la matriz definición–supuestos–función–tests–adaptador–ejemplo–artículo; la disposición de Q-01–Q-07; los contratos de MRT verdadero/observable/input, R̄/R/pico/valle y bioavailability; y una propuesta de roadmap canónico con alcance y validación por fase. Identifica qué nombres son nuevos, qué helpers se reutilizan y qué superficie pública se conserva. Define la migración de `mrt_matrix`/`mrt_moments` sin cambiar silenciosamente su significado o su integración.
>
> En esta tarea solo están autorizados los documentos de auditoría/planificación acordados. Mantén código, tests, modelos, especificaciones, notebooks del artículo, resultados, manuscritos científicos y configuración de runtime en lectura. No ejecutes proveedores, R, simulaciones ni builds para suplir una decisión de contrato. No sobrescribas evidencia aceptada.
>
> Propón la primera fase implementable y sus criterios de aceptación, y detente para aprobación del autor. No marques el código como ready ni las fases editoriales como completadas.

### 14.3 Roadmap execution handoff

Después de que el autor apruebe el roadmap y la fase correspondiente, utilizar `.github/prompts/action-execute-roadmap-phases.prompt.md` con `ROADMAP_EXECUTION_MODE = stop_after_each_phase`. La planificación anterior no inicia la ejecución. No activar continuación automática ni ejecutar LLM/DB por arrastre del roadmap general.

Secuencia consolidada propuesta:

```text
M0: auditoría y contratos
→ M0C: C explícito compatible, preservando B/j/u
→ M1: MRT
→ M2: R
→ M3: F y auxiliares de alcance aprobado
→ M4: integración / code readiness
→ Book Phase 9
→ LLM L0–L7
→ Book Phase 10
→ Book Phase 11 + higiene de release
→ Book Phase 12 / publicación
→ DB, optimización y estimación/optimización poblacional post-V1
```

---

## 15. Registro de cambios respecto a SituacionMetrics.md

| Punto del documento anterior | Tratamiento en esta actualización |
| --- | --- |
| Crear un módulo propio de acumulación | Retirado. Todas las métricas LTI en `ltimetrics.py`; estimadores muestreados en `moments.py`. |
| Describir la generalización como si faltasen C y b por igual | Corregido: B/j/u ya implementan la entrada; C explícito es la ampliación pública pendiente. |
| Uso de C en los experimentos | Incorporados `Cs` y los helpers locales K/B/C, con sus limitaciones reales y sin atribuirles cobertura genérica. |
| Papel de B_override en el estudio linfático | Precisado: conserva la dirección de entrada; el bolo concreto se administra como A0 con u continuo nulo. |
| MRT «parcial» sin inventario suficiente | Desglosado en MRT verdadero, observable, corrección de input, muestreo, NCA y adaptación declarativa. |
| Afirmaciones abreviadas sobre Vss = CL × MRT | Separada la identidad con MRT verdadero de la sustitución por momentos de concentración; deducción y reconciliación pendientes documentadas. |
| Rmax/Rtrough tratados como simples evaluaciones sin matices | Distinguidos fase fija, cociente de máximos, mínimo del ciclo y valle predosis. |
| Bioavailability regional/MLMA abierta como posible implementación Python | MLMA excluido expresamente; F convencional priorizada y alcance regional matricial sujeto a contrato independiente. |
| Propuestas de funciones presentadas cerca de APIs existentes | Separadas por tablas y marcadas como nombres de trabajo, no compromisos ni código existente. |
| Próximo trabajo del agente | Definido M0 documental, con fuentes, límites, cuestiones científicas y criterios de paso. |
| LLM, DB y cierre del libro | Conservados; LLM después de Metrics, DB/optimización post-V1 y gates editoriales/release sin cierres anticipados. |

---

## Referencias verificables

### Fuentes científicas y documento de entrada

**F1 — CybSimPKMetrics.pdf.** 116 páginas. Lecturas prioritarias: S1.1.1 (Vd), S1.1.2 (MRT), S1.1.3 (R), S1.1.4–S1.1.6 (F), S1.2 (reducciones/inputs), S1.3 (NCA), S1.5 (dosificación) y apéndices A–C y F–G. S1.4 se consulta solo para delimitar lo excluido de MLMA.  
SHA-256 de la revisión de entrada de la auditoría de septiembre/M0 (precorrección): `746bc50dc11b8b249ce5e88e814b4eb39312795db364c63931f90b1ae279dfb1`.

**F1 canónica actual — revisión corregida por el autor post-M0, 2026-10-03.**
Ruta: `doc/CybSimPKMetrics.pdf`; 123 páginas; 1.697.943 bytes.
SHA-256: `3269e526ada8dbcbe99f78a7548ff072a81eb396ae7992c59d1f8d8e1d65d626`.
El análisis y los localizadores históricos de este documento corresponden a
la revisión de entrada anterior, no se han reescrito ni renumerado.
`doc/CybSimPKMetrics_M0_corrections.md`, sección 9, registra la revisión manual,
la verificación estática y los localizadores actuales. Esta actualización
solo distingue procedencias; no modifica el análisis científico de septiembre
ni la identidad de F2.

**F2 — MainRevisitingVd.pdf.** 38 páginas. Secciones 3–4 y apéndices A–C para subsistema/C/b, Vss/Vz y clearances; sección 5 para los experimentos; sección 6 para alcance y limitaciones.  
SHA-256: `409dc0a2e7c2c8d51e207951e5c8f401ce561e26cc59ebcacdde655d11ad7435`.

**Documento de entrada — SituacionMetrics.md.** Copia aportada por el autor; se conserva sin modificación en esta entrega.  
SHA-256: `17c87cdbac84ebe1766d2b75e8096450fdd9cd2ae8c00f84fa5445fc95a4b199`.

### Código, experimentos y orquestación

Los enlaces siguientes apuntan al estado utilizado para esta revisión, no al HEAD que encuentre un agente en el futuro. En los notebooks, localizar por nombres de funciones y contenido de las celdas, no por contadores de ejecución.

[SW1]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/core/metrics/ltimetrics.py "Código de métricas LTI"
[SW2]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/core/metrics/moments.py "Momentos y estimadores NCA/semi-NCA"
[SW3]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/core/metrics/__init__.py "Exports de core.metrics"
[SW4]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/core/api.py "Fachada pública"
[SW5]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/core/scenarios/experiment_specs/metrics.py "Adaptadores declarativos de métricas"
[SW6]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/pyproject.toml "Versión, extras y configuración"
[SW7]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/core/__init__.py "Versión declarada en core"
[EXP1]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/experiments/VdStudy/Vdis_LTIStraubeFull.ipynb "Estudio Straube"
[EXP2]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/experiments/VdStudy/Vdis_LTIStraubeLymphFull.ipynb "Estudio linfático: B_override y helpers K/B/C"
[EXP3]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/experiments/VdStudy/Vdis_BjornssonFull.ipynb "Estudio Bjornsson y depots por ruta"
[EXP4]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/experiments/VdStudy/Vdis_LTIStraubeLymphStrVal.ipynb "Validación estructural complementaria"
[DOC1]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/doc/docsource_extension_external_layer.md "Roadmap del libro"
[DOC2]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/doc/pyxcybsim_database_backend_design.md "Diseño DB, no implementación"
[DOC3]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/doc/pyxcybsim_gui_workbench_meta_roadmap.md "Meta-roadmap Workbench"
[DOC4]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/doc/pyxcybsim_licensing_and_distribution.md "Licencias y distribución"
[BOOK1]: https://github.com/mpradovelasco/simulation_books/blob/2ef59687dcd9659049fcc7bfafd726a084f4e5dc/pyxcybsim/chapters/08_pk_metrics.tex "Capítulo de métricas"
[BOOK2]: https://github.com/mpradovelasco/simulation_books/blob/2ef59687dcd9659049fcc7bfafd726a084f4e5dc/pyxcybsim/chapters/13_llm_support.tex "Capítulo LLM"
[LL1]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/core/llm/config.py "Configuración LLM"
[LL2]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/core/llm/client.py "Cliente LLM"
[LL3]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/core/llm/rag.py "RAG inicial"
[LL4]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/core/llm/tests/test_local_provider_smoke.py "Smoke tests LLM locales"
[LL5]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/core/llm/ai_helper.py "Integración experimental de notebook"
[LL6]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/gui/pyxcybsim_workbench/services/llm_assist_service.py "Servicio Workbench: proveedor deshabilitado"
[OPS1]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/AGENTS.md "Reglas de agentes y validación"
[OPS2]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/.github/prompts/action-plan-roadmap.prompt.md "Planificación sin implementación"
[OPS3]: https://github.com/mpradovelasco/PyxCybSim/blob/55274ecb26fd014d613247626991a2a9f339ac55/.github/prompts/flow-metrics-lti.prompt.md "Flujo de métricas LTI"
