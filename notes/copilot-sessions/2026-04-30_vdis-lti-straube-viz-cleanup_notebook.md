Fecha: 2026-04-30  
Tema: vdis-lti-straube-viz-cleanup  
Objetivo: Refinar y limpiar las celdas de análisis/visualización 17–19 del notebook Vdis_LTIStraubeFullPrel — sin tocar simulación, datasets, métricas matriciales, NCA interna ni extracción PKNCA.

Estado actual:
- Hecho:
  - Capa activa: analysis/visualization (cells 17–19 únicamente).
  - El notebook completo corre de celda 1 a 21, todos exitosos; conteos de ejecución 1–17 en orden.
  - df_all: 1620 filas, 4 cohorts (nominal, hyperIgE, nominal_no_elim, hyperIgE_no_elim), FF in {False, True}, 6 columnas Vz y 5 columnas Vss + errores relativos.
  - Vdis_LTIStraubeFullPrel_NCA_wide.xlsx exportado (1620 filas).

  **Cell 17 (Vss relative error):**
  - Marcadores PKNCA ahora huecos (facecolors='none', edgecolors por FF, linewidths=1.0).
  - Métodos no-PKNCA permanecen rellenos.
  - Convención de color: non-FF = tab:blue, FF = tab:red (preservada).
  - Tabla df_vss_table construida solo desde grupos (cohort, FF) observados via `_observed_group_keys`.
  - Fila `hyperIgE_no_elim | FF=True` ausente del output (correcto: no hay casos en esa clase).

  **Cell 18 (Vz relative error + diagnóstico):**
  - vz_methods extendido a 6: añade Vz_F_PKNCA_standard_EV y Vz_PKNCA_EV_Fcorrected (ambas presentes en df_all).
  - Figura combinada: hollow para PKNCA, filled para internal NCA.
  - Figura A (solo internal NCA: Vz_moments_noCLz, Vz_moments_withCLzTrue): eje y comprimido independiente por panel — inspección limpia sin outliers PKNCA.
  - Figura B (solo PKNCA: Vz_PKNCA_standard_IV, Vz_PKNCA_standard_EV, Vz_F_PKNCA_standard_EV, Vz_PKNCA_EV_Fcorrected): ejes independientes, escala grande para errores EV FF.
  - Tabla df_vz_table: solo grupos observados, sin `hyperIgE_no_elim | FF=True`.
  - Diagnóstico errores extremos: umbral 100%, imprime cuenta/cohort/Ka_val por columna PKNCA EV.
  - Figura diagnóstico focalizada: ka_day/lambda_min_day vs error EV PKNCA, marcadores huecos=FF, distintos shapes por cohort.

  **Cell 19 (Vz vs Vss + ratio table):**
  - Solo un punto grande por grupo FF: (median Vss_true, median Vz_true). Segundo punto espurio eliminado.
  - ratio_tab: 7 filas (no 8); `hyperIgE_no_elim | FF=True` ausente.
  - CV log-normal calculado solo para grupos con ratio finito y positivo.

  **Helpers definidos en cell 17 (disponibles para celdas 18–19 via kernel):**
  - `_is_pknca_method(name) -> bool`
  - `_scatter_method_points(ax, x, y, *, is_pknca, color, marker, label, size=18)`
  - `_observed_group_keys(df, group_cols=("cohort", "FF"))`

- Pendiente:
  - Si se desean más figuras de CL / CLz (cell 20), aplicar la misma convención hollow/filled PKNCA.
  - Posible migración de helpers `_is_pknca_method`, `_scatter_method_points`, `_observed_group_keys` a un módulo reutilizable (no urgente).
  - Considerar si agregar anotaciones eje-x de referencia en figura diagnóstico (ka/lambda_min=1).

- Problemas:
  - Sin error computacional activo.
  - Las celdas 1–9 no fueron re-ejecutadas; su estado se preserva por diseño (simulación, construcción de casos).
  - Cell 20 (CL vs CLz) aún usa double-loop cohort_order × [False,True] para la tabla — no afecta resultados actuales pero contiene las mismas filas artificiales que fueron corregidas en 17–19.

Contexto:
- Notebook:
  - experiments/VdStudy/Vdis_LTIStraubeFullPrel.ipynb
- Archivos relevantes (sin modificar en esta iteración):
  - core/models_r/pknca_wrapper.py
  - core/metrics/moments.py  (VCLz_moments, Vss_moments, CL_moments, auc, aumc, moment)
  - core/models_py/linmodels.py
  - core/scenarios/engines/simulation_manager.py
  - core/scenarios/datasets.py

Restricciones:
- Unidades: tiempo en day, concentración en mg/L, dosis/amount en mg, conversión a nM via MWD=model.params.MWD.
- Arquitectura: no tocar simulación (celdas 1–9), datasets/NCA (celdas 10–16), ni export (df_all, xlsx).
- Convención visual fijada: hollow = PKNCA, filled = internal NCA; blue = non-FF, red = FF.
- Minimal diff: modificar solo celdas y helpers usados exclusivamente por las celdas objetivo (17–19).

Notas:
- Decisiones técnicas fijadas en esta iteración:
  - `_observed_group_keys` itera sobre grupos reales; evita filas NaN para estratos (cohort, FF) inexistentes.
  - El error de Vz PKNCA EV se almacena con sufijo `_vs_Vz_true` (p.ej. `err_Vz_PKNCA_EV_Fcorrected_vs_Vz_true`); el mapeo explícito en cell 18 resuelve esta inconsistencia de nomenclatura.
  - El punto grande en Vz-vs-Vss representa solo (median Vss_true, median Vz_true); no se gráfica CV ni log-ratio como punto en ese plano.
  - Errores EV PKNCA extremos son esperados bajo flip-flop (ka < lambda_min): lambda_z_EV ≈ ka → Vz/F sesgado hacia arriba. No se ocultan.
- Siguiente paso mínimo ejecutable:
  - Si se desea un cuarto panel de diagnóstico (distribución de ka/lambda_min separada por cohort y FF), insertar una celda entre cell 18 y cell 19.
  - Si se desea extender cell 20 (CL vs CLz) con la misma lógica de hollow/filled y `_observed_group_keys`, copiar el patrón de cell 17.
