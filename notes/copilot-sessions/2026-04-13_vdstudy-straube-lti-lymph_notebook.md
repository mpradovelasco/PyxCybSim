Fecha: 2026-04-13  
Tema: vdstudy-straube-lti-lymph  
Objetivo: cerrar iteracion de evaluacion estructural LTI (modelo/sim/metricas/dataset) para Straube con absorcion linfatica y dejar siguiente paso reproducible.

Estado actual:
- Hecho: notebook ejecuta de arriba abajo sin errores; modelo instanciado desde modulo; inspeccion estructural (Metzler, diagonal negativa, balance de columnas) validada en core/extended; simulacion baseline y observables generados; metricas LTI (AUC/AUMC, Vss, Vz, CL, CLz, MRT) calculadas; diagnostico espectral calculado; comparacion de presets simplifed vs vascular_skin ejecutada; sensibilidad compacta para ka/tau_lymph/F_lymph ejecutada; export CSV generado en experiments/sim_output/Vdis_LTIStraubeLymph_structural.csv.
- Pendiente: ampliar sensibilidad para parametros que mueven fase terminal y Vz/Vss (p.ej. keD, keDR, Q) o ampliar rangos de perturbacion para confirmar robustez de invariancias observadas.
- Problemas: no hay errores computacionales activos; observacion cientifica a revisar en siguiente iteracion: en perturbaciones +/-20% de ka, tau_lymph y F_lymph, terminal_lambda_h y Vz/Vss quedaron practicamente invariantes (esperable por separacion estructural, pero conviene corroborar con parametros de eliminacion/distribucion).

Contexto:
- Notebook: experiments/VdStudy/Vdis_LTIStraubeLymph.ipynb
- Archivos: pkmetrics/models_py/models/straubeLTI_lymph.py; pkmetrics/metrics/ltimetrics.py; pkmetrics/scenarios/engines/simulation_manager.py; experiments/sim_output/Vdis_LTIStraubeLymph_structural.csv

Restricciones:
- unidades: mantener pint/ureg explicitas (tiempo en d/h, cantidades en mg, concentracion en mg/L) sin conversiones silenciosas.
- arquitectura: respetar separacion PKMetrics (modelo en modulo, ejecucion en SimulationManager, metricas en pkmetrics.metrics, notebook solo orquesta/analiza).
- solver: mantener flujo ZOH con SimSpec(dt en dias) y variante seleccionable core/extended sin cambiar semantica de estados.
- minimal diff: proxima iteracion debe ser incremental y localizada; no refactor global del notebook ni del modulo salvo necesidad puntual justificada.

Notas:
- estado de ejecucion: runs (todas las celdas de codigo ejecutadas exitosamente en kernel actual).
- capa principal actual: study/metrics sobre modelo LTI ya validado estructuralmente.
- siguiente paso minimo ejecutable: agregar una unica celda de sensibilidad terminal para keD, keDR y Q (factores 0.8/1.0/1.2), reutilizando el mismo pipeline de simulacion/metricas y reportando solo d_lambda_pct y d_Vz_over_Vss_pct.