# ROADMAP — `ecommerce-geo-audit-template`

> **Marco de gestión:** PMBOK® 8ª Edición adaptado (Lean 72h → Medición Día 15 → Decisión v0.2 / V1.0).  
> **Regla de privacidad:** Este repositorio público (`github.com/jcotdata/ecommerce-geo-audit-template`) contiene **únicamente** la plantilla metodológica genérica y anonimizada (`src/`, `templates/`, `docs/`, `README.md`, `requirements.txt`). Los datos y entregables privados de cada caso (`data/`, `output/`, `logs/`, `*.pdf`) están excluidos en `.gitignore`.

---

## Fase 1 — MVP v0.1 (Sprint 72h) ✅ *Completado*

| Bloque | Entregable | Estado |
| :--- | :--- | :---: |
| QG1-L | `docs/PARKING_LOT.md`, `docs/MVP_BRIEF.md` y `.gitignore` estricto | ✅ Listo |
| Bloque 1 | `src/collect_and_validate.py` + contrato `Pydantic v2` (`insights.json`) | ✅ Listo |
| Bloque 1 | `src/build_visuals.py` → 3 visuales a 300 DPI (`output/figures/`) | ✅ Listo |
| Bloque 2 | `templates/report_template.html` (6 páginas + Plan 30–60–90 días + pie `jcotdata`) | ✅ Listo |
| Bloque 3 | `src/render_pdf.py` → PDF 6 páginas (`output/pdf/`) + `logs/telemetry_log.csv` | ✅ Listo |
| Cierre técnico | Repositorio público anonimizado y configurado para `jcotdata/ecommerce-geo-audit-template` | ✅ Listo |

### Pendientes opcionales antes de cada envío privado (sin agregar scope)
- [ ] **Opcional (`F-07`):** Cargar `data/raw/denue_scian_468213_zmm.csv` o `INEGI_DENUE_TOKEN` y re-ejecutar pipeline.
- [ ] **Opcional (`F-08`):** Definir `PSI_API_KEY` (para evitar `HTTP 429` en PageSpeed API v5) y re-ejecutar pipeline.
- [ ] **QA visual final:** Confirmar lectura limpia de las 6 páginas del PDF en móvil y escritorio.
- [ ] **Mensaje breve de envío:** Redactar copy final para enviar junto con el CV y el PDF privado.

---

## Fase 2 — Lanzamiento y Medición (Días 1–15 | QG4-L)

- **Acción:** Enviar el PDF privado de 6 páginas + CV + mensaje breve al contacto objetivo.
- **Instrumentación:** Registrar `sent_date` y actualizar `reply_status` en `logs/telemetry_log.csv`.
- **Congelamiento Lean:** **Prohibido** programar nuevas features durante la ventana de medición de 15 días.
- **Métrica Estrella (North Star):** `>= 1` contacto efectivo (respuesta positiva o agenda de entrevista/llamada de revisión).

---

## Fase 3 — Veredicto MVP (Día 19 | QG5-L)

Con base en los datos reales del Día 15, tomar una única decisión:
- **ESCALAR / CONTINUAR:** Activar `project-manager-pmbok8` para formalizar alcance V1.0 (multi-cliente o auditoría profunda).
- **ITERAR (1 ciclo):** Ajustar narrativa, evidencia (`F-07`/`F-08`) o canal de contacto.
- **PAUSAR / ARCHIVAR:** Conservar la plantilla genérica en GitHub como pieza de portafolio técnico.

---

## Fase 4 — Backlog v0.2 (solo si hay veredicto favorable)

*(Extraído de `docs/PARKING_LOT.md` — fuera de alcance actual)*
1. Benchmark manual de precios de 12–15 referencias clave frente a competidores y marketplaces.
2. Cruce macro de demanda vehicular (fuentes públicas oficiales) vs. mix de inventario.
3. Radar de pauta en bibliotecas públicas de anuncios y análisis de reseñas 1–3 estrellas en mapas (muestreo de Cochran).
4. Scorecard automatizado (1–5) y auditoría Guía vs. vFinal en código.
5. Parametrización CLI multi-cliente para reutilizar la plantilla en otras empresas/vacantes.
6. Instalación de runtime GTK3/Pango en Windows (para usar `WeasyPrint` nativo además del fallback a Chromium/Edge headless).

---

## Fase 5 — Prohibiciones Permanentes

- **NO** hacer scraping automático ni consumir endpoints genéricos no autorizados de marketplaces externos.
- **NO** publicar PDFs, `insights.json` ni resultados con el nombre de ningún cliente sin autorización expresa.
