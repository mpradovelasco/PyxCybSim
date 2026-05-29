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

path_excel <- "Vdis_LTIStraubeLymphFull_PKNCA_tables.xlsx"


# Concentraciones

conc_iv <- read_excel(path_excel, sheet = "conc_IV")

conc_ev <- read_excel(path_excel, sheet = "conc_EV")
  


tabla_final_conc <- bind_rows(conc_iv, conc_ev) %>%
  mutate(admin_route = case_when(
    admin_route == "intravascular"  ~ "IV",
    admin_route == "extravascular" ~ "EV",
    TRUE ~ admin_route
  )) %>%
  arrange(ID, TIME)




# Dosis

dose_iv <- read_excel(path_excel, sheet = "dose_IV")
dose_ev <- read_excel(path_excel, sheet = "dose_EV")


tabla_final_dose <- bind_rows(dose_iv, dose_ev) %>%
  mutate(admin_route = case_when(
    admin_route == "intravascular"  ~ "IV",
    admin_route == "extravascular" ~ "EV",
    TRUE ~ admin_route
  )) %>%
  distinct() %>%
  select(ID, cohort, therapy, Ka_val, admin_route, TIME, dose_mg) %>%
  arrange(ID, TIME)




inner_join(
  tabla_final_conc,
  tabla_final_dose,
  by = c("ID", "cohort", "admin_route", "therapy", "Ka_val")
) %>%
  nrow()






df_python <- read_excel("Vdis_LTIStraubeLymphFull_NCA_wide.xlsx")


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

variables_agrupacion <- "ID + cohort + admin_route + therapy + Ka_val"


# =========================================================
# 4. OBJETOS PKNCA
# =========================================================


tabla_final_conc <- tabla_final_conc %>%
  mutate(across(c(ID, cohort, therapy, admin_route), as.character))

tabla_final_dose <- tabla_final_dose %>%
  mutate(across(c(ID, cohort, therapy, admin_route), as.character))




formula_conc <- CONC ~ TIME | ID + cohort + admin_route + therapy + Ka_val
datos_conc   <- PKNCAconc(tabla_final_conc, formula_conc)


formula_dose <- dose_mg ~ TIME | ID + cohort + admin_route + therapy + Ka_val
datos_dose   <- PKNCAdose(tabla_final_dose, formula_dose)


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


# Duplicar para IV y EV
intervalos <- bind_rows(
  intervalos %>% mutate(admin_route = "IV"),
  intervalos %>% mutate(admin_route = "EV")
)


# Añadir automáticamente Vz

u <- pknca_units_table(concu="mg/L", doseu="mg", amountu="mg", timeu="day")

# Lista de códigos de parámetros que empiezan por "vz"
vz_codes <- u$PPTESTCD[grepl("^vz", u$PPTESTCD)]
print(vz_codes)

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


colnames(parametros_pk)


pk_iv %>%
  summarise(n = sum(!is.na(vz.obs)))


pk_wide <- parametros_pk %>%
  select(ID, cohort, admin_route, therapy, Ka_val,
         PPTESTCD, PPORRES) %>%
  pivot_wider(names_from = PPTESTCD, values_from = PPORRES)


pk_iv <- pk_wide %>% filter(admin_route == "IV")
pk_ev <- pk_wide %>% filter(admin_route == "EV")


#  Comparación Vz IV vs EV



compare_vz <- pk_iv %>%
  left_join(pk_ev,
            by = c("ID", "cohort", "therapy", "Ka_val"),
            suffix = c("_IV", "_EV")
  ) %>%
  filter(!is.na(vz.obs_IV), !is.na(vz.obs_EV), vz.obs_IV > 0) %>%
  mutate(
    error_vz = 100 * (vz.obs_EV - vz.obs_IV) / vz.obs_IV,
    ratio_lambda = lambda.z_EV / lambda.z_IV
  )


pk_iv %>%
  summarise(n = sum(!is.na(vz.obs)))


summary(compare_vz$error_vz)



compare_vz <- compare_vz %>%
  mutate(
    flipflop = abs(ratio_lambda - 1) > 0.2
  )


compare_vz %>%
  group_by(cohort, flipflop) %>%
  summarise(
    median_error = median(error_vz, na.rm = TRUE),
    cv = 100 * sd(error_vz, na.rm = TRUE) / abs(mean(error_vz, na.rm = TRUE)),
    n = n()
  )



library(ggplot2)


# ---------------------------------
# Clasificación flip-flop (etiquetas claras)
# ---------------------------------
compare_vz <- compare_vz %>%
  mutate(
    flipflop = abs(ratio_lambda - 1) > 0.2,
    flipflop = factor(flipflop, labels = c("NFF", "FF"))
  )



# ---------------------------------
# Figura 1: Vz IV vs Vz EV
# ---------------------------------

p1 <- ggplot(compare_vz, aes(x = vz.obs_IV, y = vz.obs_EV)) +
  geom_point(alpha = 0.6) +
  geom_abline(slope = 1, intercept = 0, color = "red", linetype = "dashed") +
  geom_abline(slope = 1.15, intercept = 0, linetype = "dotted") +
  geom_abline(slope = 0.85, intercept = 0, linetype = "dotted") +
  labs(
    x = expression(V[z]^"IV"),
    y = expression(V[z]^"EV / F"),
    title = "Vz IV vs Vz/F EV"
  ) +
  theme_bw(base_size = 12)



# ---------------------------------
# Figura 2: Vz con flip-flop
# ---------------------------------


p2 <- ggplot(compare_vz, aes(x = vz.obs_IV, y = vz.obs_EV, color = flipflop)) +
  geom_point(alpha = 0.6) +
  scale_color_manual(values = c("black", "red")) +
  geom_abline(slope = 1, intercept = 0) +
  geom_abline(slope = 1.15, intercept = 0, linetype = "dotted") +
  geom_abline(slope = 0.85, intercept = 0, linetype = "dotted") +
  labs(
    x = expression(V[z]^"IV"),
    y = expression(V[z]^"EV / F"),
    color = "Regime",
    title = "Vz IV vs Vz/F EV (NFF vs FF)"
  ) +
  theme_bw(base_size = 12)


# ---------------------------------
# Figura 3: Error vs ratio lambda
# ---------------------------------

p3 <- ggplot(compare_vz, aes(x = ratio_lambda, y = error_vz)) +
  geom_point(alpha = 0.6) +
  geom_hline(yintercept = 0, linetype = "dashed") +
  labs(
    x = expression(lambda[z]^"EV" / lambda[z]^"IV"),
    y = "Error relativo (%)",
    title = "Error de Vz vs ratio λ"
  ) +
  theme_bw(base_size = 12)

# ---------------------------------
# Figura 4: Boxplot por cohorte
# ---------------------------------
p4 <- ggplot(compare_vz, aes(x = cohort, y = error_vz)) +
  geom_boxplot() +
  labs(
    x = "Cohort",
    y = "Error (%)",
    title = "Error de Vz por cohorte"
  ) +
  theme_bw(base_size = 12)

# ---------------------------------
# Figura 5: Histograma
# ---------------------------------
p5 <- ggplot(compare_vz, aes(x = error_vz)) +
  geom_histogram(bins = 50) +
  labs(
    x = "Error (%)",
    y = "Frecuencia",
    title = "Distribución del error de Vz"
  ) +
  theme_bw(base_size = 12)

# ---------------------------------
# Figura 6: Zoom NFF
# ---------------------------------
p6 <- ggplot(compare_vz %>% filter(error_vz < 20),
             aes(x = vz.obs_IV, y = vz.obs_EV)) +
  geom_point(alpha = 0.6) +
  geom_abline(slope = 1, intercept = 0, color = "red") +
  geom_abline(slope = 1.15, intercept = 0, linetype = "dotted") +
  geom_abline(slope = 0.85, intercept = 0, linetype = "dotted") +
  labs(
    x = expression(V[z]^"IV"),
    y = expression(V[z]^"EV / F"),
    title = "Zoom no flip‑flop"
  ) +
  theme_bw(base_size = 12)

# ---------------------------------
# Exportar TODAS automáticamente
# ---------------------------------
dir.create("figures", showWarnings = FALSE)

plots <- list(
  Fig1_Vz = p1,
  Fig2_Flipflop = p2,
  Fig3_Error_lambda = p3,
  Fig4_Boxplot = p4,
  Fig5_Hist = p5,
  Fig6_Zoom = p6
)

for (name in names(plots)) {
  ggsave(
    filename = paste0("figures/", name, ".png"),
    plot = plots[[name]],
    width = 6,
    height = 5,
    dpi = 300,
    bg = "white"
  )
}




#-------------------------
# CÁLCULO DE MEDIANA Y CV
#-------------------------

#-------------------------
# Para error_vz
#-------------------------

compare_vz %>%
  summarise(
    mediana = median(error_vz, na.rm = TRUE),
    media   = mean(error_vz, na.rm = TRUE),
    sd      = sd(error_vz, na.rm = TRUE),
    
    
    cv = 100 * sd(error_vz, na.rm = TRUE) /
      abs(median(error_vz, na.rm = TRUE))
    
  )

# SEPARAR flip‑flop vs no flip‑flop


compare_vz %>%
  group_by(flipflop) %>%
  summarise(
    mediana = median(error_vz, na.rm = TRUE),
    media   = mean(error_vz, na.rm = TRUE),
    sd      = sd(error_vz, na.rm = TRUE),
    cv      = 100 * sd / abs(media),
    n       = n()
  )

# POR COHORTE


compare_vz %>%
  group_by(cohort, flipflop) %>%
  summarise(
    mediana = median(error_vz, na.rm = TRUE),
    media   = mean(error_vz, na.rm = TRUE),
    sd      = sd(error_vz, na.rm = TRUE),
    cv      = 100 * sd / abs(media),
    n       = n(),
    .groups = "drop"
  )



tabla_resumen <- compare_vz %>%
  group_by(cohort, flipflop) %>%
  summarise(
    mediana = round(median(error_vz, na.rm = TRUE), 2),
    cv      = round(100 * sd(error_vz, na.rm = TRUE) / 
                      abs(mean(error_vz, na.rm = TRUE)), 2),
    n       = n(),
    .groups = "drop"
  )



tabla_resumen <- tabla_resumen %>%
  mutate(
    flipflop = factor(flipflop,
                      labels = c("NFF", "FF"))
  )



#-------------------------
# Para error_vss
#-------------------------

compare_vss <- pk_iv %>%
  left_join(pk_ev,
            by = c("ID", "cohort", "therapy", "Ka_val"),
            suffix = c("_IV", "_EV")
  ) %>%
  filter(!is.na(vss.obs_IV), !is.na(vss.obs_EV)) %>%
  mutate(
    error_vss = 100 * (vss.obs_EV - vss.obs_IV) / vss.obs_IV
  )





compare_vss %>%
  summarise(
    mediana = median(error_vss, na.rm = TRUE),
    media   = mean(error_vss, na.rm = TRUE),
    sd      = sd(error_vss, na.rm = TRUE),
    cv = 100 * sd(error_vss, na.rm = TRUE) /
      abs(median(error_vss, na.rm = TRUE))
    
  )


# SEPARAR flip‑flop vs no flip‑flop

compare_vss <- compare_vss %>% select(-any_of("flipflop"))

compare_vss <- compare_vss %>%
  left_join(
    compare_vz %>% select(ID, cohort, therapy, Ka_val, flipflop),
    by = c("ID", "cohort", "therapy", "Ka_val")
  )

# Estadística FF vs NFF


compare_vss %>%
  group_by(flipflop) %>%
  summarise(
    mediana = median(error_vss, na.rm = TRUE),
    media   = mean(error_vss, na.rm = TRUE),
    sd      = sd(error_vss, na.rm = TRUE),
    cv      = 100 * sd / abs(media),
    n       = n(),
    .groups = "drop"
  )

# POR COHORTE


compare_vss %>%
  group_by(cohort, flipflop) %>%
  summarise(
    mediana = median(error_vss, na.rm = TRUE),
    media   = mean(error_vss, na.rm = TRUE),
    sd      = sd(error_vss, na.rm = TRUE),
    cv      = 100 * sd / abs(media),
    n       = n(),
    .groups = "drop"
  )


tabla_vss <- compare_vss %>%
  group_by(cohort, flipflop) %>%
  summarise(
    mediana = round(median(error_vss, na.rm = TRUE), 2),
    cv      = round(100 * sd(error_vss, na.rm = TRUE) /
                      abs(mean(error_vss, na.rm = TRUE)), 2),
    n       = n(),
    .groups = "drop"
  )





tabla_vss <- tabla_vss %>%
  mutate(
    flipflop = factor(flipflop,
                      labels = c("NFF", "FF"))
  )


table(tabla_resumen$flipflop)


writexl::write_xlsx(
  list(
    Tabla_Vz = tabla_resumen,
    Tabla_Vss = tabla_vss,
    Datos_completos_Vz = compare_vz,
    Datos_completos_Vss = compare_vss
  ),
  "Resultados_PK_final.xlsx"
)

str(tabla_resumen$flipflop)

