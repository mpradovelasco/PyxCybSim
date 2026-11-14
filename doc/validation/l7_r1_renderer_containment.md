# L7-R1 · Contención del renderer matemático en Windows

## Autoridad y modelo de amenaza

Producto RC4, revisión `d7b78e6cf1980a2235e6d37d7c65837faf4bf4d6`.
El SHA-256 de `assistant_rendering.py` en el árbol portable y en la
rama al inicio de R1 es
`3b59f5c7bfffbc03091bcf94d2f67e96ee70f4be8b1ab3ef69a6b7ffb035268f`.
La [calificación de UX2-M-R](assistant_ux2_m_r_mathjax_integration.md)
describe el corpus, la geometría segura y la presentación.

| Capa | Implementación entregada y alcance |
|---|---|
| Ejecución normal | Workbench lanza `python.exe -I -B -m gui.pyxcybsim_workbench.widgets.assistant_rendering --math-child` con directorio del intérprete, lista reducida de variables del SO/TEMP y PATH local/System32. Hereda el token, grupos y privilegios efectivos del usuario que lanza Workbench. |
| Protocolo y API | El proceso recibe por stdin expresiones TeX, modo y estilo acotados. Devuelve objetos JSON con PNG y diagnósticos por stdout. El host valida tamaño, geometría y PNG antes de mostrarlos. V8 usa `--jitless`, prohíbe generación de código desde cadenas y comprueba la ausencia de API de red y Node. QtSvg recibe geometría reconstruida, sin referencias externas. |
| Límites de recursos | El worker se asigna a un Job Windows dentro de `_child_render`, después de iniciar CPython y el módulo. El Job impone un proceso y 512 MiB de memoria. MiniRacer limita su heap a 144 MiB. El host impone el plazo, cancela, finaliza y recoge el proceso. El fallo conserva el TeX literal con un diagnóstico controlado. |
| Compromiso nativo | Un fallo en CPython, MiniRacer/V8, ICU o Qt podría eludir las comprobaciones del script. Con el token heredado, el SO permite al proceso las operaciones de lectura y escritura de esa cuenta y el acceso de red que permita su configuración. El Job limita hijos tras su asignación. Los tests del lenguaje y un invitado sin red cubren otras fronteras. |

El worker necesita CPython embebido, su ZIP de biblioteca estándar y sus
extensiones, las dependencias del cargador de Windows, los módulos
ligeros de Workbench, PySide6 QtCore/QtGui/QtSvg y Shiboken, MiniRacer,
la DLL V8 y los datos ICU, sus metadatos de versión y el bundle MathJax
con STIX Two. El rasterizador usa memoria y pipes. El circuito de eventos
de MiniRacer usa un socket interno de despertar en Windows. Los proyectos,
perfiles, historiales, cachés, Conda, credenciales, servicios de red y
procesos adicionales quedan fuera de lo que necesita el renderer.

## Selección y ensayos

AppContainer con un SID dedicado y sin capacidades de red es la opción
de menor alcance que demostró carga de Qt y V8. LPAC añade el opt-out
del acceso concedido a todos los paquetes de aplicación. Con las mismas
ACL de lectura/ejecución en la copia, LPAC obtuvo `0xc0000022` antes de
producir salida de Python. Un primer intento sin variables del perfil
falló antes, en `CreateProcessW`, con 203. El atributo de prohibición
de hijos en AppContainer produjo `0xc0000142` en esta combinación
de intérprete y Windows. Los códigos observados acotan la investigación.
La integridad baja y los tokens restringidos sin controles de red
carecen de la frontera combinada exigida. El Job es complementario.
La API experimental `CreateProcessInSandbox` carece de la interfaz
estable y de la herencia de handles necesarias para este producto.
[Creación de AppContainer y LPAC](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer) ·
[Aislamiento de AppContainer](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation) ·
[Atributos del proceso Windows](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute) ·
[API experimental de sandbox](https://learn.microsoft.com/en-us/windows/win32/secauthz/createprocessinsandbox).

Windows 11, build 26300, host de calificación, CPython 3.12.7 de RC4.
Se copiaron los archivos del cierre de MathJax a
`dist/l7-r1-math-closure/`. El prototipo creó un perfil efímero
sin capacidades, concedió lectura y ejecución en esa copia desechable,
e inició el intérprete con una lista explícita de handles de los pipes.
El control normal ejecutó la misma sonda, sobre las mismas rutas y el
mismo listener. Solo se usaron archivos sintéticos. Los resultados
siguientes corresponden a un prototipo, con el Job actual creado en el
hijo.

| Operación | Control normal | AppContainer y Job |
|---|---|---|
| `CreateFileW`, lectura, escritura y creación en directorio sintético de perfil | 0, 0, 0 | 5, 5, 5, acceso denegado |
| `CreateFileW` de ICU | Lectura 0, apertura de escritura 0 | Lectura 0, apertura de escritura 5 |
| `OpenProcess` del broker con permisos VM y creación | 0 | 5 |
| Creación de CPython hijo con `-c pass` | 0 | 1816, cuota insuficiente del Job |
| Conexión TCP al listener controlado `127.0.0.1` con plazo de 2 s | Conexión y accept | Timeout |
| Renderizar `x^2+1` con la función de producción | PNG, sin diagnóstico | PNG, sin diagnóstico |

Una revisión independiente repitió el experimento sobre 148 archivos
copiados y verificados por hash. Usó un Job del broker, aplicado al
crear el proceso con `PROC_THREAD_ATTRIBUTE_JOB_LIST`, y creación
suspendida. Antes de reanudar verificó el SID recién creado,
AppContainer activo, cero capacidades, integridad baja
(`S-1-16-4096`), ausencia de elevación y membresía en el Job.
Los límites observados fueron `0x2108`, un proceso activo, 512 MiB
y terminación al cerrar el último handle del Job. La sonda omitió
solo la creación del Job interior en memoria y conservó el resto
de la función de renderizado. Repitió las negativas de Win32, la
conexión de control y el PNG. El prototipo retiró el ACE y eliminó
el perfil al finalizar. Salida 0 en
`l7_r1_review_preinit_job_v2_194149.log`. Sonda
`appcontainer_preinit_job_review_probe_v2.py`, SHA-256
`378a230ce67c8c213964d6ba53959db12207a84a96262e7cac8f0daafa863085`.
El primer intento dentro del sandbox de desarrollo falló al crear
el perfil con `0x80070057`. La escalación administrada permitió
crearlo. Una consulta indicativa de LPAC devolvió el error 87.
El ensayo exitoso usa AppContainer estándar y verifica directamente
las propiedades anteriores.

La extensión de red usó tres listeners controlados en el host.
Los controles normales conectaron a IPv4 loopback, IPv6 loopback y
a la interfaz IPv4 del host. El worker contenido recibió
`WSAETIMEDOUT` (10060) en los tres. El renderizado y las
comprobaciones prearranque de token y Job siguieron pasando.
Salida 0 en `l7_r1_review_preinit_network_v3_194500.log`.
Sonda `appcontainer_preinit_network_review_probe_v3.py`, SHA-256
`a23223077a72e0a8427c9f7fc6946a0528d504a1739886f63e797999ff180bc6`.

La réplica del ciclo de vida comprobó que cerrar el último handle
del Job termina al proceso ya iniciado. Una negativa inyectada
antes de reanudar dejó cero llamadas a `ResumeThread`, cero bytes
de salida y ningún proceso superviviente. El SO devolvió código
de proceso 0 incluso al terminarlo por Job, de modo que el broker
también debe exigir una respuesta válida. Una tercera ejecución
renderizó cinco expresiones (fracción, ODE PK, matriz, AUC y
estados alineados) sin diagnósticos. Los tres comandos salieron 0.
Recibos `l7_r1_review_kill_on_close_v4_195807.log`,
`l7_r1_review_fail_closed_v4_195829.log` y
`l7_r1_review_scientific_math_v4_195838.log`. Sonda v4
SHA-256 `45dd9384dfd9fcac84e0e1e1c3275f321dbefb199c38b805ef7a973020fc9a1a`.

El ensayo básico de AppContainer también completó `socket.socketpair()` y
la inicialización de un loop asyncio. El timeout de loopback es una
observación diferencial. Faltan un endpoint controlado en otra máquina,
la repetición de la verificación prearranque del token y Job en un lanzador
de producto, rastreo de DLL cargadas, y pruebas de persistencia y
limpieza con el instalador. Las fórmulas de la sonda cubren compatibilidad preliminar. Quedan por ejercitar bajo la
misma frontera el corpus completo, transporte y presentación Qt,
cancelación, timeout, cierre, respuesta de UI, temas y 100/125 % DPI.

Recibos en `notes/agent-runs/2026-11-14/`. El comando base fue
`conda run --no-capture-output -n om_env python tools/agent/run_monitored.py --label <nombre> --hard-timeout 90 -- python <sonda> dist/l7-r1-math-closure <modo>`.
Cada fichero de log conserva el comando expandido.

| Recibo | Salida y evidencia |
|---|---|
| `l7_r1_lpac_math_closure_192650.log` | 1, error 203 al crear el proceso. |
| `l7_r1_lpac_math_profilevars_192718.log` | 1, salida nativa 0xc0000022. |
| `l7_r1_appcontainer_math_control_192809.log` | 0, socket interno y MathJax operativo. |
| `l7_r1_appcontainer_native_control_193453.log` | 1, control normal operativo, salida nativa 0xc0000142 con atributo explícito de política de hijos. |
| `l7_r1_appcontainer_native_current_job_193636.log` | 0, operaciones Win32, control positivo y PNG. Sonda `appcontainer_native_current_job_probe.py`, SHA-256 `865bb542d4ae7116bacc2a5acc4f6465c2afe61d2bf9f4942b8873dc715f2401`. |

AppContainer estándar conserva acceso a recursos del sistema y a
objetos cuyas ACL conceden derechos a `ALL_APPLICATION_PACKAGES`.
Los controles expuestos aquí se refieren a archivos y listeners
identificados. El perfil sin capacidades no certifica las ACL de
otros recursos ni el acceso de red en otra topología.
[Alcance de AppContainer y LPAC](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer).

## Disposición del producto

**BLOQUEADA.** La prueba de viabilidad usa una copia local. La ruta
entregada en RC4 conserva el token de usuario y su Job actual. La
integración precisa un lanzador con creación suspendida, verificación
del token y asignación del Job desde el broker antes de ejecutar
CPython. Debe conservar la lista explícita de handles, límites y
`KILL_ON_JOB_CLOSE`. El directorio de recursos debe admitir las DLL
discretas sustituibles de D1/D2 y las rutas Windows compatibles, con
DACL protegida de NTFS y permisos por archivo, sin derechos de
escritura, borrado o modificación de seguridad para el SID.
La preparación debe rechazar reparse points y rutas reutilizadas no
confiables, verificar las copias esperadas y mantener el espacio
escribible fuera de la búsqueda de módulos y DLL. El proceso debe
conservar la sustitución legítima de Qt, sin conceder acceso a
archivos que añada el usuario ni modificar la distribución congelada. Un fallo de
preparación o verificación debe devolver el TeX literal con diagnóstico
acotado. El lanzamiento contenido y la negativa de egress se vuelven
a calificar en D1 y D2 de un nuevo candidato.
