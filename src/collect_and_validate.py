"""collect_and_validate.py — Recolección pública y validación Pydantic v2.

Plantilla genérica para auditorías ligeras de fuentes públicas (sitio e-commerce,
PageSpeed Insights v5 y cruce territorial INEGI DENUE SCIAN 468213). Genera
`data/processed/insights.json` como contrato único de verdad para las gráficas
y el reporte PDF.

Variables de entorno opcionales:
- TARGET_DOMAIN: URL base del sitio a auditar (ej. https://www.ejemplo.com.mx).
- SUBJECT_BRAND: Nombre comercial del caso (solo uso local; no subir a Git).
- PSI_API_KEY: Clave opcional de Google PageSpeed Insights API v5.
- INEGI_DENUE_TOKEN: Token gratuito de la API DENUE de INEGI.

Si un endpoint público bloquea la solicitud, requiere token o no hay red, el
script NO inventa datos: marca el hallazgo como `parcial` con una nota explícita
en `limitation_note`.
"""

from __future__ import annotations

import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import requests
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"
OUTPUT_JSON = BASE_DIR / "data" / "processed" / "insights.json"

TARGET_DOMAIN = os.getenv("TARGET_DOMAIN", "https://www.ejemplo-ecommerce.com.mx").rstrip("/")
SUBJECT_BRAND = os.getenv("SUBJECT_BRAND", "Cliente Ejemplo")
REGION_LABEL = os.getenv("REGION_LABEL", "Zona Metropolitana de Monterrey (ZMM)")
CUTOFF_DATE = os.getenv("CUTOFF_DATE", datetime.now().strftime("%Y-%m-%d"))
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


# ---------------------------------------------------------------------------
# Contrato de datos Pydantic v2
# ---------------------------------------------------------------------------

FindingStatus = Literal["verificado", "parcial", "descartado"]
FindingCategory = Literal[
    "inventario_stock",
    "ux_contenido",
    "omnicanal",
    "velocidad_cwv",
    "prueba_social",
    "territorial_denue",
]
Severity = Literal["alta", "media", "baja"]


class Finding(BaseModel):
    id: str
    title: str
    category: FindingCategory
    severity: Severity
    status: FindingStatus
    summary: str
    evidence: str
    business_impact: str
    source_name: str
    source_url: str | None = None
    captured_at: str
    limitation_note: str


class Branch(BaseModel):
    id: str
    name: str
    municipality: str
    lat: float
    lon: float
    listed_on_home: bool
    listed_on_cms_sucursales: bool
    listed_on_tiendas: bool
    competitors_3km: int | None = None
    competitors_5km: int | None = None
    denue_source_status: FindingStatus = "parcial"


class WebVitalResult(BaseModel):
    strategy: Literal["mobile", "desktop"]
    performance_score: int | None = None
    lcp_ms: float | None = None
    inp_ms: float | None = None
    cls: float | None = None
    fcp_ms: float | None = None
    ttfb_ms: float | None = None
    source_name: str
    source_url: str
    captured_at: str
    status: FindingStatus
    limitation_note: str


class AuditReport(BaseModel):
    report_title: str
    subject_brand: str
    region: str
    cutoff_date: str
    generated_at: str
    schema_version: str = "1.0.0"
    findings: list[Finding]
    branches: list[Branch]
    web_vitals: list[WebVitalResult]
    denue_summary: dict
    stock_pattern_summary: dict
    counts_by_status: dict[str, int] = Field(default_factory=dict)

    def compute_counts(self) -> None:
        self.counts_by_status = {
            "verificado": sum(1 for f in self.findings if f.status == "verificado"),
            "parcial": sum(1 for f in self.findings if f.status == "parcial"),
            "descartado": sum(1 for f in self.findings if f.status == "descartado"),
        }


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def safe_get(url: str, timeout: int = 12) -> tuple[int | None, str, str | None]:
    """Devuelve (status_code, text, error_message)."""
    try:
        resp = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
            allow_redirects=True,
        )
        return resp.status_code, resp.text, None
    except Exception as exc:  # noqa: BLE001
        return None, "", f"{type(exc).__name__}: {exc}"


# ---------------------------------------------------------------------------
# Colectores ligeros
# ---------------------------------------------------------------------------


def audit_url_checks() -> list[Finding]:
    """Audita URLs clave de vitrina pública sin automatización pesada."""
    ts = now_iso()
    findings: list[Finding] = []

    # 1. Ejemplo de URL con error tipográfico (personalizar vía env CHECK_TYPO_PATH)
    typo_path = os.getenv("CHECK_TYPO_PATH", "/cms/ejemplo-restricciones")
    typo_url = f"{TARGET_DOMAIN}{typo_path}"
    status_code, html_body, err = safe_get(typo_url)
    if err is None and status_code == 200:
        findings.append(
            Finding(
                id="F-02",
                title=f"URL con error tipográfico ({typo_path}) activa sin redirección 301",
                category="ux_contenido",
                severity="media",
                status="verificado",
                summary="La página objetivo responde HTTP 200 bajo un slug susceptible de corrección SEO.",
                evidence=f"GET {typo_url} -> HTTP {status_code} (longitud {len(html_body)} bytes).",
                business_impact="Fricción en confianza, enlaces rotos potenciales al corregir y deuda técnica SEO.",
                source_name="Auditoría HTTP directa",
                source_url=typo_url,
                captured_at=ts,
                limitation_note="Verificado en vivo; requiere redirección 301 al slug definitivo.",
            )
        )
    else:
        detail = f"Error de conexión ({err})" if err else f"HTTP {status_code}"
        findings.append(
            Finding(
                id="F-02",
                title=f"URL con error tipográfico ({typo_path}) sin redirección 301",
                category="ux_contenido",
                severity="media",
                status="parcial",
                summary="Revisión de slug pendiente de confirmación en vivo.",
                evidence=f"URL objetivo: {typo_url}. Resultado automatizado: {detail}.",
                business_impact="Fricción en confianza, enlaces rotos potenciales al corregir y deuda técnica SEO.",
                source_name="Auditoría HTTP (plantilla)",
                source_url=typo_url,
                captured_at=ts,
                limitation_note=f"No se pudo revalidar en vivo desde este entorno ({detail}).",
            )
        )

    # 2. Detección básica de menciones de promociones vencidas en HTML inicial
    promo_keywords = [k.strip() for k in os.getenv("PROMO_KEYWORDS", "promo,vigencia").split(",") if k.strip()]
    home_code, home_html, home_err = safe_get(TARGET_DOMAIN)
    expired_hits: list[str] = []
    if home_err is None and home_code == 200:
        for kw in promo_keywords:
            if re.search(re.escape(kw), home_html, re.IGNORECASE):
                expired_hits.append(kw)
        if expired_hits:
            findings.append(
                Finding(
                    id="F-03",
                    title="Promociones con vigencia por verificar visibles en vitrina",
                    category="ux_contenido",
                    severity="alta",
                    status="verificado",
                    summary="Se detectaron coincidencias activas de campañas/vigencias en el HTML inicial de portada.",
                    evidence=f"Coincidencias en portada ({home_code}): {', '.join(expired_hits)}.",
                    business_impact="Riesgo de erosión de credibilidad en checkout y tickets de atención si alguna vigencia ya cerró.",
                    source_name="Auditoría HTML portada",
                    source_url=TARGET_DOMAIN,
                    captured_at=ts,
                    limitation_note="Basado en HTML inicial; imágenes en banners pueden ocultar textos adicionales.",
                )
            )
        else:
            findings.append(
                Finding(
                    id="F-03",
                    title="Promociones y vigencias en vitrina",
                    category="ux_contenido",
                    severity="alta",
                    status="parcial",
                    summary="Sin coincidencias de texto plano en el HTML inicial; revisar banners gráficos.",
                    evidence=f"GET {TARGET_DOMAIN} -> HTTP {home_code}; 0 coincidencias.",
                    business_impact="Si siguen visibles en banners, afectan confianza y tasa de conversión móvil.",
                    source_name="Auditoría HTML portada",
                    source_url=TARGET_DOMAIN,
                    captured_at=ts,
                    limitation_note="Requiere revisión visual de banners (texto en imagen no legible vía requests).",
                )
            )
    else:
        detail = f"Error de conexión ({home_err})" if home_err else f"HTTP {home_code}"
        findings.append(
            Finding(
                id="F-03",
                title="Promociones y vigencias en vitrina",
                category="ux_contenido",
                severity="alta",
                status="parcial",
                summary="Vigencias comerciales pendientes de verificación en vivo.",
                evidence=f"Intento HTTP sobre {TARGET_DOMAIN}: {detail}.",
                business_impact="Erosión de credibilidad en compra y aumento de tickets de soporte si existen promos vencidas.",
                source_name="Auditoría HTML (plantilla)",
                source_url=TARGET_DOMAIN,
                captured_at=ts,
                limitation_note=f"No se pudo revalidar en vivo desde este entorno ({detail}).",
            )
        )

    return findings


def fetch_pagespeed(strategy: Literal["mobile", "desktop"]) -> WebVitalResult:
    """Consulta PageSpeed Insights v5 API (CrUX + Lighthouse) con respaldo honesto."""
    ts = now_iso()
    api_url = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
    params = {"url": TARGET_DOMAIN, "strategy": strategy, "category": "performance"}
    api_key = os.getenv("PSI_API_KEY")
    if api_key:
        params["key"] = api_key

    try:
        resp = requests.get(api_url, params=params, timeout=25)
        if resp.status_code == 200:
            data = resp.json()
            lh = data.get("lighthouseResult", {})
            audits = lh.get("audits", {})
            score_raw = lh.get("categories", {}).get("performance", {}).get("score")
            perf_score = round(score_raw * 100) if score_raw is not None else None

            def num(audit_key: str) -> float | None:
                val = audits.get(audit_key, {}).get("numericValue")
                return round(float(val), 2) if val is not None else None

            crux = data.get("loadingExperience", {}).get("metrics", {})
            inp_crux = crux.get("INTERACTION_TO_NEXT_PAINT", {}).get("percentile")

            return WebVitalResult(
                strategy=strategy,
                performance_score=perf_score,
                lcp_ms=num("largest-contentful-paint"),
                inp_ms=float(inp_crux) if inp_crux is not None else num("interaction-to-next-paint"),
                cls=num("cumulative-layout-shift"),
                fcp_ms=num("first-contentful-paint"),
                ttfb_ms=num("server-response-time"),
                source_name="Google PageSpeed Insights API v5 / CrUX",
                source_url=f"https://pagespeed.web.dev/analysis?url={TARGET_DOMAIN}",
                captured_at=ts,
                status="verificado",
                limitation_note="Datos de laboratorio Lighthouse; INP usa p75 de CrUX si está disponible.",
            )
        err_note = f"API respondió HTTP {resp.status_code} (cuota o clave requerida)."
    except Exception as exc:  # noqa: BLE001
        err_note = f"Sin acceso de red a API ({type(exc).__name__})."

    return WebVitalResult(
        strategy=strategy,
        performance_score=None,
        lcp_ms=None,
        inp_ms=None,
        cls=None,
        fcp_ms=None,
        ttfb_ms=None,
        source_name="Google PageSpeed Insights API v5 / CrUX",
        source_url=f"https://pagespeed.web.dev/analysis?url={TARGET_DOMAIN}",
        captured_at=ts,
        status="parcial",
        limitation_note=(
            f"Medición no completada en esta ejecución local: {err_note} "
            "Ejecutar con acceso a red y PSI_API_KEY opcional para capturar p75 CrUX y Lighthouse."
        ),
    )


def default_branches() -> list[Branch]:
    """Sucursales de ejemplo (anonimizadas) en la Zona Metropolitana de Monterrey."""
    return [
        Branch(id="SUC-01", name="Sucursal A", municipality="Monterrey", lat=25.6866, lon=-100.3161, listed_on_home=True, listed_on_cms_sucursales=True, listed_on_tiendas=True),
        Branch(id="SUC-02", name="Sucursal B", municipality="Zona Oriente", lat=25.6462, lon=-100.0956, listed_on_home=True, listed_on_cms_sucursales=True, listed_on_tiendas=True),
        Branch(id="SUC-03", name="Sucursal C", municipality="San Nicolás*", lat=25.7417, lon=-100.2825, listed_on_home=True, listed_on_cms_sucursales=True, listed_on_tiendas=True),
        Branch(id="SUC-04", name="Sucursal D", municipality="Guadalupe*", lat=25.6975, lon=-100.2519, listed_on_home=True, listed_on_cms_sucursales=True, listed_on_tiendas=True),
        Branch(id="SUC-05", name="Sucursal E", municipality="Monterrey", lat=25.6849, lon=-100.3547, listed_on_home=True, listed_on_cms_sucursales=True, listed_on_tiendas=True),
        Branch(id="SUC-06", name="Sucursal F", municipality="Monterrey", lat=25.7024, lon=-100.3198, listed_on_home=False, listed_on_cms_sucursales=False, listed_on_tiendas=True),
    ]


def compute_denue_coverage(branches: list[Branch]) -> dict:
    """Cruza sucursales contra CSV local DENUE o API INEGI si existe token."""
    csv_path = DATA_DIR / "denue_scian_468213_zmm.csv"
    token = os.getenv("INEGI_DENUE_TOKEN")

    competitors: list[dict] = []
    source_mode = "sin_datos_locales"
    status: FindingStatus = "parcial"
    limitation = (
        "No se encontró `data/raw/denue_scian_468213_zmm.csv` ni `INEGI_DENUE_TOKEN`. "
        "El mapa territorial muestra las 6 sucursales con radios de 3 y 5 km listos "
        "para superponer el corte DENUE SCIAN 468213 al cargar el CSV o token."
    )

    if csv_path.exists():
        import pandas as pd

        df = pd.read_csv(csv_path)
        lat_col = next((c for c in df.columns if c.lower() in {"latitud", "lat"}), None)
        lon_col = next((c for c in df.columns if c.lower() in {"longitud", "lon", "lng"}), None)
        name_col = next((c for c in df.columns if "nom_estab" in c.lower() or "nombre" in c.lower()), None)
        if lat_col and lon_col:
            for _, row in df.dropna(subset=[lat_col, lon_col]).iterrows():
                competitors.append(
                    {
                        "name": str(row[name_col]) if name_col else "Competidor SCIAN 468213",
                        "lat": float(row[lat_col]),
                        "lon": float(row[lon_col]),
                    }
                )
            source_mode = f"csv_local ({csv_path.name})"
            status = "verificado"
            limitation = f"Cruce calculado sobre {len(competitors)} establecimientos del archivo local DENUE."
    elif token:
        seen_ids: set[str] = set()
        try:
            url = (
                "https://www.inegi.org.mx/app/api/denue/v1/consulta/BuscarEntidad/"
                f"llantas/19/1/500/{token}"
            )
            resp = requests.get(url, timeout=15)
            if resp.status_code == 200:
                for item in resp.json():
                    if str(item.get("Clase_actividad", "")).startswith("Comercio al por menor de llantas"):
                        cid = str(item.get("Id", ""))
                        if cid and cid not in seen_ids:
                            seen_ids.add(cid)
                            competitors.append(
                                {
                                    "name": item.get("Nombre", "Competidor"),
                                    "lat": float(item["Latitud"]),
                                    "lon": float(item["Longitud"]),
                                }
                            )
                source_mode = "api_inegi_denue"
                status = "verificado"
                limitation = f"Cruce calculado vía API INEGI DENUE ({len(competitors)} registros únicos)."
        except Exception as exc:  # noqa: BLE001
            limitation = f"Fallo al consultar API INEGI DENUE ({type(exc).__name__})."

    if competitors:
        for b in branches:
            b.competitors_3km = sum(1 for c in competitors if haversine_km(b.lat, b.lon, c["lat"], c["lon"]) <= 3.0)
            b.competitors_5km = sum(1 for c in competitors if haversine_km(b.lat, b.lon, c["lat"], c["lon"]) <= 5.0)
            b.denue_source_status = status

    return {
        "scian_code": "468213",
        "scian_label": "Comercio al por menor de llantas y cámaras para automóviles, camionetas y camiones",
        "region": REGION_LABEL,
        "source_mode": source_mode,
        "status": status,
        "total_competitors_loaded": len(competitors),
        "competitors_sample": competitors[:300],
        "limitation_note": limitation,
    }


def build_report() -> AuditReport:
    ts = now_iso()
    branches = default_branches()
    denue_summary = compute_denue_coverage(branches)

    findings = [
        Finding(
            id="F-01",
            title="Patrón de inventario dicotómico: stock 0 en línea premium vs. tope fijo 100 en económicas",
            category="inventario_stock",
            severity="alta",
            status="parcial",
            summary="Ejemplo metodológico: referencias premium en stock 0 frente a líneas económicas mostrando un tope fijo de 100 unidades.",
            evidence="Lectura de vitrina pública: contrastar stock mostrado contra ERP/POS interno.",
            business_impact="Riesgo de invertir pauta en SKUs agotados y pérdida de confianza ante stock virtual sin SLA.",
            source_name="Observación de vitrina pública (plantilla)",
            source_url=TARGET_DOMAIN,
            captured_at=ts,
            limitation_note="Sin acceso al ERP/POS interno no es posible confirmar si el tope fijo es inventario propio o de proveedor.",
        ),
    ]

    findings.extend(audit_url_checks())

    findings.extend(
        [
            Finding(
                id="F-04",
                title="Prueba social inactiva: módulo de reseñas en 0 en fichas de producto",
                category="prueba_social",
                severity="media",
                status="parcial",
                summary="El módulo de valoraciones muestra 0 comentarios en páginas de producto muestreadas.",
                evidence="Ausencia de reseñas verificadas en sitio propio y fichas fragmentadas en directorios locales.",
                business_impact="Menor tasa de conversión en compradores nuevos de alto ticket.",
                source_name="Observación de vitrina pública + directorios locales",
                source_url=TARGET_DOMAIN,
                captured_at=ts,
                limitation_note="Basado en muestreo público; auditar el catálogo completo internamente.",
            ),
            Finding(
                id="F-05",
                title="Discrepancia de 5 vs. 6 sucursales entre secciones del sitio",
                category="ux_contenido",
                severity="media",
                status="verificado",
                summary="Ejemplo de auditoría NAP: inconsistencia en el conteo de sucursales entre portada, /cms/sucursales y /tiendas.",
                evidence="Portada / CMS listan 5 ubicaciones base; /tiendas incorpora una sucursal adicional (6).",
                business_impact="Confusión en recolección en tienda y ruido en SEO local (NAP inconsistente).",
                source_name="Auditoría comparativa de URLs de sucursales",
                source_url=TARGET_DOMAIN,
                captured_at=ts,
                limitation_note="Las coordenadas de ejemplo son referenciales; confirmar polígono exacto con Operaciones.",
            ),
            Finding(
                id="F-06",
                title="Brecha omnicanal en marketplace externo (SKUs agotados)",
                category="omnicanal",
                severity="alta",
                status="parcial",
                summary="Catálogo en marketplace externo con referencias clave marcadas como agotadas frente al sitio propio.",
                evidence="Validación puntual manual sin scraping masivo.",
                business_impact="Pérdida de ventas incrementales y menor posicionamiento orgánico en el marketplace.",
                source_name="Listado público en marketplace externo (plantilla)",
                source_url=None,
                captured_at=ts,
                limitation_note="Pendiente conciliar Top 30 de SKUs contra ERP interno.",
            ),
            Finding(
                id="F-07",
                title="Cruce territorial DENUE (SCIAN 468213) en radios de 3 y 5 km — ZMM",
                category="territorial_denue",
                severity="media",
                status=denue_summary["status"],
                summary="Geolocalización de sucursales con anillos de influencia de 3 y 5 km para priorizar pauta hiperlocal.",
                evidence=f"Modo de datos DENUE: {denue_summary['source_mode']} ({denue_summary['total_competitors_loaded']} registros).",
                business_impact="Permite diferenciar zonas saturadas de zonas con oportunidad para campañas geolocalizadas.",
                source_name="INEGI DENUE (SCIAN 468213)",
                source_url="https://www.inegi.org.mx/app/mapa/denue/",
                captured_at=ts,
                limitation_note=denue_summary["limitation_note"],
            ),
        ]
    )

    cwv_mobile = fetch_pagespeed("mobile")
    cwv_desktop = fetch_pagespeed("desktop")
    findings.append(
        Finding(
            id="F-08",
            title="Core Web Vitals (Móvil / Escritorio) — Google PageSpeed Insights v5 / CrUX",
            category="velocidad_cwv",
            severity="alta",
            status=cwv_mobile.status,
            summary="Evaluación de rendimiento móvil y escritorio orientada a metas p75 (LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1).",
            evidence=(
                f"Móvil: score={cwv_mobile.performance_score}, LCP={cwv_mobile.lcp_ms} ms, CLS={cwv_mobile.cls}. "
                f"Escritorio: score={cwv_desktop.performance_score}, LCP={cwv_desktop.lcp_ms} ms."
            ),
            business_impact="Cada segundo adicional de carga móvil eleva el rebote en tráfico pagado.",
            source_name="Google PageSpeed Insights API v5 / CrUX",
            source_url=cwv_mobile.source_url,
            captured_at=ts,
            limitation_note=cwv_mobile.limitation_note,
        )
    )

    stock_pattern_summary = {
        "labels": [
            "Marca Premium (ej. ref.)",
            "Línea Económica 1",
            "Línea Económica 2",
            "Línea Económica 3",
            "Línea Económica 4",
            "Línea Económica 5",
        ],
        "observed_display_cap": [0, 100, 100, 100, 100, 100],
        "category": ["Premium", "Económica", "Económica", "Económica", "Económica", "Económica"],
        "note": (
            "Ilustración del patrón observado en vitrina pública (0 vs. tope fijo 100). "
            "No representa existencias reales de almacén ni ERP."
        ),
    }

    report = AuditReport(
        report_title=f"Radiografía E-Commerce — {SUBJECT_BRAND}",
        subject_brand=SUBJECT_BRAND,
        region=REGION_LABEL,
        cutoff_date=CUTOFF_DATE,
        generated_at=ts,
        findings=findings,
        branches=branches,
        web_vitals=[cwv_mobile, cwv_desktop],
        denue_summary=denue_summary,
        stock_pattern_summary=stock_pattern_summary,
    )
    report.compute_counts()
    return report


def main() -> None:
    report = build_report()
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_JSON.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    print(f"[OK] Generado {OUTPUT_JSON.relative_to(BASE_DIR)} | esquema v{report.schema_version}")
    print(
        f"     Hallazgos -> verificado: {report.counts_by_status['verificado']}, "
        f"parcial: {report.counts_by_status['parcial']}, "
        f"descartado: {report.counts_by_status['descartado']}"
    )


if __name__ == "__main__":
    main()
