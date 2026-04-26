from __future__ import annotations

import csv
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


BASE_DIR = Path("/home/rmontanez97/HeyBanco/datathon_2026")
OUTPUT_DIR = BASE_DIR / "outputs"
PDF_PATH = OUTPUT_DIR / "reporte_02_segmentacion_accionable.pdf"

GREEN = colors.HexColor("#00A86B")
DARK = colors.HexColor("#102820")
GRAY = colors.HexColor("#4B5563")
LIGHT_GREEN = colors.HexColor("#E8F7F0")
LIGHT_GRAY = colors.HexColor("#F3F4F6")
RED_LIGHT = colors.HexColor("#FEE2E2")
YELLOW_LIGHT = colors.HexColor("#FEF3C7")
BLUE_LIGHT = colors.HexColor("#DBEAFE")


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def to_float(value, default=0.0) -> float:
    try:
        if value in ("", None):
            return default
        return float(value)
    except Exception:
        return default


def fmt_int(value) -> str:
    return f"{int(round(to_float(value))):,}"


def fmt_pct(value) -> str:
    return f"{100 * to_float(value):.2f}%"


def fmt_money(value) -> str:
    return f"${to_float(value):,.0f}"


def mean(rows: list[dict[str, str]], col: str) -> float:
    vals = [to_float(r.get(col)) for r in rows if r.get(col) not in ("", None)]
    return statistics.fmean(vals) if vals else 0.0


def count_by(rows: list[dict[str, str]], col: str) -> Counter:
    return Counter(r.get(col, "Sin dato") or "Sin dato" for r in rows)


def pct(part: int, total: int) -> str:
    return f"{100 * part / max(total, 1):.1f}%"


def top_counter_table(counter: Counter, total: int, limit: int | None = None) -> list[list[str]]:
    items = counter.most_common(limit)
    return [["Categoria", "Usuarios", "% total"]] + [
        [str(k), fmt_int(v), pct(v, total)] for k, v in items
    ]


def styles():
    base = getSampleStyleSheet()
    return {
        "Title": ParagraphStyle(
            "Title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=24,
            leading=30,
            textColor=DARK,
            alignment=TA_LEFT,
            spaceAfter=14,
        ),
        "Subtitle": ParagraphStyle(
            "Subtitle",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=12,
            leading=17,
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
            fontSize=12.5,
            leading=16,
            textColor=DARK,
            spaceBefore=9,
            spaceAfter=5,
        ),
        "Body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9.8,
            leading=14,
            textColor=colors.HexColor("#111827"),
            spaceAfter=6,
        ),
        "Small": ParagraphStyle(
            "Small",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=8.4,
            leading=11.3,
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
            fontSize=11.5,
            leading=16,
            textColor=DARK,
            backColor=LIGHT_GREEN,
            borderColor=GREEN,
            borderWidth=1,
            borderPadding=8,
            spaceBefore=5,
            spaceAfter=10,
        ),
    }


S = styles()


def p(text: str, style="Body") -> Paragraph:
    return Paragraph(text, S[style])


def bullet(items: list[str]) -> list[Paragraph]:
    return [p(f"&bull; {item}") for item in items]


def table(data: list[list], widths=None, header=True, font_size=8.2) -> Table:
    converted = []
    for row in data:
        converted.append([
            cell if hasattr(cell, "getPlainText") else Paragraph(str(cell), S["Small"])
            for cell in row
        ])
    t = Table(converted, colWidths=widths, hAlign="LEFT", repeatRows=1 if header else 0)
    commands = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("LEADING", (0, 0), (-1, -1), font_size + 2.5),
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
    canvas.drawString(0.65 * inch, height - 0.35 * inch, "Datathon Hey Banco 2026 · Notebook 02")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#6B7280"))
    canvas.drawRightString(width - 0.65 * inch, 0.35 * inch, f"Pagina {doc.page}")
    canvas.restoreState()


def as_rows_from_counter(counter: Counter, total: int, title: str) -> list:
    story = [p(title, "H2"), table(top_counter_table(counter, total), [3.1 * inch, 1.2 * inch, 1.1 * inch])]
    story.append(Spacer(1, 0.08 * inch))
    return story


def aggregate_micro(rows: list[dict[str, str]]) -> list[list[str]]:
    if not rows:
        return [["Microsegmento", "Usuarios", "Lectura"], ["Pendiente", "N/A", "Ejecutar notebook 02 actualizado para generar microsegmentos."]]
    out = [["Microsegmento accionable", "Usuarios", "Topico", "Lectura"]]
    rows_sorted = sorted(rows, key=lambda r: to_float(r.get("usuarios")), reverse=True)
    for r in rows_sorted[:12]:
        out.append(
            [
                r.get("microsegmento_accionable", r.get("microsegmento_id", "N/A")),
                fmt_int(r.get("usuarios")),
                r.get("topico_principal_moda", r.get("topico_dominante", "N/A")),
                (
                    f"Valor prom. {fmt_money(r.get('monto_promedio'))}; "
                    f"satisfaccion {to_float(r.get('satisfaccion_promedio')):.2f}; "
                    f"friccion {fmt_pct(r.get('tasa_no_procesadas'))}"
                ),
            ]
        )
    return out


def main():
    df = read_csv_rows(OUTPUT_DIR / "dataset_maestro_segmentado.csv")
    matrix = read_csv_rows(OUTPUT_DIR / "matriz_segmentos_accionables.csv")
    micro = read_csv_rows(OUTPUT_DIR / "microsegmentos_accionables.csv")
    topics = read_csv_rows(OUTPUT_DIR / "topicos_nlp_no_supervisado.csv")
    text_clusters = read_csv_rows(OUTPUT_DIR / "clusters_texto_no_supervisado.csv")
    retention = read_csv_rows(OUTPUT_DIR / "usuarios_priorizados_retencion.csv")
    friction = read_csv_rows(OUTPUT_DIR / "usuarios_priorizados_friccion.csv")
    cross_sell = read_csv_rows(OUTPUT_DIR / "usuarios_priorizados_cross_sell.csv")

    if not df:
        raise FileNotFoundError("No existe outputs/dataset_maestro_segmentado.csv")

    total = len(df)
    fin = count_by(df, "segmento_financiero")
    conv = count_by(df, "segmento_conversacional")
    cases = count_by(df, "caso_de_negocio")
    priority = count_by(df, "prioridad")
    micro_counter = count_by(df, "microsegmento_accionable") if "microsegmento_accionable" in df[0] else Counter()
    topic_counter = count_by(df, "topico_principal_nlp") if "topico_principal_nlp" in df[0] else Counter()

    avg_stats = {
        "monto_total": mean(df, "monto_total"),
        "ingreso": mean(df, "ingreso_mensual_mxn"),
        "score": mean(df, "score_buro"),
        "satisfaccion": mean(df, "satisfaccion_1_10"),
        "tasa_no_proc": mean(df, "tasa_no_procesadas"),
        "interacciones": mean(df, "total_interacciones"),
        "productos": mean(df, "productos_activos"),
    }

    story = []
    story.append(Spacer(1, 0.45 * inch))
    story.append(p("REPORTE EJECUTIVO · NOTEBOOK 02", "Kicker"))
    story.append(p("Segmentacion accionable de finanzas + conversaciones", "Title"))
    story.append(
        p(
            "Este documento explica que descubrimos, por que importa, que dice cada capa del analisis "
            "y como se traduce en decisiones para retencion, friccion operativa y cross-sell.",
            "Subtitle",
        )
    )
    story.append(
        p(
            "Tesis central: el valor del proyecto no esta en tener clusters; esta en convertir comportamiento financiero "
            "y conversacional en perfiles accionables, razones explicables y experimentos de negocio.",
            "Callout",
        )
    )
    story.append(
        table(
            [
                ["Metrica", "Resultado"],
                ["Usuarios en dataset maestro", fmt_int(total)],
                ["Monto promedio por usuario", fmt_money(avg_stats["monto_total"])],
                ["Ingreso promedio mensual", fmt_money(avg_stats["ingreso"])],
                ["Score buro promedio", f"{avg_stats['score']:.1f}"],
                ["Satisfaccion promedio", f"{avg_stats['satisfaccion']:.2f}/10"],
                ["Tasa promedio no procesadas", fmt_pct(avg_stats["tasa_no_proc"])],
                ["Interacciones promedio por usuario", f"{avg_stats['interacciones']:.2f}"],
                ["Productos activos promedio", f"{avg_stats['productos']:.2f}"],
            ],
            [3.2 * inch, 2.7 * inch],
        )
    )
    story.append(PageBreak())

    story.append(p("1. Que construye el notebook 02", "H1"))
    story.append(
        p(
            "El notebook 02 toma los datos de clientes, productos, transacciones y conversaciones, "
            "los agrega a nivel user_id y genera una vista maestra de decision. Esa vista ya no describe tablas; "
            "describe personas financieras: cuanto valor tienen, cuanta friccion viven, que productos usan, "
            "como conversan y que accion conviene activar.",
        )
    )
    story.extend(
        bullet(
            [
                "Nivel de analisis: un registro por usuario.",
                "Capas usadas: financiera, operativa, productos, conversacional, NLP por keywords y NLP no supervisado.",
                "Salida principal: dataset_maestro_segmentado.csv.",
                "Salida de negocio: listas priorizadas para retencion, friccion operativa y cross-sell.",
            ]
        )
    )
    story.append(p("Por que importa", "H2"))
    story.append(
        p(
            "Porque el banco no necesita solamente saber que existen grupos. Necesita saber que grupo requiere una accion, "
            "que tan prioritaria es, cual es la razon explicable y que KPI deberia moverse si se actua correctamente."
        )
    )

    story.append(p("2. Segmentacion financiera macro", "H1"))
    story.append(
        p(
            "La primera capa mantiene tres perfiles grandes. Son faciles de explicar y sirven como mapa ejecutivo. "
            "No son suficientes para personalizar, pero ayudan a organizar la historia."
        )
    )
    story.extend(as_rows_from_counter(fin, total, "Distribucion de segmentos financieros"))
    story.append(
        table(
            [
                ["Segmento", "Que dice", "Implicacion"],
                [
                    "Alto valor",
                    "Usuarios con mayor actividad, monto, score, ingreso o profundidad de relacion.",
                    "Cuidarlos y expandir la relacion: retencion, beneficios, productos premium.",
                ],
                [
                    "Riesgo operativo",
                    "Usuarios con mas senales de friccion, no procesadas o reintentos.",
                    "Reducir fallas antes de que se conviertan en queja, abandono o costo operativo.",
                ],
                [
                    "Bajo engagement / mixto por validar",
                    "Usuarios con menor actividad, menor profundidad o satisfaccion mas baja.",
                    "Investigar si son nuevos, dormidos, frustrados o de bajo potencial.",
                ],
            ],
            [1.55 * inch, 2.55 * inch, 2.65 * inch],
        )
    )
    story.append(PageBreak())

    story.append(p("3. Segmentacion conversacional", "H1"))
    story.append(
        p(
            "La capa conversacional separa principalmente usuarios de contacto puntual contra usuarios intensivos en voz. "
            "Esto importa porque el canal puede revelar complejidad, urgencia, preferencia de atencion o barreras digitales."
        )
    )
    story.extend(as_rows_from_counter(conv, total, "Distribucion conversacional"))
    story.append(
        p(
            "Lectura: la mayoria usa contacto puntual, pero el grupo de voz intensiva es estrategico. "
            "Aunque sea menor en tamano, puede concentrar problemas que no se resuelven bien por autoservicio."
        )
    )

    story.append(p("4. Matriz finanzas x conversacion", "H1"))
    story.append(
        p(
            "La matriz cruzada es uno de los hallazgos mas importantes. Combina valor financiero con comportamiento conversacional. "
            "Esto permite pasar de 'segmentos descriptivos' a 'rutas de accion'."
        )
    )
    matrix_table = [["Segmento financiero", "Segmento conversacional", "Usuarios", "% total", "Monto prom.", "Satisfaccion", "No proc."]]
    for r in sorted(matrix, key=lambda x: to_float(x.get("usuarios")), reverse=True):
        matrix_table.append(
            [
                r.get("segmento_financiero"),
                r.get("segmento_conversacional"),
                fmt_int(r.get("usuarios")),
                fmt_pct(r.get("pct_total")),
                fmt_money(r.get("monto_transaccionado_promedio")),
                f"{to_float(r.get('satisfaccion_promedio')):.2f}",
                fmt_pct(r.get("tasa_no_procesadas")),
            ]
        )
    story.append(table(matrix_table, [1.45 * inch, 1.25 * inch, 0.7 * inch, 0.65 * inch, 1.0 * inch, 0.75 * inch, 0.75 * inch]))
    story.append(
        p(
            "Como leerla: si un grupo tiene alto monto y baja satisfaccion, es candidato a retencion. "
            "Si tiene alta tasa de no procesadas, es candidato a remediacion operativa. "
            "Si tiene pocos productos y buen score, puede ser candidato a cross-sell."
        )
    )
    story.append(PageBreak())

    story.append(p("5. Microsegmentos: la capa de personalizacion", "H1"))
    story.append(
        p(
            "Aqui resolvemos el primer bloqueo detectado: tres segmentos son demasiado generales. "
            "La microsegmentacion agrega perfiles mas puntuales, pensados para campanas, dashboards y priorizacion operacional."
        )
    )
    if micro_counter:
        story.extend(as_rows_from_counter(micro_counter, total, "Distribucion de microsegmentos en el dataset maestro"))
    story.append(table(aggregate_micro(micro), [2.15 * inch, 0.65 * inch, 1.15 * inch, 2.9 * inch]))
    story.append(
        p(
            "Que dice: ya no hablamos solamente de 'alto valor' o 'riesgo operativo'. Ahora aparecen perfiles como "
            "alto valor en riesgo, friccion operativa recurrente, potencial cross-sell, asistencia por voz o bajo engagement vulnerable. "
            "Eso permite personalizar accion, mensaje y KPI."
        )
    )

    story.append(p("6. NLP: de keywords a topicos emergentes", "H1"))
    story.append(
        p(
            "El notebook 02 tiene dos niveles de NLP. El primero usa keywords para senales faciles de auditar: cancelar, tarjeta, bloqueo, pago, credito, fraude, transferencia o error. "
            "El segundo usa TF-IDF + NMF y clustering de texto para descubrir topicos sin etiquetas manuales."
        )
    )
    if topic_counter:
        story.extend(as_rows_from_counter(topic_counter, total, "Topico NLP principal por usuario"))
    if topics:
        topic_rows = [["Topico NMF", "Etiqueta", "Terminos principales"]]
        for r in topics[:10]:
            topic_rows.append(
                [
                    r.get("topico_nmf_id", ""),
                    r.get("topico_label", ""),
                    r.get("terminos_principales", ""),
                ]
            )
        story.append(table(topic_rows, [0.75 * inch, 1.65 * inch, 4.3 * inch]))
    if text_clusters:
        cluster_rows = [["Cluster texto", "Etiqueta", "Conversaciones", "Terminos"]]
        for r in sorted(text_clusters, key=lambda x: to_float(x.get("conversaciones")), reverse=True)[:10]:
            cluster_rows.append(
                [
                    r.get("cluster_texto_id", ""),
                    r.get("cluster_texto_label", ""),
                    fmt_int(r.get("conversaciones")),
                    r.get("terminos_principales", ""),
                ]
            )
        story.append(Spacer(1, 0.1 * inch))
        story.append(table(cluster_rows, [0.75 * inch, 1.45 * inch, 0.85 * inch, 3.65 * inch]))
    story.append(
        p(
            "Por que importa: las keywords explican dolores conocidos; los topicos no supervisados ayudan a descubrir temas que no habiamos etiquetado. "
            "Esto evita que el analisis conversacional se quede solo en 'texto contra voz'."
        )
    )
    story.append(PageBreak())

    story.append(p("7. Casos de negocio y prioridad", "H1"))
    story.append(
        p(
            "El notebook traduce perfiles en tres rutas de accion. La columna caso_de_negocio asigna a cada usuario una intencion operativa."
        )
    )
    story.extend(as_rows_from_counter(cases, total, "Distribucion de casos de negocio"))
    story.extend(as_rows_from_counter(priority, total, "Distribucion de prioridad"))
    story.append(
        table(
            [
                ["Caso", "Usuarios priorizados", "Accion", "KPI esperado"],
                [
                    "Retencion proactiva",
                    fmt_int(len(retention)),
                    "Atencion prioritaria, beneficio personalizado y diagnostico de causa raiz.",
                    "Reducir churn, mejorar satisfaccion, reducir contactos repetidos.",
                ],
                [
                    "Friccion operativa",
                    fmt_int(len(friction)),
                    "Alerta operativa, revision de fallas, mensaje contextual en app.",
                    "Reducir no procesadas, tickets y reintentos; aumentar operaciones completadas.",
                ],
                [
                    "Cross-sell asistido",
                    fmt_int(len(cross_sell)),
                    "Oferta personalizada de credito, inversion, seguro o Hey Pro.",
                    "Aumentar conversion, productos por cliente e ingreso por usuario.",
                ],
            ],
            [1.35 * inch, 0.9 * inch, 2.45 * inch, 2.1 * inch],
        )
    )

    story.append(p("8. Que significa cada descubrimiento", "H1"))
    story.extend(
        bullet(
            [
                "La cobertura por user_id permite recomendaciones individualizadas, no solo reportes agregados.",
                "Los segmentos macro son buenos para contar la historia, pero los microsegmentos son los que habilitan personalizacion.",
                "El grupo de riesgo operativo es una oportunidad de eficiencia: menos fallas pueden significar menos tickets y mejor experiencia.",
                "El grupo de alto valor no debe tratarse como una sola masa: algunos son autosuficientes, otros muestran friccion o riesgo de retencion.",
                "El NLP no supervisado agrega descubrimiento: permite ver temas emergentes sin depender completamente de reglas manuales.",
                "Las recomendaciones son explicables por usuario, lo cual es clave para convencer a negocio y para auditar decisiones.",
            ]
        )
    )
    story.append(PageBreak())

    story.append(p("9. Limitaciones importantes", "H1"))
    story.extend(
        bullet(
            [
                "KMeans y NMF son interpretables, pero simplifican la realidad. No deben presentarse como verdad final.",
                "Los nombres de microsegmentos son heuristicas ejecutivas; deben validarse con expertos de producto, operaciones y riesgo.",
                "Las reglas de negocio usan umbrales por cuantiles. Funcionan para prototipo, pero deben calibrarse con KPIs reales.",
                "El NLP no supervisado descubre temas, pero necesita revision humana de conversaciones representativas.",
                "Si los datos son sinteticos, las conclusiones deben tratarse como hipotesis de negocio, no como evidencia productiva final.",
            ]
        )
    )

    story.append(p("10. Que sigue", "H1"))
    story.append(
        p(
            "Antes de seguir construyendo mas notebooks, lo mas valioso es convertir estos hallazgos en una narrativa y en validacion cualitativa."
        )
    )
    story.extend(
        bullet(
            [
                "Revisar 10 usuarios arquetipo por cada caso de negocio.",
                "Revisar conversaciones representativas por topico NLP.",
                "Confirmar con negocio si las acciones recomendadas son operables.",
                "Definir 3 experimentos: retencion, friccion operativa y cross-sell.",
                "Preparar un dashboard con microsegmento, topico, prioridad, accion y KPI.",
                "Medir impacto con pilotos antes de pensar en automatizacion productiva.",
            ]
        )
    )
    story.append(
        p(
            "Conclusion: el notebook 02 ya tiene una base fuerte. El reto ahora no es encontrar mas clusters, sino decidir cuales perfiles tienen una accion concreta, "
            "un responsable de negocio y una metrica de exito.",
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
        title="Reporte 02 Segmentacion Accionable",
        author="Datathon Hey Banco 2026",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="report", frames=[frame], onPage=header_footer)])
    doc.build(story)
    print(PDF_PATH)


if __name__ == "__main__":
    main()
