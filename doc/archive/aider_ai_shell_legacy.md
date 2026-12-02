# Aider y ai-shell · Integración histórica

**Retirada en RDR-2F · 2026-12-02.** El autor retiró el soporte activo
porque PyxCybSim ya no utiliza Aider. Esta referencia documenta la
integración anterior y cómo recuperar sus fuentes. La
[guía operativa de agentes](../guia_operativa_agentes_pyxcybsim.md)
describe los recorridos actuales.

## Arquitectura original

Aider era una herramienta externa para consultar y editar archivos desde
la terminal. `ai-shell` la envolvía con funciones PowerShell para pasar
preguntas, archivos editables, contexto de solo lectura y perfiles de
prompts. El backend podía arrancar Aider desde la raíz y pasar
`--config`, `--read`, `--file` y `--chat-mode`. La ruta de producción de
esa integración era `aider`. El backend `mock` solo imprimía la petición
y los nombres de archivos para comprobar el despliegue. Los comandos de
diagnóstico y el estado del shell dependían de esa misma infraestructura.

| Ruta original | Función |
| --- | --- |
| `.aider.conf.yml`, `.aiderignore` | Configuración del checkout y exclusiones del mapa y de las propuestas de edición. |
| `ai-shell-deploy/install-ai-shell.ps1` | Despliegue de archivos del repositorio y bloques gestionados en perfiles de usuario. |
| `ai-shell-deploy/templates/` | Comandos, plantillas de configuración, bloque de perfil y prompts `system/` y `profiles/`. |
| `ai-shell/config/ai-shell.ps1`, `ai-shell/config/backend.ps1` | Configuración y backend de despliegue que se versionaban en el checkout. |
| `ai-shell/bin/`, `ai-shell/prompts/`, `ai-shell/logs/`, `ai-shell/config/user.local.ps1` | Scripts y prompts copiados, logs y configuración privada que el despliegue creaba o usaba localmente. |
| `.vscode/tasks.json` | Las tareas `AI: Ask (PyxCybSim)`, `AI: Ask about current file` y `AI: Explain last command` arrancaban `pwsh` y llamaban a `ask`, `ask-file` o `ask-last`. Requerían el perfil cargado. |

## Recuperación de las fuentes

La [revisión anterior a la retirada](https://github.com/mpradovelasco/PyxCybSim/tree/b1043ecbea2558c7ddd5b4e44155ca319c628da9)
conserva los 25 archivos originales, los ejemplos de VS Code y las guías
anteriores. Se pueden consultar desde el checkout actual con Git:

```powershell
$legacy = 'b1043ecbea2558c7ddd5b4e44155ca319c628da9'
git ls-tree -r --name-only $legacy -- .aider.conf.yml .aiderignore ai-shell ai-shell-deploy
git show "${legacy}:ai-shell-deploy/install-ai-shell.ps1"
git show "${legacy}:doc/guia_operativa_agentes_pyxcybsim.md"
git show "${legacy}:doc/guia_prompt_files_copilot_codex.md"
git show "${legacy}:.vscode/tasks.json"
```

Para estudiar el conjunto en un directorio diferente, la opción histórica
es `git worktree add --detach ..\PyxCybSim-aider-archive $legacy`. Ese
checkout tampoco recupera perfiles, credenciales, logs ni archivos
locales ignorados.

## Instalación y configuración anteriores

Este procedimiento se conserva como evidencia del diseño anterior.
Usaba Windows, PowerShell 7 como shell preferido y Aider instalado fuera
del Conda del proyecto. El instalador también preparaba cargadores para
Windows PowerShell. La compatibilidad con versiones actuales de Aider,
sus proveedores y el código de PyxCybSim requeriría una revisión antes
de reactivar la integración.

La guía anterior registraba esta instalación de Aider y el despliegue
desde la raíz del checkout histórico:

```powershell
python -m pip install aider-install
aider-install
aider --version
Set-Location .\ai-shell-deploy
.\install-ai-shell.ps1
```

El instalador comprobaba la disponibilidad de Aider, copiaba comandos y
prompts, creaba `ai-shell/config/user.local.ps1` cuando faltaba y escribía
una ruta absoluta del despliegue en el perfil PowerShell. La plantilla
seleccionaba `mock`, mientras que la configuración versionada en
`ai-shell/config/ai-shell.ps1` seleccionaba `aider`. El despliegue normal
preservaba archivos existentes. `-Force` podía sobrescribir las plantillas
desplegadas y `.aider.conf.yml`. El instalador preservaba
`user.local.ps1` también en ese modo.

La configuración local seleccionaba el backend, el modelo mediante
`AIDER_MODEL`, y opcionalmente el modelo de edición mediante
`AIDER_EDITOR_MODEL`. El proveedor elegido necesitaba sus propias
credenciales. La [plantilla de usuario anterior](https://github.com/mpradovelasco/PyxCybSim/blob/b1043ecbea2558c7ddd5b4e44155ca319c628da9/ai-shell-deploy/templates/user.local.template.ps1)
documenta los nombres de las variables. Las claves y los logs eran
privados. En particular, `ask` podía escribir el texto de una pregunta en
un log local, y `ask-last` enviaba al backend el último comando, su código
de salida o el error de PowerShell.

La guía recomendaba contexto de lectura acotado: las instrucciones
Copilot, la guía operativa y los dos prompts de `ai-shell/prompts/system/`.
El YAML real de la revisión fijada solo enumeraba esos dos prompts en
`read`. `CoreReadFiles`, desactivar commits automáticos, usar diffs y
registrar wrappers de test y lint eran recomendaciones documentadas,
no garantías del backend versionado. Los perfiles de terminal eran
`ask`, `plan`, `verify`, `refactor` y `architect`. Los prompts de
workflow bajo `.github/prompts/` se elegían por tarea.

## Ejemplos históricos

| Comando | Comportamiento |
| --- | --- |
| `ask`, `ask-file` | Consulta breve o revisión de un archivo. |
| `explain`, `ask-last`, `ask-cmd` | Diagnóstico de texto o del último comando, o elaboración de una orden PowerShell. |
| `ai-status` | Estado del despliegue, backend y presencia de variables, sin imprimir sus valores de credencial. |
| `ai-plan`, `ai-arch` | Planificación en modo de consulta y trabajo en modo arquitecto con archivos explícitos. |

```powershell
ask "Hello"
ask-file .\core\metrics\ltimetrics.py "Explain this module"
ai-plan "Plan the minimal fix" -ReadFiles .github\prompts\review-failing-nb.prompt.md
ai-arch "Plan a focused refactor" -Files core\scenarios\input_compiler.py -ReadFiles .github\prompts\flow-sim-lti.prompt.md
```

El modo directo de Aider se abría desde la raíz. El usuario cargaba el
workflow con `/read .github/prompts/flow-metrics-lti.prompt.md` y delimitaba
archivos editables con órdenes como `/add core/metrics/ltimetrics.py`.
La validación se hacía fuera del asistente con los wrappers de
`tools/agent/`. La tarea de VS Code para `ask-last` abría otro proceso de
PowerShell y podía carecer del historial del terminal anterior.

## Retirada manual de restos en PowerShell

1. Localiza la carpeta de documentos con
   `[Environment]::GetFolderPath('MyDocuments')`. Comprueba los perfiles
   `PowerShell/Profile.ps1`, `PowerShell/Microsoft.PowerShell_profile.ps1`,
   `WindowsPowerShell/Profile.ps1` y
   `WindowsPowerShell/Microsoft.PowerShell_profile.ps1` bajo esa carpeta.
2. Haz una copia de seguridad local antes de editar. En el perfil común
   de PowerShell, el bloque de funciones estaba delimitado por
   `# >>> ai-shell start >>>` y `# <<< ai-shell end <<<`. En los otros
   perfiles, los cargadores usaban
   `# >>> ai-shell host-loader start >>>` y
   `# <<< ai-shell host-loader end <<<`. Las instalaciones anteriores
   también podían dejar el bloque de funciones en esos perfiles.
3. Abre cada archivo como texto. Comprueba la ruta del bloque y, si
   corresponde a esta instalación, retira solo ese par de marcas y su
   contenido. Los cargadores llamaban al perfil común. Conserva cualquier
   otra inicialización, en particular la de Conda, y los bloques de
   otros proyectos. Reinicia las sesiones de PowerShell y los terminales
   integrados de VS Code para descargar las funciones antiguas.
4. Revisa por separado `ai-shell/config/user.local.ps1`, los logs y los
   archivos `.aider*` que aún tengas. Consérvalos en privado o retíralos
   manualmente según tu necesidad. Mantén las credenciales y variables
   que compartan otros proyectos, proveedores o perfiles del Workbench.
   La retirada del repositorio conserva esos archivos de usuario.
