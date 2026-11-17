# L7 · Revisión manual de los candidatos Windows

La realiza el autor sobre los binarios identificados en
`dist/candidates/<candidato>/release-candidate.json`. Anota el nombre
del candidato, revisión Git, SHA-256 del ZIP D1 y del instalador D2, versión
de Windows, fecha, escalas de pantalla y ruta de proveedor ensayada. Marca
cada fila como **PASS**, **FAIL** o **PENDIENTE** y enlaza las capturas o notas.
Conserva datos sintéticos y oculta credenciales de toda evidencia.

El candidato actual de L7-LC es **RC10**, fuente
`94e45e41561369ee4836343aab05bb0ba0316c0f`. Su revisión manual por el autor
sigue **PENDIENTE**. Las pruebas automáticas no completan esta lista.

| Archivo | SHA-256 esperado |
| --- | --- |
| `PyxCybSim-1.2.0-l7-rc10-portable-win64.zip` | `bbfc5dcce0bd66e021ba5fef1166368ad5d500fe47c22e79245be839a492d4dd` |
| `PyxCybSim-1.2.0-l7-rc10-installer-win64.exe` | `10e642683b89cb8e6f0ae0651879f81d9bdc1f409cf3c9081fa2f2830641ecea` |
| `PyxCybSim-1.2.0-l7-rc10-source-compliance-v4.zip` | `0ea6c8e4e2a530ae581645c870d2bc7a2cb0cc760688e2068078f92eba14a470` |

Consulta la [calificación RC10](l7_lc_rc10_qualification.md).
RC9 conserva su [calificación histórica](l7_r4_release_qualification.md#rc9-construido-y-regresión-completa-final);
no se infiere que el autor realizara su checklist anterior.
RC8 conserva su [identificación histórica](l7_windows_release_qualification.md#identidad-y-fuente).
Arranca Workbench con una cuenta estándar. Prueba el renderizado desde
Assistant en cada producto y, si una fórmula no puede renderizarse,
comprueba que el TeX original y el diagnóstico permanecen disponibles.
Anota el resultado observado junto a las huellas.

Comprueba las huellas con `Get-FileHash -Algorithm SHA256`. Usa un invitado,
una VM o una cuenta de prueba para instalar, actualizar y desinstalar.
Usa un proyecto desechable fuera de la instalación. Elige material de
dominio público o sintético. El primer ensayo puede hacerse con una ruta
local ya calificada. Si se ensaya un servicio cloud, deja constancia de la
autorización, el destino, el modelo y los datos que se permite enviar.

| Caso | Acción y evidencia esperada | D1 | D2 |
|---|---|---|---|
| Inicio y cierre | Arranca D1 desde la carpeta extraída y D2 desde Inicio. Para D2, repite con el lanzador desde otro directorio. Cierra la ventana principal y comprueba que el proceso sale. | PENDIENTE | PENDIENTE |
| Avisos y licencias | Comprueba LICENSE y THIRD_PARTY_NOTICES.md en la raíz. En About abre «Licencias y avisos de terceros» y revisa el texto, sólo lectura y sin red, también en Light/Dark y ventana estrecha. En D2 comprueba la página de avisos antes de instalar y conserva el SOURCE compañero. | PENDIENTE | PENDIENTE |
| Cancelación del instalador | Antes de instalar, desde la página de avisos pulsa Cancel/cerrar, revisa y confirma el diálogo de salida normal. Comprueba que el instalador sale y no se ha instalado el producto. Este caso quedó sin confirmar en la sonda automatizada; no lo sustituye el uninstall. Si falla, registra el mensaje y no aceptes el candidato hasta revisarlo. | — | PENDIENTE |
| Ventana y navegación | Abre Assistant con la barra y con `Ctrl+Alt+A`. Usa Light/Dark a 100 % y 125 %, acopla/separa el panel, reduce/restaura el ancho y desplázate con el teclado. Conserva una captura por configuración problemática. | PENDIENTE | PENDIENTE |
| Ayuda y configuración | Abre **Help → Workbench Help → Assistant → Usar el Assistant**. Sigue un enlace de tema y localiza el ejemplo de Python/IPython. Abre **Manage LLM profiles**, comprueba el modelo, las rutas de generación/embedding y los requisitos del perfil. Selecciona una persona y comprueba su identidad en la revisión. | PENDIENTE | PENDIENTE |
| Pregunta y fuentes | Abre el proyecto sintético, elige explícitamente una fuente y prepara **Context Preview** y **Exact Preview**. Comprueba el texto admitido, el destino y los elementos omitidos. Envía solo cuando corresponda y revisa ruta, referencias, modelo y coste conocido o desconocido. Repite desde Python y desde la extensión IPython entregada. | PENDIENTE | PENDIENTE |
| Resultados y PDF | En Monitor añade un resultado preparado, comprueba identidad y unidades con procedencia incompleta, y revisa exactamente qué se incluye. En Investigación abre el PDF público, revisa las páginas elegidas y añade solo las seleccionadas a la pregunta. | PENDIENTE | PENDIENTE |
| Privacidad y control | Con un perfil remoto preparado y datos públicos o sintéticos, pulsa **Do not send** y verifica que el borrador sigue disponible. Cancela una operación local intencional y comprueba que se restablecen los controles y que no aparece una respuesta tardía. Abre History y revisa su estado y la eliminación explícita por ámbito. | PENDIENTE | PENDIENTE |
| Flujos revisables | En Standard examina un candidato para `.modelspec` o `.experimentspec`. En Advanced abre una propuesta sobre un archivo propio. Revisa diferencias y diagnósticos estáticos. Comprueba que el archivo generado remite a su fuente declarativa y que la revisión conserva el archivo original. | PENDIENTE | PENDIENTE |
| Matemáticas y diagnóstico | Revisa una fórmula que incluya una fracción o matriz, otra sin soporte y el mensaje cuando no está disponible el proveedor opcional. Confirma que el fallback conserva el texto de entrada. | PENDIENTE | PENDIENTE |
| Estado en D2 | En el invitado, crea un proyecto y estado sintéticos, conserva una copia de referencia y verifica los resultados de actualización y desinstalación. El fixture 1.1.99 prueba la actualización compatible. El instalador rechaza un registro heredado de propiedad anterior a L7 y da instrucciones para preservar archivos ajenos. | — | PENDIENTE |

Para **RC9 → RC10**, los paths del payload se conservan y se ha calificado
el upgrade compatible directo. En el invitado desechable, conserva hashes
de un estado/proyecto sintético antes de actualizar y compara después de
actualizar y desinstalar RC10. No uses la instalación normal del autor.

Históricamente, en la transición real **RC8 → RC9**, Qt adicional y Mesa se retiraron del
payload. Si el upgrade directo se rechaza por los archivos anteriores,
conserva una copia de referencia del estado y proyecto, desinstala RC8 con
su desinstalador e instala RC9 en el entorno desechable. Comprueba después
los hashes del estado y proyecto, el inicio y la desinstalación final. No
elimines manualmente archivos ajenos. El fixture 1.1.99 contiene el payload
RC9 y sólo prueba upgrade compatible; no sustituye esta transición histórica.

Como evidencia histórica, en la transición RC6 → RC8 el inventario anterior incluye
archivos UCRT que se retiraron de la entrega. El instalador conserva su
regla de propiedad y rechaza sustituir una lista que dejaría archivos
anteriores. En el entorno desechable, conserva una copia del estado,
desinstala RC6 con su desinstalador registrado e instala RC8. Verifica
que el proyecto y el estado externos conservan sus bytes. Los añadidos
opcionales del usuario que no pertenecen al inventario se conservan y
requieren revisión antes de su retirada manual.

El acta separa el resultado de esta revisión manual, las pruebas automáticas
y la decisión del autor. La revisión queda pendiente hasta que el autor
entregue su resultado para las huellas anotadas. La aprobación explícita de
`LLM CODE-READINESS — AUTHOR APPROVED` y la autorización de publicación son
decisiones posteriores e independientes.

Consulta la [preparación y calificación de candidatos](../operations/release_candidate_windows.md),
la [evidencia de L7](l7_windows_release_qualification.md) y las
[puertas exactas de code-readiness](../pyxcybsim_llm_v1_roadmap.md#11-validation-strategy-and-exact-llm-code-readiness-gate).
