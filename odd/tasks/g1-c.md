# G1-C — Local scientific SVG export
research/g0 · ask-on-risk · ~540 authored lines (implementation plus documentation closure) · python3 -B -m unittest discover -s tests -v

## Specs
S1. Construí exclusivamente un visualizador científico local utilizando los lectores existentes y las observaciones reales conservadas.
S2. Wind: espectrograma relativo por índice de canal, tiempo nominal UTC y ceros enmascarados.
S3. GOES: curvas temporales por banda, irradiancia en W/m² y registros flagged excluidos.
S4. Mostrar procedencia, unidades, cobertura, faltantes e incertidumbres.
S5. Permitir exportación local reproducible de las visualizaciones.
S6. Utilizá la solución gráfica más simple viable. Sin datos sintéticos como evidencia, nuevas descargas instrumentales, calibración absoluta, detección automática, correlaciones ni infraestructura web compleja.
S7. Regresión completa, inspección visual, revisión independiente y checkpoint.
S8. Commit separado y push tras auditoría satisfactoria. No publicar datos originales ni gráficos derivados sin verificar sus condiciones de uso.
S9. Sin merge ni inicio de G2.

## Tasks
- T1 S1-S9 worker renderer/tests/docs, parent real-data/visual/independent audit/checkpoint done; implementation dc0fe1c, closure in this commit

## Log
L1:
# SPACEFIELD — G1-C: First Scientific Visualization

G1-B aceptado y publicado en `d157862`.

Construí exclusivamente un visualizador científico local utilizando los lectores existentes y las observaciones reales conservadas.

- Wind: espectrograma relativo por índice de canal, tiempo nominal UTC y ceros enmascarados.
- GOES: curvas temporales por banda, irradiancia en W/m² y registros flagged excluidos.
- Mostrar procedencia, unidades, cobertura, faltantes e incertidumbres.
- Permitir exportación local reproducible de las visualizaciones.

Utilizá la solución gráfica más simple viable. Sin datos sintéticos como evidencia, nuevas descargas instrumentales, calibración absoluta, detección automática, correlaciones ni infraestructura web compleja.

Regresión completa, inspección visual, revisión independiente y checkpoint.

Commit separado y push tras auditoría satisfactoria. No publicar datos originales ni gráficos derivados sin verificar sus condiciones de uso.

Sin merge ni inicio de G2.

L2: Choose static SVG with embedded lossless PNG heatmap (stdlib encoding), no frontend or mockups. Outputs ignored under .g0/. No runtime dependencies added. Separate plots/dates; no physical frequency or cross-instrument alignment. Existing readers unchanged. Scientific export, not UI design/artboards.

L3: Renderer missing-module RED then 5/5 focused GREEN; full regression 29/29 (parent 3.910 s; independent 3.926 s). Both real exports byte-reproducible, numerical pixel/curve checks and pilot visual inspection passed. Existing readers/evidence unchanged. Two native approvals (workspace then committed selector), no findings: review-4d09860aee8eafea and review-0cf8be579bfd142c. Implementation dc0fe1c; passive checkpoint closure follows separately. All graphics remain ignored; terms verified only as general policies, no graphic publication authorized. No downloads or G2. Risk: none.
