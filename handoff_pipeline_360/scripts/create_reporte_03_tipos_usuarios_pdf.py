from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path

from reportlab.lib import colors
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
DEEP_DIR = OUTPUT_DIR / "exploracion_profunda"
PDF_PATH = OUTPUT_DIR / "reporte_03_tipos_de_usuarios.pdf"

GREEN = colors.HexColor("#00A86B")
DARK = colors.HexColor("#102820")
GRAY = colors.HexColor("#4B5563")
LIGHT_GREEN = colors.HexColor("#E8F7F0")
LIGHT_GRAY = colors.HexColor("#F3F4F6")
LIGHT_BLUE = colors.HexColor("#EAF2FF")
LIGHT_YELLOW = colors.HexColor("#FFF7D6")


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
    return f"{100 * fnum(value):.2f}%"


def pct(value, total) -> str:
    return f"{100 * fnum(value) / max(fnum(total), 1):.1f}%"


def clean_label(label: str) -> str:
    return (label or "Sin dato").replace("·", "-")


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
            fontSize=12.5,
            leading=16,
            textColor=DARK,
            spaceBefore=8,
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
            fontSize=8.2,
            leading=11,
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
            fontSize=11.2,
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
            fontSize=9,
            leading=12.5,
            textColor=colors.HexColor("#374151"),
            backColor=LIGHT_YELLOW,
            borderColor=colors.HexColor("#F59E0B"),
            borderWidth=0.5,
            borderPadding=7,
            spaceAfter=8,
        ),
    }


S = build_styles()


def p(text: str, style="Body") -> Paragraph:
    return Paragraph(str(text), S[style])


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
    canvas.drawString(0.65 * inch, height - 0.35 * inch, "Datathon Hey Banco 2026 - Notebook 03")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#6B7280"))
    canvas.drawRightString(width - 0.65 * inch, 0.35 * inch, f"Pagina {doc.page}")
    canvas.restoreState()


def best_opportunity(opps: list[dict[str, str]], micro: str) -> dict[str, str] | None:
    candidates = [r for r in opps if r.get("microsegmento_accionable") == micro]
    if not candidates:
        return None
    return sorted(candidates, key=lambda r: fnum(r.get("score_oportunidad")), reverse=True)[0]


def archetype_for(archetypes: list[dict[str, str]], micro: str) -> dict[str, str] | None:
    candidates = [r for r in archetypes if r.get("microsegmento_accionable") == micro]
    if not candidates:
        return None
    return sorted(candidates, key=lambda r: fnum(r.get("archetype_score")), reverse=True)[0]


def micro_narrative(micro: dict[str, str]) -> tuple[str, str, str, str]:
    name = micro.get("microsegmento_accionable", "")
    topic = micro.get("topico_dominante", "Sin topico")
    value = micro.get("valor", "")
    friction = micro.get("friccion_operativa", "")
    satisfaction = micro.get("satisfaccion", "")
    intensity = micro.get("intensidad_conversacional", "")

    if "Fricción operativa recurrente" in name:
        what = "Usuarios con senales claras de fallas, reintentos o problemas que obligan al cliente a esforzarse mas de lo normal."
        risk = "Riesgo de costo operativo, tickets repetidos, mala experiencia y deterioro de satisfaccion."
        action = "Atacar causa raiz: revisar transacciones fallidas, bloquear puntos de friccion y mandar guia contextual en app."
        kpi = "Bajar tasa de no procesadas, reducir contactos repetidos y elevar operaciones completadas."
    elif "Bajo engagement" in name:
        what = "Usuarios con bajo valor relativo, satisfaccion baja y alta necesidad de acompanamiento."
        risk = "Riesgo de abandono silencioso: no necesariamente se quejan mas, pero tampoco profundizan su relacion."
        action = "Onboarding, educacion contextual, recordatorios utiles y rutas simples para activar productos clave."
        kpi = "Subir actividad, satisfaccion, productos activos y recurrencia de uso."
    elif "Asistencia por voz" in name:
        what = "Usuarios que muestran preferencia o necesidad de resolver por voz, senal de complejidad o baja comodidad digital."
        risk = "Mayor costo de atencion y posible frustracion si el autoservicio no resuelve."
        action = "Disenar flujos asistidos, callback selectivo y transferencia inteligente entre voz, chat y app."
        kpi = "Reducir tiempo de resolucion, contactos repetidos y escalaciones a asesor."
    elif "Interés en tarjeta" in name:
        what = "Usuarios cuyo tema dominante gira alrededor de tarjeta; pueden tener dudas, uso activo o interes en funcionalidades."
        risk = "Si la experiencia de tarjeta falla, el dolor se vuelve visible rapido porque es un producto cotidiano."
        action = "Mejorar educacion sobre tarjeta, limites, bloqueo, activacion y beneficios; detectar cross-sell cuando hay buen score."
        kpi = "Aumentar uso de tarjeta, conversion a productos relacionados y reducir consultas repetidas."
    elif "Alto valor" in name:
        what = "Clientes financieramente relevantes que tambien muestran esfuerzo conversacional o temas sensibles."
        risk = "Aunque su satisfaccion pueda verse aceptable, la friccion conversacional puede anticipar desgaste futuro."
        action = "Retencion preventiva, beneficios personalizados, revision de problemas y experiencia premium."
        kpi = "Proteger valor transaccional, reducir churn potencial y aumentar profundidad de relacion."
    else:
        what = f"Perfil con valor {value}, friccion {friction}, satisfaccion {satisfaction}, intensidad conversacional {intensity} y tema dominante {topic}."
        risk = "Riesgo por validar con muestra cualitativa."
        action = "Monitorear y revisar conversaciones representativas."
        kpi = "Definir KPI tras validacion."
    return what, risk, action, kpi


def main():
    personas = rows(DEEP_DIR / "persona_cards_segmentos.csv")
    opps = rows(DEEP_DIR / "ranking_oportunidades_negocio.csv")
    archetypes = rows(DEEP_DIR / "usuarios_arquetipo_storytelling.csv")
    topics = rows(DEEP_DIR / "valor_y_friccion_por_topico.csv")
    dataset = rows(OUTPUT_DIR / "dataset_maestro_segmentado.csv")

    if not personas:
        raise FileNotFoundError("No existe persona_cards_segmentos.csv. Ejecuta el notebook 03.")

    total = sum(fnum(r.get("usuarios")) for r in personas)
    topic_counter = Counter(r.get("topico_principal_nlp", "Sin dato") for r in dataset)

    story = []
    story.append(Spacer(1, 0.45 * inch))
    story.append(p("REPORTE EJECUTIVO - NOTEBOOK 03", "Kicker"))
    story.append(p("Tipos de usuarios y narrativa accionable", "Title"))
    story.append(
        p(
            "Este PDF traduce la exploracion profunda del notebook 03 en una narrativa de tipos de usuario: "
            "quienes son, que senales los definen, que significa su friccion conversacional y que accion deberia probar Hey Banco.",
            "Subtitle",
        )
    )
    story.append(
        p(
            "Lectura central: ya no estamos buscando solo clusters. Estamos buscando perfiles de usuario con una accion concreta, "
            "un riesgo de negocio y un KPI que se pueda mover.",
            "Callout",
        )
    )
    overview = [["Tipo de usuario", "Usuarios", "%", "Valor", "Friccion", "Satisfaccion", "Topico"]]
    for r in sorted(personas, key=lambda x: fnum(x.get("usuarios")), reverse=True):
        overview.append(
            [
                clean_label(r.get("microsegmento_accionable")),
                fmt_int(r.get("usuarios")),
                pct(r.get("usuarios"), total),
                r.get("valor"),
                r.get("friccion_operativa"),
                r.get("satisfaccion"),
                r.get("topico_dominante"),
            ]
        )
    story.append(table(overview, [2.0 * inch, 0.65 * inch, 0.45 * inch, 0.65 * inch, 0.75 * inch, 0.85 * inch, 1.15 * inch]))
    story.append(PageBreak())

    story.append(p("1. Que significa friccion conversacional", "H1"))
    story.append(
        p(
            "Friccion conversacional es cualquier senal en la conversacion que indique esfuerzo extra, incertidumbre, molestia o dificultad para resolver algo. "
            "No significa necesariamente enojo; significa que el usuario tuvo que pedir ayuda porque algo no fluyo."
        )
    )
    story.extend(
        bullet(
            [
                "Ejemplos: tarjeta bloqueada, cargo no reconocido, no puedo transferir, quiero hablar con un asesor, quiero cancelar, no aparece mi dinero.",
                "La medimos con keywords explicables y con NLP no supervisado que agrupa conversaciones por temas emergentes.",
                "Es importante porque puede anticipar tickets, abandono, mala satisfaccion o costo operativo.",
            ]
        )
    )
    if topics:
        topic_table = [["Topico", "Usuarios", "% usuarios", "Satisfaccion", "No procesadas", "Friccion textual"]]
        for r in topics:
            topic_table.append(
                [
                    r.get("topico_principal_nlp"),
                    fmt_int(r.get("usuarios")),
                    fmt_pct(r.get("pct_usuarios")),
                    f"{fnum(r.get('satisfaccion_promedio')):.2f}",
                    fmt_pct(r.get("tasa_no_procesadas")),
                    f"{fnum(r.get('friccion_textual')):.2f}",
                ]
            )
        story.append(p("Topicos principales encontrados", "H2"))
        story.append(table(topic_table, [1.75 * inch, 0.8 * inch, 0.8 * inch, 0.85 * inch, 0.9 * inch, 1.0 * inch]))
    story.append(
        p(
            "Nota metodologica: algunos nombres de topicos son automaticos y deben validarse manualmente con conversaciones reales. "
            "Por ejemplo, un grupo etiquetado como retencion puede contener temas de cuenta que requieren renombrarse.",
            "Note",
        )
    )
    story.append(PageBreak())

    for i, micro in enumerate(sorted(personas, key=lambda x: fnum(x.get("usuarios")), reverse=True), start=1):
        name = clean_label(micro.get("microsegmento_accionable"))
        what, risk, action, kpi = micro_narrative(micro)
        opp = best_opportunity(opps, micro.get("microsegmento_accionable"))
        arch = archetype_for(archetypes, micro.get("microsegmento_accionable"))

        story.append(p(f"{i}. {name}", "H1"))
        story.append(
            table(
                [
                    ["Metrica", "Valor"],
                    ["Usuarios", f"{fmt_int(micro.get('usuarios'))} ({pct(micro.get('usuarios'), total)})"],
                    ["Valor", micro.get("valor")],
                    ["Friccion operativa", micro.get("friccion_operativa")],
                    ["Satisfaccion", micro.get("satisfaccion")],
                    ["Intensidad conversacional", micro.get("intensidad_conversacional")],
                    ["Topico dominante", micro.get("topico_dominante")],
                ],
                [2.4 * inch, 3.5 * inch],
            )
        )
        story.append(p("Que tipo de usuario es", "H2"))
        story.append(p(what))
        story.append(p("Riesgo de negocio", "H2"))
        story.append(p(risk))
        story.append(p("Accion recomendada", "H2"))
        story.append(p(action))
        story.append(p("KPI que deberia moverse", "H2"))
        story.append(p(kpi))

        if opp:
            story.append(p("Mejor oportunidad detectada", "H2"))
            story.append(
                table(
                    [
                        ["Topico", "Canal", "Usuarios", "Monto prom.", "Satisfaccion", "No proc.", "Experimento"],
                        [
                            opp.get("topico_principal_nlp"),
                            opp.get("segmento_conversacional"),
                            fmt_int(opp.get("usuarios")),
                            fmt_money(opp.get("monto_promedio")),
                            f"{fnum(opp.get('satisfaccion_promedio')):.2f}",
                            fmt_pct(opp.get("tasa_no_procesadas")),
                            opp.get("experimento_sugerido"),
                        ],
                    ],
                    [1.0 * inch, 0.8 * inch, 0.65 * inch, 0.85 * inch, 0.75 * inch, 0.75 * inch, 2.1 * inch],
                )
            )

        if arch:
            story.append(p("Usuario arquetipo", "H2"))
            story.append(
                table(
                    [
                        ["Usuario", "Caso", "Prioridad", "Monto", "Satisfaccion", "Friccion conversacional"],
                        [
                            arch.get("user_id"),
                            arch.get("caso_de_negocio"),
                            arch.get("prioridad"),
                            fmt_money(arch.get("monto_total")),
                            arch.get("satisfaccion_1_10"),
                            (
                                f"Textual {arch.get('score_friccion_textual')}; "
                                f"NLP {fnum(arch.get('score_friccion_no_supervisada')):.2f}"
                            ),
                        ],
                    ],
                    [0.85 * inch, 1.55 * inch, 0.7 * inch, 0.85 * inch, 0.8 * inch, 1.65 * inch],
                )
            )
            story.append(p(arch.get("razon_explicable", ""), "Small"))

        if i in {2, 4}:
            story.append(PageBreak())
        else:
            story.append(Spacer(1, 0.15 * inch))

    story.append(PageBreak())
    story.append(p("Cierre: como usar estos tipos de usuario", "H1"))
    story.append(
        p(
            "El principal valor del notebook 03 es que transforma microsegmentos en decision. "
            "Cada tipo de usuario debe conectarse con un experimento, un responsable y un KPI."
        )
    )
    story.extend(
        bullet(
            [
                "Para retencion: priorizar alto valor con friccion conversacional y topicos de cancelacion, cuenta o tarjeta.",
                "Para friccion operativa: priorizar friccion operativa recurrente, no procesadas altas, errores, bloqueos y cargos no reconocidos.",
                "Para cross-sell: priorizar interes en tarjeta o productos financieros con buen score, baja friccion y pocos productos activos.",
                "Para experiencia digital: revisar asistencia por voz y soporte intensivo para detectar que flujos de app no estan resolviendo.",
                "Para storytelling: usar usuarios arquetipo y ejemplos de conversaciones por topico, no solo promedios.",
            ]
        )
    )
    story.append(
        p(
            "Recomendacion profesional: antes de crear mas modelos, revisen manualmente 20 conversaciones por topico y 10 usuarios por tipo. "
            "Eso va a afinar nombres, acciones y la narrativa final del datathon.",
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
        title="Reporte 03 Tipos de Usuarios",
        author="Datathon Hey Banco 2026",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="report", frames=[frame], onPage=header_footer)])
    doc.build(story)
    print(PDF_PATH)


if __name__ == "__main__":
    main()
