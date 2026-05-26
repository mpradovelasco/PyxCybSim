Fecha: 2026-04-29  
Tema: vdstudy-straube-hybrid-zoh-pknca  
Objetivo: cerrar la iteracion del notebook Vdis_LTIStraubeFullPrel con simulacion zoh_hybrid-equivalente y bloqueo PKNCA route/group_cols resuelto.

Estado actual:
- Hecho:
  - Capas activas: scenario execution, datasets/export, metrics, study/review.
  - El notebook corre de la celda 11 a la 20 en secuencia con ejecuciones recientes exitosas (conteos 19-29).
  - EV e IV usan configuracion hibrida soportada por API: method='zoh' + zoh_policy='hybrid', con dt_base/max_step y u_change_times=None.
  - Se mantuvo la semantica: EV por depot inicial; IV bolus via condicion inicial en core; grillas de reporte separadas EV/IV.
  - PKNCA ya no usa route en group_cols; route se conserva como columna de dosis y admin_route como metadato de bookkeeping.
  - Se confirmo alineacion de llaves entre tablas conc/dose antes del llamado PKNCA.
  - Se regenero salida ancha: Vdis_LTIStraubeFullPrel_NCA_wide.xlsx con 1620 filas.
- Pendiente:
  - Validar en proxima iteracion si se desea reducir ruido de salida (benchmark prints) manteniendo trazabilidad minima.
  - Si se requiere, fijar un criterio formal de aceptacion de runtime (no solo referencia puntual de benchmark 1-caso).
- Problemas:
  - No hay error computacional bloqueante activo en la ruta principal 11-20.
  - Riesgo residual: las celdas 1-9 no fueron re-ejecutadas en esta pasada; su estado se preserva por diseno.

Contexto:
- Notebook:
  - experiments/VdStudy/Vdis_LTIStraubeFullPrel.ipynb
- Archivos:
  - core/scenarios/engines/simulation_manager.py
  - core/models_py/linmodels.py
  - core/scenarios/datasets.py
  - core/models_r/pknca_wrapper.py
  - core/metrics/moments.py
  - core/metrics/ltimetrics.py

Restricciones:
- Unidades:
  - Mantener pint explicito: tiempo en day, concentracion en mg/L, dosis/amount en mg, conversion a nM via MWD.
- Arquitectura:
  - No mezclar definicion de modelo con orquestacion/metricas/export.
  - Mantener separacion inputs -> sim -> dataset -> metrics -> analysis.
- Solver:
  - Para API actual, zoh_hybrid se representa como method='zoh' + zoh_policy='hybrid'.
  - t es grilla de salida; subdivision interna controlada por dt_base/max_step; u_change_times solo para discontinuidades reales.
- Minimal diff:
  - En siguiente turno, tocar solo celdas/ayudantes estrictamente necesarios para el objetivo incremental.

Notas:
- Decisiones tecnicas fijadas:
  - group_cols PKNCA: ('cohort','subject_id','therapy','Ka_val','F_val','dose_mg').
  - route excluida de group_cols; admin_route preservada para export/bookkeeping.
  - cache_zoh/cache_mats habilitados en ejecucion EV/IV para reutilizacion de discretizaciones y matrices.
- Validaciones realizadas:
  - check de grillas de salida EV/IV True contra grillas pedidas.
  - corrida completa desde la celda PKNCA hasta analisis finales y export.
- Siguiente paso minimo ejecutable:
  - Re-ejecutar solo celdas 12-13 y verificar: (1) llaves conc/dose alineadas, (2) columnas PKNCA no vacias en df_pknca, (3) columnas Vss_PKNCA y Vz_PKNCA pobladas en df_all tras la celda 16.