
# =========================================================
# 1. LIBRERÍAS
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

path_excel <- "Vdis_LTIStraubeFull_PKNCA_tables.xlsx"


# Concentraciones

conc_iv <- read_excel(path_excel, sheet = "conc_IV")%>%
  mutate(route = admin_route)
conc_ev <- read_excel(path_excel, sheet = "conc_EV")%>%
  mutate(route = admin_route)

tabla_final_conc <- bind_rows(conc_iv, conc_ev) 


# Dosis

dose_iv <- read_excel(path_excel, sheet = "dose_IV")
dose_ev <- read_excel(path_excel, sheet = "dose_EV")

tabla_final_dose <- bind_rows(dose_iv, dose_ev)


df_python <- read_excel("Vdis_LTIStraubeFull_NCA_wide.xlsx")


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

variables_agrupacion <- "ID + cohort + admin_route + therapy + Ka_val + F_val"


# =========================================================
# 4. PRE-FLIGHT CHECKS
# =========================================================

req_conc <- c("ID","cohort","admin_route","therapy","Ka_val","F_val","TIME","CONC")
req_dose <- c("ID","cohort","admin_route","therapy","Ka_val","F_val","TIME","DOSE")

missing_conc <- setdiff(req_conc, names(tabla_final_conc))
missing_dose <- setdiff(req_dose, names(tabla_final_dose))

if (length(missing_conc) > 0) stop("Faltan columnas en tabla_final_conc: ", paste(missing_conc, collapse=", "))
if (length(missing_dose) > 0) stop("Faltan columnas en tabla_final_dose: ", paste(missing_dose, collapse=", "))

if (!is.numeric(tabla_final_conc$TIME)) stop("TIME en conc no es numérico")
if (!is.numeric(tabla_final_conc$CONC)) stop("CONC no es numérico")

if (!is.numeric(tabla_final_dose$TIME)) stop("TIME en dose no es numérico")
if (!is.numeric(tabla_final_dose$DOSE)) stop("DOSE no es numérico")

cat("Rutas (conc):", unique(tabla_final_conc$admin_route), "\n")
cat("Rutas (dose):", unique(tabla_final_dose$admin_route), "\n")


# =========================================================
# 5. OBJETOS PKNCA
# =========================================================

formula_conc <- as.formula(paste("CONC ~ TIME |", variables_agrupacion))
datos_conc   <- PKNCAconc(tabla_final_conc, formula_conc)


formula_dose <- as.formula(paste("DOSE ~ TIME |", variables_agrupacion))
datos_dose   <- PKNCAdose(tabla_final_dose, formula_dose)



# =========================================================
# 6. INTERVALOS (incluyendo Vz)
# =========================================================

intervalos <- data.frame(
  start = 0,
  end = Inf,
  aucinf.obs  = TRUE,
  aucinf.pred = TRUE,
  cmax = TRUE,
  tmax = TRUE,
  
  # Para poder tener Vss (y sus dependencias)
  cl.obs  = TRUE,
  cl.pred = TRUE,
  
  mrt.iv.obs  = TRUE,
  mrt.iv.pred = TRUE,
  mrt.obs  = TRUE,
  mrt.pred = TRUE,
  
  # Vss extravascular / general
  vss.obs  = TRUE,
  vss.pred = TRUE,
  
  # Vss intravascular (IV)
  vss.iv.obs  = TRUE,
  vss.iv.pred = TRUE
)

# Añadir automáticamente Vz

u <- pknca_units_table(concu="mg/L", doseu="mg", amountu="mg", timeu="day")

# Lista de códigos de parámetros que empiezan por "vz"
vz_codes <- u$PPTESTCD[grepl("^vz", u$PPTESTCD)]
print(vz_codes)

# Activar en intervalos todos los Vz disponibles en esta versión

for (nm in vz_codes) intervalos[[nm]] <- TRUE


# =========================================================
# 7. EJECUCIÓN PKNCA
# =========================================================

# Ensamblaje con asignación de unidades integrada

datos_nca <- PKNCAdata(datos_conc, datos_dose,
                       intervals = intervalos,
                       units = mis_unidades)


resultados <- pk.nca(datos_nca)


# Extracción de la matriz completa de parámetros

parametros_pk <- as.data.frame(resultados)



# =========================================================
# 8. CHECK PARÁMETROS
# =========================================================

# ¿Existen los PPTESTCD que voy a usar después?

target <- c("vss.obs","vss.iv.obs")
present <- sort(unique(parametros_pk$PPTESTCD))
missing_target <- setdiff(target, present)

if (length(missing_target) > 0) {
  warning("Faltan estos PPTESTCD: ", paste(missing_target, collapse=", "))
} else {
  cat("OK: todos los PPTESTCD necesarios están presentes\n")
}


# =========================================================
# 9. DATASET COMPLETO (Vss + Vz)
# =========================================================

# 1) Extraer Vss + Vz a formato ancho


vol_wide <- parametros_pk %>%
  filter(grepl("^(vss|vz|lambda\\.z)", PPTESTCD))%>%
  select(any_of(c("ID","cohort","admin_route","therapy","Ka_val","F_val")),
         PPTESTCD, PPORRES) %>%
  pivot_wider(names_from = PPTESTCD,
              values_from = PPORRES,
              values_fn = list(PPORRES = \(x) x[1]))



# DEBUG
print(names(vol_wide))

# VSS IV dinámico
vss_iv_candidates <- names(vol_wide)[grepl("^vss.*iv", names(vol_wide))]
if (length(vss_iv_candidates) == 0) stop("No se encontró vss IV")
vss_iv_col <- vss_iv_candidates[1]

# opcional, pero robusto
vss_ev_candidates <- names(vol_wide)[grepl("^vss(?!.*iv)", names(vol_wide), perl = TRUE)]
if (length(vss_ev_candidates) == 0) stop("No se encontró vss EV")
vss_ev_col <- vss_ev_candidates[1]

# VZ dinámico
vz_candidates <- names(vol_wide)[grepl("^vz", names(vol_wide))]
if (length(vz_candidates) == 0) stop("No se encontró Vz")
vz_obs_col <- vz_candidates[1]


cat("Usando Vss IV:", vss_iv_col, "\n")
cat("Usando Vss EV:", vss_ev_col, "\n")
cat("Usando Vz:", vz_obs_col, "\n")


# =========================================================
# DATASET FINAL PARA COMPARACIONES (INCLUYE Vz/F)
# =========================================================

Vss_PKNCA_IV_direct_col = "vss.iv.obs"
Vz_over_F_PKNCA_standard_EV_direct_col = "vz.obs"


df_compare <- vol_wide %>%
  mutate(
    Vss_IV = .data[[Vss_PKNCA_IV_direct_col]],
    
    # En EV esto es Vz/F
    Vz_over_F = if_else(admin_route == "extravascular",
                       .data[[Vz_over_F_PKNCA_standard_EV_direct_col]],
                       NA_real_)
  )




# Inspección

df_compare %>%
  select(Vss_IV, Vz_over_F) %>%
  head()

table(df_compare$admin_route, is.na(df_compare$Vz_over_F))



df_compare %>%
  filter(admin_route == "extravascular" & is.na(Vz_over_F)) %>%
  select(ID, cohort, therapy, Ka_val, F_val) %>%
  head()

# -----------------------------
# Diagnóstico detallado (filas)
# -----------------------------


df_compare %>%
  filter(admin_route == "extravascular" & is.na(Vz_over_F)) %>%
  select(lambda.z, lambda.z.time.last, lambda.z.n.points) %>%
  head()


# -----------------------------
# Diagnóstico global (conteo)
# -----------------------------
df_compare %>%
  filter(admin_route == "extravascular") %>%
  summarise(
    total = n(),
    vz_missing = sum(is.na(Vz_over_F)),
    lambda_missing = sum(is.na(lambda.z))
  )


df_compare %>%
  filter(admin_route == "extravascular" & is.na(Vz_over_F)) %>%
  count(cohort, therapy)


df_compare <- df_compare %>%
  left_join(
    df_python,
    by = c("ID","cohort","therapy","Ka_val","F_val")
  )

names(df_compare)

# Renombrar solo si existe admin_route.x
if ("admin_route.x" %in% names(df_compare)) {
  df_compare <- df_compare %>%
    rename(admin_route = admin_route.x)
}


print(names(df_compare))
table(is.na(df_compare$Vss_PKNCA_IV_direct))



# Comprobación rápida
summary(df_compare$Vz_over_F)


print(names(vol_wide))


# =========================================================
# 10. FIGURA 4 → Vz vs Vss
# =========================================================

# =========================================================
# IV
# =========================================================


df_iv <- vol_wide %>%
  filter(admin_route == "intravascular") %>%
  mutate(
    Vss = .data[[Vss_PKNCA_IV_direct_col]]
    )


# -----------------------------
# Identificar outliers
# -----------------------------
df_iv %>% filter(Vss > 100)


# -----------------------------
#DATASET LIMPIO (sin escenario hyperIgE_no_elim)
# -----------------------------
df_iv_clean <- df_iv %>%
  filter(cohort != "hyperIgE_no_elim")



# =========================================================
# COMPROBACIÓN DE LOG-NORMALIDAD (visual)
# =========================================================

ggplot(df_iv_clean, aes(x = log(Vss))) +
  geom_histogram(bins = 30,
                 fill = "grey70",
                 color = "black") +
  theme_bw() +
  labs(
    title = "Histogram of log(Vss)",
    x = "log(Vss)",
    y = "Count"
  )






# =========================================================
# COMPROBACIÓN
# =========================================================

# Todos los datos
summary(df_iv$Vss)

# Sin outliers estructurales
summary(df_iv_clean$Vss)




# =========================================================
# FIGURAS Vss (con y sin outliers)
# =========================================================

# -----------------------------
# 1. Histograma con outliers
# -----------------------------

g_iv <- ggplot(df_iv, aes(x = Vss)) +
  geom_histogram(bins = 30, fill = "grey70", color = "black") +
  theme_bw() +
  labs(
    title = "Distribution of Vss (all data)",
    x = "Vss",
    y = "Frequency"
  )



# -----------------------------
# 2. Histograma limpio, sin outliers estructurales
# -----------------------------

g_iv_clean <- ggplot(df_iv_clean, aes(x = Vss)) +
  geom_histogram(bins = 30, fill = "grey70", color = "black") +
  theme_bw() +
  labs(
    title = "Distribution of Vss (excluding hyperIgE_no_elim)",
    x = "Vss",
    y = "Frequency"
  )


# -----------------------------
# 3. FIGURA FINAL tipo journal
# -----------------------------

g_iv_journal <- ggplot(df_iv_clean, aes(x = Vss)) +
  
  geom_histogram(aes(y = ..density..),
                 bins = 30,
                 fill = "grey85",
                 color = "black",
                 alpha = 0.5) +
  
  geom_density(color = "#2C7BB6", size = 1.2) +
  geom_density(fill = "#2C7BB6", alpha = 0.2) +
  
  scale_x_log10() +
  
  theme_bw(base_size = 12) +
  
  theme(
    panel.grid.major = element_line(color = "grey85"),
    panel.grid.minor = element_blank(),
    plot.title = element_text(face = "bold"),
    axis.title = element_text(face = "bold")
  ) +
  
  labs(
    title = "Distribution of Vss",
    subtitle = "Intravascular profiles (log scale)",
    x = expression(V[ss]~"(L)"),
    y = "Density"
  )

print(g_iv_journal)

ggsave("Fig_Vss_journal.png",
       g_iv_journal,
       width = 6,
       height = 4,
       dpi = 300)



# =========================================================
# VISUALIZACIÓN
# =========================================================

print(g_iv)
print(g_iv_clean)


# =========================================================
# GUARDADO
# =========================================================

ggsave("Hist_Vss_all.png", g_iv, width = 6, height = 4, dpi = 300)
ggsave("Hist_Vss_clean.png", g_iv_clean, width = 6, height = 4, dpi = 300)










# =========================================================
# 10. FIGURA TIPO PÁGINA 16 → ERROR + FLIP-FLOP
# =========================================================


# Selección de lambda EV (no hay IV en el dataset)
lambda_ev_candidates <- names(vol_wide)[grepl("^lambda\\.z", names(vol_wide))]

if (length(lambda_ev_candidates) == 0) stop("No lambda EV")

# Preferir lambda.z.time.last si existe (más adecuado)
if ("lambda.z.time.last" %in% lambda_ev_candidates) {
  lambda_ev_col <- "lambda.z.time.last"
} else {
  lambda_ev_col <- lambda_ev_candidates[1]
}

cat("Usando lambda EV:", lambda_ev_col, "\n")

# Construcción del dataset
df_err_vss <- vol_wide %>%
  filter(admin_route == "extravascular") %>%
  mutate(
    lambda_ev = .data[[lambda_ev_col]],
    
    # usar nombres nuevos
    Vss_IV = .data[[Vss_PKNCA_IV_direct_col]],
    VzF_EV = .data[[Vz_over_F_PKNCA_standard_EV_direct_col]],
    
    
    # error relativo (seguir comparando magnitudes)
    err_rel = 100 * (VzF_EV - Vss_IV) / Vss_IV,
    
    # Clasificación flip-flop
    flipflop = abs(lambda_ev - Ka_val) / Ka_val < 0.25
  )



# Diagnóstico rápido
cat("Diagnóstico de filas problemáticas:\n")
cat("x (Vss IV no finito):", sum(!is.finite(df_err_vss$Vss_IV)), "\n")
cat("err_rel no finito:",    sum(!is.finite(df_err_vss$err_rel)), "\n")
cat("flipflop NA:",          sum(is.na(df_err_vss$flipflop)), "\n")

# Filtro para eliminar NA / Inf antes de plotear
df_err_vss <- df_err_vss %>%
  filter(
    is.finite(Vss_IV),
    is.finite(err_rel),
    !is.na(flipflop)
  )

# Ver distribución final
print(table(df_err_vss$flipflop))


summary(df_err_vss$Vss_IV)
summary(df_err_vss$err_rel)



# =========================================================
# PLOT
# =========================================================

# -----------------------------
# Versión lineal
# -----------------------------
g_err_vss_linear <- ggplot(df_err_vss,
                           aes(x = Vss_IV,
                               y = err_rel,
                               color = flipflop)) +
  geom_hline(yintercept = 0, linetype = "dashed") +
  geom_point(position = position_jitter(width = 0.15),
             alpha = 0.8,
             size = 2) +
  facet_wrap(~ cohort, scales = "fixed") +
  scale_color_manual(values = c("black", "red"),
                     breaks = c(FALSE, TRUE),
                     labels = c("No", "Yes")) +
  theme_bw() +
  labs(
    title = "Relative error (Vz/F vs Vss)",
    subtitle = "Flip-flop classification (λ_EV ≈ Ka)",
    x = "Vss IV",
    y = "Relative error (%)",
    color = "Flip-flop"
  )

# -----------------------------
# Versión pseudo-log
# -----------------------------
g_err_vss_log <- g_err_vss_linear +
  scale_y_continuous(trans = "pseudo_log") +
  labs(subtitle = "Flip-flop classification (λ_EV ≈ Ka) – pseudo-log scale")


# -----------------------------
# PRINT (visualización en RStudio)
# -----------------------------
print(g_err_vss_linear)
print(g_err_vss_log)


# -----------------------------
# Guardar
# -----------------------------
ggsave("Fig_error_linear.png", g_err_vss_linear, width = 10, height = 6, dpi = 300)
ggsave("Fig_error_log.png", g_err_vss_log, width = 10, height = 6, dpi = 300)






# =========================================================
# 11. FIGURA CLÁSICA (Fig2)
# =========================================================


vss_wide <- parametros_pk %>%
  filter(grepl("^vss", PPTESTCD)) %>%
  pivot_wider(names_from = PPTESTCD, values_from = PPORRES,
              values_fn = list(PPORRES = \(x) x[1]))


datos_iv <- vol_wide %>%
  filter(admin_route == "intravascular") %>%
  select(ID, cohort, therapy, Ka_val, F_val,
         Vss_ref = all_of(Vss_PKNCA_IV_direct_col))



datos_ev <- vol_wide %>%
  filter(admin_route == "extravascular") %>%
  select(ID, cohort, therapy, Ka_val, F_val,
         VzF_est = all_of(Vz_over_F_PKNCA_standard_EV_direct_col))


datos_plot <- left_join(datos_ev, datos_iv,
                        by = c("ID","cohort","therapy","Ka_val","F_val")) %>%
  mutate(
    error_rel = 100 * (VzF_est - Vss_ref) / Vss_ref
  )



grafico <- ggplot(datos_plot,
                  aes(x = cohort, y = error_rel, color = therapy)) +
  geom_hline(yintercept = 0, linetype = "dashed") +
  geom_point(position = position_jitter(width = 0.2), alpha = 0.8) +
  theme_bw() +
  labs(
    title = "Relative error (Vz/F vs Vss)",
    y = "Relative error (%)"
  )


print(grafico)
ggsave("Fig2_VzF_vs_Vss_equivalente_R.png", grafico, width = 9, height = 7, dpi = 300)


names(df_compare)
# =========================================================
# 12. EXPORTACIÓN DE RESULTADOS
# =========================================================

write_xlsx(df_compare, "PKNCA_VssIV_VzF_resultados.xlsx")



# =========================================================
# ✅ VALIDACIÓN  SEPARANDO IV y EV)
# =========================================================

# =========================================================
# 1. SEPARAR DATASETS
# =========================================================

df_val_iv <- df_compare %>%
  filter(admin_route == "intravascular")

df_val_ev <- df_compare %>%
  filter(admin_route == "extravascular")


# =========================================================
# 2. VSS (IV)
# =========================================================

df_val_iv <- df_val_iv %>%
  mutate(
    vss_pk  = Vss_IV,
    vss_ref = Vss_PKNCA_IV_direct,
    
    err_abs_vss = abs(vss_pk - vss_ref),
    err_rel_vss = 100 * (vss_pk - vss_ref) / vss_ref
  )

# Comprobación rápida
cat("Resumen error Vss (IV):\n")
print(summary(df_val_iv$err_rel_vss))


# RMSE Vss
rmse_vss <- sqrt(mean((df_val_iv$vss_pk - df_val_iv$vss_ref)^2, na.rm = TRUE))


# =========================================================
# 3. VZ/F (EV)
# =========================================================

df_val_ev <- df_val_ev %>%
  mutate(
    vz_pk  = Vz_over_F,
    vz_ref = Vz_over_F_PKNCA_standard_EV_direct
  ) %>%
  filter(is.finite(vz_pk) & is.finite(vz_ref)) %>%
  mutate(
    err_abs_vz = abs(vz_pk - vz_ref),
    err_rel_vz = 100 * (vz_pk - vz_ref) / vz_ref
  )

# Comprobación rápida
cat("Resumen error Vz/F (EV):\n")
print(summary(df_val_ev$err_rel_vz))


# RMSE Vz/F
rmse_vz <- sqrt(mean((df_val_ev$vz_pk - df_val_ev$vz_ref)^2, na.rm = TRUE))


# =========================================================
# 4. RESUMEN GLOBAL
# =========================================================

summary_validation <- tibble(
  variable = c("Vss (IV)", "Vz/F (EV)"),
  RMSE = c(rmse_vss, rmse_vz),
  mean_error_abs = c(
    mean(df_val_iv$err_abs_vss, na.rm = TRUE),
    mean(df_val_ev$err_abs_vz, na.rm = TRUE)
  ),
  max_error_abs = c(
    max(df_val_iv$err_abs_vss, na.rm = TRUE),
    max(df_val_ev$err_abs_vz, na.rm = TRUE)
  )
)

print(summary_validation)


# =========================================================
# 5. CHECK FINAL (DEBE SER ~0)
# =========================================================

cat("\nCHECK FINAL:\n")

cat("Max error Vss:", max(abs(df_val_iv$vss_pk - df_val_iv$vss_ref), na.rm = TRUE), "\n")
cat("Max error Vz/F:", max(abs(df_val_ev$vz_pk - df_val_ev$vz_ref), na.rm = TRUE), "\n")


# =========================================================
# 6. EXPORTACIÓN
# =========================================================

write_xlsx(df_val_iv, "validacion_VSS_IV.xlsx")
write_xlsx(df_val_ev, "validacion_VzF_EV.xlsx")
write_xlsx(summary_validation, "summary_validacion_PK.xlsx")



# =========================================================
# DATASET EV
# =========================================================

df_ev <- vol_wide %>%
  filter(admin_route == "extravascular") %>%
  mutate(
    VzF = .data[[Vz_over_F_PKNCA_standard_EV_direct_col]]
  )

# -----------------------------
# Subset válido (solo donde hay dato)
# -----------------------------
df_ev_clean <- df_ev %>%
  filter(is.finite(VzF))

# -----------------------------
# Comprobación
# -----------------------------
summary(df_ev$VzF)
summary(df_ev_clean$VzF)

# -----------------------------
# Histograma EV
# -----------------------------
g_ev <- ggplot(df_ev_clean, aes(x = VzF)) +
  geom_histogram(bins = 30, fill = "grey70", color = "black") +
  theme_bw() +
  labs(
    title = "Distribution of Vz/F (EV, valid cases)",
    x = "Vz/F",
    y = "Frequency"
  )

print(g_ev)

ggsave("Hist_VzF_EV.png", g_ev, width = 6, height = 4, dpi = 300)



# =========================================================
# RESUMEN FINAL: MEDIANA + CV (%)
# =========================================================

# -----------------------------
# Función CV (%)
# -----------------------------
calc_cv <- function(x) {
  sd(x, na.rm = TRUE) / mean(x, na.rm = TRUE) * 100
}

# -----------------------------
# Vss (IV)
# -----------------------------
median_vss <- median(df_val_iv$err_rel_vss, na.rm = TRUE)
cv_vss     <- calc_cv(df_val_iv$err_rel_vss)

# -----------------------------
# Vz/F (EV)
# -----------------------------
median_vz <- median(df_val_ev$err_rel_vz, na.rm = TRUE)
cv_vz     <- calc_cv(df_val_ev$err_rel_vz)

# -----------------------------
# Tabla final tipo paper
# -----------------------------
summary_final <- tibble(
  variable = c("Vss (IV)", "Vz/F (EV)"),
  median_error_percent = c(median_vss, median_vz),
  CV_percent = c(cv_vss, cv_vz)
)

print(summary_final)



# =========================================================
# ✅ CHECK FINAL (DEBE SER ~0)
# =========================================================

cat("\n================ VALIDATION CHECK ================\n")

cat("Max error Vss:", 
    max(abs(df_val_iv$vss_pk - df_val_iv$vss_ref), na.rm = TRUE), "\n")

cat("Max error Vz/F:", 
    max(abs(df_val_ev$vz_pk - df_val_ev$vz_ref), na.rm = TRUE), "\n")



# -----------------------------
# Exportación
# -----------------------------
write_xlsx(summary_final, "summary_median_CV_PK.xlsx")

