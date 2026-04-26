"""
Reporte EDA — NPS por Edad y Satisfaccion
Genera un PDF independiente a partir de hey_clientes.csv.

NPS (escala satisfaccion_1_10, rango 3-10):
  Promotores  : 9-10
  Pasivos     : 7-8
  Detractores : 1-6
  NPS         = %Promotores - %Detractores
"""
from __future__ import annotations

import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
CSV_PATH = REPO_ROOT / "temp_transacciones" / "dataset_transacciones" / "hey_clientes.csv"
PDF_PATH = SCRIPT_DIR.parent / "reports" / "reporte_nps_eda.pdf"

# ---------------------------------------------------------------------------
# Brand colours
# ---------------------------------------------------------------------------
GREEN = colors.HexColor("#00A86B")
DARK = colors.HexColor("#102820")
GRAY = colors.HexColor("#4B5563")
LIGHT_GREEN = colors.HexColor("#E8F7F0")
LIGHT_GRAY = colors.HexColor("#F3F4F6")
RED_HEX = colors.HexColor("#DC2626")
AMBER_HEX = colors.HexColor("#D97706")

MPL_GREEN = "#00A86B"
MPL_RED = "#DC2626"
MPL_AMBER = "#D97706"
MPL_DARK = "#102820"
MPL_GRAY = "#4B5563"
MPL_LIGHT = "#F3F4F6"

# ---------------------------------------------------------------------------
# ReportLab styles
# ---------------------------------------------------------------------------

def _build_styles():
    base = getSampleStyleSheet()
    return {
        "Title": ParagraphStyle("Title", parent=base["Title"], fontName="Helvetica-Bold",
                                fontSize=24, leading=30, textColor=DARK, alignment=TA_LEFT, spaceAfter=14),
        "Subtitle": ParagraphStyle("Subtitle", parent=base["BodyText"], fontName="Helvetica",
                                   fontSize=12, leading=17, textColor=GRAY, spaceAfter=12),
        "H1": ParagraphStyle("H1", parent=base["Heading1"], fontName="Helvetica-Bold",
                             fontSize=17, leading=22, textColor=DARK, spaceBefore=12, spaceAfter=8),
        "H2": ParagraphStyle("H2", parent=base["Heading2"], fontName="Helvetica-Bold",
                             fontSize=12.5, leading=16, textColor=DARK, spaceBefore=9, spaceAfter=5),
        "Body": ParagraphStyle("Body", parent=base["BodyText"], fontName="Helvetica",
                               fontSize=9.8, leading=14, textColor=colors.HexColor("#111827"), spaceAfter=6),
        "Small": ParagraphStyle("Small", parent=base["BodyText"], fontName="Helvetica",
                                fontSize=8.4, leading=11.3, textColor=colors.HexColor("#111827")),
        "Kicker": ParagraphStyle("Kicker", parent=base["BodyText"], fontName="Helvetica-Bold",
                                 fontSize=9, leading=11, textColor=GREEN, spaceAfter=8),
        "Callout": ParagraphStyle("Callout", parent=base["BodyText"], fontName="Helvetica-Bold",
                                  fontSize=11.5, leading=16, textColor=DARK, backColor=LIGHT_GREEN,
                                  borderColor=GREEN, borderWidth=1, borderPadding=8,
                                  spaceBefore=5, spaceAfter=10),
        "Center": ParagraphStyle("Center", parent=base["BodyText"], fontName="Helvetica",
                                 fontSize=9.8, leading=14, textColor=colors.HexColor("#111827"),
                                 alignment=TA_CENTER),
    }


S = _build_styles()


def p(text: str, style: str = "Body") -> Paragraph:
    return Paragraph(text, S[style])


def spacer(h: float = 0.15) -> Spacer:
    return Spacer(1, h * inch)


def rl_table(data: list[list], widths=None, header: bool = True, font_size: float = 8.2) -> Table:
    converted = [
        [cell if hasattr(cell, "getPlainText") else Paragraph(str(cell), S["Small"]) for cell in row]
        for row in data
    ]
    t = Table(converted, colWidths=widths, hAlign="LEFT", repeatRows=1 if header else 0)
    cmds = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("LEADING", (0, 0), (-1, -1), font_size + 2.5),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#D1D5DB")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        cmds += [
            ("BACKGROUND", (0, 0), (-1, 0), DARK),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    for i in range(1 if header else 0, len(data)):
        if i % 2 == 0:
            cmds.append(("BACKGROUND", (0, i), (-1, i), LIGHT_GRAY))
    t.setStyle(TableStyle(cmds))
    return t


def header_footer(canvas, doc):
    canvas.saveState()
    w, h = letter
    canvas.setStrokeColor(GREEN)
    canvas.setLineWidth(2)
    canvas.line(0.65 * inch, h - 0.48 * inch, w - 0.65 * inch, h - 0.48 * inch)
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.setFillColor(DARK)
    canvas.drawString(0.65 * inch, h - 0.35 * inch, "Datathon Hey Banco 2026 · EDA NPS por Edad")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#6B7280"))
    canvas.drawRightString(w - 0.65 * inch, 0.35 * inch, f"Pagina {doc.page}")
    canvas.restoreState()


def fig_to_image(fig, width: float = 6.3) -> Image:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    buf.seek(0)
    plt.close(fig)
    aspect = fig.get_figheight() / fig.get_figwidth()
    return Image(buf, width=width * inch, height=width * aspect * inch)


# ---------------------------------------------------------------------------
# Data & NPS logic
# ---------------------------------------------------------------------------

AGE_BINS = [18, 26, 36, 46, 56, 200]
AGE_LABELS = ["18-25", "26-35", "36-45", "46-55", "56+"]


def classify_nps(score: int) -> str:
    if score >= 9:
        return "Promotor"
    if score >= 7:
        return "Pasivo"
    return "Detractor"


def nps_score(df: pd.DataFrame) -> float:
    total = len(df)
    pct_p = (df["nps_cat"] == "Promotor").sum() / total * 100
    pct_d = (df["nps_cat"] == "Detractor").sum() / total * 100
    return round(pct_p - pct_d, 1)


def load_and_prepare() -> pd.DataFrame:
    df = pd.read_csv(CSV_PATH)
    df["nps_cat"] = df["satisfaccion_1_10"].apply(classify_nps)
    df["grupo_edad"] = pd.cut(df["edad"], bins=AGE_BINS, labels=AGE_LABELS, right=False)
    return df


# ---------------------------------------------------------------------------
# Chart builders
# ---------------------------------------------------------------------------

def fig_nps_donut(df: pd.DataFrame) -> Image:
    cats = ["Promotor", "Pasivo", "Detractor"]
    counts = [int((df["nps_cat"] == c).sum()) for c in cats]
    pcts = [v / len(df) * 100 for v in counts]
    palette = [MPL_GREEN, MPL_AMBER, MPL_RED]

    fig, ax = plt.subplots(figsize=(5, 4), facecolor="white")
    wedges, texts, autotexts = ax.pie(
        counts, labels=None, colors=palette,
        autopct="%1.1f%%", startangle=90,
        wedgeprops={"width": 0.55, "edgecolor": "white", "linewidth": 2},
        textprops={"fontsize": 11, "color": MPL_DARK},
    )
    for at, c in zip(autotexts, palette):
        at.set_color("white")
        at.set_fontweight("bold")
        at.set_fontsize(10)

    nps = nps_score(df)
    color = MPL_GREEN if nps >= 0 else MPL_RED
    ax.text(0, 0.06, f"{nps:+.0f}", ha="center", va="center",
            fontsize=26, fontweight="bold", color=color)
    ax.text(0, -0.22, "NPS", ha="center", va="center",
            fontsize=11, color=MPL_GRAY)

    legend_labels = [f"{c}  {p:.1f}%  ({v:,})" for c, p, v in zip(cats, pcts, counts)]
    ax.legend(wedges, legend_labels, loc="lower center", bbox_to_anchor=(0.5, -0.12),
              ncol=3, frameon=False, fontsize=8.5)
    ax.set_title("Distribucion NPS global", fontsize=12, fontweight="bold", color=MPL_DARK, pad=10)
    fig.tight_layout()
    return fig_to_image(fig, width=5.2)


def fig_nps_by_age(df: pd.DataFrame) -> Image:
    groups = df.groupby("grupo_edad", observed=True)
    ages = list(AGE_LABELS)
    nps_vals, pct_prom, pct_pas, pct_det = [], [], [], []

    for g in ages:
        sub = df[df["grupo_edad"] == g]
        n = len(sub)
        if n == 0:
            nps_vals.append(0); pct_prom.append(0); pct_pas.append(0); pct_det.append(0)
            continue
        pp = (sub["nps_cat"] == "Promotor").sum() / n * 100
        pa = (sub["nps_cat"] == "Pasivo").sum() / n * 100
        pd_ = (sub["nps_cat"] == "Detractor").sum() / n * 100
        nps_vals.append(round(pp - pd_, 1))
        pct_prom.append(pp); pct_pas.append(pa); pct_det.append(pd_)

    x = np.arange(len(ages))
    bar_w = 0.22

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 4), facecolor="white")

    # Stacked bar
    ax1.bar(x, pct_prom, bar_w * 2.5, label="Promotor", color=MPL_GREEN, alpha=0.9)
    ax1.bar(x, pct_pas, bar_w * 2.5, bottom=pct_prom, label="Pasivo", color=MPL_AMBER, alpha=0.9)
    ax1.bar(x, pct_det, bar_w * 2.5, bottom=[p + a for p, a in zip(pct_prom, pct_pas)],
            label="Detractor", color=MPL_RED, alpha=0.9)
    ax1.set_xticks(x); ax1.set_xticklabels(ages, fontsize=9)
    ax1.yaxis.set_major_formatter(mticker.PercentFormatter())
    ax1.set_title("Composicion NPS por grupo de edad", fontsize=10, fontweight="bold", color=MPL_DARK)
    ax1.legend(fontsize=8, frameon=False)
    ax1.set_facecolor("white"); ax1.spines[["top", "right"]].set_visible(False)
    ax1.set_ylim(0, 105)

    # NPS line
    bar_colors = [MPL_GREEN if v >= 0 else MPL_RED for v in nps_vals]
    bars = ax2.bar(x, nps_vals, bar_w * 2.5, color=bar_colors, alpha=0.88)
    for bar, val in zip(bars, nps_vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + (1 if val >= 0 else -3),
                 f"{val:+.0f}", ha="center", va="bottom" if val >= 0 else "top",
                 fontsize=9, fontweight="bold", color=MPL_DARK)
    ax2.axhline(0, color=MPL_GRAY, linewidth=0.8, linestyle="--")
    ax2.set_xticks(x); ax2.set_xticklabels(ages, fontsize=9)
    ax2.set_title("NPS por grupo de edad", fontsize=10, fontweight="bold", color=MPL_DARK)
    ax2.set_facecolor("white"); ax2.spines[["top", "right"]].set_visible(False)

    fig.tight_layout(pad=2)
    return fig_to_image(fig, width=6.5)


def fig_insatisfaccion(df: pd.DataFrame) -> Image:
    ages = list(AGE_LABELS)
    pct_det = []
    for g in ages:
        sub = df[df["grupo_edad"] == g]
        n = len(sub)
        pct_det.append((sub["nps_cat"] == "Detractor").sum() / max(n, 1) * 100)

    x = np.arange(len(ages))
    fig, ax = plt.subplots(figsize=(7, 3.5), facecolor="white")
    bar_colors = [MPL_RED if v > 40 else MPL_AMBER if v > 25 else MPL_GREEN for v in pct_det]
    bars = ax.bar(x, pct_det, 0.5, color=bar_colors, alpha=0.88)
    global_det = (df["nps_cat"] == "Detractor").sum() / len(df) * 100
    ax.axhline(global_det, color=MPL_GRAY, linewidth=1.2, linestyle="--", label=f"Promedio global {global_det:.1f}%")
    for bar, val in zip(bars, pct_det):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                f"{val:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold", color=MPL_DARK)
    ax.set_xticks(x); ax.set_xticklabels(ages, fontsize=9)
    ax.yaxis.set_major_formatter(mticker.PercentFormatter())
    ax.set_title("% Insatisfaccion (Detractores) por grupo de edad", fontsize=10, fontweight="bold", color=MPL_DARK)
    ax.legend(fontsize=8.5, frameon=False)
    ax.set_facecolor("white"); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig_to_image(fig, width=6.3)


def fig_score_dist(df: pd.DataFrame) -> Image:
    fig, ax = plt.subplots(figsize=(7, 3.5), facecolor="white")
    score_counts = df["satisfaccion_1_10"].value_counts().sort_index()
    bar_colors = []
    for s in score_counts.index:
        if s >= 9:
            bar_colors.append(MPL_GREEN)
        elif s >= 7:
            bar_colors.append(MPL_AMBER)
        else:
            bar_colors.append(MPL_RED)
    bars = ax.bar(score_counts.index, score_counts.values, color=bar_colors, alpha=0.88, edgecolor="white")
    for bar, val in zip(bars, score_counts.values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 30,
                f"{val:,}", ha="center", va="bottom", fontsize=8, color=MPL_DARK)
    ax.set_xlabel("Puntuacion satisfaccion (1-10)", fontsize=9)
    ax.set_ylabel("Usuarios", fontsize=9)
    ax.set_title("Distribucion de puntuaciones de satisfaccion", fontsize=10, fontweight="bold", color=MPL_DARK)
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor=MPL_GREEN, label="Promotores (9-10)"),
        Patch(facecolor=MPL_AMBER, label="Pasivos (7-8)"),
        Patch(facecolor=MPL_RED, label="Detractores (1-6)"),
    ]
    ax.legend(handles=legend_elements, fontsize=8.5, frameon=False)
    ax.set_facecolor("white"); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig_to_image(fig, width=6.3)


# ---------------------------------------------------------------------------
# Table helpers
# ---------------------------------------------------------------------------

def age_nps_table(df: pd.DataFrame) -> list[list]:
    header = ["Grupo edad", "Usuarios", "% total", "Promotores", "Pasivos", "Detractores", "NPS"]
    rows = [header]
    total = len(df)
    for g in AGE_LABELS:
        sub = df[df["grupo_edad"] == g]
        n = len(sub)
        if n == 0:
            continue
        pp = (sub["nps_cat"] == "Promotor").sum()
        pa = (sub["nps_cat"] == "Pasivo").sum()
        pd_ = (sub["nps_cat"] == "Detractor").sum()
        nps = round(pp / n * 100 - pd_ / n * 100, 1)
        rows.append([
            g,
            f"{n:,}",
            f"{n / total * 100:.1f}%",
            f"{pp / n * 100:.1f}%",
            f"{pa / n * 100:.1f}%",
            f"{pd_ / n * 100:.1f}%",
            f"{nps:+.1f}",
        ])
    return rows


def global_metrics_table(df: pd.DataFrame) -> list[list]:
    total = len(df)
    pp = int((df["nps_cat"] == "Promotor").sum())
    pa = int((df["nps_cat"] == "Pasivo").sum())
    pd_ = int((df["nps_cat"] == "Detractor").sum())
    nps = round(pp / total * 100 - pd_ / total * 100, 1)
    avg_score = df["satisfaccion_1_10"].mean()
    median_score = df["satisfaccion_1_10"].median()
    return [
        ["Metrica", "Valor"],
        ["Total usuarios", f"{total:,}"],
        ["Puntuacion promedio (1-10)", f"{avg_score:.2f}"],
        ["Puntuacion mediana", f"{median_score:.1f}"],
        ["Promotores (9-10)", f"{pp:,}  ({pp / total * 100:.1f}%)"],
        ["Pasivos (7-8)", f"{pa:,}  ({pa / total * 100:.1f}%)"],
        ["Detractores (1-6)", f"{pd_:,}  ({pd_ / total * 100:.1f}%)"],
        ["NPS global", f"{nps:+.1f}"],
        ["% Insatisfaccion (Detractores)", f"{pd_ / total * 100:.1f}%"],
    ]


# ---------------------------------------------------------------------------
# PDF builder
# ---------------------------------------------------------------------------

def build_pdf(df: pd.DataFrame):
    story = []

    # — Cover —
    story.append(spacer(0.45))
    story.append(p("REPORTE EDA · HEY BANCO 2026", "Kicker"))
    story.append(p("Analisis de NPS por Edad y Satisfaccion", "Title"))
    story.append(p(
        "Exploracion rapida del Net Promoter Score (NPS) segmentado por grupos de edad. "
        "Incluye distribucion de promotores, pasivos y detractores, porcentaje de insatisfaccion y comparativo por cohorte etaria.",
        "Subtitle",
    ))
    story.append(p(
        "Metodologia: NPS = %Promotores (9-10) − %Detractores (1-6). "
        "La escala utilizada es satisfaccion_1_10 del dataset hey_clientes.csv.",
        "Callout",
    ))

    # Global metrics table
    story.append(p("Metricas globales", "H2"))
    story.append(rl_table(global_metrics_table(df), [3.2 * inch, 2.7 * inch]))
    story.append(spacer(0.2))

    # Donut chart
    story.append(fig_nps_donut(df))
    story.append(PageBreak())

    # — Score distribution —
    story.append(p("1. Distribucion de puntuaciones", "H1"))
    story.append(p(
        "Histograma de frecuencias de la variable satisfaccion_1_10. "
        "Verde = Promotores, Amarillo = Pasivos, Rojo = Detractores.",
    ))
    story.append(fig_score_dist(df))
    story.append(spacer(0.1))

    # — NPS by age —
    story.append(p("2. NPS por grupo de edad", "H1"))
    story.append(p(
        "Los grupos de edad se definieron en intervalos de decada. "
        "El grafico izquierdo muestra la composicion porcentual; el derecho el NPS neto de cada grupo.",
    ))
    story.append(fig_nps_by_age(df))
    story.append(spacer(0.1))
    story.append(rl_table(
        age_nps_table(df),
        [0.9 * inch, 0.85 * inch, 0.75 * inch, 0.9 * inch, 0.75 * inch, 0.9 * inch, 0.75 * inch],
    ))
    story.append(PageBreak())

    # — Insatisfaccion —
    story.append(p("3. Insatisfaccion por grupo de edad", "H1"))
    story.append(p(
        "Se define insatisfaccion como el porcentaje de usuarios calificados como Detractores (score 1-6). "
        "La linea punteada representa el promedio global. Barras rojas superan 40%, amarillas entre 25-40%, verdes por debajo.",
    ))
    story.append(fig_insatisfaccion(df))
    story.append(spacer(0.2))

    # — Key findings —
    story.append(p("4. Hallazgos clave", "H1"))
    df_age = df.groupby("grupo_edad", observed=True).apply(
        lambda x: pd.Series({
            "nps": round((x["nps_cat"] == "Promotor").mean() * 100 - (x["nps_cat"] == "Detractor").mean() * 100, 1),
            "pct_det": round((x["nps_cat"] == "Detractor").mean() * 100, 1),
        })
    )
    best_age = df_age["nps"].idxmax()
    worst_age = df_age["nps"].idxmin()
    most_unsat = df_age["pct_det"].idxmax()
    global_nps = nps_score(df)

    findings = [
        f"NPS global: <b>{global_nps:+.1f}</b>. Se calcula como %Promotores minus %Detractores.",
        f"Grupo con mejor NPS: <b>{best_age}</b> ({df_age.loc[best_age, 'nps']:+.1f}).",
        f"Grupo con peor NPS: <b>{worst_age}</b> ({df_age.loc[worst_age, 'nps']:+.1f}).",
        f"Mayor insatisfaccion: grupo <b>{most_unsat}</b> con {df_age.loc[most_unsat, 'pct_det']:.1f}% de Detractores.",
        "Los Pasivos representan usuarios con potencial de conversion a Promotores con mejoras de experiencia.",
    ]
    for f in findings:
        story.append(p(f"&bull; {f}"))

    story.append(spacer(0.15))
    story.append(p(
        "Recomendacion: priorizar acciones de mejora de experiencia en el grupo de mayor insatisfaccion "
        "y campanas de activacion para convertir Pasivos en Promotores en los grupos con mayor volumen de usuarios.",
        "Callout",
    ))

    # — Build doc —
    PDF_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc = BaseDocTemplate(
        str(PDF_PATH),
        pagesize=letter,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.72 * inch,
        bottomMargin=0.62 * inch,
        title="EDA NPS por Edad — Hey Banco 2026",
        author="Datathon Hey Banco 2026",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="report", frames=[frame], onPage=header_footer)])
    doc.build(story)
    print(f"PDF generado: {PDF_PATH}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print(f"Leyendo {CSV_PATH} ...")
    df = load_and_prepare()
    print(f"  {len(df):,} usuarios cargados.")
    print("Generando PDF ...")
    build_pdf(df)
