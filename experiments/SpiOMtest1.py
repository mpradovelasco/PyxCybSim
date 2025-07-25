from OMPython import OMCSessionZMQ
import os
import matplotlib.pyplot as plt


omc = OMCSessionZMQ()

# Ruta al directorio raíz del paquete
ruta_paquete = r"C:/DESARROLLOYDATOS/Areas/ProyectosNoFinanciados/CybSim/lib/CybSim"

# Cargar el paquete completo
archivo = os.path.join(ruta_paquete,'package.mo')
omc.sendExpression(f'loadFile("{archivo}")')

# Verificar que se cargó
print(omc.sendExpression("getClassNames()"))

# Simular un modelo dentro del paquete
omc.sendExpression("simulate(CybSim.UseCases.Papers.PBPK.PKmetricsOne.biCmpPK)")

# Plot desde OM
omc.sendExpression("plot(central.c[lvchems.MD])")


# Extraer datos de una variable
time = omc.sendExpression('val(time, 0:1:3600)')
c = omc.sendExpression('val(central.c[lvchems.MD], 0:1:3600)')


plt.plot(time, c)
plt.xlabel("Tiempo (s)")
plt.ylabel("c")
plt.title("Evolución de c")
plt.grid(True)
plt.show()

