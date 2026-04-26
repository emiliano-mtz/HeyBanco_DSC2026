"""
Genera el PDF de documentacion de Havi 360 — Datathon Hey Banco 2026
Ejecutar: python generate_pdf.py
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY, TA_RIGHT
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# ── Paleta Hey Banco ───────────────────────────────────────────
C_DARK     = colors.HexColor("#0f0f1a")
C_PURPLE   = colors.HexColor("#7c5cfc")
C_BLUE     = colors.HexColor("#4f8ef7")
C_TEAL     = colors.HexColor("#22d3a0")
C_YELLOW   = colors.HexColor("#f59e0b")
C_RED      = colors.HexColor("#f87171")
C_ORANGE   = colors.HexColor("#fb923c")
C_GRAY     = colors.HexColor("#64748b")
C_LIGHT    = colors.HexColor("#f1f5f9")
C_MID      = colors.HexColor("#e2e8f0")
C_WHITE    = colors.white
C_BG_CHAT  = colors.HexColor("#1e1e2e")
C_BUBBLE_AI   = colors.HexColor("#2d2d44")
C_BUBBLE_USER = colors.HexColor("#7c5cfc")

W, H = A4

styles = getSampleStyleSheet()

def S(name, **kw):
    return ParagraphStyle(name, parent=styles["Normal"], **kw)

S_BODY      = S("Body", fontSize=10, leading=15, textColor=C_DARK, spaceAfter=4, alignment=TA_JUSTIFY)
S_BODY_SM   = S("BodySm", fontSize=9, leading=13, textColor=C_GRAY, spaceAfter=3)
S_BULLET    = S("Bullet", fontSize=10, leading=15, textColor=C_DARK, leftIndent=14, spaceAfter=3)
S_TH        = S("TH", fontSize=9, leading=12, textColor=C_WHITE, fontName="Helvetica-Bold", alignment=TA_CENTER)
S_TC        = S("TC", fontSize=9, leading=13, textColor=C_DARK)
S_TC_SM     = S("TCSM", fontSize=8, leading=12, textColor=C_DARK)

def hr(color=C_PURPLE, t=1.5):
    return HRFlowable(width="100%", thickness=t, color=color, spaceAfter=8, spaceBefore=4)

def sp(h=6):
    return Spacer(1, h)

def B(t): return f"<b>{t}</b>"
def I(t): return f"<i>{t}</i>"
def C(t, c): return f'<font color="{c}">{t}</font>'

def section_title(text, color=C_PURPLE):
    return [
        sp(10),
        Paragraph(text, S("ST" + text[:4], fontSize=18, leading=24, textColor=color,
                           fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=4)),
        hr(color),
    ]

def subsection(text, color=C_BLUE):
    return Paragraph(text, S("SS" + text[:4], fontSize=13, leading=18, textColor=color,
                              fontName="Helvetica-Bold", spaceBefore=8, spaceAfter=4))

def card_table(rows, widths, hdr_bg=C_DARK):
    ts = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), hdr_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), C_WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [C_WHITE, C_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, C_MID),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ])
    return Table(rows, colWidths=widths, style=ts, repeatRows=1)

# ── Chat bubble helpers ──────────────────────────────────────────
def bubble_ai(text):
    """Burbuja del asistente Havi 360 (izquierda, oscura)."""
    inner = Table(
        [[Paragraph(text, S("BAI", fontSize=9, leading=14, textColor=C_WHITE))]],
        colWidths=[10.5*cm]
    )
    inner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), C_BUBBLE_AI),
        ("LEFTPADDING", (0, 0), (0, 0), 10),
        ("RIGHTPADDING", (0, 0), (0, 0), 10),
        ("TOPPADDING", (0, 0), (0, 0), 8),
        ("BOTTOMPADDING", (0, 0), (0, 0), 8),
    ]))
    row = Table(
        [[Paragraph("🤖", S("AVI", fontSize=12, alignment=TA_CENTER)), inner, Paragraph("", S("Sp"))]],
        colWidths=[1.2*cm, 10.5*cm, 5.3*cm]
    )
    row.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return row

def bubble_user(text, nombre="Usuario"):
    """Burbuja del usuario (derecha, púrpura)."""
    inner = Table(
        [[Paragraph(text, S("BU", fontSize=9, leading=14, textColor=C_WHITE))]],
        colWidths=[9.5*cm]
    )
    inner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), C_BUBBLE_USER),
        ("LEFTPADDING", (0, 0), (0, 0), 10),
        ("RIGHTPADDING", (0, 0), (0, 0), 10),
        ("TOPPADDING", (0, 0), (0, 0), 8),
        ("BOTTOMPADDING", (0, 0), (0, 0), 8),
    ]))
    row = Table(
        [[Paragraph("", S("SpL")), inner, Paragraph("👤", S("USI", fontSize=12, alignment=TA_CENTER))]],
        colWidths=[6.3*cm, 9.5*cm, 1.2*cm]
    )
    row.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return row

def chat_box(exchanges, bg=C_BG_CHAT):
    """Caja de chat completa con fondo oscuro."""
    rows = []
    for sender, text in exchanges:
        if sender == "ai":
            rows.append([bubble_ai(text)])
        else:
            rows.append([bubble_user(text)])
        rows.append([sp(4)])
    t = Table(rows, colWidths=[W - 4*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), bg),
        ("LEFTPADDING", (0, 0), (0, -1), 10),
        ("RIGHTPADDING", (0, 0), (0, -1), 10),
        ("TOPPADDING", (0, 0), (0, -1), 6),
        ("BOTTOMPADDING", (0, 0), (0, -1), 6),
    ]))
    return t

def contrast_box(sin_havi, con_havi):
    """Caja de contraste Sin Havi 360 vs Con Havi 360."""
    sin = Table(
        [[Paragraph("❌  Sin Havi 360", S("SHT", fontSize=10, textColor=C_WHITE, fontName="Helvetica-Bold"))],
         [Paragraph(sin_havi, S("SHD", fontSize=9, leading=13, textColor=C_LIGHT))]],
        colWidths=[(W - 4*cm) / 2 - 0.3*cm]
    )
    sin.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#7f1d1d")),
        ("LEFTPADDING", (0, 0), (0, -1), 10),
        ("RIGHTPADDING", (0, 0), (0, -1), 10),
        ("TOPPADDING", (0, 0), (0, -1), 7),
        ("BOTTOMPADDING", (0, 0), (0, -1), 7),
    ]))
    con = Table(
        [[Paragraph("✅  Con Havi 360°", S("CHT", fontSize=10, textColor=C_WHITE, fontName="Helvetica-Bold"))],
         [Paragraph(con_havi, S("CHD", fontSize=9, leading=13, textColor=C_LIGHT))]],
        colWidths=[(W - 4*cm) / 2 - 0.3*cm]
    )
    con.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#14532d")),
        ("LEFTPADDING", (0, 0), (0, -1), 10),
        ("RIGHTPADDING", (0, 0), (0, -1), 10),
        ("TOPPADDING", (0, 0), (0, -1), 7),
        ("BOTTOMPADDING", (0, 0), (0, -1), 7),
    ]))
    outer = Table([[sin, sp(6), con]], colWidths=[(W-4*cm)/2 - 0.3*cm, 0.6*cm, (W-4*cm)/2 - 0.3*cm])
    outer.setStyle(TableStyle([("VALIGN", (0,0),(-1,-1), "TOP")]))
    return outer

def radar_box(items, color):
    """Caja de lo que Havi 360 ya sabe (Motor 360°)."""
    rows = []
    for label, value in items:
        rows.append([
            Paragraph(B(label), S("RL"+label[:3], fontSize=8, textColor=color, fontName="Helvetica-Bold")),
            Paragraph(value, S("RV"+label[:3], fontSize=9, leading=13, textColor=C_DARK)),
        ])
    t = Table(rows, colWidths=[4.5*cm, 12.5*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_LIGHT),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, -2), 0.3, C_MID),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t

def persona_header(nombre, uid, segmento, accion, prioridad, color):
    hdr = Table(
        [[Paragraph(f"{nombre}  —  {uid}", S("PH"+uid[:3], fontSize=16, textColor=C_WHITE,
                    fontName="Helvetica-Bold")),
          Paragraph(f"🎯 {accion}", S("PA"+uid[:3], fontSize=9, textColor=C_WHITE,
                    alignment=TA_RIGHT))],
         [Paragraph(f"Segmento: {B(segmento)}", S("PS"+uid[:3], fontSize=10, textColor=C_LIGHT)),
          Paragraph(f"Prioridad: {B(prioridad)}", S("PP"+uid[:3], fontSize=9, textColor=C_LIGHT,
                    alignment=TA_RIGHT))]],
        colWidths=[12*cm, 5*cm]
    )
    hdr.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), color),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (0, 0), 10),
        ("TOPPADDING", (0, 1), (-1, 1), 2),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return hdr

def impact_bar(label, value_str, color):
    t = Table(
        [[Paragraph(B(label), S("IB"+label[:3], fontSize=10, textColor=C_WHITE, fontName="Helvetica-Bold")),
          Paragraph(value_str, S("IV"+label[:3], fontSize=14, textColor=C_WHITE,
                    fontName="Helvetica-Bold", alignment=TA_RIGHT))]],
        colWidths=[10*cm, 7*cm]
    )
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), color),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t

# ══════════════════════════════════════════════════════════════
# SECCIONES DEL PDF
# ══════════════════════════════════════════════════════════════

def build_cover():
    e = []
    e.append(sp(55))
    e.append(Paragraph("Hey Banco  ·  Datathon 2026", S("Logo", fontSize=12,
        textColor=C_GRAY, alignment=TA_CENTER)))
    e.append(sp(18))
    e.append(Paragraph("Havi 360", S("Title", fontSize=60, leading=64, textColor=C_DARK,
        fontName="Helvetica-Bold", alignment=TA_CENTER)))
    e.append(Paragraph(C("Asistente de Bienestar Financiero", "#7c5cfc"),
        S("Sub", fontSize=18, leading=24, textColor=C_PURPLE,
          fontName="Helvetica-Bold", alignment=TA_CENTER)))
    e.append(sp(28))
    e.append(hr(C_PURPLE, 2))
    e.append(sp(10))
    e.append(Paragraph("Motor de Personalización 360°", S("D1", fontSize=15,
        textColor=C_DARK, alignment=TA_CENTER, fontName="Helvetica-Bold")))
    e.append(sp(6))
    e.append(Paragraph(
        "Hiper-personalización bancaria con ML + LLM · 5 personas reales · 5 segmentos accionables",
        S("D2", fontSize=11, textColor=C_GRAY, alignment=TA_CENTER)))
    e.append(sp(36))

    tags = [("Gemini 2.5 Flash", C_BLUE), ("Google Cloud SQL", C_TEAL),
            ("Motor 360° ML", C_PURPLE), ("Datathon 2026", C_YELLOW)]
    row = [[Paragraph(f'<font color="{col}">◉</font>  {lbl}',
                      S(f"T{lbl[:2]}", fontSize=10, textColor=C_DARK, alignment=TA_CENTER))
            for lbl, col in tags]]
    t = Table(row, colWidths=[(W - 4*cm)/4]*4)
    t.setStyle(TableStyle([("ALIGN",(0,0),(-1,-1),"CENTER")]))
    e.append(t)
    e.append(sp(32))
    e.append(Paragraph("Monterrey, México  ·  2026",
        S("Dt", fontSize=9, textColor=C_GRAY, alignment=TA_CENTER)))
    e.append(PageBreak())
    return e

def build_executive_summary():
    e = []
    e += section_title("¿Qué es Havi 360?")
    e.append(Paragraph(
        "Havi 360 es el asistente conversacional de bienestar financiero de <b>Hey Banco</b>, "
        "impulsado por Gemini 2.5 Flash y un Motor de Personalización 360° pre-computado con ML. "
        "Cada conversación se construye sobre un perfil individual que combina datos financieros reales, "
        "historial conversacional y segmentación accionable — sin respuestas genéricas.", S_BODY))
    e.append(sp(10))
    e += section_title("El Problema", C_BLUE)
    problems = [
        ("Millones de interacciones sin contexto",
         "Los clientes reciben respuestas idénticas sin importar su historial, nivel de riesgo o urgencia."),
        ("Señales de churn invisibles",
         "Las menciones de cancelación, fricción operativa y baja satisfacción se pierden en el volumen."),
        ("Cross-sell inoportuno",
         "Ofrecer productos al usuario incorrecto en el momento equivocado daña la relación."),
        ("Escalaciones innecesarias",
         "Sin contexto, problemas resolubles en 30 segundos terminan en llamadas de 20 minutos."),
    ]
    for t, d in problems:
        e.append(Paragraph(f"●  <b>{t}:</b>  {d}", S_BULLET))
    e.append(sp(10))
    e += section_title("La Solución en 4 Pilares", C_TEAL)
    pilares = [
        ("Motor 360°", C_PURPLE,
         "Pipeline ML offline que clasifica a cada usuario en 1 de 5 acciones accionables."),
        ("NLP Hiper-Personalizado", C_BLUE,
         "65+ keywords detectan el contexto del mensaje y cruzan con el segmento para generar instrucciones únicas."),
        ("Elegibilidad verificada en BD", C_TEAL,
         "Ningún producto se sugiere sin verificar en Cloud SQL que el cliente no lo tiene y que cumple los criterios."),
        ("CTAs Contextuales", C_YELLOW,
         "Tarjetas de acción (teléfono, WhatsApp, app) solo aparecen cuando el usuario menciona keywords relevantes."),
    ]
    rows = []
    for lbl, col, desc in pilares:
        rows.append([
            Paragraph(B(f"✓  {lbl}"), S("PH"+lbl[:2], fontSize=9, textColor=C_WHITE,
                                         fontName="Helvetica-Bold")),
            Paragraph(desc, S("PD"+lbl[:2], fontSize=9, leading=13, textColor=C_DARK)),
        ])
    ts = TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), C_DARK),
        ("BACKGROUND", (1, 0), (1, -1), C_LIGHT),
        ("GRID", (0, 0), (-1, -1), 0.4, C_MID),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ])
    e.append(Table(rows, colWidths=[5*cm, 12*cm], style=ts))
    e.append(PageBreak())
    return e

def build_architecture():
    e = []
    e += section_title("Arquitectura del Sistema")
    layers = [
        ("FRONTEND", "Dashboard HTML/CSS/JS  ·  Chart.js  ·  Markdown renderer",
         "Interfaz web en tiempo real con dashboard financiero, chat IA y CTAs animadas", C_BLUE),
        ("HTTP SERVER", "Python ThreadingHTTPServer  ·  Puerto 8888",
         "Endpoints /chat (POST) y /profile (GET). Sirve archivos estáticos sin frameworks", C_PURPLE),
        ("LLM LAYER", "Gemini 2.5 Flash API  ·  Backoff exponencial 429",
         "System prompt dinámico por usuario + historial 6 turnos + instrucciones NLP inyectadas", C_TEAL),
        ("MOTOR 360°", "Pipeline pre-computado  ·  Radar CSV + Context Packs JSONL",
         "Segmentación ML offline → accion_llm + score_prioridad_final + restricciones por usuario", C_YELLOW),
        ("BASE DE DATOS", "MySQL  ·  Google Cloud SQL  ·  SQLAlchemy + PyMySQL",
         "Tablas: clientes, productos, transacciones  ·  10k+ usuarios anonimizados reales", C_RED),
    ]
    for layer, tech, desc, col in layers:
        row = Table(
            [[Paragraph(layer, S(f"L{layer[:2]}", fontSize=10, textColor=C_WHITE,
                                  fontName="Helvetica-Bold", alignment=TA_CENTER)),
              Paragraph(f"<b>{tech}</b><br/><font color='#94a3b8'>{desc}</font>",
                        S(f"LD{layer[:2]}", fontSize=9, leading=14, textColor=C_WHITE))]],
            colWidths=[3.2*cm, 13.8*cm]
        )
        row.setStyle(TableStyle([
            ("BACKGROUND", (0,0),(0,0), col),
            ("BACKGROUND", (1,0),(1,0), C_DARK),
            ("LEFTPADDING",(0,0),(-1,-1),10),
            ("RIGHTPADDING",(0,0),(-1,-1),10),
            ("TOPPADDING",(0,0),(-1,-1),9),
            ("BOTTOMPADDING",(0,0),(-1,-1),9),
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("LINEBELOW",(0,0),(-1,0),0.5,C_DARK),
        ]))
        e.append(row)
        e.append(sp(2))

    e.append(sp(14))
    e += section_title("Flujo de una Conversación", C_BLUE)
    steps = [
        ("1","Usuario ingresa ID (ej. USR-13907 — Martín)", C_PURPLE),
        ("2","Server carga Motor 360°: radar, context pack, perfil SQL", C_BLUE),
        ("3","Se construye system prompt: accion_llm + señales históricas + restricciones", C_TEAL),
        ("4","Usuario envía mensaje → NLP detecta categorías (65+ keywords)", C_YELLOW),
        ("5","Se inyectan: instrucciones NLP × segmento + productos elegibles + promociones", C_PURPLE),
        ("6","Gemini 2.5 Flash genera respuesta personalizada (máx. 2048 tokens)", C_BLUE),
        ("7","Frontend recibe respuesta + CTAs contextuales → dashboard en tiempo real", C_TEAL),
    ]
    for num, desc, col in steps:
        row = Table(
            [[Paragraph(num, S(f"SN{num}", fontSize=12, textColor=C_WHITE,
                                fontName="Helvetica-Bold", alignment=TA_CENTER)),
              Paragraph(desc, S(f"SD{num}", fontSize=10, leading=14, textColor=C_DARK))]],
            colWidths=[1.2*cm, 15.8*cm]
        )
        row.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(0,0),col),
            ("BACKGROUND",(1,0),(1,0),C_LIGHT),
            ("LEFTPADDING",(0,0),(-1,-1),8),
            ("RIGHTPADDING",(0,0),(-1,-1),10),
            ("TOPPADDING",(0,0),(-1,-1),6),
            ("BOTTOMPADDING",(0,0),(-1,-1),6),
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("LINEBELOW",(0,0),(-1,0),0.3,C_MID),
        ]))
        e.append(row)
        e.append(sp(2))
    e.append(PageBreak())
    return e

def build_motor_360():
    e = []
    e += section_title("Motor de Personalización 360°")
    e.append(Paragraph(
        "El Motor 360° es un pipeline de Machine Learning pre-computado que combina "
        "datos financieros transaccionales con análisis de texto no supervisado para generar "
        "un perfil accionable por usuario. Corre offline y produce los artefactos que el servidor "
        "consume en tiempo real — sin recalcular ML en cada mensaje.", S_BODY))
    e.append(sp(10))
    e += section_title("5 Segmentos Accionables", C_BLUE)
    segs = [
        ("retencion_prioritaria","🔴 Alta", C_RED,
         "Cliente valioso con señales de desgaste o cancelación.",
         "Empático + retención. PROHIBIDO cross-sell.",
         "Churn, monto retenido"),
        ("remediacion_operativa","🟠 Media-Alta", C_ORANGE,
         "Fallas activas: cargos no reconocidos, operaciones fallidas.",
         "Directo y técnico. Pide detalles, ofrece folio inmediato.",
         "Tickets resueltos, reintentos reducidos"),
        ("soporte_asistido","🟡 Media", C_YELLOW,
         "Necesita guía paso a paso — autoservicio no basta.",
         "Muy amable, pasos numerados, lenguaje sencillo.",
         "Tiempo de resolución, escalaciones"),
        ("cross_sell_contextual","🟢 Media", C_TEAL,
         "Buena salud financiera, pocos productos, señales de interés.",
         "Profesional. Resuelve primero, menciona UN producto después.",
         "Conversión, productos por cliente"),
        ("monitoreo","⚪ Baja", C_GRAY,
         "Sin señal fuerte para intervención inmediata.",
         "Neutral. Acumula señales para futura reclasificación.",
         "Engagement, evolución de señales"),
    ]
    rows = [[Paragraph(B("Segmento"), S_TH), Paragraph(B("Prioridad"), S_TH),
             Paragraph(B("Descripción"), S_TH), Paragraph(B("Comportamiento LLM"), S_TH),
             Paragraph(B("KPI"), S_TH)]]
    for accion, pri, col, desc, behav, kpi in segs:
        rows.append([
            Paragraph(accion, S("SN"+accion[:3], fontSize=8, textColor=col, fontName="Helvetica-Bold")),
            Paragraph(pri, S("SP"+accion[:3], fontSize=8, textColor=C_DARK, alignment=TA_CENTER)),
            Paragraph(desc, S_TC_SM),
            Paragraph(behav, S_TC_SM),
            Paragraph(kpi, S_TC_SM),
        ])
    e.append(card_table(rows, [3.8*cm, 2*cm, 3.7*cm, 4.2*cm, 3.3*cm]))
    e.append(PageBreak())
    return e

# ══════════════════════════════════════════════════════════════
# STORYTELLING POR USUARIO
# ══════════════════════════════════════════════════════════════

def build_storytelling_diego():
    e = []
    e.append(persona_header(
        "🚀  Diego", "USR-00247",
        "Nativo Digital Ascendente",
        "remediacion_operativa", "🔴 Alta", C_BLUE))
    e.append(sp(2))

    # Perfil rápido
    e.append(subsection("Perfil del cliente", C_BLUE))
    e.append(radar_box([
        ("Edad / Ingreso",   "23 años  ·  $14,500 MXN/mes  ·  Freelancer / Estudiante de posgrado"),
        ("Score Buró",       "692  ·  Hey Pro activo  ·  Canal: App iOS"),
        ("Productos activos","Cuenta débito  ·  Tarjeta de crédito Hey (82% utilización)  ·  Inversión Hey"),
        ("Top gastos",       "Delivery 38%  ·  Suscripciones digitales 22%  ·  Transporte 17%"),
        ("Punto de fricción","Límite excedido 4.2× al mes, siempre en días 20-28 del mes"),
    ], C_BLUE))

    e.append(sp(10))
    e.append(subsection("El momento clave", C_BLUE))
    e.append(Paragraph(
        "Son las 10:30 PM del día 24. Diego intenta pagar su pedido de comida "
        "y la tarjeta es declinada. Lleva 3 semanas trabajando en su proyecto freelance "
        "más importante y está en un momento de alta tensión. Abre la app de Hey Banco.", S_BODY))

    e.append(sp(8))
    e.append(subsection("Lo que Havi 360 ya sabe (Motor 360°) — antes de que Diego escriba", C_TEAL))
    e.append(radar_box([
        ("accion_llm",         "remediacion_operativa — fricción técnica activa"),
        ("Señal crítica",      "TC Hey al 82% de utilización — límite excedido 4.2× este mes"),
        ("Patrón detectado",   "Fricción siempre entre días 20-28 (gasto de fin de quincena)"),
        ("Señales históricas", "Ha consultado sobre cargos y tarjeta en conversaciones anteriores"),
        ("Estilo asignado",    "Técnico: lenguaje dinámico, emojis tech, términos financieros OK"),
        ("Regla de producto",  "No sugerir TC nueva — ya la tiene. Foco: resolver el límite AHORA"),
    ], C_TEAL))

    e.append(sp(10))
    e.append(subsection("La conversación con Havi 360", C_PURPLE))
    e.append(sp(4))
    e.append(chat_box([
        ("user", "no me dejó pagar con mi tarjeta en el restaurante, qué pasó?"),
        ("ai",   "🚨 Tu tarjeta Hey está al 82% de utilización — por eso fue declinada, Diego.\n\n"
                 "Un pago de $1,800 HOY baja la utilización al 65% y protege tu Score Buró activamente.\n\n"
                 "📱 App Hey → Mi tarjeta → Pagar ahora\n"
                 "Solo toma 10 segundos."),
        ("user", "cuánto sería lo mínimo para que funcione de nuevo?"),
        ("ai",   "Para que la tarjeta vuelva a operar necesitas bajar la utilización por debajo del 80%.\n\n"
                 "Con tu límite actual: un pago de $520 MXN ya te dejaría en 79%.\n"
                 "Con $1,800 llegas al 65% — que además mejora tu Score Buró. 📈\n\n"
                 "¿Lo hacemos ahora?"),
    ]))

    e.append(sp(10))
    e.append(subsection("Sin Havi 360 vs Con Havi 360", C_RED))
    e.append(sp(4))
    e.append(contrast_box(
        "Diego cierra la app frustrado. Busca otra tarjeta en Google. "
        "Su Score Buró sigue cayendo por la alta utilización. "
        "La relación con Hey Banco se deteriora silenciosamente.",
        "Diego paga $1,800 en 10 segundos desde la app. "
        "Su Score Buró queda protegido. "
        "La experiencia es fluida — Hey Banco resolvió su problema a las 10:30 PM sin llamadas."
    ))

    e.append(sp(10))
    e.append(impact_bar("Impacto de retener a Diego",
                         "TC activa + Score protegido + relación fortalecida", C_BLUE))
    e.append(PageBreak())
    return e

def build_storytelling_valeria():
    e = []
    e.append(persona_header(
        "💼  Valeria", "USR-08831",
        "Empresaria con Doble Vida Financiera",
        "cross_sell_contextual → retención operativa", "🟡 Media", C_PURPLE))
    e.append(sp(2))

    e.append(subsection("Perfil del cliente", C_PURPLE))
    e.append(radar_box([
        ("Edad / Ingreso",   "38 años  ·  $68,000 MXN/mes  ·  Empresaria (tienda ropa online + física)"),
        ("Score Buró",       "748  ·  Hey Pro activa  ·  Canal: App Android"),
        ("Productos activos","Cuenta débito  ·  Cuenta negocios  ·  TC Negocios (41%)  ·  TC Hey (28%)  ·  Crédito auto  ·  Inversión Hey"),
        ("Top gastos",       "Proveedores 44%  ·  Restaurantes de negocio 18%  ·  Viajes 14%  ·  Meta Ads 11%"),
        ("Punto de fricción","Fondos insuficientes en cuenta negocios (2× al mes, días 1-7)"),
    ], C_PURPLE))

    e.append(sp(10))
    e.append(subsection("El momento clave", C_PURPLE))
    e.append(Paragraph(
        "Es el día 3 del mes. Valeria necesita transferir $42,000 a su proveedor de telas para "
        "confirmar el pedido de temporada. Sus cobros de clientes online llegan después del día 10, "
        "pero el crédito auto ya se descontó esta mañana. La cuenta de negocios tiene $6,200. "
        "Abre la app del banco.", S_BODY))

    e.append(sp(8))
    e.append(subsection("Lo que Havi 360 ya sabe (Motor 360°)", C_TEAL))
    e.append(radar_box([
        ("accion_llm",         "cross_sell_contextual — buena salud financiera, baja fricción operativa"),
        ("Patrón crítico",     "Gap de liquidez recurrente días 1-7: 2 pagos fallidos el mes anterior"),
        ("Señal de negocio",   "Proveedor de telas = pago crítico para continuidad del negocio"),
        ("Señales históricas", "Ha consultado sobre transferencias y fondos en conversaciones anteriores"),
        ("Estilo asignado",    "Ejecutivo: conciso, datos primero, máximo 4 líneas"),
        ("Línea disponible",   "$50,000 de liquidez para cuenta_negocios sin comisión si liquida antes del día 10"),
    ], C_TEAL))

    e.append(sp(10))
    e.append(subsection("La conversación con Havi 360", C_PURPLE))
    e.append(sp(4))
    e.append(chat_box([
        ("user", "no tengo fondos en mi cuenta de negocios para pagar a mi proveedor"),
        ("ai",   "Valeria, este patrón ocurrió también el mes pasado (días 1-7).\n\n"
                 "Tienes disponible:\n"
                 "• Línea de Liquidez $50,000 para cuenta negocios\n"
                 "• Sin comisión si liquidas antes del día 10\n"
                 "• Transferencia inmediata — sin ir a sucursal\n\n"
                 "¿Activo la línea ahora o prefieres hablar con tu asesor?"),
        ("user", "cómo funciona exactamente?"),
        ("ai",   "Es una línea revolvente vinculada a tu cuenta negocios.\n\n"
                 "Usas lo que necesitas hoy ($42,000 en tu caso).\n"
                 "Liquidas antes del día 10 cuando entren tus cobros online → costo $0.\n"
                 "La línea queda disponible de nuevo para el próximo mes.\n\n"
                 "¿Procedo con la activación?"),
    ]))

    e.append(sp(10))
    e.append(subsection("Sin Havi 360 vs Con Havi 360", C_RED))
    e.append(sp(4))
    e.append(contrast_box(
        "Valeria llama al banco: 20 minutos en espera, el agente no conoce su patrón "
        "de liquidez. Le piden documentación. El proveedor pierde la paciencia. "
        "El pedido de temporada queda sin confirmar.",
        "En 45 segundos de chat: Valeria entiende la opción, la activa, "
        "transfiere al proveedor. Cero llamadas, cero documentos, cero fricción. "
        "El negocio sigue operando."
    ))

    e.append(sp(10))
    e.append(impact_bar("Impacto para Valeria",
                         "Gap de liquidez resuelto · Negocio protegido · 0 llamadas al banco", C_PURPLE))
    e.append(PageBreak())
    return e

def build_storytelling_martin():
    e = []
    e.append(persona_header(
        "🤝  Martín", "USR-13907",
        "Empleado en Zona de Riesgo Silencioso",
        "remediacion_operativa", "🔴 Alta", C_TEAL))
    e.append(sp(2))

    e.append(subsection("Perfil del cliente", C_TEAL))
    e.append(radar_box([
        ("Edad / Ingreso",   "45 años  ·  $22,000 MXN/mes  ·  Supervisor de manufactura"),
        ("Score Buró",       "631  ·  Hey Pro no activo  ·  Canal: POS Físico"),
        ("Productos activos","Cuenta débito (nómina)  ·  Crédito nómina (2 pagos atrasados)  ·  Crédito personal (atrasado 34 días)  ·  TC Garantizada (97%)"),
        ("Top gastos",       "Supermercados 41%  ·  Farmacias 19%  ·  Servicios básicos 16%  ·  Remesas 11%"),
        ("Punto de fricción","Saldo insuficiente 8.7× al mes — el más alto del dataset completo"),
    ], C_TEAL))

    e.append(sp(10))
    e.append(subsection("El momento clave", C_TEAL))
    e.append(Paragraph(
        "Es día 15, día de quincena. Martín recibió $11,000 de nómina esta mañana, "
        "pero cuando fue al OXXO a pagar la despensa, la tarjeta falló. "
        "No entiende qué pasó con el dinero que acababa de recibir. "
        "Está solo, preocupado, y escribe al chatbot desde su teléfono.", S_BODY))

    e.append(sp(8))
    e.append(subsection("Lo que Havi 360 ya sabe (Motor 360°)", C_TEAL))
    e.append(radar_box([
        ("accion_llm",         "remediacion_operativa — fricción financiera severa y recurrente"),
        ("Señal crítica",      "Quincena = -$8,400 automáticos en 3 créditos. Le quedan $2,600"),
        ("Patrón detectado",   "Saldo insuficiente 8.7× al mes — el más alto de todo el dataset"),
        ("Riesgo real",        "64% del ingreso ($14,200 de $22,000) destinado a deuda. 2 productos en mora"),
        ("Estilo asignado",    "Empático: lenguaje MUY simple, frases cortas, cero tecnicismos"),
        ("Regla de lenguaje",  "NUNCA usar: mora, impago, deuda vencida. SIEMPRE usar: pago pendiente, te ayudo"),
    ], C_TEAL))

    e.append(sp(10))
    e.append(subsection("La conversación con Havi 360", C_PURPLE))
    e.append(sp(4))
    e.append(chat_box([
        ("user", "me quedé sin dinero otra vez y no sé por qué, hoy me pagaron"),
        ("ai",   "Martín, entiendo, eso es muy frustrante.\n\n"
                 "Te cuento qué pasó: hoy en la mañana se descontaron automáticamente $8,400 "
                 "de tus pagos programados. Por eso de tus $11,000 te quedaron $2,600.\n\n"
                 "¿Quieres que te ayude a ver cómo organizar ese dinero para que te alcance mejor el mes?"),
        ("user", "sí por favor, ya no sé cómo le hago"),
        ("ai",   "Claro, aquí vamos paso a paso.\n\n"
                 "De tus $2,600 disponibles, te sugiero separar primero:\n"
                 "• $800 para despensa de la semana\n"
                 "• $400 para transporte y servicios básicos\n"
                 "• $1,400 guardados para urgencias\n\n"
                 "También hay una opción para bajar tu pago mensual de crédito de $2,100 a $1,400, "
                 "sin ir a ninguna sucursal. ¿Te cuento cómo?"),
    ]))

    e.append(sp(10))
    e.append(subsection("Sin Havi 360 vs Con Havi 360", C_RED))
    e.append(sp(4))
    e.append(contrast_box(
        "Martín llama al banco. El agente le habla de 'mora' y 'créditos vencidos'. "
        "Martín se siente juzgado y corta la llamada. "
        "El ciclo de saldo insuficiente continúa mes a mes sin solución.",
        "Martín recibe una explicación clara y cálida de qué pasó. "
        "Havi 360 lo ayuda a organizar sus $2,600 y le abre la puerta a la reestructura "
        "que puede liberarle $700 al mes. Por primera vez siente que el banco lo ayuda."
    ))

    e.append(sp(10))
    e.append(impact_bar("Impacto para Martín",
                         "Claridad sobre su dinero · Reestructura -$700/mes · Relación de confianza", C_TEAL))
    e.append(PageBreak())
    return e

def build_storytelling_roberto():
    e = []
    e.append(persona_header(
        "⚠️  Roberto", "USR-03713",
        "Empresario Senior en Zona de Fuga",
        "retencion_prioritaria", "🔴 Alta — MÁXIMA URGENCIA", C_RED))
    e.append(sp(2))

    e.append(subsection("Perfil del cliente", C_RED))
    e.append(radar_box([
        ("Edad / Ingreso",   "50 años  ·  $73,000 MXN/mes  ·  Empresario / Dueño de negocio (Tlaquepaque, Jalisco)"),
        ("Score Buró",       "782 (excelente)  ·  Sin Hey Pro  ·  Canal: App Huawei"),
        ("Productos activos","Cuenta débito  ·  Cuenta negocios  ·  TC Negocios (16% utilización)"),
        ("Top gastos",       "Hogar $76k  ·  Transporte $61k  ·  Servicios digitales $26k  ·  Tecnología $25k"),
        ("Señal de alarma",  "menciones_cancelar × 4  ·  score_friccion_nlp = 1.0 (MÁXIMO POSIBLE)  ·  2 operaciones fallidas"),
    ], C_RED))

    e.append(sp(10))
    e.append(subsection("El momento clave", C_RED))
    e.append(Paragraph(
        "Roberto lleva semanas frustrado. No sabe bien explicar qué está mal, "
        "pero siente que el banco no le da el trato que merece para lo que mueve. "
        "Ha mencionado cancelar 4 veces en conversaciones pasadas. Hoy abre el chat "
        "con una frase que dispara todas las alertas del Motor 360°.", S_BODY))

    e.append(sp(8))
    e.append(subsection("Lo que Havi 360 ya sabe (Motor 360°) — ALERTA ROJA", C_RED))
    e.append(radar_box([
        ("accion_llm",         "retencion_prioritaria — MÁXIMA PRIORIDAD"),
        ("Score fricción NLP", "1.0 — el MÁXIMO posible en todo el dataset"),
        ("Historial churn",    "Ha mencionado cancelar o darse de baja 4 veces en conversaciones previas"),
        ("Volumen en riesgo",  "$754,061 en transacciones anuales. Su salida = impacto inmediato y crítico"),
        ("Estilo asignado",    "Ejecutivo con modo retención: escuchar primero, NO ofrecer nada sin entender el problema"),
        ("REGLA ABSOLUTA",     "PROHIBIDO mencionar, ofrecer o insinuar cualquier producto. Escuchar y resolver PRIMERO"),
    ], C_RED))

    e.append(sp(10))
    e.append(subsection("La conversación con Havi 360", C_PURPLE))
    e.append(sp(4))
    e.append(chat_box([
        ("user", "llevo meses con problemas con este banco y ya estoy pensando en cambiarme"),
        ("ai",   "Roberto, gracias por decírmelo directamente — eso me ayuda a ayudarte mejor.\n\n"
                 "Quiero entender qué ha estado pasando de verdad.\n\n"
                 "¿Qué es lo que más te ha frustrado en estos meses?"),
        ("user", "que tengo operaciones que no se procesan y nadie me da seguimiento"),
        ("ai",   "Eso es completamente inaceptable, Roberto. Tienes razón en estar frustrado.\n\n"
                 "Voy a conectarte ahora con un asesor premium que tiene la autoridad "
                 "para revisar cada operación y darte respuesta hoy mismo.\n\n"
                 "¿Prefieres que te llamen en los próximos 30 minutos o en otro horario?"),
    ]))

    e.append(sp(10))
    e.append(subsection("Sin Havi 360 vs Con Havi 360", C_RED))
    e.append(sp(4))
    e.append(contrast_box(
        "El chatbot genérico le ofrece una tarjeta nueva o le pide que llame al "
        "centro de atención. Roberto interpreta eso como que nadie lo entiende. "
        "Cancela esa semana y migra sus $754k anuales a otro banco.",
        "Havi 360 escucha, valida su frustración y activa al asesor premium en minutos. "
        "Roberto siente que el banco lo toma en serio. "
        "La relación se puede salvar — y el banco retiene $754,000 en volumen anual."
    ))

    e.append(sp(10))
    e.append(impact_bar("Volumen en riesgo de fuga",
                         "$754,061 / año  ·  Retención = acción inmediata hoy", C_RED))
    e.append(PageBreak())
    return e

def build_storytelling_alejandro():
    e = []
    e.append(persona_header(
        "🔴  Alejandro", "USR-07553",
        "Alto Ejecutivo con Desgaste Silencioso",
        "retencion_prioritaria", "🔴 Alta — CLIENTE MÁS VALIOSO", colors.HexColor("#7f1d1d")))
    e.append(sp(2))

    e.append(subsection("Perfil del cliente", C_RED))
    e.append(radar_box([
        ("Edad / Ingreso",   "42 años  ·  $95,000 MXN/mes  ·  Ejecutivo / Empresario de alto nivel (Villahermosa)"),
        ("Score Buró",       "681  ·  Sin Hey Pro  ·  Canal: App Android"),
        ("Productos activos","Cuenta débito  ·  Cuenta negocios  ·  Crédito auto (52% utilización)"),
        ("Top gastos",       "Hogar $192k  ·  Restaurantes y negocio $155k  ·  Gobierno $122k  ·  Transporte $118k"),
        ("Señal crítica",    "2 operaciones fallidas  ·  menciones_cancelar × 2  ·  score_friccion_nlp = 1.0 (MÁXIMO)"),
    ], C_RED))

    e.append(sp(10))
    e.append(subsection("El momento clave", C_RED))
    e.append(Paragraph(
        "Alejandro nunca ha dicho explícitamente que quiere cancelar. "
        "Pero el Motor 360° detectó lo que ningún agente humano vería: "
        "score de fricción NLP al máximo, 2 operaciones fallidas, $95k/mes de ingreso "
        "sin Hey Pro ni inversión — un cliente de $1.48M al año que está siendo "
        "captado solo por una cuenta corriente. Extremadamente vulnerable. "
        "Hoy escribe una pregunta aparentemente rutinaria.", S_BODY))

    e.append(sp(8))
    e.append(subsection("Lo que Havi 360 ya sabe (Motor 360°) — DESGASTE SILENCIOSO DETECTADO", C_RED))
    e.append(radar_box([
        ("accion_llm",          "retencion_prioritaria — desgaste silencioso, sin señal verbal explícita"),
        ("Volumen en riesgo",   "$1,480,000 anuales — el cliente de MAYOR valor del portfolio demo"),
        ("Score fricción NLP",  "1.0 (MÁXIMO) con $95k/mes sin productos premium — señal de insatisfacción latente"),
        ("Señal financiera",    "Score Buró 681 con $95k/mes: desconexión que indica endeudamiento externo o desconfianza"),
        ("Gap de producto",     "Sin Hey Pro · Sin inversión · Solo cuenta corriente = ancla muy frágil"),
        ("Estilo asignado",     "Ejecutivo premium: darle control, no asumir. Escuchar antes de cualquier oferta"),
    ], C_RED))

    e.append(sp(10))
    e.append(subsection("La conversación con Havi 360", C_PURPLE))
    e.append(sp(4))
    e.append(chat_box([
        ("user", "quiero hablar con alguien sobre el manejo de mi cuenta de negocios"),
        ("ai",   "Claro, Alejandro.\n\n"
                 "¿Prefieres que te conecte ahora con tu asesor asignado, o quieres que te muestre "
                 "primero un resumen de tu cuenta de negocios para que llegues preparado a esa conversación?"),
        ("user", "muéstrame el resumen primero"),
        ("ai",   "Tu cuenta negocios — últimos 30 días:\n\n"
                 "• Flujo de entrada: $142,000 MXN\n"
                 "• Flujo de salida: $138,500 MXN\n"
                 "• 2 operaciones no procesadas (pendientes de revisión)\n\n"
                 "Las 2 operaciones pendientes pueden revisarse hoy con tu asesor. "
                 "También tenemos herramientas de gestión de cuenta ejecutiva que podrían "
                 "optimizar ese flujo. ¿Te lo explico o conectamos con el asesor?"),
    ]))

    e.append(sp(10))
    e.append(subsection("Sin Havi 360 vs Con Havi 360", C_RED))
    e.append(sp(4))
    e.append(contrast_box(
        "Alejandro habla con un agente genérico que no conoce sus operaciones fallidas. "
        "La conversación no lleva a ninguna solución concreta. "
        "Semanas después, migra su cuenta de negocios a otro banco. "
        "Hey Banco pierde $1.48M en volumen sin haber visto venir la salida.",
        "Havi 360 detecta el desgaste ANTES de que Alejandro lo verbalice. "
        "Le da contexto inmediato, resuelve las operaciones fallidas, "
        "y abre la conversación de cuenta ejecutiva de forma natural. "
        "La relación se profundiza en lugar de deteriorarse."
    ))

    e.append(sp(10))
    e.append(impact_bar("Volumen en riesgo — el más alto del portfolio",
                         "$1,480,000 / año  ·  Detectado y atendido antes del churn", colors.HexColor("#7f1d1d")))
    e.append(PageBreak())
    return e

def build_tech_stack():
    e = []
    e += section_title("Stack Tecnológico Completo")

    stack = [
        ("Backend", C_PURPLE, [
            "Python 3.x — ThreadingHTTPServer (stdlib, sin frameworks externos)",
            "SQLAlchemy 2.0 + PyMySQL — queries parametrizadas a Cloud SQL",
            "Pandas — procesamiento de CSV/Parquet y consultas analíticas",
            "threading.Thread — refresh de promociones vigentes en background (cada 30 min)",
        ]),
        ("LLM / IA", C_BLUE, [
            "Gemini 2.5 Flash — modelo de lenguaje con contexto extenso y bajo costo",
            "System prompt dinámico: Motor 360° + NLP + productos elegibles + promociones",
            "Backoff exponencial para rate limiting (429): 6s → 8s → 14s → 32s",
            "Historial: últimos 6 turnos (3 pares) — eficiencia de tokens sin perder contexto",
        ]),
        ("Motor 360° ML", C_TEAL, [
            "Clustering financiero no supervisado (K-Means sobre perfil transaccional)",
            "NLP no supervisado sobre 50k conversaciones anonimizadas",
            "5 segmentos accionables con política auditable y KPIs explícitos",
            "Context Packs pre-computados para Top 500 usuarios — lookup O(1) en producción",
        ]),
        ("Base de Datos", C_YELLOW, [
            "Google Cloud SQL (MySQL) — instancia en us-central1",
            "3 tablas: clientes (10k+), productos, transacciones",
            "Queries parametrizadas con sqlalchemy.text() — sin riesgo de SQL injection",
            "Verificación de elegibilidad de productos en tiempo real por usuario",
        ]),
        ("Frontend", C_ORANGE, [
            "HTML5 / CSS3 / Vanilla JS — sin frameworks, carga instantánea",
            "Chart.js 4.4 — donut chart de gastos por categoría en tiempo real",
            "Clipboard API — copiado de mensaje para asesor con feedback visual",
            "CSS animations (fadeSlideIn) — CTAs con entrada animada",
        ]),
    ]

    for cat, col, items in stack:
        hdr = Table(
            [[Paragraph(cat, S(f"SH{cat[:2]}", fontSize=11, textColor=C_WHITE,
                                fontName="Helvetica-Bold", alignment=TA_CENTER))]],
            colWidths=[W - 4*cm]
        )
        hdr.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(0,0),col),
            ("LEFTPADDING",(0,0),(0,0),12),
            ("TOPPADDING",(0,0),(0,0),6),
            ("BOTTOMPADDING",(0,0),(0,0),6),
        ]))
        rows = [[Paragraph(f"•  {item}", S(f"SI{item[:3]}", fontSize=9, leading=14,
                                             textColor=C_DARK))] for item in items]
        body = Table(rows, colWidths=[W - 4*cm])
        body.setStyle(TableStyle([
            ("ROWBACKGROUNDS",(0,0),(-1,-1),[C_WHITE, C_LIGHT]),
            ("LEFTPADDING",(0,0),(-1,-1),14),
            ("TOPPADDING",(0,0),(-1,-1),4),
            ("BOTTOMPADDING",(0,0),(-1,-1),4),
        ]))
        e.append(KeepTogether([hdr, body, sp(4)]))

    e.append(sp(14))
    e += section_title("Propuesta de Valor", C_TEAL)
    props = [
        ("Personalización real a escala",
         "Cada respuesta combina: segmento ML + señales históricas + NLP del mensaje + "
         "productos elegibles en BD + promociones vigentes. No hay dos conversaciones iguales."),
        ("Ético y auditable",
         "El motor es 100% basado en reglas explícitas. El LLM nunca inventa tasas ni "
         "aprobaciones. Las restricciones personalizadas por usuario vienen del context pack."),
        ("Escalable sin recalcular ML",
         "El pipeline corre offline. La inferencia es O(1) por lookup del radar indexado. "
         "No hay costo de ML en tiempo real por mensaje."),
        ("Orientado a KPIs de negocio",
         "Cada segmento tiene un KPI explícito. El LLM opera siempre con ese objetivo: "
         "retener, resolver, guiar o convertir — según el perfil del usuario."),
    ]
    for t, d in props:
        e.append(Paragraph(f"✓  <b>{t}:</b>  {d}", S_BULLET))
        e.append(sp(4))

    e.append(sp(20))
    e.append(hr(C_PURPLE))
    e.append(Paragraph(
        "Havi 360  ·  Datathon Hey Banco 2026  ·  Motor de Personalización 360°  ·  "
        "Gemini 2.5 Flash + Google Cloud SQL",
        S("Footer", fontSize=9, textColor=C_GRAY, alignment=TA_CENTER)))
    return e

# ══════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════

def main():
    output = PROJECT_ROOT / "docs" / "Havi_Documentacion_360.pdf"
    output.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output), pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm,
        title="Havi 360 — Asistente de Bienestar Financiero · Datathon 2026",
        author="Equipo Hey Banco",
        subject="Motor de Personalización 360° · Storytelling por Usuario",
    )

    story = []
    story += build_cover()
    story += build_executive_summary()
    story += build_architecture()
    story += build_motor_360()

    # Storytelling por usuario
    story += build_storytelling_diego()
    story += build_storytelling_valeria()
    story += build_storytelling_martin()
    story += build_storytelling_roberto()
    story += build_storytelling_alejandro()

    story += build_tech_stack()

    doc.build(story)
    print(f"[OK] PDF generado: {output}")

if __name__ == "__main__":
    main()
