# L7 · Corrección final del diagnóstico y RC11

Estado: EN EJECUCIÓN, 19-11-2026. Una sola campaña autorizada,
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

Pendientes: suite completa final una vez en el clon autorizado dist/r4env;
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
se hará sobre la fuente final que contiene el ajuste, sin cambios al runtime.

No publicación, rebuild nativo, Codex ni A1/A2/A3/A4. Book Phase 10 no iniciado.
RDX3-RESULT-PROVENANCE-01 permanece OPEN / UNIMPLEMENTED / NOT WAIVED.
