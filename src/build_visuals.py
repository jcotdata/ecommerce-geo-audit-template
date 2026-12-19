"""build_visuals.py — Generación de mapa territorial ZMM y gráficas a 300 DPI.

Lee exclusivamente `insights.json` (contrato único Pydantic v2) y exporta
imágenes PNG de 300 DPI en `assets/generated/` listas para incrustarse en
`report_template.html`.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parent.parent
INSIGHTS_PATH = BASE_DIR / "data" / "processed" / "insights.json"
OUT_DIR = BASE_DIR / "output" / "figures"

# Paleta ejecutiva sobria (alto contraste en impresión y lectura móvil)
NAVY = "#0F2744"
SLATE = "#334155"
MUTED = "#64748B"
LIGHT_BG = "#F8FAFC"
BORDER = "#CBD5E1"
ALERT_RED = "#B91C1C"
AMBER = "#B45309"
TEAL = "#0F766E"
BLUE_ACCENT = "#1D4ED8"

sns.set_theme(style="whitegrid", font="DejaVu Sans")


def load_insights() -> dict:
    if not INSIGHTS_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró {INSIGHTS_PATH.name}. Ejecuta primero: python collect_and_validate.py"
        )
    return json.loads(INSIGHTS_PATH.read_text(encoding="utf-8"))


def plot_stock_pattern(data: dict) -> Path:
    """Gráfica 1: Patrón de vitrina — stock 0 (línea premium) vs. tope fijo 100."""
    sp = data["stock_pattern_summary"]
    labels = sp["labels"]
    values = sp["observed_display_cap"]
    colors = [ALERT_RED if v == 0 else BLUE_ACCENT for v in values]

    fig, ax = plt.subplots(figsize=(7.6, 3.3), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor(LIGHT_BG)

    y = np.arange(len(labels))
    bars = ax.barh(y, values, color=colors, height=0.58, edgecolor="none", zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9, fontweight="bold", color=SLATE)
    ax.invert_yaxis()
    ax.set_xlim(-2, 118)
    ax.set_xlabel("Unidades mostradas en vitrina pública (patrón observado, no ERP)", fontsize=8.5, color=MUTED)
    fig.suptitle(
        "Patrón de stock en vitrina: 0 en referencias premium vs. tope fijo 100 en líneas económicas",
        fontsize=9.6,
        fontweight="bold",
        color=NAVY,
        x=0.02,
        y=0.96,
        ha="left",
    )

    for bar, val in zip(bars, values):
        if val == 0:
            ax.text(2.5, bar.get_y() + bar.get_height() / 2, "0 (Agotado / sin stock)", va="center", ha="left", fontsize=8.5, fontweight="bold", color=ALERT_RED)
        else:
            ax.text(val + 1.8, bar.get_y() + bar.get_height() / 2, "100 (Tope fijo)", va="center", ha="left", fontsize=8.5, fontweight="bold", color=BLUE_ACCENT)

    ax.axvline(100, color=AMBER, linestyle="--", linewidth=1.0, alpha=0.7, zorder=2)
    ax.grid(axis="x", linestyle=":", color=BORDER, zorder=0)
    ax.grid(axis="y", visible=False)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color(BORDER)
    ax.spines["bottom"].set_color(BORDER)

    fig.text(
        0.02,
        0.02,
        "Fuente: Observación pública de vitrina (sitio objetivo). Estado: parcial — requiere validación contra ERP/POS interno.",
        fontsize=6.8,
        color=MUTED,
        style="italic",
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.90])
    out = OUT_DIR / "fig_stock_pattern.png"
    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    return out


def plot_branch_consistency(data: dict) -> Path:
    """Gráfica 2: Matriz de presencia de sucursales (5 vs. 6 ubicaciones)."""
    branches = data["branches"]
    names = [f"{b['name']}\n({b['municipality']})" for b in branches]
    matrix = np.array(
        [
            [
                1 if b["listed_on_home"] else 0,
                1 if b["listed_on_cms_sucursales"] else 0,
                1 if b["listed_on_tiendas"] else 0,
            ]
            for b in branches
        ]
    )
    cols = ["Portada", "/cms/10/sucursales", "/tiendas"]

    fig, ax = plt.subplots(figsize=(7.6, 3.0), dpi=300)
    fig.patch.set_facecolor("white")

    cmap = matplotlib.colors.ListedColormap(["#FEE2E2", "#CCFBF1"])
    ax.imshow(matrix, cmap=cmap, aspect="auto", vmin=0, vmax=1)

    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            val = matrix[i, j]
            txt = "Listada" if val == 1 else "Ausente"
            col = TEAL if val == 1 else ALERT_RED
            ax.text(j, i, txt, ha="center", va="center", fontsize=8.5, fontweight="bold", color=col)

    ax.set_xticks(np.arange(len(cols)))
    ax.set_xticklabels(cols, fontsize=9, fontweight="bold", color=NAVY)
    ax.xaxis.tick_top()
    ax.set_yticks(np.arange(len(names)))
    ax.set_yticklabels(names, fontsize=8.2, color=SLATE)

    # Líneas divisorias limpias (sin grid mayor de seaborn atravesando celdas)
    ax.grid(which="major", visible=False)
    ax.set_xticks(np.arange(-0.5, len(cols), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(names), 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=2.4)
    ax.tick_params(which="both", bottom=False, left=False, top=False)
    for spine in ax.spines.values():
        spine.set_visible(False)

    fig.suptitle(
        "Discrepancia de sucursales: 5 visibles en portada/CMS vs. 6 en /tiendas",
        fontsize=9.8,
        fontweight="bold",
        color=NAVY,
        x=0.02,
        y=0.96,
        ha="left",
    )
    fig.text(
        0.02,
        0.02,
        "*Municipio marcado para homologación en fichas locales (NAP). Fuente: Auditoría comparativa de vitrina pública.",
        fontsize=6.8,
        color=MUTED,
        style="italic",
    )
    plt.tight_layout(rect=[0, 0.05, 1, 0.89])
    out = OUT_DIR / "fig_branch_consistency.png"
    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    return out


def plot_zmm_map(data: dict) -> Path:
    """Gráfica 3: Mapa territorial ZMM con sucursales y anillos de 3 y 5 km."""
    branches = data["branches"]
    denue = data["denue_summary"]
    competitors = denue.get("competitors_sample", [])

    # Factor aproximado grados -> km a latitud de Monterrey (~25.7° N)
    ref_lat = 25.69
    km_per_deg_lat = 110.78
    km_per_deg_lon = 111.32 * math.cos(math.radians(ref_lat))

    fig, ax = plt.subplots(figsize=(7.6, 4.9), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#F1F5F9")

    # Competidores DENUE (si fueron cargados)
    if competitors:
        c_lons = [c["lon"] for c in competitors]
        c_lats = [c["lat"] for c in competitors]
        ax.scatter(
            c_lons,
            c_lats,
            s=14,
            color="#64748B",
            alpha=0.55,
            edgecolors="none",
            label=f"Competidores DENUE SCIAN 468213 (n={len(competitors)})",
            zorder=2,
        )

    # Anillos de 5 km y 3 km por sucursal
    for b in branches:
        is_partial_branch = not (b["listed_on_home"] and b["listed_on_cms_sucursales"])
        edge_5 = AMBER if is_partial_branch else BLUE_ACCENT
        fill_5 = "#FEF3C7" if is_partial_branch else "#DBEAFE"
        edge_3 = AMBER if is_partial_branch else TEAL

        el5 = mpatches.Ellipse(
            (b["lon"], b["lat"]),
            width=(5.0 * 2) / km_per_deg_lon,
            height=(5.0 * 2) / km_per_deg_lat,
            facecolor=fill_5,
            edgecolor=edge_5,
            linewidth=1.0,
            linestyle="--",
            alpha=0.28,
            zorder=1,
        )
        el3 = mpatches.Ellipse(
            (b["lon"], b["lat"]),
            width=(3.0 * 2) / km_per_deg_lon,
            height=(3.0 * 2) / km_per_deg_lat,
            facecolor=fill_5,
            edgecolor=edge_3,
            linewidth=1.1,
            alpha=0.36,
            zorder=1.5,
        )
        ax.add_patch(el5)
        ax.add_patch(el3)

    # Puntos y etiquetas de sucursales
    label_offsets = {
        "Sucursal A": (0.008, -0.011),
        "Sucursal B": (-0.012, 0.012),
        "Sucursal C": (0.010, 0.006),
        "Sucursal D": (0.010, -0.009),
        "Sucursal E": (-0.048, -0.012),
        "Sucursal F": (0.010, 0.008),
    }

    for b in branches:
        is_partial_branch = not (b["listed_on_home"] and b["listed_on_cms_sucursales"])
        color = AMBER if is_partial_branch else NAVY
        marker = "D" if is_partial_branch else "o"
        ax.scatter(
            b["lon"],
            b["lat"],
            s=85 if not is_partial_branch else 95,
            color=color,
            edgecolor="white",
            linewidth=1.5,
            marker=marker,
            zorder=4,
        )
        dx, dy = label_offsets.get(b["name"], (0.008, 0.008))
        tag = f"{b['name']}*" if is_partial_branch else b["name"]
        if b.get("competitors_3km") is not None:
            tag += f"\n(3km: {b['competitors_3km']} | 5km: {b['competitors_5km']})"
        ax.text(
            b["lon"] + dx,
            b["lat"] + dy,
            tag,
            fontsize=7.6,
            fontweight="bold",
            color=color,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=BORDER, alpha=0.9, linewidth=0.6),
            zorder=5,
        )

    ax.set_xlim(-100.43, -100.03)
    ax.set_ylim(25.59, 25.81)
    ax.set_aspect(1 / math.cos(math.radians(ref_lat)))
    ax.set_xlabel("Longitud (Oeste)", fontsize=8.5, color=MUTED)
    ax.set_ylabel("Latitud (Norte)", fontsize=8.5, color=MUTED)
    fig.suptitle(
        "Cobertura territorial ZMM: 6 sucursales y radios de 3 / 5 km (DENUE SCIAN 468213)",
        fontsize=9.5,
        fontweight="bold",
        color=NAVY,
        x=0.02,
        y=0.97,
        ha="left",
    )

    legend_handles = [
        mpatches.Patch(facecolor="#DBEAFE", edgecolor=TEAL, linewidth=1.1, label="Radio operativo 3 km"),
        mpatches.Patch(facecolor="#DBEAFE", edgecolor=BLUE_ACCENT, linestyle="--", linewidth=1.0, label="Radio de influencia 5 km"),
        plt.Line2D([0], [0], marker="o", color="w", label="Sucursal listada en portada/CMS (5)", markerfacecolor=NAVY, markersize=8),
        plt.Line2D([0], [0], marker="D", color="w", label="Sucursal adicional* (solo en /tiendas)", markerfacecolor=AMBER, markersize=8),
    ]
    if competitors:
        legend_handles.append(
            plt.Line2D([0], [0], marker="o", color="w", label=f"Competidores DENUE (n={len(competitors)})", markerfacecolor="#64748B", alpha=0.7, markersize=6)
        )
    ax.legend(handles=legend_handles, loc="lower left", fontsize=7.3, frameon=True, facecolor="white", edgecolor=BORDER)

    status_note = (
        f"Modo DENUE: {denue['source_mode']} | Estado: {denue['status']}. "
        "Coordenadas de referencia para priorización de pauta hiperlocal."
    )
    fig.text(0.02, 0.015, status_note, fontsize=6.7, color=MUTED, style="italic")

    plt.tight_layout(rect=[0, 0.035, 1, 0.93])
    out = OUT_DIR / "fig_zmm_map.png"
    fig.savefig(out, dpi=300, facecolor="white")
    plt.close(fig)
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = load_insights()
    generated = [
        plot_stock_pattern(data),
        plot_branch_consistency(data),
        plot_zmm_map(data),
    ]
    for path in generated:
        print(f"[OK] Visual 300 DPI -> {path.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
