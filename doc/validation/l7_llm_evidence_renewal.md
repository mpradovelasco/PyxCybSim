# L7 · Renovación acotada de evidencia LLM, 19-11-2026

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
La nueva revisión es del **19-11-2026**, con vencimiento inclusivo
**19-12-2026**; después se conserva el bloqueo. Es una ventana de mantenimiento
de treinta días, no una promesa de disponibilidad futura. Revisar antes del
vencimiento, de otra publicación o de un cambio del proveedor, lo que ocurra
primero. No hay monitor ni renovación automática.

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
  modelo automáticamente. La ventana renovada termina antes de esa fecha.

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

La fecha de vencimiento participa en las identidades de evidencia, planes,
consentimiento y caché. Las preparaciones anteriores requieren revisión nueva.
La fecha inferior histórica de messages.py conserva su significado original;
no expresa una revisión retrospectiva ni vuelve vigente un recibo caducado.
Una fecha pasada se interpreta frente a la revisión del registro seleccionada:
el rechazo histórico del 18/11 se prueba restaurando el corte antiguo 17/11.
El registro nuevo puede describir soporte desde la fecha histórica inferior;
eso no revalida recibos ni autorizaciones de la revisión anterior.
Los fixtures opt-in fijan sólo el reloj LLM; no cambian reloj del sistema,
temporizadores, validación instalada ni controles productivos. Se comprueban
el 18/11 con evidencia antigua, 19/11 renovado, 19/12 y 20/12, más el reloj
real del proceso y las invalidaciones de preparación/caché existentes.

## Entrega

La corrección entregada requiere **RC12**, overlay de cuatro archivos sobre
RC11: ambos módulos core, RECORD y BUILD-PROVENANCE. GUI, ayuda, About,
avisos, prompts, dependencias y todos los nativos deben permanecer idénticos.
SOURCE RC12 queda fijado al SHA del SOURCE RC11 y exporta las fuentes y
fixtures nuevos desde su commit de construcción. Regresión completa y
aceptación instalada siguen pendientes hasta sus recibos, sin inferir PASS.
