# L7-R3 · SDK cloud opcional en el producto Windows

## Instalación separada y prueba offline

El intérprete integrado importa el producto desde `app/`. La instalación
base contiene HTTPX 0.28.1 y las dependencias comunes, y excluye el SDK
OpenAI. La copia desechable de RC6 se cotejó con su ZIP antes del ensayo
(`l7_r3_rc6_cloud_base_equivalence_222435.log`, salida 0).
En el perfil CLOUD sin SDK, la vista previa rechazó el despacho con
`message_serializer_unqualified`. El adaptador informó
`provider_sdk_unavailable`. Recibo `l7_r3_cloud_missing_sdk_223349.log`,
salida 0.

Las cinco ruedas adicionales se descargaron de PyPI y se cotejaron por
nombre, plataforma, tamaño y SHA-256 contra sus metadatos de publicación.
Se instalaron localmente con `--require-hashes --no-index --no-deps` en
`app/` de la copia desechable. Los SDK y dependencias del ensayo se
preparan fuera de D1 y D2.

| Rueda | SHA-256 |
| --- | --- |
| `openai-2.44.0-py3-none-any.whl` | `0a2a3ab2e29aeda368700f662ff9ba0f9df17ba4c54577a64e08b8115a3cc0ad` |
| `distro-1.9.0-py3-none-any.whl` | `7bffd925d65168f85027d8da9af6bddab658135b840670a223589bc0c8ef02b2` |
| `jiter-0.13.0-cp312-cp312-win_amd64.whl` | `15db60e121e11fe186c0b15236bd5d18381b9ddacdcf4e659feb96fc6c969c92` |
| `sniffio-1.3.1-py3-none-any.whl` | `2f6da418d1f1e0fddd844478f41680e794e6051915791a034ff65e5f100525a2` |
| `tqdm-4.67.3-py3-none-any.whl` | `ee1e4c0e59148062281c49d80b25b67771a127c85fc9676d3be5f243206826bf` |

Con el intérprete del producto, un directorio de trabajo alternativo,
PATH de Windows y una referencia ambiental sintética, se ejecutó:

```powershell
& "$product\python\python.exe" -I -B "$repo\packaging\installed_cloud_acceptance.py" --state "$fixture" --report "$receipt"
```

El arnés ejecuta el SDK y el adaptador reales, intercepta las peticiones
en el transporte HTTPX y bloquea los sockets. Verifica origen de
importación, diagnóstico de credencial ausente, rechazo sin consentimiento,
rutas, contenido de los cuerpos y procedencia. La respuesta 503 se
simula una vez con cero reintentos. El perfil CLOUD incluye generación y
embeddings. HYBRID obtiene dos embeddings locales sintéticos, recupera
la fuente seleccionada y envía su texto al adaptador de generación
después de comprobar el consentimiento. El recibo incluye el JSON
sintético completo y su SHA-256, sin encabezados de autorización.

Recibos iniciales RC6 `l7_r3_cloud_install_offline_223416.log` y
`l7_r3_cloud_sdk_offline_223528.log`, ambos salida 0. Se repitió la
prueba con la comprobación de procedencia del error y de que no queda
la credencial sintética en el estado. Recibo
`l7_r3_cloud_sdk_offline_224128.log`, salida 0. El informe
`dist/l7-r3-cloud/qualify-explicit.json` tiene SHA-256
`451ea2500470a31525a49f9b56ba74fc5732469d12611511492912a3cc3af9ec`.

## Repetición sobre D2 RC8 instalado

El invitado limpio instaló D2 SHA-256
`c518bfdb589789c6b173aab9fc9b66ff997967aefd030d7ebf103f8f4d237c27`.
Antes de añadir el SDK verificó sus 19.749 archivos contra D1
`0cd6e012335ba164317d77e99a20b8d91f727f579670c5f1bf908b453bed782e`.
La instalación base informó correctamente la ausencia del SDK.
En esa copia desechable se instalaron únicamente las cinco ruedas
fijadas. La red del invitado estuvo deshabilitada.

El intérprete y el SDK real proceden de la instalación de D2.
Los seis intentos de transporte quedaron interceptados localmente.
Se verificaron generación/embeddings CLOUD simulados, recuperación
HYBRID sintética, credencial ausente, consentimiento y error transitorio.
El estado de usuario y proyecto conservó sus bytes después de la prueba.

`run-l7-r3-functional.ps1 -Candidate
dist/candidates/PyxCybSim-1.2.0-l7-rc8 -Output <nuevo>
-Mode transition-sdk` terminó con salida 0, 13/13 entradas y
118,891 s. Recibo `l7_r3_rc8_transition_sdk_002036.log` bajo
`notes/agent-runs/2026-11-16/`. El directorio
`l7-r3-rc8-transition-sdk/` contiene `sdk-installed.json`,
SHA-256 `04001805359675861c0fff97540ce276752fbfd18938d098dddcf83dceb94be1`.
La clase de evidencia es `offline-real-sdk-mocked-http`.
La conexión real, TLS, resultado del proveedor y coste real siguen
pendientes de la autorización y ejecución descritas abajo.

## Solicitud real preparada y pendiente

Puerta separada, pendiente de autorización específica de destino, datos
y coste. El comando propuesto abre una sesión del producto con su SDK
opcional ya verificado:

```powershell
& "$product\python\python.exe" -I -B -m IPython --quick --no-banner
```

En esa sesión, carga las constantes y la receta de perfiles del arnés.
Selecciona una ruta nueva para datos sintéticos. Esta preparación
no envía peticiones:

```python
from pathlib import Path
from runpy import run_path
from core.llm import contracts as c
from core.llm.assistance import AssistanceService
from core.llm.config import LLMConfig
from core.llm.ipython import NativeAssistant
from core.llm.state import StateLocations, StateStore

fixture = Path(r"<directorio-desechable-nuevo>")
project = fixture / "synthetic"
project.mkdir(parents=True)
proof = run_path(r"<checkout>\packaging\installed_cloud_acceptance.py")
(project / "orion.md").write_text(proof["EVIDENCE"], encoding="utf-8", newline="\n")
state = StateStore(StateLocations.resolve(user_root=fixture / "user", project_root=project))
cloud, hybrid = [proof["profile"](kind) for kind in (c.ProfileKind.CLOUD, c.ProfileKind.HYBRID)]
state.change_profile(state.profile_configuration(), value=cloud, allow_remote=True)
state.change_profile(state.profile_configuration(), value=hybrid)
native = NativeAssistant(AssistanceService(state=state, config=LLMConfig(
    timeout_s=30, deadline_s=45, max_retries=0, use_cache=False, use_embed_cache=False,
)))
request = native.request(proof["QUESTION"], profile_id=cloud.profile_id, max_output_tokens=192)
prepared = native.prepare(request)
print(prepared.preview.serialized_messages)
```

Para embeddings usa `native.prepare_index` con el corpus explícito de
`orion.md`. Para HYBRID utiliza `native.prepare_query` y la recuperación
del corpus local antes de `native.prepare` con evidencia. Antes de
cada envío, revisa el destino y la proyección de generación en
`prepared.preview`. Usa solo una referencia de credencial de la
cuenta habilitada para el ensayo. La operación individual después de
la aprobación del autor es:

```python
authorized = native.authorize(
    prepared, explicit_action=True, remote_egress_confirmed=True,
)
observed = native.execute(prepared, authorized)
```

| Operación propuesta | Destino y datos revisados |
| --- | --- |
| Generación CLOUD | Un POST a `https://api.openai.com/v1/responses`, `gpt-6-luna`, pregunta sintética sobre ORION con el prompt de sistema público, sin recuperar documentos. Cuerpo simulado de 7.661 bytes, salida máxima de 192 tokens. |
| Embedding CLOUD | Un POST a `https://api.openai.com/v1/embeddings`, `text-embedding-3-small`, un texto sintético, cuerpo simulado de 145 bytes y receta real de 1.536 dimensiones. |
| Generación HYBRID | Embeddings de documento y consulta en Ollama local, Nomic con receta de 768 dimensiones, y un POST a `/v1/responses` sobre el mismo origen oficial. Incluye la única fuente seleccionada, `In this fictional experiment the recorded value of signal ORION is 42.` Solicita el dato y una cita. Cuerpo simulado de 8.678 bytes y 192 tokens de salida. |

La pregunta exacta es `What is the recorded value of signal ORION? Cite the selected evidence if present.`
La propuesta limita el ensayo a una petición de cada tipo de la tabla,
cero reintentos, `store=False` en generación, y hasta 16.000 bytes
revisados por cuerpo. La vista previa excluye archivos o historial
ajenos. Si cambian la huella, el modelo, la política de datos o el
destino respecto del ensayo aprobado, revisa la nueva solicitud antes
de transmitirla.

Presupuesto solicitado de **0,05 USD** para las tres llamadas, con
estimación inferior a 0,01 USD a tarifa estándar corta publicada el
15 de noviembre de 2026. El recibo real debe registrar tarifas
aplicadas, usage devuelto, origen del intérprete y del SDK, modelo,
resultado y cita, con secretos excluidos. R3 realizó cero llamadas
de pago o cloud. [Tarifas de generación](https://developers.openai.com/api/docs/pricing) ·
[Tarifa de embeddings](https://developers.openai.com/api/docs/models/text-embedding-3-small).
