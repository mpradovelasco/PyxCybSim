Fecha: 2026-04-10  
Tema: tmdd lti straube vz-vss plausibility  
Objetivo: Consolidar la revisión de plausibilidad PK del modelo TMDD lineal de Straube, incluyendo comparación Vz-Vss en cuatro cohortes y exportación reproducible de dataset.

Estado actual:
- Hecho:
  - Notebook ejecutado completo sin fallos en las celdas de simulación, barridos, métricas, exportación y visualización.
  - Definidos y validados 4 puntos de operación/cohortes: nominal, hyperIgE, nominal_no_elim, hyperIgE_no_elim.
  - Validada la coherencia del muestreo jerárquico (cohorte -> sujeto -> terapia -> grid Ka/F) con 1200 casos totales.
  - Añadidos análisis y visualizaciones Vz-Vss por FF, por cohorte, y bloque específico para cohortes sin eliminación periférica.
  - Añadidos plots percentilares por cohorte para D_c y DR_c, más panel combinado D_c vs DR_c por cohorte.
  - Exportación Excel consolidada en Dataset_PKNCA_Straube.xlsx con hojas PKNCA_D_c, PKNCA_DR_c y CohortSummary.
- Pendiente:
  - Ejecutar un barrido específico para estudiar FF con eliminación central anulada (keD = 0), ya que no apareció ningún caso en el barrido actual.
  - Definir si el siguiente ciclo prioriza ampliación fisiológica (nuevas hipótesis) o robustez estadística (más sujetos/semillas).
- Problemas:
  - Errores computacionales: no observados en la ejecución actual.
  - Inconsistencias de dominio: no críticas; queda abierto el análisis dedicado de FF bajo keD = 0 por falta de casos.

Contexto:
- Notebook:
  - experiments/VdStraube/Vdis_LTIStraubeFullPrel.ipynb
- Archivos:
  - PyxCybSim/models_py/models/straubeLTI.py
  - PyxCybSim/scenarios/engines/simulation_manager.py
  - PyxCybSim/scenarios/sweeps.py
  - PyxCybSim/scenarios/runners.py
  - PyxCybSim/metrics
  - PyxCybSim/ownSetting/units.py
  - Dataset_PKNCA_Straube.xlsx

Restricciones:
- Mantener unidades explícitas con pint (tiempo en dia/hora segun funcion, concentraciones y masas consistentes).
- Preservar arquitectura por capas (modelo, simulacion, orquestacion de escenarios, metricas, dataset).
- Mantener supuestos del solver actual (zoh, dt=0.05 d) salvo experimento controlado.
- Aplicar cambios minimos y localizados en la siguiente iteracion (minimal diff), sin refactor transversal.

Notas:
- Estado de ejecucion actual: runs (no errores), con salida cientificamente coherente para el objetivo de esta iteracion.
- Supuesto fijado: en cohortes no_elim, keDR se fuerza a 0 de forma determinista a nivel de sujeto.
- Hallazgo operativo: Vz se aproxima a Vss en cohortes con keDR = 0, consistente con la hipotesis estructural evaluada.
- Next step minimo y ejecutable: agregar un brazo de barrido con keD=0 (manteniendo el resto del pipeline), reejecutar celdas de barrido/metricas/plots y reevaluar Vz-Vss especificamente en subpoblacion FF+keD=0.
