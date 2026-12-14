# G1-B — Scientific Data Import
research/g0 · ask-on-risk · ~470 lines (single local work unit; no PR requested) · python3 -B -m unittest discover -s tests -v

## Specs
S1. Auditá, commiteá y publicá G1-A preservando su independencia histórica.
S2. Lectores locales reproducibles de GOES y Wind.
S3. Validación de integridad, dimensiones, procedencia y metadatos.
S4. GOES: filtrado de calidad por banda y conservación de unidades.
S5. Wind: índices espectrales, enmascaramiento de ceros y tiempos nominales explícitos.
S6. Preservar valores originales e incertidumbres científicas.
S7. Ejecutá pruebas de regresión, validación sobre observaciones reales y revisión independiente.
S8. Commit separado y checkpoint. Push únicamente tras auditoría satisfactoria.
S9. Sin nuevas descargas instrumentales, calibración absoluta, frontend, detección de eventos, correlaciones ni inicio de G1-C.

## Tasks
- T1 S1 parent done 8797773 (passive, not due, pushed)
- T2 S2–S9 worker + independent review + parent checkpoint/audit done; G1-B work-unit commit (this commit)

## Log
L1:
# SPACEFIELD — G1-B: Scientific Data Import

G1-A aceptado con GO condicionado para inspección descriptiva.

Auditá, commiteá y publicá G1-A preservando su independencia histórica.

Implementá exclusivamente G1-B:

- Lectores locales reproducibles de GOES y Wind.
- Validación de integridad, dimensiones, procedencia y metadatos.
- GOES: filtrado de calidad por banda y conservación de unidades.
- Wind: índices espectrales, enmascaramiento de ceros y tiempos nominales explícitos.
- Preservar valores originales e incertidumbres científicas.

Ejecutá pruebas de regresión, validación sobre observaciones reales y revisión independiente.

Commit separado y checkpoint. Push únicamente tras auditoría satisfactoria.

Sin nuevas descargas instrumentales, calibración absoluta, frontend, detección de eventos, correlaciones ni inicio de G1-C.

L2: G1-A published 8797773. G1-B test-first: missing-module RED, duplicate-time RED and dimensions/CLI RED, then 24/24 GREEN. Parent isolated staged-tree suite and full real-original/mask comparisons passed; independent S2–S7/S9 PASS. No shared G0 code changed, so differential CLI check not applicable. Risk: none. Publication audit passed; delivery is one ~470-line work unit, no PR or merge. Native assessment medium, not due (under_budget); committed-range assessment precedes push. Budget unchanged: 93753554 remaining. G1-C is not authorized.
