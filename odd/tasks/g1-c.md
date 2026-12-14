# G1-C — Local scientific SVG export
research/g0 · ask-on-risk · ~350 lines forecast · python3 -B -m unittest discover -s tests -v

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
- T1 S1-S9 worker renderer/tests/docs, parent real-data/visual/independent audit/checkpoint in progress; commit pending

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
