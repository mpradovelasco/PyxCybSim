library(PKNCA)
library(dplyr)

# Asegurar que el directorio de trabajo coincida con el de los ficheros csv
# 1. Cargar los datos
d_conc <- read.csv("straubeTMDD/straube_pknca_conc.csv", stringsAsFactors = FALSE)
d_dose <- read.csv("straubeTMDD/straube_pknca_dose.csv", stringsAsFactors = FALSE)

# 2. Opcional pero recomendado: Tabla de unidades
mis_unidades <- pknca_units_table(
  concen_unit = "mg/L", # Asumiendo las unidades que vi en tu código de Python
  dose_unit   = "mg", 
  time_unit   = "h"
)

# 3. Construir los objetos base de PKNCA
# Usamos las tres columnas de agrupación: cohort, therapy e ID
obj_conc <- PKNCAconc(
  d_conc, 
  CONC ~ TIME | cohort + therapy + ID
)

# Para las infusiones, usamos el parámetro 'duration' apuntando a tu columna 'DUR'.
# (Alternativamente, podrías usar rate = "RATE"). Asumimos "intravascular" por la infusión.
obj_dose <- PKNCAdose(
  d_dose, 
  DOSE ~ TIME | cohort + therapy + ID,
  route    = "intravascular",
  duration = "DUR" 
)

# 4. Definir intervalos. Tus datos tienen dosis en t=0 y t=120h. 
# Podemos pedirle a PKNCA que calcule métricas globales o por periodos.
# Aquí configuramos que lo averigüe automáticamente o definimos 0 a Infinito.
tabla_intervalos <- data.frame(
  start       = 0, 
  end         = Inf, 
  auclast     = TRUE,
  aucinf.obs  = TRUE, 
  cl.obs      = TRUE,
  vss.obs     = TRUE,
  half.life   = TRUE
)

# 5. Ensamblaje y Cálculo
obj_pknca_data <- PKNCAdata(
  data.conc = obj_conc, 
  data.dose = obj_dose, 
  intervals = tabla_intervalos,
  units     = mis_unidades
)

# Ejecutar el motor matemático
resultados_nca <- pk.nca(obj_pknca_data)

# Ver resumen
print(summary(resultados_nca))

# Transformar a dataframe final
df_final <- as.data.frame(resultados_nca)