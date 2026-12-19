"""render_pdf.py — Compila el PDF editorial de 6 páginas y registra telemetría.

Lee `data/processed/insights.json`, inserta métricas y rutas a los gráficos 300 DPI dentro de
`templates/report_template.html`, compila `output/pdf/analisis_ecommerce_template.pdf`
mediante WeasyPrint (o fallback Chromium/Edge headless) y agrega una fila a `logs/telemetry_log.csv`.
"""

from __future__ import annotations

import csv
import html
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSIGHTS_PATH = BASE_DIR / "data" / "processed" / "insights.json"
TEMPLATE_PATH = BASE_DIR / "templates" / "report_template.html"
RENDERED_HTML = BASE_DIR / "output" / "html" / "report_rendered.html"
ASSETS_DIR = BASE_DIR / "output" / "figures"
OUTPUT_PDF = BASE_DIR / "output" / "pdf" / "analisis_ecommerce_template.pdf"
TELEMETRY_CSV = BASE_DIR / "logs" / "telemetry_log.csv"

REPORT_VERSION = "0.1.0"
REPORT_CATEGORY = "deteccion_fugas+inteligencia_territorial"


def fmt_ms_or_s(val: float | None, as_seconds: bool = False) -> str:
    if val is None:
        return "N/D"
    if as_seconds:
        return f"{val / 1000:.2f} s"
    return f"{val:.0f} ms"


def badge_class(status: str) -> str:
    mapping = {
        "verificado": "badge-verificado",
        "parcial": "badge-parcial",
        "descartado": "badge-descartado",
    }
    return mapping.get(status, "badge-parcial")


def build_html(data: dict) -> str:
    template = TEMPLATE_PATH.read_text(encoding="utf-8")

    findings_by_id = {f["id"]: f for f in data["findings"]}
    counts = data["counts_by_status"]

    # Filas Core Web Vitals
    cwv_rows_parts: list[str] = []
    cwv_limitation = "Sin observaciones adicionales."
    for wv in data["web_vitals"]:
        strategy_label = "Móvil" if wv["strategy"] == "mobile" else "Escritorio"
        score_str = f"{wv['performance_score']}/100" if wv["performance_score"] is not None else "N/D"
        cls_str = f"{wv['cls']:.3f}" if wv["cls"] is not None else "N/D"
        cwv_rows_parts.append(
            f"<tr>"
            f"<td><strong>{strategy_label}</strong></td>"
            f"<td>{score_str}</td>"
            f"<td>{fmt_ms_or_s(wv['lcp_ms'], as_seconds=True)}</td>"
            f"<td>{fmt_ms_or_s(wv['inp_ms'])}</td>"
            f"<td>{cls_str}</td>"
            f"<td>{fmt_ms_or_s(wv['ttfb_ms'])}</td>"
            f"<td><span class='badge {badge_class(wv['status'])}'>{html.escape(wv['status'])}</span></td>"
            f"</tr>"
        )
        if wv["strategy"] == "mobile":
            cwv_limitation = wv["limitation_note"]

    # Filas sucursales ZMM
    branch_rows_parts: list[str] = []
    for b in data["branches"]:
        home_txt = "Sí" if b["listed_on_home"] and b["listed_on_cms_sucursales"] else "No (ausente)"
        tiendas_txt = "Sí" if b["listed_on_tiendas"] else "No"
        if b.get("competitors_3km") is not None:
            denue_txt = f"{b['competitors_3km']} / {b['competitors_5km']} comp."
        else:
            denue_txt = "Pendiente CSV/token"
        branch_rows_parts.append(
            f"<tr>"
            f"<td class='mono'>{html.escape(b['id'])}</td>"
            f"<td><strong>{html.escape(b['name'])}</strong></td>"
            f"<td>{html.escape(b['municipality'])}</td>"
            f"<td>{home_txt}</td>"
            f"<td>{tiendas_txt}</td>"
            f"<td>{denue_txt}</td>"
            f"</tr>"
        )

    replacements = {
        "{{cutoff_date}}": html.escape(data["cutoff_date"]),
        "{{schema_version}}": html.escape(data["schema_version"]),
        "{{total_findings}}": str(len(data["findings"])),
        "{{count_verificado}}": str(counts.get("verificado", 0)),
        "{{count_parcial}}": str(counts.get("parcial", 0)),
        "{{count_descartado}}": str(counts.get("descartado", 0)),
        "{{status_f02}}": html.escape(findings_by_id["F-02"]["status"]),
        "{{badge_f02}}": badge_class(findings_by_id["F-02"]["status"]),
        "{{status_f03}}": html.escape(findings_by_id["F-03"]["status"]),
        "{{badge_f03}}": badge_class(findings_by_id["F-03"]["status"]),
        "{{img_stock_pattern}}": (ASSETS_DIR / "fig_stock_pattern.png").resolve().as_uri(),
        "{{img_branch_consistency}}": (ASSETS_DIR / "fig_branch_consistency.png").resolve().as_uri(),
        "{{img_zmm_map}}": (ASSETS_DIR / "fig_zmm_map.png").resolve().as_uri(),
        "{{cwv_rows}}": "\n".join(cwv_rows_parts),
        "{{cwv_limitation}}": html.escape(cwv_limitation),
        "{{branch_rows}}": "\n".join(branch_rows_parts),
        "{{denue_source_mode}}": html.escape(data["denue_summary"]["source_mode"]),
        "{{denue_limitation}}": html.escape(data["denue_summary"]["limitation_note"]),
    }

    rendered = template
    for key, val in replacements.items():
        rendered = rendered.replace(key, val)
    return rendered


def append_telemetry(data: dict, pdf_size_kb: float) -> None:
    TELEMETRY_CSV.parent.mkdir(parents=True, exist_ok=True)
    counts = data["counts_by_status"]
    headers = [
        "timestamp",
        "version",
        "category",
        "verified_findings_count",
        "partial_findings_count",
        "discarded_count",
        "pdf_size_kb",
        "sent_date",
        "reply_status",
    ]
    file_exists = TELEMETRY_CSV.exists()
    with TELEMETRY_CSV.open("a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(headers)
        writer.writerow(
            [
                datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
                REPORT_VERSION,
                REPORT_CATEGORY,
                counts.get("verificado", 0),
                counts.get("parcial", 0),
                counts.get("descartado", 0),
                f"{pdf_size_kb:.1f}",
                "",
                "pendiente_envio",
            ]
        )


def find_chromium_binary() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if Path(path).exists():
            return path
    for name in ("msedge", "chrome", "chromium"):
        found = shutil.which(name)
        if found:
            return found
    return None


def compile_pdf(rendered_html: str) -> str:
    """Compila usando WeasyPrint; si faltan DLLs GTK en Windows, usa Edge/Chrome headless."""
    RENDERED_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    RENDERED_HTML.write_text(rendered_html, encoding="utf-8")
    try:
        from weasyprint import HTML as WeasyHTML

        WeasyHTML(string=rendered_html, base_url=str(BASE_DIR)).write_pdf(str(OUTPUT_PDF))
        return "weasyprint"
    except Exception as exc:  # noqa: BLE001
        browser = find_chromium_binary()
        if not browser:
            raise RuntimeError(
                f"WeasyPrint no pudo cargar ({exc}) y no se encontró Edge/Chrome."
            ) from exc
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={OUTPUT_PDF}",
            RENDERED_HTML.resolve().as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return f"chromium_fallback ({Path(browser).name})"


def main() -> None:
    if not INSIGHTS_PATH.exists():
        raise FileNotFoundError("Falta insights.json. Ejecuta primero collect_and_validate.py")
    data = json.loads(INSIGHTS_PATH.read_text(encoding="utf-8"))
    rendered_html = build_html(data)
    engine = compile_pdf(rendered_html)
    pdf_size_kb = OUTPUT_PDF.stat().st_size / 1024.0
    append_telemetry(data, pdf_size_kb)
    print(f"[OK] PDF generado ({engine}) -> {OUTPUT_PDF.name} ({pdf_size_kb:.1f} KB)")
    print(f"[OK] Telemetría registrada -> {TELEMETRY_CSV.name}")


if __name__ == "__main__":
    main()
