# SPACEFIELD G0-H
Baseline c4b3f75 on research/g0. One commit for all tasks.

## Specs
S1. “Limitar los bytes descomprimidos durante el streaming, abortando de forma segura ante excesos.”
S2. “Eliminar la fecha hardcodeada de Wind y verificar su consistencia con los metadatos de origen.”
S3. “Incorporar pruebas de fallos de adquisición, respuestas HTTP inválidas y prevención de manifiestos exitosos ante ejecuciones incompletas.”
S4. “Auditar el historial publicado y reforzar la exclusión de datasets originales, temporales y credenciales.”
S5. “Preservá la evidencia de G0 y sus incertidumbres científicas.” “Ejecutá regresión completa, revisión independiente y actualizá el checkpoint.”

## Tasks
T1 S4 inline — audit history and exclusions — checked (3 commits, 17 blobs, 12 ignore probes); same G0-H commit
T2 S1–S3 worker + inline — harden and test — 17 tests passed, same G0-H commit
T3 S5 independent verification + inline — regression and checkpoint in the same commit; delivery gated on satisfactory audit.

T1–T3 commit: `fix: bound Wind decoding and harden G0 acquisition evidence` (`git log -1 --format=%H -- odd/tasks/g0-h.md`).

## Log
L1:
# SPACEFIELD — G0-H: Hardening instrumental

G0 cerrado con CONDITIONAL GO y respaldado en `origin/research/g0` (`c4b3f75`).

Ejecutá exclusivamente:

1. Limitar los bytes descomprimidos durante el streaming, abortando de forma segura ante excesos.
2. Eliminar la fecha hardcodeada de Wind y verificar su consistencia con los metadatos de origen.
3. Incorporar pruebas de fallos de adquisición, respuestas HTTP inválidas y prevención de manifiestos exitosos ante ejecuciones incompletas.
4. Auditar el historial publicado y reforzar la exclusión de datasets originales, temporales y credenciales.

Preservá la evidencia de G0 y sus incertidumbres científicas.

Ejecutá regresión completa, revisión independiente y actualizá el checkpoint.

**Criterio de cierre:** advertencias técnicas resueltas, pruebas PASS, evidencia intacta y árbol limpio.

Realizá un commit independiente, push a `research/g0` y verificá la sincronización remota, únicamente si la auditoría es satisfactoria.

Sin merge, squash, nuevas funcionalidades ni inicio de G1.

Mínima complejidad. Máxima confiabilidad instrumental.
