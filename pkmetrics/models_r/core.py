import logging

try:
    import rpy2.robjects as ro
    from rpy2.robjects import pandas2ri
    from rpy2.robjects.packages import importr
except ImportError:
    raise ImportError("El paquete 'rpy2' no está instalado.")

logger = logging.getLogger(__name__)

class REngine:
    """
    Clase Singleton para manejar la inicialización del entorno R y 
    la carga del paquete PKNCA de forma segura en memoria.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(REngine, cls).__new__(cls)
            cls._instance._initialize()
        return cls._instance

    def _initialize(self):
        # Importar librerías base de R sin activar el conversor globalmente
        self.base = importr('base')
        current_lib_paths = self.base.libPaths()
        try:
            self.pknca = importr('PKNCA')
            logger.info("PKNCA importado correctamente en el entorno R.")
        except Exception as e:
            logger.error(f"Fallo al importar PKNCA en R. Detalle: {e}")
            # Diagnóstico automático para que veas dónde está buscando Python
            print("\n--- DIAGNÓSTICO DE RUTAS DE R ---")
            print("Python está buscando paquetes de R en estas carpetas:")
            for path in current_lib_paths:
                print(f"- {path}")
            print("---------------------------------\n")
            raise ImportError(
                "No se encontró el paquete PKNCA en R. \n"
                "Revisa el diagnóstico de rutas arriba. Si instalaste PKNCA en otra carpeta, "
                "necesitas asegurarte de que esa carpeta esté en las rutas (libPaths) de R."
            )
            
    def get_pknca(self):
        return self.pknca