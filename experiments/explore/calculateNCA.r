library(PKNCA)
library(dplyr)
library(tidyr)
library(writexl)

# Asegurar que el directorio de trabajo coincida con el de los ficheros csv
# 1. Cargar los datos
df_conc <- read.csv("straube_pknca_conc.csv", stringsAsFactors = FALSE)
df_dose <- read.csv("straube_pknca_dose.csv", stringsAsFactors = FALSE)

# (Opcional) Tratamiento de datos sucios: 
# Convertir BLOQ reportados como "<0.5" a NA para que PKNCA aplique reglas LOQ
df_conc$CONC <- as.numeric(gsub("<.*", NA, df_conc$CONC))

# 2. DEFINICIÓN DE UNIDADES 
# PKNCA inferirá que CL estará en L/h y Vd en L.
mis_unidades <- pknca_units_table(
  concu = "mg/L", 
  doseu = "mg", 
  timeu = "h"
)

# 3. Construir los objetos base de PKNCA
# Usamos las tres columnas de agrupación: cohort, therapy e ID
obj_conc <- PKNCAconc(
  data    = df_conc, 
  formula = CONC ~ TIME | cohort + therapy + ID
)

# Para las infusiones, usamos el parámetro 'duration' apuntando a tu columna 'DUR'.
# (Alternativamente, podrías usar rate = "RATE"). Asumimos "intravascular" por la infusión.
obj_dose <- PKNCAdose(
  data     = df_dose, 
  formula  = DOSE ~ TIME | cohort + therapy + ID,
  route    = "intravascular",
  duration = "DUR" # PKNCA mapeará esta columna para hallar T_inf
)

# 4. Definir intervalos. Tus datos tienen dosis en t=0 y t=120h. 
# Podemos pedirle a PKNCA que calcule métricas globales o por periodos.
# Aquí configuramos que lo averigüe automáticamente o definimos 0 a Infinito.
tabla_intervalos <- data.frame(
  start      = 0, 
  end        = Inf, 
  auclast    = TRUE,  # AUC hasta la última medición válida
  cmax       = TRUE,  # Cmax observado (ajustado a T_inf si corresponde)
  tmax       = TRUE,  # Tiempo donde ocurre Cmax
  aucinf.obs = TRUE,  # AUC extrapolado a infinito
  half.life  = TRUE,  # Vida media terminal de eliminación
  cl.obs     = TRUE,  # Aclaramiento
  vss.obs    = TRUE,  # Volumen de distribución en estado estacionario
  vz.obs     = TRUE   # Volumen de distribución terminal
)

# 5. Ensamblaje y Cálculo
obj_pknca_data <- PKNCAdata(
  data.conc = obj_conc, 
  data.dose = obj_dose, 
  intervals = tabla_intervalos,
  units     = mis_unidades
)

# 6. EJECUCIÓN DEL MOTOR MATEMÁTICO
resultados_nca <- pk.nca(obj_pknca_data)

# Mostrar resumen en la consola
print(summary(resultados_nca))

# 7. EXTRACCIÓN Y EXPORTACIÓN DE RESULTADOS
df_resultados_finales <- as.data.frame(resultados_nca)

# El output nativo de PKNCA es formato largo (Long): cada fila una observación.
# Pivotamos a formato ancho (Wide) para que cada paciente sea una fila y las 
# métricas (AUC, CL, Vz...) sean columnas, ideal para análisis posterior.
df_formato_ancho <- df_resultados_finales %>%
  select(cohort, therapy, ID, start, end, PPTESTCD, PPORRES) %>%
  pivot_wider(names_from = PPTESTCD, values_from = PPORRES)

# Exportar a CSV
#write.csv(df_formato_ancho, "Resultados_NCA_Straube.csv", row.names = FALSE)
write_xlsx(df_formato_ancho, "Resultados_NCA_Straube.xlsx")