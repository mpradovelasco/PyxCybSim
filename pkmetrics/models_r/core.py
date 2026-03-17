import logging
import warnings

# Silenciar el aviso ABI en Windows e importar todo lo necesario de rpy2
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    try:
        import rpy2.robjects as ro
        from rpy2.robjects import pandas2ri
        from rpy2.robjects.packages import importr
        import rpy2.robjects.packages as rpackages
        from rpy2.robjects.vectors import StrVector
    except ImportError:
        raise ImportError("El paquete 'rpy2' no está instalado. Ejecuta: pip install rpy2")

logger = logging.getLogger(__name__)

class REngine:
    """
    Clase Singleton para manejar la inicialización del entorno R y 
    la carga (o instalación automática) del paquete PKNCA de forma segura.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            temp_instance = super(REngine, cls).__new__(cls)
            try:
                temp_instance._initialize()
                cls._instance = temp_instance
            except Exception as e:
                # Si falla o el usuario cancela, no guardamos la instancia
                raise e
                
        return cls._instance

    def _initialize(self):
        # Importar librerías base de R
        self.base = importr('base')
        self.utils = importr('utils')
        
        try:
            # 1. Intentar cargar PKNCA directamente
            self.pknca = importr('PKNCA')
            logger.info("PKNCA importado correctamente en el entorno R.")
            
        except Exception as e:
            logger.warning("PKNCA no encontrado. Iniciando asistente de instalación interactivo.")
            
            # 2. Preguntar al usuario mediante un prompt interactivo
            mensaje = (
                "\nEl paquete 'PKNCA' de R no está instalado en este entorno virtual.\n"
                "¿Deseas descargarlo e instalarlo automáticamente ahora? (s/n): "
            )
            respuesta = input(mensaje).strip().lower()
            
            if respuesta in ['s', 'si', 'y', 'yes']:
                print("\nIniciando instalación de PKNCA y sus dependencias.")
                print("Esto puede tardar un par de minutos, por favor espera...")
                
                # Configurar mirror (CRAN) de forma no interactiva
                self.utils.chooseCRANmirror(ind=1)
                
                packnames = ('PKNCA',)
                names_to_install = [x for x in packnames if not rpackages.isinstalled(x)]
                
                if len(names_to_install) > 0:
                    self.utils.install_packages(StrVector(names_to_install), repos='https://cloud.r-project.org/')
                    print("¡Instalación de paquetes de R completada!\n")
                
                # 3. Reintentar cargar el paquete tras la instalación
                try:
                    self.pknca = importr('PKNCA')
                    logger.info("PKNCA importado correctamente tras la instalación automática.")
                except Exception as post_e:
                    self._imprimir_diagnostico()
                    raise ImportError(
                        "No se pudo cargar PKNCA ni siquiera tras intentar instalarlo. "
                        "Revisa las rutas del diagnóstico arriba."
                    )
            else:
                self._imprimir_diagnostico()
                raise ImportError("Instalación cancelada por el usuario. No se puede continuar sin PKNCA.")

    def _imprimir_diagnostico(self):
        """Función auxiliar para imprimir las rutas donde R está buscando librerías."""
        current_lib_paths = ro.r('.libPaths()')
        print("\n--- DIAGNÓSTICO DE RUTAS DE R ---")
        print("Python está buscando paquetes de R en estas carpetas:")
        for path in current_lib_paths:
            print(f"- {path}")
        print("---------------------------------\n")

    def get_pknca(self):
        return self.pknca