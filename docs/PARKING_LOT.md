# PARKING LOT — Radiografía E-Commerce & Territorial (Plantilla Genérica)

> **Regla Lean (PMBOK® 8 Tailored — QG1-L):** Todo elemento fuera del Flujo Feliz v0.1 entra aquí y **NO se programa** durante el sprint de 72 horas.

## Pospuesto a v0.2
- **Benchmark manual de precios:** Comparativa de 12–15 referencias clave frente a competidores regionales y marketplaces líderes.
- **Cruce macro de demanda vehicular:** Integración de indicadores públicos estatales/nacionales vs. mix de inventario.
- **Radar de pauta y voz del cliente:** Revisión de bibliotecas públicas de anuncios y análisis de reseñas 1–3 estrellas en mapas con muestreo de Cochran.
- **Scorecard automatizado:** Matriz de selección (1–5) y auditoría Guía vs. vFinal en código.
- **Automatización reutilizable / empaquetado de producto:** CLI parametrizable multi-cliente, suite de pruebas e interfaz web.

## Descartado (Prohibido Programar)
- Scraping automático o consumo no autorizado de endpoints genéricos de marketplaces externos.
- Publicación pública de PDFs o resultados con el nombre de cualquier cliente sin autorización expresa (este repositorio de GitHub `ecommerce-geo-audit-template` solo aloja la plantilla metodológica genérica y anonimizada).

## Ideas / Atajos Registrados Durante el Sprint
- **Atajo Lean PDF (Windows):** `WeasyPrint` requiere DLLs externas de GTK/Pango (`libgobject-2.0-0`) no instaladas por defecto en Windows. Se implementó respaldo automático a `msedge.exe --headless=new --print-to-pdf` en `src/render_pdf.py` para no bloquear la entrega. Si se desea usar exclusivamente `WeasyPrint` en v0.2, instalar GTK3 Runtime en Windows.
