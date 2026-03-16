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
        # Activar la conversión automática entre Pandas y R
        pandas2ri.activate()
        
        # Importar librerías base
        self.base = importr('base')
        
        try:
            self.pknca = importr('PKNCA')
            logger.info("PKNCA importado correctamente en el entorno R.")
        except Exception as e:
            logger.error(f"Fallo al importar PKNCA en R. ¿Está instalado en el entorno de R? Detalle: {e}")
            raise ImportError(
                "No se encontró el paquete PKNCA en R. \n"
                "Para instalarlo, abre una consola de R y ejecuta: install.packages('PKNCA')"
            )
            
    def get_pknca(self):
        return self.pknca