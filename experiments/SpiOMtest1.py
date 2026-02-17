# %% Celda para autoreload
# Importante aplicar esto si estamos modificando módulos en desarrollo, para forzar a Python a actualizar
# Cargo extensión de IPython que permite recargar módulos cuando cambian en disco
%load_ext autoreload 
# Modo automático. Antes de ejecutar cada celda comprueba si los módulos han cambiado
%autoreload 2 

# %% Cabecera script Python 

from OMPython import OMCSessionZMQ
import os
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
import sys

# Unidades (estilo CybSim) con pint
from pkmetrics.ownSetting.units import ureg

# ----------------------------
# Root del proyecto (robusto)
# ----------------------------
from pkmetrics.config.paths.paths import PROJECT_ROOT
from pkmetrics.config.paths.paths import CYBSIM_DIR

# Carpeta de salida
output_dir = PROJECT_ROOT / "experiments" / "sim_output"
os.makedirs(output_dir, exist_ok=True)
print(f"Folder created: {output_dir}")

omc = OMCSessionZMQ()

# Cargar el paquete completo
archivo = (CYBSIM_DIR / 'package.mo').resolve().as_posix()
omc.sendExpression(f'loadFile("{archivo}")')

# Verificar que se cargó
print(omc.sendExpression("getClassNames()"))

# %%
# Cambiar directorio de trabajo de OpenModelica
output_dir_OM = (output_dir).resolve().as_posix()
omc.sendExpression(f'cd("{output_dir_OM}")')

# Simular un modelo dentro del paquete
omc.sendExpression("simulate(CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK)")

# Plot desde OM
omc.sendExpression("plot(central.c[lvchems.MD])")
# 
print("Current folder:",os.getcwd())
# %%

# Extraer datos de una variable
time = omc.sendExpression('val(time, 0:1:3600)')
c = omc.sendExpression('val(central.c[lvchems.MD], 0:1:3600)')


plt.plot(time, c)
plt.xlabel("Tiempo (s)")
plt.ylabel("c")
plt.title("Evolución de c")
plt.grid(True)
plt.show()

# %% 
# Ejecución de código externo sin import como módulo

# Ruta a archivo
archivo = (PROJECT_ROOT / "scripts" / "example.py").resolve()

# Equivalente a %run -i
exec(open(archivo).read())
print(floatExample)  # confirmo que almacena variables del script

# %%
# Ejecución de código externo sin import como módulo

# Ruta a archivo
archivo = (PROJECT_ROOT / "scripts" / "example.py").resolve()

# Para aislar variables, pero aquí hay que capturar la salida si se necesita
import subprocess
subprocess.run(["python",archivo]) # no tiene salida a terminal
result = subprocess.run(["python",archivo],
                        capture_output=True,
                        text=True)
print (result.stdout)
print(floatExample) # la variable la almacena cualquiera de las dos llamadas

# %%
# Ejecución de código externo sin import como módulo

# Ruta a archivo
archivo = (PROJECT_ROOT / "scripts" / "example.py").resolve()

# Devuelve las variables como diccionario
import runpy
globals_dict = runpy.run_path(archivo)
print(globals_dict["floatExample"])

# %% 
from pkmetrics.modules_py import clean_space, detect_frontend
# Limpiar datos

detect_frontend()
clean_space(full=False)

#%%
from pkmetrics.modules_py import clean_space, detect_frontend
# Limpiar datos más funciones / clases / módulos 

detect_frontend()
clean_space(full=True) 


