# L7-R2 · Decisión técnica inicial

| Punto | Decisión y verificación |
|---|---|
| A · Proceso existente | RC4 abre CPython con `-I -B` y el token de Workbench. El Job se instala dentro de Python. Conservar el protocolo JSON/PNG, el plazo, la cancelación, el TeX literal y las verificaciones SVG, MathJax y V8. |
| B · Prototipo R1 | Los ensayos v2–v4 verificaron el SID de AppContainer, el Job antes de reanudar CPython, negativas Win32 y renderizado en una copia. LPAC falló en la inicialización. Los timeouts de red de R1 solo prueban alcance diferencial. |
| C · Frontera mínima | AppContainer sin capacidades y SID efímero por lanzamiento. El padre solo hereda tres handles explícitos, crea el proceso suspendido en un Job propio y comprueba token y Job antes de reanudar. La copia privada de recursos explícitos tiene DACL protegida y acceso de lectura/ejecución para el SID. El área escribible del contenedor queda fuera de importaciones. Un error de preparación entrega TeX literal. Distinguir las ACL de Windows para todos los AppContainers de los permisos específicos del renderer. Para evidencia de red se exige control positivo y atribución al filtro de Windows. |
| D · Binarios | Qt Quick y Qt Network requieren revisar avisos y correcciones por ruta. Probar la actualización del par Qt/PySide6/Shiboken y PDF sin cambiar el cierre científico. CPython 3.12.16 tiene fuente oficial y retiene la ABI 3.12. El host dispone de MSVC/SDK para evaluar el empaquetado embebible oficial. V8/ICU y PDFium requieren verificar procedencia nativa con las huellas de las ruedas. |
| E · Fuentes y avisos | Preparar archivos de fuente versionados, recetas, parches y textos correspondientes, conservar las sustituciones Qt discretas y cotejar los DLL Microsoft por origen y huella. |
| F · Interpretación | Verificar los términos que cubren al distribuidor para cada origen de UCRT/VC y el mecanismo de entrega de fuente LGPL. Conservar `LEGAL REVIEW REQUIRED` si las condiciones del titular o de la redistribución concreta siguen abiertas. |
| G · Reuso | RC4 permanece inmutable. La evidencia científica, UX y de proveedores conserva su alcance si se cotejan las identidades relevantes. La equivalencia y la matriz de producto deben repetirse para las nuevas huellas. |
| H · Reconstrucción | El lanzador y las actualizaciones cambian el producto. Construir un candidato nuevo solo después de acotar y probar los cambios, por la ruta D1 verificado → D2. |

Véanse [prototipo R1](l7_r1_renderer_containment.md), [auditoría R1](l7_r1_native_redistribution.md),
[AppContainer de Windows](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer)
y [atributos de proceso](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute).

## Integración del proceso matemático

`assistant_rendering.typeset()` mantiene el presupuesto de 15 s, el
límite de 64 expresiones y la validación de la respuesta antes de mostrar
PNG. En Windows delega el arranque a `assistant_math_windows.py`.
Cada lote crea un SID efímero sin capacidades y un directorio nuevo
en LocalAppData sobre un volumen local fijo con ACL persistente.
El directorio se crea con una DACL protegida. Solo el usuario del
broker y SYSTEM tienen control completo. El SID dedicado recibe
lectura y ejecución. Antes de iniciar el proceso se comprueban la
DACL, los permisos descendientes y la ausencia de reparse points y
hardlinks en la copia. Los recursos originales se abren en lectura
sin compartir escritura o borrado durante su copia.

`assistant_math_runtime.py` prepara el cierre explícito de Python,
MathJax/STIX Two, MiniRacer/ICU y QtCore/QtGui/QtSvg/Shiboken. D1 y D2
copian el ZIP estándar del intérprete entregado. Desarrollo prepara el
ZIP a partir de la biblioteca estándar del intérprete activo. El
`._pth` privado excluye los hooks de `site` y cualquier ruta de proyecto,
instalación global o directorio de trabajo alternativo. Las rutas de
biblioteca del worker carecen de espacios escribibles por el SID
restringido. Las DLL sustituibles se copian de la instalación actual
al siguiente arranque, con el mismo control de permisos.

El broker restringe stdin/stdout/stderr a tres handles explícitos y
usa el Job asignado durante `CreateProcessW` con un máximo de un proceso,
512 MiB y `KILL_ON_JOB_CLOSE`. El hijo arranca suspendido. El padre
comprueba SID, AppContainer, cero capacidades, integridad baja, ausencia
de elevación y el Job efectivo antes de reanudarlo. Un arranque
rechazado no llega a ejecutar código del hijo. Un plazo vencido,
cancelación o error produce TeX literal con el diagnóstico correspondiente.
El broker recoge el proceso y retira el directorio y el perfil
efímeros en las salidas controladas. Una terminación abrupta del
broker cierra el Job por el sistema. La limpieza de entradas
temporales ante pérdida abrupta del host queda fuera de la garantía
de salida controlada.

La frontera protege los datos de proyecto y perfil con ACL normales
de usuario. Los recursos que Windows u otras aplicaciones concedan
explícitamente a `ALL_APPLICATION_PACKAGES` siguen accesibles según
sus ACL. El modelo supone un broker y una instalación legítimos. Un
proceso ya ejecutado con los permisos del usuario del broker puede
modificar esa instalación. Véase
[aislamiento de AppContainer](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation).
