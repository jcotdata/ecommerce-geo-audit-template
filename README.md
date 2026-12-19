# `ecommerce-geo-audit-template`

Plantilla metodológica ligera en Python para diagnósticos **e-commerce** y **cobertura territorial** usando fuentes públicas verificables:

- Auditoría HTTP ligera de vitrina pública (estado de URLs, vigencias, consistencia de sucursales).
- Rendimiento web vía **Google PageSpeed Insights API v5 / CrUX**.
- Cruce geoespacial en radios de **3 y 5 km** usando **INEGI DENUE (`SCIAN 468213`)**.
- Contrato único de hallazgos validado con **Pydantic v2** (`verificado`, `parcial`, `descartado`).
- Visuales a **300 DPI** (`matplotlib` / `seaborn`) y compilación editorial a PDF (`WeasyPrint` con respaldo automático a Chromium/Edge headless en Windows).
- Telemetría de seguimiento en `logs/telemetry_log.csv`.

> **Privacidad:** `.gitignore` excluye por completo `data/`, `output/`, `logs/` y `*.pdf` para garantizar que ningún diagnóstico privado o nombre de cliente se publique por accidente en GitHub.

## Arquitectura de carpetas

```text
ecommerce-geo-audit-template/
├── .gitignore
├── README.md
├── requirements.txt
├── docs/                                  # Documentación de gestión Lean
│   ├── MVP_BRIEF.md
│   └── PARKING_LOT.md
├── src/                                   # Código fuente reutilizable
│   ├── collect_and_validate.py            # Recolección + esquema Pydantic v2
│   ├── build_visuals.py                   # Mapa ZMM y gráficas a 300 DPI
│   └── render_pdf.py                      # Compilación PDF + telemetría
├── templates/                             # Plantillas editoriales HTML/CSS
│   └── report_template.html               # 6 páginas (8.5 × 11 in) + Plan 30–60–90
├── data/                                  # [Ignorado en Git]
│   ├── raw/                               # CSVs opcionales (ej. denue_scian_468213_zmm.csv)
│   └── processed/
│       └── insights.json                  # Contrato único validado
├── output/                                # [Ignorado en Git]
│   ├── figures/                           # PNGs a 300 DPI
│   ├── html/                              # HTML renderizado intermedio
│   └── pdf/                               # PDF ejecutivo final (6 páginas)
└── logs/                                  # [Ignorado en Git]
    └── telemetry_log.csv                  # Seguimiento de corridas y Día 15
```

## Flujo de ejecución local (desde la raíz)

```powershell
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. (Opcional) Variables de entorno para datos en vivo
# $env:PSI_API_KEY="TU_API_KEY_PAGESPEED"
# $env:INEGI_DENUE_TOKEN="TU_TOKEN_INEGI_DENUE"
# O colocar un CSV local en: data/raw/denue_scian_468213_zmm.csv

# 3. Recolección y validación Pydantic v2 -> data/processed/insights.json
python src/collect_and_validate.py

# 4. Gráficas y mapa territorial a 300 DPI -> output/figures/*.png
python src/build_visuals.py

# 5. Compilación de PDF de 6 páginas + registro en logs/telemetry_log.csv
python src/render_pdf.py
```
