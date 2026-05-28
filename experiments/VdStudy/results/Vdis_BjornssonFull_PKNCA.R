


rm(list = ls())
# =========================================================
# LIBRERÍAS
# =========================================================

library(readxl)
library(dplyr)
library(PKNCA)
library(ggplot2)
library(writexl)
library(tidyr)

# =========================================================
# 2. DATOS
# =========================================================

path_excel <- "Vdis_BjornssonFull_PKNCA_tables.xlsx"



# Concentraciones

conc_iv  <- read_excel(path_excel, sheet = "conc_IV")  %>% mutate(route_group = "IV")
conc_sl  <- read_excel(path_excel, sheet = "conc_SL")  %>% mutate(route_group = "SL")
conc_q1w <- read_excel(path_excel, sheet = "conc_Q1W") %>% mutate(route_group = "Q1W")
conc_q4w <- read_excel(path_excel, sheet = "conc_Q4W") %>% mutate(route_group = "Q4W")

tabla_final_conc <- bind_rows(conc_iv, conc_sl, conc_q1w, conc_q4w) %>%
  arrange(ID, TIME)


# Dosis

dose_iv  <- read_excel(path_excel, sheet = "dose_IV")  %>% mutate(route_group = "IV")
dose_sl  <- read_excel(path_excel, sheet = "dose_SL")  %>% mutate(route_group = "SL")
dose_q1w <- read_excel(path_excel, sheet = "dose_Q1W") %>% mutate(route_group = "Q1W")
dose_q4w <- read_excel(path_excel, sheet = "dose_Q4W") %>% mutate(route_group = "Q4W")




tabla_final_dose <- bind_rows(dose_iv, dose_sl, dose_q1w, dose_q4w) %>%
  select(ID,route_group, TIME, dose_mg) %>%
  distinct() %>%
  arrange(ID, TIME)



# =========================================================
# 3. CONFIGURACIÓN PKNCA
# =========================================================

mis_unidades <- pknca_units_table(
  concu = "mg/L",
  doseu = "mg",
  amountu = "mg",
  timeu = "day"
)

# Variable única de agrupación para aislar cada escenario de simulación



# =========================================================
# 4. OBJETOS PKNCA
# =========================================================


tabla_final_conc <- tabla_final_conc %>%
  mutate(across(c(ID, route_group), as.character))

tabla_final_dose <- tabla_final_dose %>%
  mutate(across(c(ID, route_group), as.character))





formula_conc <- CONC ~ TIME | ID + route_group
formula_dose <- dose_mg ~ TIME | ID + route_group



datos_conc <- PKNCAconc(tabla_final_conc, formula_conc)
datos_dose <- PKNCAdose(tabla_final_dose, formula_dose)


# =========================================================
# 5. INTERVALOS (incluyendo Vz)
# =========================================================

intervalos <- data.frame(
  start = 0,
  end = Inf,
  aucinf.obs  = TRUE,
  aucinf.pred = TRUE,
  cmax = TRUE,
  tmax = TRUE,
  cl.obs  = TRUE,
  cl.pred = TRUE,
  mrt.iv.obs  = TRUE,
  mrt.iv.pred = TRUE,
  mrt.obs  = TRUE,
  mrt.pred = TRUE,
  vss.obs  = TRUE,
  vss.pred = TRUE,
  vss.iv.obs  = TRUE,
  vss.iv.pred = TRUE
)



# Añadir automáticamente Vz

u <- pknca_units_table(concu="mg/L", doseu="mg", amountu="mg", timeu="day")

# Lista de códigos de parámetros que empiezan por "vz"
vz_codes <- u$PPTESTCD[grepl("^vz", u$PPTESTCD)]


# Activar en intervalos todos los Vz disponibles en esta versión

for (nm in vz_codes) intervalos[[nm]] <- TRUE


# =========================================================
# 6. EJECUCIÓN PKNCA
# =========================================================

# Ensamblaje con asignación de unidades integrada

datos_nca <- PKNCAdata(datos_conc, datos_dose,
                       intervals = intervalos,
                       units = mis_unidades)


resultados <- pk.nca(datos_nca)


# Extracción de la matriz completa de parámetros

parametros_pk <- as.data.frame(resultados)


# PREPARAR DATOS Formato ancho

pk_wide <- parametros_pk %>%
  select(ID, route_group, PPTESTCD, PPORRES) %>%
  pivot_wider(names_from = PPTESTCD, values_from = PPORRES)


pk_wide <- pk_wide %>%
  mutate(
    vz_type = ifelse(route_group == "IV", "Vz", "Vz/F"),
    is_ev = route_group != "IV"
  )


# SEPARAR IV vs RESTO


pk_iv <- pk_wide %>% filter(route_group == "IV")

pk_other <- pk_wide %>% filter(route_group != "IV")




# =========================================================
# Vz CLEAN – separación correcta IV vs EV
# =========================================================

# 🔹 Asegurar unicidad


pk_iv <- pk_iv %>%
  distinct(ID, .keep_all = TRUE)

pk_other <- pk_other %>%
  distinct(ID, route_group, .keep_all = TRUE)


# -----------------------------
# 1. Vz IV (referencia real)
# -----------------------------
vz_iv <- pk_iv %>%
  select(ID, vz.obs, lambda.z) %>%
  rename(
    Vz_IV = vz.obs,
    lambda_IV = lambda.z
  )

# -----------------------------
# 2. Vz/F EV (uno por régimen)
# -----------------------------
vz_ev <- pk_other %>%
  select(ID, route_group, vz.obs, lambda.z) %>%
  rename(
    VzF_EV = vz.obs,
    lambda_EV = lambda.z,
    route_EV = route_group
  )

# -----------------------------
# 3. JOIN (por ID solamente)
# -----------------------------
compare_vz_clean <- vz_iv %>%
  inner_join(vz_ev, by = "ID")

# -----------------------------
# 4. Check por régimen
# -----------------------------


# -----------------------------
# 5. Ratio lambda
# -----------------------------
compare_vz_clean <- compare_vz_clean %>%
  mutate(
    ratio_lambda = lambda_EV / lambda_IV
  )

# -----------------------------
# 6. Flip-flop
# -----------------------------
compare_vz_clean <- compare_vz_clean %>%
  mutate(
    flipflop = abs(ratio_lambda - 1) > 0.2
  )

# -----------------------------
# 7. Error Vz (Vz/F vs Vz)
# -----------------------------
compare_vz_clean <- compare_vz_clean %>%
  mutate(
    error_vz = 100 * (VzF_EV - Vz_IV) / Vz_IV
  )


# =========================================================
# VSS COMPARISON (sin tocar estructura original)
# =========================================================



compare_vss <- pk_wide %>%
  filter(route_group == "IV") %>%
  inner_join(
    pk_wide %>% filter(route_group != "IV"),
    by = "ID",
    suffix = c("_IV", "_OTHER")
  ) %>%    
  filter(!is.na(vss.obs_IV), !is.na(vss.obs_OTHER)) %>%
  mutate(
    error_vss = 100 * (vss.obs_OTHER - vss.obs_IV) / vss.obs_IV,
    ratio_lambda = lambda.z_OTHER / lambda.z_IV,
    route_OTHER = route_group_OTHER,
    flipflop = abs(ratio_lambda - 1) > 0.2
  )


# -----------------------------
# Tabla Vss
# -----------------------------

tabla_vss <- compare_vss %>%
  group_by(route_OTHER, flipflop) %>%
  summarise(
    mediana = round(median(error_vss, na.rm = TRUE), 2),
    cv = round(100 * sd(error_vss, na.rm = TRUE) /
                 median(abs(error_vss), na.rm = TRUE), 2),
    n = n(),
    .groups = "drop"
  ) %>%
  mutate(
    flipflop = factor(flipflop, labels = c("NFF", "FF"))
  )


# =========================================================
# COMBINACIÓN FINAL (Vz + Vss)
# =========================================================

compare_all <- compare_vz_clean %>%
  select(ID, route_EV, flipflop,
         Vz_IV, VzF_EV, error_vz) %>%
  rename(
    route_OTHER = route_EV,
    IV = Vz_IV,
    OTHER = VzF_EV,
    error = error_vz
  ) %>%
  mutate(parametro = "Vz") %>%
  bind_rows(
    compare_vss %>%
      select(ID, route_OTHER, flipflop,
             vss.obs_IV, vss.obs_OTHER,
             error_vss) %>%
      rename(
        IV = vss.obs_IV,
        OTHER = vss.obs_OTHER,
        error = error_vss
      ) %>%
      mutate(parametro = "Vss")
  )


compare_all %>%
  filter(parametro == "Vz") %>%
  group_by(route_OTHER) %>%
  summarise(
    mediana = median(error, na.rm = TRUE),
    cv = 100 * sd(error, na.rm = TRUE) /
      median(abs(error), na.rm = TRUE),
    n = n()
  )







# =========================================================
# VALIDACIÓN VS BJORNSSON (Scenario 3)
# =========================================================

bj <- read_excel("Vdis_BjornssonFull_NCA_wide.xlsx")


bj_subset <- bj %>%
  select(ID, route, Vss_PKNCA, Vz_PKNCA, Vz_F_PKNCA) %>%
  mutate(route = toupper(route)) %>%
  distinct(ID, route, .keep_all = TRUE)



bj_subset <- bj_subset %>%
  mutate(
    Vss_PKNCA = ifelse(Vss_PKNCA == 0, NA, Vss_PKNCA)
  )


# -----------------------------
# tus datos
# -----------------------------


my_pk <- pk_wide %>%
  select(ID, route_group, vss.obs, vz.obs) %>%
  rename(
    route = route_group,
    vss_my = vss.obs,
    vz_my = vz.obs
  ) %>%
  mutate(route = toupper(route)) %>%
  distinct(ID, route, .keep_all = TRUE)


# -----------------------------
# join + definición correcta
# -----------------------------


compare_bj_raw <- my_pk %>%
  inner_join(bj_subset, by = c("ID", "route")) %>%
  mutate(
    Vz_ref = ifelse(route == "IV", Vz_PKNCA, Vz_F_PKNCA)
  )





compare_vss_bj <- compare_bj_raw %>%
  filter(
    !is.na(vss_my),
    !is.na(Vss_PKNCA)
  )


compare_vz_bj <- compare_bj_raw %>%
  filter(
    !is.na(vz_my),
    !is.na(Vz_ref)
  )



# -----------------------------
# cálculo de errores
# -----------------------------


# ==========================
# FILTRADO Vss (CLAVE)
# ==========================

compare_vss_bj <- compare_vss_bj %>%
  filter(
    !is.na(vss_my),
    !is.na(Vss_PKNCA)
  )


compare_vss_bj %>%
  group_by(route) %>%
  summarise(n = n())


# ==========================
# ERROR Vss y Vz
# ==========================

compare_vss_bj <- compare_vss_bj %>%
  mutate(
    error_vss = 100 * (vss_my - Vss_PKNCA) / Vss_PKNCA
  )

names(compare_vss_bj)

summary(compare_vss_bj$error_vss)


compare_vz_bj <- compare_vz_bj %>%
  mutate(
    error_vz = 100 * (vz_my - Vz_ref) / Vz_ref
  )


summary(compare_vz_bj$error_vz)


compare_vz_bj %>%
  select(ID, route, vz_my, Vz_ref) %>%
  head(10)

# ==========================
# TABLA RESUMEN
# ==========================

resumen_comparacion <- bind_rows(
  
  compare_vss_bj %>%
    mutate(parametro = "Vss", error = error_vss) %>%
    select(route, parametro, error),
  
  compare_vz_bj %>%
    mutate(parametro = "Vz", error = error_vz) %>%
    select(route, parametro, error)
  
) %>%
  group_by(route, parametro) %>%
  summarise(
    mediana = median(error, na.rm = TRUE),
    cv = 100 * sd(error, na.rm = TRUE) /
      median(abs(error), na.rm = TRUE),
    n = n(),
    .groups = "drop"
  )


# ==========================
# ANÁLISIS Vz POR FLIP-FLOP (CLAVE SCENARIO 3)
# ==========================

compare_all %>%
  filter(parametro == "Vz") %>%
  group_by(route_OTHER, flipflop) %>%
  summarise(
    mediana = median(error, na.rm = TRUE),
    cv = 100 * sd(error, na.rm = TRUE) /
      median(abs(error), na.rm = TRUE),
    n = n(),
    .groups = "drop"
  )









# ==========================
# RMSE
# ==========================

metricas <- list(
  
  Vss = compare_vss_bj %>%
    summarise(
      RMSE_vss = sqrt(mean((vss_my - Vss_PKNCA)^2, na.rm = TRUE))
    ),
  
  Vz = compare_vz_bj %>%
    summarise(
      RMSE_vz = sqrt(mean((vz_my - Vz_ref)^2, na.rm = TRUE))
    )
)


# ---------------------------------
# FIGURAS 
# ---------------------------------

# FIGURA 1 — Scatter combinado (Vz vs Vss)


p_comb1 <- ggplot(compare_vss_bj,
                  aes(x = vss_my, y = Vss_PKNCA)) +
  geom_point(alpha = 0.5, size = 1.5) +
  geom_abline(slope = 1, intercept = 0, linetype = "dashed") +
  scale_x_log10() +
  scale_y_log10() +
  labs(
    x = "Vss (simulación)",
    y = "Vss (Bjornsson)",
    title = "Vss: comparación simulación vs referencia"
  ) +
  theme_bw(base_size = 12)




# ===============================
# FIGURA 2 — Scatter Vz (correcto)
# ===============================

p_comb2 <- ggplot(compare_vz_bj,
                  aes(x = vz_my, y = Vz_ref)) +
  geom_point(alpha = 0.5, size = 1.5) +
  geom_abline(slope = 1, intercept = 0, linetype = "dashed") +
  scale_x_log10() +
  scale_y_log10() +
  labs(
    x = "Vz (simulación)",
    y = "Vz (Bjornsson)",
    title = "Vz: comparación simulación vs referencia"
  ) +
  theme_bw(base_size = 12)





# FIGURA 3 — Error combinado


p_comb3 <- ggplot(compare_all,
                  aes(x = parametro,
                      y = error,
                      fill = parametro)) +
  geom_boxplot(outlier.alpha = 0.3, size = 0.8) +   
  scale_y_continuous(trans = "pseudo_log") +
  labs(
    x = "",
    y = "Relative error (%)",
    title = "Relative error distribution for Vz and Vss"
  ) +
  guides(fill = "none") +   
  theme_bw(base_size = 12)



# FIGURA 4 — Error por régimen


p_comb4 <- ggplot(compare_all,
                  aes(x = route_OTHER,
                      y = abs(error),
                      fill = parametro)) +
  geom_boxplot(position = "dodge",
               outlier.alpha = 0.3,
               size = 0.8) +   # ✅ líneas más claras
  scale_y_continuous(trans = "pseudo_log") +
  labs(
    x = "Regimen",
    y = "Absolute error (%)",
    fill = "Parameter",
    title = "Absolute error by dosing regimen"
  ) +
  theme_bw(base_size = 12)




# FIGURA 5 — Flip‑flop combinado



p_comb5 <- ggplot(compare_all,
                  aes(x = flipflop,
                      y = abs(error),
                      fill = parametro)) +
  geom_boxplot(outlier.alpha = 0.3,
               size = 0.8) +   # ✅ mejor visibilidad
  scale_y_continuous(trans = "pseudo_log") +
  labs(
    x = "Flip-flop condition",
    y = "Absolute error (%)",
    fill = "Parameter",
    title = "Impact of flip-flop on Vz and Vss estimates"
  ) +
  theme_bw(base_size = 12)



#-------------------------
# CÁLCULO DE MEDIANA Y CV (Vz vs Vss)
#-------------------------


resumen_global <- compare_all %>%
  group_by(parametro) %>%
  summarise(
    mediana = round(median(error, na.rm = TRUE), 2),
    media   = round(mean(error, na.rm = TRUE), 2),
    sd      = round(sd(error, na.rm = TRUE), 2),
    cv      = round(
      100 * sd(error, na.rm = TRUE) /
        median(abs(error), na.rm = TRUE),
      2
    ),
    n = n(),
    .groups = "drop"
  )



#-------------------------
# POR FLIP‑FLOP (CLAVE DEL PAPER)
#-------------------------


resumen_ff <- compare_all %>%
  group_by(parametro, flipflop) %>%
  summarise(
    mediana = round(median(error, na.rm = TRUE), 2),
    cv      = round(
      100 * sd(error, na.rm = TRUE) /
        median(abs(error), na.rm = TRUE),
      2
    ),
    n = n(),
    .groups = "drop"
  )


# POR RÉGIMEN (SCENARIO 3 — MUY IMPORTANTE)



resumen_regimen <- compare_all %>%
  group_by(parametro, route_OTHER, flipflop) %>%
  summarise(
    mediana = round(median(error, na.rm = TRUE), 2),
    cv      = round(
      100 * sd(error, na.rm = TRUE) /
        median(abs(error), na.rm = TRUE),
      2
    ),
    n = n(),
    .groups = "drop"
  )


# FORMATO FINAL (tabla tipo paper)



tabla_final <- compare_all %>%
  group_by(parametro, route_OTHER, flipflop) %>%
  summarise(
    mediana = round(median(error, na.rm = TRUE), 2),
    cv      = round(
      100 * sd(error, na.rm = TRUE) /
        median(abs(error), na.rm = TRUE),
      2
    ),
    n = n(),
    .groups = "drop"
  ) %>%
  arrange(parametro, route_OTHER, flipflop)


# EXPORTAR A EXCEL


# =========================================================
# CREAR TABLA TIPO SCENARIO 2 (NCA WIDE)
# =========================================================

nca_scenario3_wide <- pk_wide %>%
  select(
    ID,
    route_group,
    cmax,
    tmax,
    tlast,
    cl.obs,
    mrt.obs,
    lambda.z,
    vss.obs,
    vz.obs
  ) %>%
  rename(
    route = route_group,
    Cmax = cmax,
    Tmax = tmax,
    Tlast = tlast,
    CL = cl.obs,
    MRT = mrt.obs,
    lambda_z = lambda.z,
    Vss = vss.obs,
    Vz_or_VzF = vz.obs
  ) %>%
  mutate(
    Vz_type = ifelse(route == "IV", "Vz", "Vz/F")
  ) %>%
  arrange(ID, route)

nca_scenario3_wide



# =========================================================
# TABLA COMPARABLE IV vs EV (tipo Scenario 2)
# =========================================================

compare_scenario3 <- nca_scenario3_wide %>%
  filter(route == "IV") %>%
  inner_join(
    nca_scenario3_wide %>% filter(route != "IV"),
    by = "ID",
    suffix = c("_IV", "_EV")
  ) %>%
  mutate(
    error_vss = 100 * (Vss_EV - Vss_IV) / Vss_IV,
    error_vz  = 100 * (Vz_or_VzF_EV - Vz_or_VzF_IV) / Vz_or_VzF_IV,
    ratio_lambda = lambda_z_EV / lambda_z_IV,
    flipflop = abs(ratio_lambda - 1) > 0.2
  )

compare_scenario3


# =========================================================
# FORMATO LARGO (como Scenario 2)
# =========================================================

compare_long_scenario3 <- compare_scenario3 %>%
  select(ID, route_EV,
         Vss_IV, Vss_EV,
         Vz_or_VzF_IV, Vz_or_VzF_EV,
         error_vss, error_vz, flipflop) %>%
  pivot_longer(
    cols = c(Vss_IV, Vss_EV, Vz_or_VzF_IV, Vz_or_VzF_EV),
    names_to = "variable",
    values_to = "value"
  )

compare_long_scenario3




writexl::write_xlsx(
  list(
    # --- NUEVAS TABLAS CLAVE ---
    NCA_wide_S3 = nca_scenario3_wide,
    Compare_IV_EV_S3 = compare_scenario3,
    Compare_long_S3 = compare_long_scenario3,
    
    # --- TUS TABLAS EXISTENTES ---
    Global = resumen_global,
    FlipFlop = resumen_ff,
    Por_regimen = resumen_regimen,
    Tabla_final = tabla_final
  ),
  "Resultados_Scenario3_FULL_comparable.xlsx"
)



#======================
# 9. LISTA DE FIGURAS (CRÍTICO)
#=======================


plots_comb <- list(
  Fig1_Vz_Vss_scatter = p_comb1,
  Fig2_By_param = p_comb2,
  Fig3_Error_global = p_comb3,
  Fig4_Error_regimen = p_comb4,
  Fig5_Flipflop = p_comb5
)


#======================
# 10. EXPORT DE FIGURAS 
#=======================


output_dir <- "figures_combined"
dir.create(output_dir, showWarnings = FALSE)

for (name in names(plots_comb)) {
  
  file_path <- file.path(output_dir, paste0(name, ".png"))
  
  ggsave(
    filename = file_path,
    plot = plots_comb[[name]],
    width = 6,
    height = 5,
    dpi = 300,
    bg = "white"
  )
  
  cat("✅ Guardado:", file_path, "\n")
}



# =========================================================
# EXPORT COMPLETO tipo Scenario 2
# =========================================================


metricas_df <- bind_rows(
  metricas$Vss %>% mutate(parametro = "Vss"),
  metricas$Vz %>% mutate(parametro = "Vz")
)





writexl::write_xlsx(
  list(
    Compare_full_Vss = compare_vss_bj,
    Compare_full_Vz = compare_vz_bj,
    My_PK = my_pk,
    Reference_PK = bj_subset,
    Summary = resumen_comparacion,
    Metrics = metricas_df
  ),
  "Scenario3_validation_vs_Bjornsson_FULL.xlsx"
)












