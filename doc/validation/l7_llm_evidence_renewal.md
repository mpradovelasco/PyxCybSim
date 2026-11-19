# L7 · Política de revisión de evidencia LLM y RC13, 19-11-2026

Estado: implementación y calificación en curso. El autor autorizó expresamente
el mantenimiento de los dos registros tras el fallo de regresión RC11.
No autoriza llamadas cloud, nuevos modelos/proveedores, cambios científicos,
recompilación nativa, publicación ni ejecución de A1. RC11 permanece congelado.

## Hallazgo y alcance

La suite RC11 de c8a92b56dc40c59e13e436745e1f568129c7f26f terminó con
**78 failed, 6910 passed, 4 skipped, 37 deselected, 28 warnings; salida 1**.
Log: notes/agent-runs/2026-11-19/pytest_sandbox_all_testpaths_192423.log.
Los dos registros vencieron el 17 de noviembre. La inspección relaciona
74 fallos con esa caducidad; no constituye una reproducción aislada de los 74.
Los otros cuatro casos temporizados pasan aislados, **4/4, salida 0**, sin
cambiar umbrales: rc11_isolated_timing_diagnosis_200156.log. Esto no anula
los fallos bajo carga ni transforma la suite fallida en PASS.

Se renuevan únicamente el registro de effort Luna en providers/base.py y
el de mensajes Responses GPT-4.1 en messages.py. No cambian versiones SDK,
identidades de modelos, endpoints, parámetros, límites ni capacidades admitidas.
El autor aprobó expresamente el 19-11-2026 sustituir el bloqueo por calendario
por una recomendación de revisión. La revisión documental del 19/11 y la
fecha recomendada 19/12 se conservan como información. Superar esta última
no deshabilita effort, mensajes nativos, preparación, consentimiento o caché.

## Política aprobada

La disponibilidad depende de coincidencia de modelo, endpoint, contrato,
SDK/transporte y serialización, restricciones del perfil y parámetros
compatibles. Un cambio real puede invalidar una preparación y exige nueva
revisión/consentimiento. El paso del tiempo por sí solo no cambia esa identidad.
No se añade detección remota, fallback silencioso ni aceptación automática
de SDK/modelos desconocidos. Los errores reales conservan sus diagnósticos.

La ayuda de razonamiento existente muestra última revisión y fecha recomendada;
puede indicar que procede mantenimiento. Esa información es de presentación:
no altera Support, snapshots, solicitud ni permisos. No aparecen diálogos
nuevos ni acciones obligatorias para seguir usando el producto.

El mantenedor revisa la evidencia antes de publicar otra distribución, ante
un cambio del proveedor o al llegar la fecha recomendada. Una revisión pendiente
puede impedir aprobar otra publicación, pero no apaga capacidades del producto
entregado. No existe monitor, renovación o revocación remota automática.
Los timeouts, límites de recursos, autorización y controles de frescura de
fuentes/solicitudes permanecen intactos.

## Fuentes oficiales y comprobación estática

- [Luna](https://developers.openai.com/api/docs/models/gpt-6-luna): mantiene
  los seis valores de effort, default medium y límites 1050000/128000.
- [Guía de despliegue](https://developers.openai.com/api/docs/guides/deployment-checklist):
  conserva la incompatibilidad de sampling cuando effort no es none.
  Sustituye como referencia específica el enlace genérico latest-model,
  que ahora describe otra familia.
- [GPT-4.1](https://developers.openai.com/api/docs/models/gpt-4.1) y
  [Responses](https://developers.openai.com/api/reference/resources/responses/methods/create):
  snapshot 2025-04-14, endpoint, mensajes tipados y máximo 32768 documentados.
- [Retiradas](https://developers.openai.com/api/docs/deprecations): GPT-4.1
  está deprecado y tiene retirada prevista el 14-01-2027. No se cambia el
  modelo automáticamente. La recomendación de revisión precede a esa fecha; no garantiza disponibilidad del servicio.

Copias públicas Markdown, URLs finales, tamaños, fechas UTC y SHA-256:
notes/agent-runs/2026-11-19/rc12-official-review-v2/receipt.json;
adquisición salida 0, rc12_official_markdown_review_200753.log.
La primera captura HTML excedió el límite local de 5 MB en Responses;
se conserva ese intento, salida 1, sin usarlo como evidencia completa.
La variante Markdown está anunciada por el propio sitio y reduce el volumen.

## Contratos preservados y comprobaciones

Los SDK OpenAI 2.44.0 y HTTPX 0.28.1 siguen siendo los únicos calificados
para estas proyecciones. Se vuelve a comprobar su serialización con HTTP
simulado, sin cuenta ni socket. No se atribuye una nueva aceptación remota:
la evidencia real R4 → RC10 → RC11 conserva su fecha y alcance histórico.
No se amplía la cualificación de esfuerzos reales más allá de lo acreditado.

El campo interno legacy review_until conserva nombre y formato para evitar
cambiar la forma de los contratos; expresa ahora fecha recomendada, no caducidad.
Los valores publicados forman parte del snapshot: editar realmente el registro
sigue cambiando su identidad. El calendario no modifica sus valores ni deriva
un Support distinto. review_date se conserva como argumento compatible en
resolve_transports, sin revocar soporte por fecha.

Se retiraron los fixtures opt-in que fijaban el reloj. Las nuevas pruebas
comparan fechas anteriores, recomendada y posteriores hasta 2031; demuestran
igualdad de proyecciones e identidades y reutilización de preparación,
consentimiento y caché. Se conservan los negativos técnicos y las pruebas
de invalidación por un registro realmente distinto. La aceptación instalada
usa calendario real, SDK real con HTTP simulado y compara además fecha futura.

## Entrega

RC12 fue interrumpido por petición de pausa del autor después de congelar D1;
no tiene D2 ni calificación final. Se conserva su árbol/ZIP y todos los recibos.
La nueva política requiere **RC13**, overlay de seis archivos sobre RC11:
ambos registros core, GUI de ayuda existente, servicio de presentación,
RECORD y BUILD-PROVENANCE. Ayuda de perfiles corregida, About, avisos,
prompts, dependencias y nativos permanecen iguales. No hay rebuild nativo.
SOURCE RC13 usa el SHA exacto del SOURCE RC11 y exporta las fuentes/fixtures
correspondientes desde su commit. Regresión completa y aceptación instalada
quedan pendientes hasta los recibos propios. RC11 conserva su FAIL global;
ninguna aprobación de readiness o publicación se concede por este cambio.

## Calibración del comprobador instalado

El primer guest RC13 pasó siete checks y falló en el contador del nuevo
comprobador de calendario (assert not attempts); se conserva como FAIL,
rc13_clean_installed_204030.log. El diagnóstico posterior en el clon con el
mismo guard deny-all registró dos eventos socket.gethostname, no conexiones:
rc13_audit_event_diagnosis_204329.log, salida 0. Esa atribución procede del
clon; la repetición del guest debe acreditar sus propios eventos.
La [documentación de Python](https://docs.python.org/3.12/library/socket.html#socket.gethostname)
identifica esa consulta como lectura del nombre del equipo local.

Se separa ese metadato en el recibo y se sigue rechazando, igual que todos
los demás eventos socket.*. No se permite ninguna operación nueva ni se
cambia la configuración de red. Sólo cambia el harness externo al producto;
D1/D2 permanecen congelados en la fuente 93844432e9078e17aaa2bb70a98f3624b77301e0.
SOURCE conserva la versión original y la corrección desde un post-build
identificado. La excepción se limita a RC13 y no puede autorizar cambios
de módulos runtime, SDK, recursos, avisos legales o políticas del sistema.
