# L7 · Corrección final del diagnóstico y RC11

Estado: RC11 FOCAL/INSTALADO PASS; REGRESIÓN GLOBAL FAIL, 19-11-2026.
Continuación acotada autorizada para renovar dos evidencias LLM; véase
[renovación y sucesor RC12](l7_llm_evidence_renewal.md). Una sola campaña autorizada,
stop_after_each_phase / MAX_PHASES_PER_RUN=1. Base local
`b7eaa4d6941488499c87eadf925325eeadd6754e`, rama codex/l7-installed-product.
Main verificado: `9186bb64c832d91c04bb79b18e7b70dc66c80660`.

El autor confirmó el smoke RC10 satisfactorio, incluido D2, con una observación
menor: Profiles fallaba con un diagnóstico genérico si Project association
era la carpeta del producto. Confirmó también que con un proyecto externo
podía abrir el gestor y crear el primer perfil. Esta aceptación se conserva;
no se declara fallido el conjunto del smoke anterior ni se exige repetirlo.

La protección StateLocations contra estado dentro del producto es correcta.
El cambio clasifica StateError por su código estable y confirma la asociación
mediante is_inside_installation. Profiles y Storage explican cómo seleccionar
una carpeta externa o dejar el campo vacío y aplicar explícitamente la
asociación. Las demás causas conservan sus diagnósticos. No se modifica
arranque, elección de proyecto, permisos, persistencia, esquemas ni rutas LLM.

Fuente editable: llm_assist.py, un párrafo de assistant-profiles.md y focales
del editor. Packaging usa la overlay RC11 sobre RC10 con exactamente cuatro
cambios previstos: ese módulo GUI, esa ayuda, RECORD y BUILD-PROVENANCE.
Todos los nativos, avisos, About, prompts y demás módulos deben ser idénticos.
El SOURCE de entrada queda fijado al RC10 v4 y se preservan los insumos
históricos; no hay compilación nativa ni llamadas cloud nuevas.

Preflight de las tres huellas RC10 y main: salida 0,
`notes/agent-runs/2026-11-19/rc11_reference_preflight_191428.log`.
Focales GUI/perfiles: 44 passed, salida 0 y QSettings intacto, log
`pytest_sandbox_tests_gui_test_workbench_llm_profile_editor.py_tests_test_llm_profile_configuration.py_191002.log`.
Focales de overlay/SOURCE: 28 passed, salida 0, log
`pytest_sandbox_tests_test_source_master_index.py_tests_test_documentary_repackaging.py_tests_test_release_comp_191507.log`.
Las pruebas de perfiles bloquean conexiones de red y usan estado temporal.

Plan inicial histórico (los resultados efectivos se recogen debajo): suite completa en el clon autorizado dist/r4env;
build D1/D2/SOURCE, delta/RECORD y equivalencia; recorrido instalado mínimo
de diagnóstico/recuperación/About en D1/D2; review final del delta y packet
de Code-Readiness. Sólo el recorrido corregido requiere confirmación nueva
del autor. El resto se reutiliza conforme a identidad RC10.

El primer build a6d158e se detuvo antes de congelar ZIP: el repack heredaba
los hashes de recursos RC10 y el freezer rechazó la ayuda actualizada
(`rc11_build_191639.log`, freeze salida 2). Se corrige sólo el recibo del
builder usando el resultado de verify_package_resources; no se debilita la
comprobación. El árbol fallido se retiene como intento previo sin artefactos
congelados. La suite iniciada en a6 se interrumpió por esta corrección antes
de completarse; no se cuenta como PASS. La única ejecución completa aceptable
debía hacerse sobre la fuente final que contiene el ajuste, sin cambios al runtime.

No publicación, rebuild nativo, Codex ni A1/A2/A3/A4. Book Phase 10 no iniciado.
RDX3-RESULT-PROVENANCE-01 permanece OPEN / UNIMPLEMENTED / NOT WAIVED.

## Resultado RC11 preservado

Fuente congelada c8a92b56dc40c59e13e436745e1f568129c7f26f. D1/D2 build
salida 0, rc11_final_build_192419.log. Cuatro archivos cambiados, 17959
idénticos a RC10; 656 nativos sin cambios y 17963 archivos D1/D2 equivalentes.
SOURCE: 2203 materiales y dos generaciones con el mismo SHA-256.

| Artefacto RC11 | SHA-256 |
| --- | --- |
| D1 portable | `6e185f1f25b4bfeff74b08f16f3031946032cca2e36490fd77e556c6460c79eb` |
| D2 installer | `e0116e1a2b6a49c4ffbe92f1a0e019e6f037ae83cc0cfcb3f16e13c775c0d189` |
| SOURCE v1 | `2a69b685e744ca079897cb68c1dd352d712c9a9a4b0c388945aa9afb800ec19a` |

Aceptación Windows limpia: **8/8, salida 0**, rc11_clean_installed_193232.log.
Ambas variantes verifican diagnóstico Profiles/Storage, recuperación con
proyecto externo o vacío, primer perfil y About/avisos offline. Ningún intento
de conexión interceptado. Equivalencia se mide antes de cualquier opt-in.

La regresión global **NO pasó**: 78 failed, 6910 passed, 4 skipped,
37 deselected, 28 warnings; salida 1 ordinaria, sin timeout; 2130,297 s de
wrapper. Log pytest_sandbox_all_testpaths_192423.log, vigilado mediante
rc11_final_source_sandbox_192422.log. Los cuatro fallos temporizados pasan
aislados, sin cambiar umbrales, en rc11_isolated_timing_diagnosis_200156.log;
el resto se relaciona estáticamente con las dos evidencias vencidas. Esto
no convierte la ejecución global en PASS.

La revisión independiente rc11-focused-review.md confirma los pases focales
y de artefacto, y mantiene regresión/Code-Readiness bloqueados. SHA del acta:
`f49ae09c4c0a518d6b123da11a40eb8bae2e5d19a625533d36b11d437261b78a`.
El autor autorizó renovar los registros de manera acotada, sin cloud ni
rebuild nativo. RC11 no se sobrescribe; su sucesor previsto es RC12.
