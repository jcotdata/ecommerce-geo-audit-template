# MVP BRIEF — Radiografía E-Commerce & Territorial (Plantilla Genérica)

**Categoría:** Detección de fugas (principal) + Inteligencia de mercado territorial (secundaria)
**Ciclo:** Sprint Lean 72 horas (3 bloques) + Evaluación Día 15
**Entregable final (privado):** `output/pdf/analisis_ecommerce_template.pdf` (6 páginas, `8.5 × 11 in`)

## Flujo Feliz (Happy Path)
1. **Input:** URLs públicas del sitio e-commerce objetivo (`ejemplo-ecommerce.com.mx`) y listado en marketplace externo, datos públicos de INEGI DENUE (`SCIAN 468213` en ZMM) y Google PageSpeed Insights API v5 / CrUX.
2. **Proceso:** `src/collect_and_validate.py` → valida hallazgos con `Pydantic v2` en `data/processed/insights.json` (`verificado`, `parcial`, `descartado`) → `src/build_visuals.py` genera mapa territorial ZMM (radios 3 y 5 km) y gráficas a 300 DPI → `src/render_pdf.py` + `templates/report_template.html` compilan el PDF ejecutivo de 6 páginas (con **Plan 30–60–90 días** y pie discreto de GitHub en **Página 6**).
3. **Output:** PDF privado listo para envío directo junto con el CV.

## Stack Minimalista
- Python 3.13 local (Windows), `requests`, `pandas`, `Pydantic v2`, `matplotlib`/`seaborn` (300 DPI), `WeasyPrint` (con fallback a Chromium/Edge headless), JSON/CSV locales.

## Plan de 3 Bloques (QG2-L)
- **Bloque 1 (Esqueleto funcional):** `docs/PARKING_LOT.md`, `docs/MVP_BRIEF.md`, `src/collect_and_validate.py` (esquema `Pydantic v2` + recolección/validación con respaldo explícito), `data/processed/insights.json` y `src/build_visuals.py`.
- **Bloque 2 (Interfaz editorial + Telemetría):** `templates/report_template.html` (6 páginas, incluyendo Página 6 con Plan 30–60–90 días y pie metodológico), `src/render_pdf.py` y registro automático en `logs/telemetry_log.csv`.
- **Bloque 3 (Empaquetado y cierre):** Verificación visual/estructural del PDF de 6 páginas, `.gitignore` estricto para proteger datos privados de clientes, `README.md` genérico de la plantilla y entrega lista para envío.

## Métrica Estrella (Día 15 — QG4-L)
- **North Star:** Respuesta positiva o agenda de entrevista/llamada de revisión dentro de los 15 días posteriores al envío (objetivo binario: `>= 1` contacto efectivo).
- **Telemetría:** `logs/telemetry_log.csv` (`timestamp, version, category, verified_findings_count, partial_findings_count, discarded_count, pdf_size_kb, sent_date, reply_status`).

## Lista Negra
- Ver [PARKING_LOT.md](PARKING_LOT.md).
