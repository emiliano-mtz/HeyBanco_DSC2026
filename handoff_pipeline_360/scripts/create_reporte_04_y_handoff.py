from __future__ import annotations

import csv
import json
import re
import shutil
import unicodedata
from collections import Counter
from pathlib import Path

from reportlab.lib import colors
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


BASE_DIR = Path("/home/rmontanez97/HeyBanco/datathon_2026")
OUTPUT_DIR = BASE_DIR / "outputs"
RADAR_DIR = OUTPUT_DIR / "radar_cliente_360"
DEEP_DIR = OUTPUT_DIR / "exploracion_profunda"

PDF_PATH = OUTPUT_DIR / "reporte_04_motor_personalizacion_360.pdf"
HANDOFF_DIR = BASE_DIR / "handoff_pipeline_360"
ZIP_PATH = BASE_DIR / "handoff_pipeline_360.zip"

GREEN = colors.HexColor("#00A86B")
DARK = colors.HexColor("#102820")
GRAY = colors.HexColor("#4B5563")
LIGHT_GREEN = colors.HexColor("#E8F7F0")
LIGHT_GRAY = colors.HexColor("#F3F4F6")
LIGHT_BLUE = colors.HexColor("#EAF2FF")


def clean(text) -> str:
    text = "" if text is None else str(text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "So")
    text = text.replace("·", "-").replace("—", "-").replace("–", "-")
    return text


def rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fnum(value, default=0.0) -> float:
    try:
        if value in ("", None):
            return default
        return float(value)
    except Exception:
        return default


def fmt_int(value) -> str:
    return f"{int(round(fnum(value))):,}"


def fmt_money(value) -> str:
    return f"${fnum(value):,.0f}"


def fmt_pct(value) -> str:
    return f"{100 * fnum(value):.1f}%"


def pct(part, total) -> str:
    return f"{100 * fnum(part) / max(fnum(total), 1):.1f}%"


def counter(rows_: list[dict[str, str]], col: str) -> Counter:
    return Counter(clean(r.get(col, "Sin dato") or "Sin dato") for r in rows_)


def build_styles():
    base = getSampleStyleSheet()
    return {
        "Title": ParagraphStyle(
            "Title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=24,
            leading=30,
            textColor=DARK,
            spaceAfter=14,
        ),
        "Subtitle": ParagraphStyle(
            "Subtitle",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=11.5,
            leading=16,
            textColor=GRAY,
            spaceAfter=12,
        ),
        "H1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=17,
            leading=22,
            textColor=DARK,
            spaceBefore=12,
            spaceAfter=8,
        ),
        "H2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12.3,
            leading=16,
            textColor=DARK,
            spaceBefore=8,
            spaceAfter=5,
        ),
        "Body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9.6,
            leading=13.6,
            textColor=colors.HexColor("#111827"),
            spaceAfter=6,
        ),
        "Small": ParagraphStyle(
            "Small",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.0,
            leading=10.8,
            textColor=colors.HexColor("#111827"),
        ),
        "Kicker": ParagraphStyle(
            "Kicker",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11,
            textColor=GREEN,
            spaceAfter=8,
        ),
        "Callout": ParagraphStyle(
            "Callout",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=11.0,
            leading=15.5,
            textColor=DARK,
            backColor=LIGHT_GREEN,
            borderColor=GREEN,
            borderWidth=1,
            borderPadding=8,
            spaceBefore=5,
            spaceAfter=10,
        ),
        "Note": ParagraphStyle(
            "Note",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.8,
            leading=12.2,
            textColor=colors.HexColor("#374151"),
            backColor=LIGHT_BLUE,
            borderColor=colors.HexColor("#60A5FA"),
            borderWidth=0.5,
            borderPadding=7,
            spaceAfter=8,
        ),
    }


S = build_styles()


def p(text: str, style="Body") -> Paragraph:
    return Paragraph(clean(text), S[style])


def bullet(items: list[str]) -> list[Paragraph]:
    return [p(f"&bull; {item}") for item in items]


def table(data: list[list], widths=None, header=True) -> Table:
    converted = []
    for row in data:
        converted.append([cell if hasattr(cell, "getPlainText") else p(cell, "Small") for cell in row])
    t = Table(converted, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#D1D5DB")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), DARK),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]
        )
    for i in range(1 if header else 0, len(data)):
        if i % 2 == 0:
            commands.append(("BACKGROUND", (0, i), (-1, i), LIGHT_GRAY))
    t.setStyle(TableStyle(commands))
    return t


def header_footer(canvas, doc):
    canvas.saveState()
    width, height = letter
    canvas.setStrokeColor(GREEN)
    canvas.setLineWidth(2)
    canvas.line(0.65 * inch, height - 0.48 * inch, width - 0.65 * inch, height - 0.48 * inch)
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.setFillColor(DARK)
    canvas.drawString(0.65 * inch, height - 0.35 * inch, "Datathon Hey Banco 2026 - Motor Personalizacion 360")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#6B7280"))
    canvas.drawRightString(width - 0.65 * inch, 0.35 * inch, f"Pagina {doc.page}")
    canvas.restoreState()


def add_image(story, path: Path, width=6.7 * inch):
    if path.exists():
        img = Image(str(path))
        scale = min(width / img.imageWidth, 4.3 * inch / img.imageHeight)
        img.drawWidth = img.imageWidth * scale
        img.drawHeight = img.imageHeight * scale
        story.append(img)
        story.append(Spacer(1, 0.08 * inch))


def top_table(counter_: Counter, total: int, headers=("Categoria", "Usuarios", "%"), limit=20):
    data = [list(headers)]
    for k, v in counter_.most_common(limit):
        data.append([k, fmt_int(v), pct(v, total)])
    return data


def make_pdf():
    seg360 = rows(OUTPUT_DIR / "segmentacion_360_completa.csv")
    radar = rows(RADAR_DIR / "radar_cliente_360_priorizado.csv")
    policy = rows(RADAR_DIR / "politica_acciones_llm.csv")
    experiments = rows(RADAR_DIR / "experimentos_recomendados.csv")
    topic_map = rows(RADAR_DIR / "mapeo_topicos_refinados.csv")
    personas = rows(DEEP_DIR / "persona_cards_segmentos.csv")

    if not seg360:
        raise FileNotFoundError("No existe outputs/segmentacion_360_completa.csv")

    total = len(seg360)
    story = []
    story.append(Spacer(1, 0.45 * inch))
    story.append(p("REPORTE EJECUTIVO - NOTEBOOK 04", "Kicker"))
    story.append(p("Motor de Personalizacion 360 accionado por LLM", "Title"))
    story.append(
        p(
            "Este reporte consolida las salidas del notebook 04 ejecutado. Explica las segmentaciones detectadas, "
            "como se convierten en acciones y que artefactos se entregan para integrarlo en un pipeline con LLM.",
            "Subtitle",
        )
    )
    story.append(
        p(
            "Tesis central: el LLM no decide desde cero. El LLM opera sobre segmentos, topicos, reglas, prioridades y context packs. "
            "Eso permite acciones personalizadas, explicables y auditables.",
            "Callout",
        )
    )
    story.append(
        table(
            [
                ["Metrica", "Resultado"],
                ["Usuarios procesados", fmt_int(total)],
                ["Segmentos financieros", "5 grupos financieros"],
                ["Topicos conversacionales", "7 clusters NLP / 5 topicos dominantes a nivel usuario"],
                ["Acciones del motor 360 ejecutado", "7 recomendaciones primarias"],
                ["Acciones LLM operativas", "5 colas: retencion, remediacion, soporte, cross-sell, monitoreo"],
                ["Prioridad notebook 04 ejecutado", f"{fmt_int(counter(seg360, 'priority').get('high', 0))} high / {fmt_int(counter(seg360, 'priority').get('medium', 0))} medium"],
            ],
            [3.1 * inch, 3.2 * inch],
        )
    )
    story.append(PageBreak())

    story.append(p("1. Segmentaciones detectadas", "H1"))
    story.append(p("El sistema detecta varias capas de segmentacion. Cada capa responde una pregunta distinta."))
    story.extend(
        bullet(
            [
                "Segmento financiero: valor, actividad, riesgo, uso de productos y comportamiento transaccional.",
                "Topico NLP: necesidad conversacional dominante detectada por clustering de texto.",
                "Microsegmento accionable: perfil operativo/comercial mas puntual para personalizacion.",
                "Accion LLM: cola operativa final para actuar sobre el usuario.",
            ]
        )
    )

    story.append(p("Segmentos financieros del motor 04", "H2"))
    financial_labels = {
        "0": "Clientes Premium / Alto Valor",
        "1": "Clientes Inactivos / En Riesgo",
        "2": "Segmento Medio / Estandar",
        "3": "Clientes Activos Hey Pro",
        "4": "Clientes Inactivos / En Riesgo",
    }
    fin_counts = counter(seg360, "financial_cluster")
    fin_data = [["Cluster", "Nombre de negocio", "Usuarios", "%", "Lectura"]]
    fin_reading = {
        "0": "Mayor valor y profundidad: defender relacion y aumentar experiencia premium.",
        "1": "Bajo score/actividad: reactivacion, educacion y prevencion de abandono.",
        "2": "Base media: oportunidades por topico, categoria y producto.",
        "3": "Usuarios Hey Pro activos: beneficios, fidelizacion y upsell.",
        "4": "Bajo engagement: validar riesgo, activar onboarding y soporte simple.",
    }
    for k, v in fin_counts.most_common():
        fin_data.append([k, financial_labels.get(k, "Segmento financiero"), fmt_int(v), pct(v, total), fin_reading.get(k, "")])
    story.append(table(fin_data, [0.6 * inch, 1.65 * inch, 0.75 * inch, 0.55 * inch, 3.1 * inch]))

    story.append(p("Topicos conversacionales dominantes", "H2"))
    topic_counts = counter(seg360, "nlp_dominant_label")
    story.append(table(top_table(topic_counts, total, limit=10), [3.4 * inch, 1.1 * inch, 0.8 * inch]))
    story.append(
        p(
            "Hallazgo clave: tarjeta de credito y bloqueos domina la voz del cliente. Esto indica que el producto tarjeta es al mismo tiempo "
            "un eje de valor, friccion y oportunidad comercial.",
            "Note",
        )
    )
    story.append(PageBreak())

    story.append(p("2. Microsegmentos accionables", "H1"))
    if personas:
        data = [["Microsegmento", "Usuarios", "Valor", "Friccion", "Satisfaccion", "Topico", "Palanca"]]
        for r in sorted(personas, key=lambda x: fnum(x.get("usuarios")), reverse=True):
            data.append(
                [
                    r.get("microsegmento_accionable"),
                    fmt_int(r.get("usuarios")),
                    r.get("valor"),
                    r.get("friccion_operativa"),
                    r.get("satisfaccion"),
                    r.get("topico_dominante"),
                    r.get("palanca_sugerida"),
                ]
            )
        story.append(table(data, [1.55 * inch, 0.6 * inch, 0.55 * inch, 0.65 * inch, 0.7 * inch, 0.85 * inch, 1.85 * inch]))
    story.append(
        p(
            "Estos microsegmentos son la capa de personalizacion. El segmento financiero cuenta la historia macro; "
            "el microsegmento define el tratamiento operativo: retener, remediar, asistir, vender o monitorear."
        )
    )

    story.append(p("3. Como accionamos cada segmento", "H1"))
    action_counts = counter(radar, "accion_llm") if radar else Counter()
    if action_counts:
        story.append(p("Distribucion de acciones LLM operativas", "H2"))
        story.append(table(top_table(action_counts, len(radar), headers=("Accion", "Usuarios", "%"), limit=10), [2.8 * inch, 1.2 * inch, 0.9 * inch]))

    policy_data = [["Accion", "Canal", "Objetivo", "KPI"]]
    for r in policy:
        policy_data.append([r.get("accion_llm"), r.get("canal_sugerido"), r.get("objetivo"), r.get("kpi")])
    story.append(table(policy_data, [1.25 * inch, 1.45 * inch, 1.95 * inch, 2.0 * inch]))
    story.append(
        p(
            "Regla de gobernanza: el LLM recibe la accion base, la prioridad y la razon politica. Puede redactar y explicar, "
            "pero no debe inventar beneficios, aprobaciones, tasas ni diagnosticos no validados.",
            "Note",
        )
    )
    story.append(PageBreak())

    story.append(p("4. Recomendaciones primarias del motor ejecutado", "H1"))
    rec_counts = counter(seg360, "primary_recommendation")
    rec_data = [["Recomendacion primaria", "Usuarios", "% total", "Como accionarla"]]
    action_hint = {
        "Asignar gestor Hey Premium + beneficios exclusivos": "Cola de retencion/premium: contacto proactivo y beneficios personalizados.",
        "Activar campaña de retención: beneficio personalizado inmediato": "Cola de retencion: oferta controlada y seguimiento de churn proxy.",
        "Activar campaña de cashback doble por categoría favorita": "Cola de crecimiento: incentivo personalizado por categoria.",
        "Escalar a agente humano para resolver fricción recurrente": "Cola de soporte/remediacion: resolver causa raiz y reducir contactos repetidos.",
        "Ofrecer seguro de vida / compras en flujo de pago": "Cola cross-sell: oferta contextual en momento de pago.",
        "Aumentar límite de crédito basado en comportamiento": "Cola cross-sell/riesgo: pre-evaluacion, no prometer aprobacion.",
        "Comunicar promociones MSI en comercios favoritos": "Cola crecimiento: mensaje contextual de promociones.",
    }
    for k, v in rec_counts.most_common():
        rec_data.append([k, fmt_int(v), pct(v, total), action_hint.get(k, "Revisar en cola operativa.")])
    story.append(table(rec_data, [2.4 * inch, 0.75 * inch, 0.65 * inch, 2.8 * inch]))

    story.append(p("5. Topicos refinados para el LLM", "H1"))
    topic_data = [["Topico original", "Topico refinado", "Significado para negocio"]]
    for r in topic_map:
        topic_data.append([r.get("topico_original"), r.get("topico_refinado"), r.get("significado_negocio")])
    story.append(table(topic_data, [1.35 * inch, 1.8 * inch, 3.45 * inch]))

    story.append(PageBreak())
    story.append(p("6. Visualizaciones clave", "H1"))
    story.append(p("Dashboard 360", "H2"))
    add_image(story, OUTPUT_DIR / "dashboard_360.png")
    story.append(p("Matriz 360", "H2"))
    add_image(story, OUTPUT_DIR / "matriz_360.png")

    story.append(PageBreak())
    story.append(p("7. Experimentos para llevarlo a negocio", "H1"))
    exp_data = [["Accion", "Experimento", "KPI primario", "Horizonte"]]
    for r in experiments:
        exp_data.append([r.get("accion_llm"), r.get("experimento"), r.get("kpi_primario"), r.get("horizonte")])
    story.append(table(exp_data, [1.15 * inch, 3.25 * inch, 1.25 * inch, 0.8 * inch]))
    story.append(
        p(
            "La integracion al pipeline debe operar como experimento controlado. Cada accion necesita grupo control, KPI y ventana de medicion."
        )
    )

    story.append(p("8. Artefactos para integracion en pipeline", "H1"))
    story.extend(
        bullet(
            [
                "radar_cliente_360_priorizado.csv: tabla usuario-nivel con accion, prioridad, score y contexto.",
                "context_packs_llm_top500.jsonl: contexto compacto para invocar un LLM por usuario.",
                "prompt_examples_llm.md: contrato de prompt esperado para JSON de salida.",
                "politica_acciones_llm.csv: catalogo de acciones, canales, objetivos y KPIs.",
                "colas por accion: archivos CSV listos para asignar a equipos operativos.",
                "mapeo_topicos_refinados.csv: traduccion de topicos NLP a lenguaje de negocio.",
            ]
        )
    )
    story.append(
        p(
            "Cierre: el producto final no es un dashboard pasivo. Es un motor que decide a quien priorizar, por que razon, "
            "con que accion, por que canal y con que metrica de exito.",
            "Callout",
        )
    )

    doc = BaseDocTemplate(
        str(PDF_PATH),
        pagesize=letter,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.72 * inch,
        bottomMargin=0.62 * inch,
        title="Reporte 04 Motor Personalizacion 360",
        author="Datathon Hey Banco 2026",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="report", frames=[frame], onPage=header_footer)])
    doc.build(story)


def copy_file(src: Path, dst: Path):
    if src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def write_text(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip() + "\n", encoding="utf-8")


def make_handoff():
    if HANDOFF_DIR.exists():
        shutil.rmtree(HANDOFF_DIR)
    HANDOFF_DIR.mkdir(parents=True)

    groups = {
        "notebooks": [
            "04_motor_personalizacion_360.executed.ipynb",
            "04_motor_personalizacion_360.ipynb",
            "04_radar_cliente_360_llm_accionable.ipynb",
            "03_exploracion_profunda_segmentos_nlp_negocio.ipynb",
            "02_segmentacion_accionable_finanzas_conversaciones.ipynb",
        ],
        "scripts": [
            "scripts/create_radar_cliente_360_notebook.py",
            "scripts/create_reporte_04_y_handoff.py",
            "scripts/create_reporte_03_tipos_usuarios_pdf.py",
            "scripts/create_reporte_02_pdf.py",
        ],
        "pipeline_artifacts": [
            "outputs/segmentacion_360_completa.csv",
            "outputs/radar_cliente_360/radar_cliente_360_priorizado.csv",
            "outputs/radar_cliente_360/context_packs_llm_top500.jsonl",
            "outputs/radar_cliente_360/prompt_examples_llm.md",
            "outputs/radar_cliente_360/respuestas_simuladas_llm.jsonl",
            "outputs/radar_cliente_360/politica_acciones_llm.csv",
            "outputs/radar_cliente_360/mapeo_topicos_refinados.csv",
            "outputs/radar_cliente_360/experimentos_recomendados.csv",
            "outputs/radar_cliente_360/cola_retencion_prioritaria.csv",
            "outputs/radar_cliente_360/cola_remediacion_operativa.csv",
            "outputs/radar_cliente_360/cola_soporte_asistido.csv",
            "outputs/radar_cliente_360/cola_cross_sell_contextual.csv",
            "outputs/radar_cliente_360/cola_monitoreo.csv",
        ],
        "supporting_outputs": [
            "outputs/dataset_maestro_segmentado.csv",
            "outputs/microsegmentos_accionables.csv",
            "outputs/topicos_nlp_no_supervisado.csv",
            "outputs/clusters_texto_no_supervisado.csv",
            "outputs/matriz_segmentos_accionables.csv",
            "outputs/exploracion_profunda/persona_cards_segmentos.csv",
            "outputs/exploracion_profunda/ranking_oportunidades_negocio.csv",
            "outputs/exploracion_profunda/usuarios_arquetipo_storytelling.csv",
            "outputs/exploracion_profunda/valor_y_friccion_por_topico.csv",
        ],
        "visuals": [
            "outputs/dashboard_360.png",
            "outputs/matriz_360.png",
            "outputs/nlp_clusters.png",
            "outputs/nlp_seleccion_k.png",
            "outputs/clustering_heatmap.png",
            "outputs/clustering_pca2d.png",
            "outputs/clustering_seleccion_k.png",
        ],
        "reports": [
            "outputs/reporte_04_motor_personalizacion_360.pdf",
            "outputs/reporte_03_tipos_de_usuarios.pdf",
            "outputs/reporte_02_segmentacion_accionable.pdf",
        ],
        "config": [
            "requirements.txt",
        ],
    }

    manifest = []
    for folder, paths in groups.items():
        for rel in paths:
            src = BASE_DIR / rel
            dst = HANDOFF_DIR / folder / Path(rel).name
            copy_file(src, dst)
            if src.exists():
                manifest.append({"group": folder, "file": str(dst.relative_to(HANDOFF_DIR)), "source": rel, "size_bytes": src.stat().st_size})

    readme = """
    # Handoff Pipeline 360 - Datathon Hey Banco 2026

    Esta carpeta contiene los artefactos necesarios para integrar el Motor de Personalizacion 360 en un pipeline.

    ## Orden recomendado

    1. Revisar `reports/reporte_04_motor_personalizacion_360.pdf`.
    2. Leer `pipeline_artifacts/politica_acciones_llm.csv`.
    3. Revisar el contrato de prompt en `pipeline_artifacts/prompt_examples_llm.md`.
    4. Probar el consumo de `pipeline_artifacts/context_packs_llm_top500.jsonl`.
    5. Integrar colas por accion:
       - `cola_retencion_prioritaria.csv`
       - `cola_remediacion_operativa.csv`
       - `cola_soporte_asistido.csv`
       - `cola_cross_sell_contextual.csv`
       - `cola_monitoreo.csv`

    ## Archivos principales

    - `pipeline_artifacts/radar_cliente_360_priorizado.csv`: dataset usuario-nivel con accion, prioridad, score y contexto.
    - `pipeline_artifacts/context_packs_llm_top500.jsonl`: contexto compacto para LLM.
    - `pipeline_artifacts/politica_acciones_llm.csv`: politica auditable de decisiones.
    - `pipeline_artifacts/mapeo_topicos_refinados.csv`: traduccion de topicos a lenguaje negocio.
    - `pipeline_artifacts/experimentos_recomendados.csv`: experimentos y KPIs por accion.

    ## Contrato de integracion LLM

    El LLM debe:

    - recibir un context_pack por usuario,
    - respetar `decision_base.accion_llm`,
    - devolver JSON valido,
    - no inventar beneficios, tasas, aprobaciones o diagnosticos,
    - marcar `requiere_revision_humana=true` en casos sensibles.

    ## Nota

    Los datos originales crudos no se incluyen aqui. Esta carpeta contiene outputs procesados y artefactos de integracion.
    """
    write_text(HANDOFF_DIR / "README.md", readme)

    data_contract = """
    # Data Contract - Motor Personalizacion 360

    ## radar_cliente_360_priorizado.csv

    Grano: 1 fila por `user_id`.

    Campos clave:

    - `user_id`: identificador anonimo de usuario.
    - `segmento_financiero`: cluster financiero macro.
    - `microsegmento_accionable`: perfil accionable.
    - `segmento_conversacional`: contacto puntual o voz intensiva.
    - `topico_refinado`: topico conversacional traducido a negocio.
    - `accion_llm`: accion base para el LLM.
    - `prioridad_llm`: alta, media, baja.
    - `score_prioridad_final`: ordenamiento dentro de colas.
    - `razon_politica`: explicacion de la regla que activo la accion.
    - `canal_sugerido`: canal operativo recomendado.
    - `objetivo`: objetivo de negocio.
    - `kpi`: metrica a mover.

    ## context_packs_llm_top500.jsonl

    Grano: 1 JSON por usuario priorizado.

    Incluye:

    - segmentos,
    - metricas,
    - decision base,
    - restricciones.

    ## colas por accion

    Cada cola es un subconjunto de usuarios filtrado por `accion_llm`.
    Debe ordenarse por `score_prioridad_final` descendente.
    """
    write_text(HANDOFF_DIR / "DATA_CONTRACT.md", data_contract)

    write_text(HANDOFF_DIR / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    shutil.make_archive(str(ZIP_PATH.with_suffix("")), "zip", HANDOFF_DIR)


def main():
    make_pdf()
    make_handoff()
    print(PDF_PATH)
    print(HANDOFF_DIR)
    print(ZIP_PATH)


if __name__ == "__main__":
    main()
