# Directory Update Log

## 2026-08-23
* **Consolidación**: migrados a references — cli-commands (←docs/command.md), runtime-state (←docs/context.md), dx-cookbook (←dx-guide+cookbook), tutorials cap1-8+plan (conservados por decisión human:carlos); sources de 6 concepts actualizados a bundle-relative; docs-map reescrito; **docs/ eliminada** (git rm).
* **Spec**: added `/specs/consolidate-docs.md` — migrar 3 references al bundle y eliminar docs/ (decisión human:carlos: context es la memoria principal); revoca cláusula del spec de onboarding.
* **Implement**: añadidos 7 conceptos — overview, hierarchy, schemas, serialization, cli-core, mcp-compiler, adk-compiler (+ docs-map); index.md hub completo; verificado features ADK vs adk_generator.py.
* **Spec**: added `/specs/okf-onboarding-daedalus.md` (sesión docs de onboarding; 8 conceptos planeados).
* **Creation**: bundle bootstrapped via `wf.py init-bundle`.
