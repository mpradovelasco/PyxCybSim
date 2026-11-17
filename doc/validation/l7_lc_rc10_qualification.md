# L7-LC · Cumplimiento documental y RC10

Estado: **EN EJECUCIÓN**, 17-11-2026. Autorización de una sola campaña,
`stop_after_each_phase`, sobre `codex/l7-installed-product` desde
`25f31ee63469c1859e403a552910906098f17d36`. No autoriza rebuild nativo,
publicación, nuevas llamadas de proveedor ni implementación agéntica.

## Autoridad jurídica y conservación RC9

El autor designó expresamente el dictamen consolidado
[LicYDist.md](../legal/LicYDist.md) como fuente definitiva. Se conserva el
texto íntegro y su hash en el [registro separado](../legal/rc9_licensing_compliance_decision.md).
Su conclusión favorable condicionada no autoriza por sí sola publicar en esta
campaña. No se verifica ni se atribuye una credencial profesional al emisor.

RC9 permanece inmutable, con fuente
`6df098059d2f2d2fdc2871e97f0d18db7f1b30d5`:

| Artefacto | SHA-256 |
| --- | --- |
| D1 RC9 | `82d98a686d821bc5b3b4a90f0e93fdb04d236d81c5a45059836e2304e8343140` |
| D2 RC9 | `c28faa236287603e46d46f86940ed378e441c98f4ccf2ee71a20751106369a83` |
| SOURCE v2 RC9 | `f949c88653b15f7ebbffe92dc168ce50a73e2730f9f723761cfadca56f93c51f` |

La preflight de referencias, manifiestos y hashes salió 0,
`notes/agent-runs/2026-11-17/l7_lc_rc9_reference_preflight_203747.log`.
Confirmó rama limpia inicial, ascendencia y `main` publicado
`9186bb64c832d91c04bb79b18e7b70dc66c80660`. El archivo aportado por el
autor en el checkout principal se preserva sin modificarlo.

## Cambios y autoridad

La capa afectada es presentación, documentación y release engineering.
No cambian modelos, parsers, IR, lowering, solver, eventos, unidades, datasets,
métricas, librerías científicas ni fronteras de runtimes externos.

| Condición | Fuente | Implementación | Verificación / estado |
| --- | --- | --- | --- |
| Base VS Community y copias Microsoft exactas | Dictamen §§2–4 | Aviso Microsoft separado de BSD; nativos preservados | Textos incorporados; comparación RC10 pendiente |
| Derechos del receptor y términos Microsoft | §5 | THIRD_PARTY_NOTICES raíz, visor About e InfoBeforeFile D2 | GUI focal pasa; instalación RC10 pendiente |
| Salvaguarda LGPL | §6.2.1 | Cláusula acotada a componentes propietarios y derechos LGPL/ley aplicable | Revisión técnica preliminar favorable; cierre final pendiente |
| Sección 6.a GNU libiconv | §6.2.2 | REPLACING-LXML, fuentes/patches/headers/relink reales, MANIFEST SOURCE | Generador preparado; ZIP final pendiente |
| Ausencia de bloqueo de reemplazo | §6.2.3 | Loaders ordinarios; locks sólo de build, prompts separados | Reuso de Qt/lxml RC9; contraste final pendiente |
| Índice maestro raíz | §6.2.4 | MANIFEST.md con hash en source-index.json | Tests del builder pasan; artefacto pendiente |
| CRT/UCRT estático | §7 | Atribución y procedencia PDB existentes | Sin recompilación; preservación por hash pendiente |

## About y pruebas focales

El diálogo existente muestra BSD-3-Clause y abre «Licencias y avisos de
terceros». Un visor QPlainTextEdit de solo lectura carga el archivo raíz
real, sin navegador, red o editor externo. Su raíz se determina por módulo
e intérprete embebido, nunca por proyecto/CWD ni por hashes de bibliotecas.
Si falta el aviso o no se puede leer, muestra un diagnóstico explícito.
No duplica el texto completo dentro del código GUI.

Comando canónico, `om_env`, import de `core` desde el worktree L7:

```powershell
conda run --no-capture-output -n om_env python tools/agent/run_tests.py --scope sandbox --paths tests/gui/test_workbench_third_party_notices.py tests/gui/test_workbench_info_service.py --timeout 300
```

Resultado final focal: **40 passed, 1 warning, salida 0**, 5,76 s pytest,
QSettings intacto. Log
`pytest_sandbox_tests_gui_test_workbench_third_party_notices.py_tests_gui_test_workbench_info_service.py_204351.log`.
Los logs previos de 39/40 pruebas se conservan con sus fuentes anteriores.
La revisión preliminar GPT-6 Astra `ultra` resolvió menores de raíz llamada
`app`, Qt opcional/offscreen y dependencia de provenance; actas
`l7-lc-about-preliminary-review.md` y `l7-lc-about-preliminary-review-addendum-01.md`.
No son aceptación instalada, manual ni certificación legal.

## Construcción y gates pendientes

`build_release_candidate.py --repackage-from <RC9> --overlay-policy
packaging/rc10_compliance_overlay.json` usa el wheel propio nuevo y los
builders/validators existentes; no llama al build nativo. La allowlist exige
exactamente siete cambios, cero altas/bajas y preservación de todos los
archivos nativos. Los demás módulos y paquetes deben ser idénticos.
Se reescribe RECORD del paquete propio después de retirar los wrappers
ligados al host y PEP610, como en el builder original.

El instalador conserva AppId, BSD LICENSE, copia exacta del payload y política
de estado. `InfoBeforeFile` presenta una copia textual literal de los avisos
D1, `installer-notices.txt`, fuera del payload, mediante parámetro explícito
`/DThirdPartyNoticesFile`. No modifica el archivo LICENSE del proyecto.

Pendientes antes de emitir PASS: review de preparación final; commits de fuente;
regresión completa una vez sobre fuente final en el clon RC9 ya calificado;
D1/D2 RC10, inventario/delta/RECORD; SOURCE v3 y doble generación; About y
avisos reales instalados en Windows limpio, temas/CWD y lifecycle afectado;
review independiente final, ledger y checklist manual RC10. Se reutilizan
las evidencias científicas, nativas, de proveedores y seguridad RC9 sólo tras
demostrar identidad del cierre relevante. No habrá nuevas llamadas pagadas.

No se concede L7 AUTHOR ACCEPTED ni LLM CODE-READINESS AUTHOR APPROVED.
A1/A2/A3/A4 y Book Phase 10 permanecen NOT STARTED. RDX3 continúa
OPEN / UNIMPLEMENTED / NOT WAIVED.
