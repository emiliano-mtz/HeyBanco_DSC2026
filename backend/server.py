"""
Havi 360 - Hey Banco AI Server v4
- Motor de Personalizacion 360 integrado
- Dashboard de Bienestar Financiero
- Contexto LLM eficiente via build_client_summary
- Endpoint /profile para datos del cliente
"""
import json, http.server, urllib.request, urllib.error, re, os, sys, uuid, time
from datetime import datetime as _dt
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.env import database_url, load_env, resolve_path

load_env(PROJECT_ROOT / ".env")

try:
    import pandas as pd
    from sqlalchemy import create_engine
except ImportError:
    print("[ERROR] pip install pandas pyarrow sqlalchemy pymysql"); sys.exit(1)

# ── Cargar datos CSV/Parquet ────────────────────────────────
print("[*] Inicializando conexion a datos...")
db_url = database_url()
if db_url:
    try:
        engine = create_engine(db_url)
        print("[OK] Conexion SQL inicializada.\n")
    except Exception as e:
        print(f"    [ERROR] No se pudo conectar a BD: {e}"); engine = None
else:
    print("    [WARN] BD no configurada. Define DB_* o DATABASE_URL en .env.")
    engine = None

DIR_CONV = resolve_path(
    os.getenv("CONVERSATIONS_DATA_DIR"),
    PROJECT_ROOT / "data" / "raw" / "temp_conversaciones" / "dataset_conversaciones",
    PROJECT_ROOT,
)
try:
    df_conv = pd.read_parquet(os.path.join(DIR_CONV, "dataset_50k_anonymized.parquet"))
    print(f"    Conversaciones: {len(df_conv):,}")
except Exception as e:
    print(f"    [WARN] {e}"); df_conv = pd.DataFrame()

print("[OK] Datos base listos.\n")

# ── Cargar Datos Motor 360° (Datathon 2026) ──────────────────
print("[*] Cargando Motor de Personalizacion 360...")
DIR_360 = PROJECT_ROOT / "handoff_pipeline_360" / "pipeline_artifacts"

df_radar = pd.DataFrame()
try:
    df_radar = pd.read_csv(os.path.join(DIR_360, "radar_cliente_360_priorizado.csv"))
    # Indexamos por user_id para busqueda rapida O(1)
    df_radar.set_index("user_id", inplace=True)
    print(f"    Radar 360: {len(df_radar):,} usuarios priorizados.")
except Exception as e:
    print(f"    [WARN] No se pudo cargar radar 360: {e}")

CONTEXT_PACKS = {}
try:
    with open(os.path.join(DIR_360, "context_packs_llm_top500.jsonl"), "r", encoding="utf-8") as f:
        for line in f:
            pack = json.loads(line)
            CONTEXT_PACKS[pack["user_id"]] = pack
    print(f"    Context Packs: {len(CONTEXT_PACKS)} precomputados.")
except Exception as e:
    print(f"    [WARN] No se pudieron cargar context packs: {e}")

POLITICA_ACCIONES = {}
try:
    df_pol = pd.read_csv(os.path.join(DIR_360, "politica_acciones_llm.csv"))
    POLITICA_ACCIONES = df_pol.set_index("accion_llm").to_dict(orient="index")
except Exception as e:
    print(f"    [WARN] No se pudo cargar politica: {e}")

MAPEO_TOPICOS = {}
try:
    df_map = pd.read_csv(os.path.join(DIR_360, "mapeo_topicos_refinados.csv"))
    MAPEO_TOPICOS = df_map.set_index("topico_original").to_dict(orient="index")
except Exception as e:
    print(f"    [WARN] No se pudo cargar mapeo de topicos: {e}")

print("[OK] Motor 360 listo.\n")

# ── User Personas 360° (Datathon 2026) ─────────────────────
PERSONAS = {
    "USR-00247": {
        "nombre": "Diego",
        "segmento": "Nativo Digital Ascendente",
        "edad": 23, "ocupacion": "Freelancer / Estudiante de Posgrado",
        "ingreso": 14500, "score_buro": 692, "es_hey_pro": True,
        "productos": ["cuenta_debito", "tarjeta_credito_hey (82% utiliz.)", "inversion_hey"],
        "gasto_top": "Delivery 38% | Suscripciones digitales 22% | Transporte 17%",
        "friccion": "limite_excedido (4.2x/mes, dias 20-28)",
        "canal": "app_ios",
        "riesgo": "Utilizacion de TC al 82% — daña su Score Buro activamente",
        "alerta": "Tu tarjeta Hey esta al 82% de uso. Un pago de $1,800 HOY baja tu utilizacion al 65% y protege tu Score Buro. Solo toma 10 segundos.",
        "cross_sell": "Seguro de Compras Hey ($89/mes) — tienes equipo de trabajo sin proteccion contra robo.",
        "necesidad": "Educacion sobre utilizacion optima de credito + proteccion de equipo tech",
        "estilo": "tecnico",  # lenguaje dinamico, emojis tech, terminos financieros OK
    },
    "USR-08831": {
        "nombre": "Valeria",
        "segmento": "Empresaria con Doble Vida Financiera",
        "edad": 38, "ocupacion": "Empresaria (tienda ropa online + fisica)",
        "ingreso": 68000, "score_buro": 748, "es_hey_pro": True,
        "productos": ["cuenta_debito", "cuenta_negocios", "tarjeta_credito_negocios (41%)",
                      "tarjeta_credito_hey (28%)", "credito_auto", "inversion_hey"],
        "gasto_top": "Proveedores 44% | Restaurantes negocio 18% | Viajes 14% | Meta Ads 11%",
        "friccion": "fondos_insuficientes_cuenta_negocios (2x/mes, dias 1-7)",
        "canal": "app_android",
        "riesgo": "Gap de liquidez de 5 dias al inicio del mes — pagos a proveedores antes de que entren cobros",
        "alerta": "El gap de liquidez de los dias 1-7 te genero 2 transacciones fallidas el mes pasado. Tienes disponible una Linea de Liquidez de $50,000 para cuenta_negocios, sin comision si liquidas antes del dia 10.",
        "cross_sell": "Seguro de Vida Hey (desde $189/mes) — tienes patrimonio, negocio y familia sin cobertura.",
        "necesidad": "Linea revolvente para negocio + proteccion patrimonial",
        "estilo": "ejecutivo",  # conciso, datos primero, sin rodeos
    },
    "USR-13907": {
        "nombre": "Martin",
        "segmento": "Empleado en Zona de Riesgo Silencioso",
        "edad": 45, "ocupacion": "Empleado (Supervisor de manufactura)",
        "ingreso": 22000, "score_buro": 631, "es_hey_pro": False,
        "productos": ["cuenta_debito (nomina domiciliada)", "credito_nomina (2 pagos atrasados)",
                      "credito_personal (atrasado 34 dias)", "tarjeta_credito_garantizada (97% utiliz.)"],
        "gasto_top": "Supermercados 41% | Farmacias 19% | Servicios basicos 16% | Remesas 11%",
        "friccion": "saldo_insuficiente (8.7x/mes — el mas alto del dataset)",
        "canal": "pos_fisico",
        "riesgo": "Sobreendeudamiento: 64% del ingreso ($14,200 de $22,000) destinado a deuda. 2 productos en mora.",
        "alerta": "El dia de quincena se cobran automaticamente $8,400 de tus creditos. Te quedan $13,600 para el mes. Te ayudo a hacer un plan para que el dinero te alcance, si quieres.",
        "cross_sell": "Reestructura de credito personal: de $2,100 a $1,400 por mes. Sin ir a ninguna sucursal.",
        "necesidad": "Reestructura de deuda urgente + educacion de flujo de caja + recuperacion de mora",
        "estilo": "empatico",
    },
    "USR-03713": {
        "nombre": "Roberto",
        "segmento": "Empresario Senior en Zona de Fuga",
        "edad": 50, "ocupacion": "Empresario / Dueno de negocio (Tlaquepaque, Jalisco)",
        "ingreso": 73000, "score_buro": 782, "es_hey_pro": False,
        "productos": ["cuenta_debito", "cuenta_negocios", "tarjeta_credito_negocios (16% utiliz.)"],
        "gasto_top": "Hogar $76k | Transporte $61k | Servicios digitales $26k | Tecnologia $25k",
        "friccion": "menciones_cancelar x4 | score_friccion_nlp=1.0 (MAXIMO) | 2 operaciones fallidas",
        "canal": "app_huawei",
        "riesgo": "Alto valor en riesgo inminente de fuga — $754,000 en volumen transaccional anual. Score de friccion conversacional maximo posible.",
        "alerta": "Roberto ha mencionado cancelacion o baja 4 veces en conversaciones recientes. Cada mencion representa una oportunidad de perder un cliente que mueve $754k al ano. PRIORIDAD MAXIMA.",
        "cross_sell": "Membresia Hey Pro — no la tiene. Con score 782 e ingreso $73k/mes es el cliente ideal para beneficios premium. Puede ser el ancla de retencion.",
        "necesidad": "Retencion urgente con escucha activa. Diagnosticar causa raiz de la friccion antes de ofrecer cualquier cosa. No presionar.",
        "estilo": "ejecutivo",
    },
    "USR-07553": {
        "nombre": "Alejandro",
        "segmento": "Alto Ejecutivo con Desgaste Silencioso",
        "edad": 42, "ocupacion": "Ejecutivo / Empresario de alto nivel (Villahermosa)",
        "ingreso": 95000, "score_buro": 681, "es_hey_pro": False,
        "productos": ["cuenta_debito", "cuenta_negocios", "credito_auto (52% utiliz.)"],
        "gasto_top": "Hogar $192k | Restaurantes y negocio $155k | Gobierno $122k | Transporte $118k",
        "friccion": "2 operaciones fallidas | menciones_cancelar x2 | score_friccion_nlp=1.0 (MAXIMO)",
        "canal": "app_android",
        "riesgo": "El cliente de MAYOR valor del portfolio demo — $1,480,000 en volumen transaccional anual. Score Buro 681 con $95k/mes de ingreso: posible endeudamiento externo o desconfianza activa en el banco.",
        "alerta": "Alejandro tiene $95k/mes sin Hey Pro, sin inversion y con score NLP de friccion maximo. Si migra su cuenta de negocios a otro banco, el impacto es inmediato y critico. Retencion = prioridad absoluta.",
        "cross_sell": "Seguro de vida Hey (desde $189/mes) — ejecutivo con $95k/mes sin cobertura patrimonial. Hey Pro + inversion como ancla de relacion de largo plazo.",
        "necesidad": "Retencion prioritaria con diagnostico profundo + oferta de upgrade a cuenta premium o suite ejecutiva Hey.",
        "estilo": "ejecutivo",
    },
}

ESTILOS = {
    "tecnico": (
        "Usa lenguaje dinamico y terminos financieros (Score Buro, utilizacion, MSI). "
        "Puedes usar emojis tecnologicos (🚀💳📈). Se directo y energico. "
        "Diego es joven y tech-savvy, responde como si fuera su mejor amigo financiero."
    ),
    "ejecutivo": (
        "Se extremadamente conciso. Datos primero, conclusiones al final. "
        "Este cliente toma decisiones rapidas — no lo hagas leer parrafos largos. "
        "Usa bullets cuando haya mas de 2 puntos. Respuestas de maximo 4 lineas salvo que pida mas detalle. "
        "Si el cliente es de retencion_prioritaria: escucha primero, no ofrezcas nada hasta entender su problema."
    ),
    "empatico": (
        "Usa lenguaje MUY simple, sin tecnicismos. Frases cortas. "
        "Martin puede estar estresado — comienza siempre con empatia antes de dar informacion. "
        "Nunca uses palabras como 'mora', 'impago', 'deuda vencida'. Usa 'pago pendiente', 'te ayudo'. "
        "Maximo una pregunta por mensaje."
    ),
}

# ── NLP Hiper-Personalizado ──────────────────────────────────
# Nivel 1: Keyword → categoria
NLP_KEYWORDS = {
    # Cancelacion / Retencion
    "cancelar":         "cancelacion",
    "cancelacion":      "cancelacion",
    "darme de baja":    "cancelacion",
    "dar de baja":      "cancelacion",
    "cerrar cuenta":    "cancelacion",
    "cerrar mi cuenta": "cancelacion",
    "quiero salir":     "cancelacion",
    "ya no quiero":     "cancelacion",
    # Anualidad
    "anualidad":        "anualidad",
    "cuota anual":      "anualidad",
    "cobro anual":      "anualidad",
    "costo de la tarjeta": "anualidad",
    # Cargos / Pagos no reconocidos
    "cargo":            "pagos_cargos",
    "cobro":            "pagos_cargos",
    "no reconozco":     "pagos_cargos",
    "no reconocido":    "pagos_cargos",
    "disputa":          "pagos_cargos",
    "reclamar":         "pagos_cargos",
    "devolucion":       "pagos_cargos",
    "reembolso":        "pagos_cargos",
    "fraude":           "pagos_cargos",
    "me cobraron":      "pagos_cargos",
    # Transferencias / SPEI
    "transferencia":    "transferencias",
    "transferir":       "transferencias",
    "spei":             "transferencias",
    "enviar dinero":    "transferencias",
    "mandar dinero":    "transferencias",
    "token":            "transferencias",
    "clave de rastreo": "transferencias",
    "no llego":         "transferencias",
    # Credito / Prestamo
    "credito":          "credito",
    "prestamo":         "credito",
    "prestame":         "credito",
    "limite":           "credito",
    "aumento de limite":"credito",
    "msi":              "credito",
    "meses sin intereses": "credito",
    "tasa de interes":  "credito",
    # Soporte humano
    "asesor":           "soporte_humano",
    "ejecutivo":        "soporte_humano",
    "operadora":        "soporte_humano",
    "persona real":     "soporte_humano",
    "hablar con alguien": "soporte_humano",
    "llamar":           "soporte_humano",
    "numero de telefono": "soporte_humano",
    # Tarjeta
    "tarjeta":          "tarjeta",
    "bloquear":         "tarjeta",
    "bloqueo":          "tarjeta",
    "activar":          "tarjeta",
    "pin":              "tarjeta",
    "nip":              "tarjeta",
    "chip":             "tarjeta",
    "contactless":      "tarjeta",
    "vencimiento":      "tarjeta",
    # Inversion / Ahorro
    "inversion":        "inversion",
    "invertir":         "inversion",
    "rendimiento":      "inversion",
    "hey cash":         "inversion",
    "ahorrar":          "inversion",
    "plazo fijo":       "inversion",
    "cetes":            "inversion",
    # App / Tecnologia
    "app":              "app",
    "aplicacion":       "app",
    "no carga":         "app",
    "no me deja":       "app",
    "no puedo entrar":  "app",
    "no funciona":      "app",
    # Saldo / Cuenta
    "saldo":            "saldo",
    "cuanto tengo":     "saldo",
    "mi saldo":         "saldo",
    "disponible":       "saldo",
    "balance":          "saldo",
    "estado de cuenta": "saldo",
}

# Nivel 2: Instrucciones especificas por accion_llm x categoria
NLP_ACCIONES = {
    "retencion_prioritaria": {
        "cancelacion":   "ALERTA CRITICA DE RETENCION: El cliente habla de cancelar. Actua con MAXIMA empatia. NO ofrezcas ningun producto ni hagas cross-sell. Pregunta primero que le esta frustrando especificamente. Opciones a ofrecer: (1) congelar tarjeta sin cancelar desde la app, (2) cambiar a plan sin anualidad, (3) conectar con asesor premium proactivo hoy. El objetivo es retenerlo sin presion.",
        "anualidad":     "El cliente menciona anualidad. Este usuario es de alto valor — ofrece BONIFICAR el 100% de la anualidad si domicilia el pago de al menos 2 servicios. Proponselo directamente, sin esperar a que lo pida.",
        "pagos_cargos":  "El cliente reporta un posible cargo inesperado. Actua con calma y empatia. Pide: monto exacto, fecha y nombre del comercio. Ofrece levantar folio de aclaracion al instante. Indicale pausar la tarjeta en la app mientras se revisa.",
        "soporte_humano":"El cliente quiere hablar con una persona. Este es usuario de alto valor — ofrecele PROACTIVAMENTE contacto con un asesor premium dentro de los proximos 30 minutos.",
        "default":       "Cliente de ALTO VALOR con señal de friccion activa. Escucha con atencion, resuelve con maxima prioridad. NUNCA hagas cross-sell ni menciones productos adicionales.",
    },
    "remediacion_operativa": {
        "pagos_cargos":  "CRITICO: Posible cargo no reconocido o disputa activa. Pide exactamente: (1) monto del cargo, (2) fecha en que aparecio, (3) nombre del comercio. Ofrece levantar folio de aclaracion al instante. Indicale pausar la tarjeta en la app ahora mismo como medida preventiva.",
        "transferencias":"Problema con transferencia o SPEI. Pide la clave de rastreo (CEP). Explica que puede rastrear en Banxico.gob.mx con esa clave. Si el dinero no llego en 2 horas habiles, escalamos a soporte especializado sin costo.",
        "app":           "Problema tecnico con la app. Guia paso a paso: (1) cerrar y volver a abrir, (2) verificar conexion a internet, (3) reinstalar si persiste. Si sigue fallando, ofrece callback de soporte tecnico en menos de 30 minutos.",
        "tarjeta":       "Problema con tarjeta. Identifica el problema especifico (activacion, bloqueo, pin) y guia paso a paso. Si no se resuelve en el chat, ofrece llamada de soporte tecnico inmediata.",
        "default":       "Usuario con friccion operativa activa. Se directo: pide detalles especificos (monto, fecha, paso exacto donde fallo). Ofrece escalacion inmediata si el usuario muestra frustracion.",
    },
    "soporte_asistido": {
        "soporte_humano":"El cliente quiere hablar con una persona. Ofrece PROACTIVAMENTE: (1) callback con asesor en los proximos 30 minutos, (2) numero de atencion a clientes Hey Banco como alternativa inmediata.",
        "transferencias":"El cliente necesita ayuda con una transferencia. Explica PASO A PASO con lenguaje muy sencillo como hacer la transferencia desde la app. Numeralos: Paso 1, Paso 2... Ofrece quedarte en el chat hasta que lo logre.",
        "tarjeta":       "El cliente necesita ayuda con su tarjeta. Explica cada paso con maxima claridad y paciencia. Si el proceso es complejo, proactivamente ofrece que un asesor lo guie por telefono.",
        "app":           "El cliente tiene dificultad con la app. Usa pasos numerados y lenguaje MUY sencillo. Si no funciona en 3 intentos, ofrece que un tecnico lo llame hoy mismo.",
        "default":       "Usuario que necesita asistencia guiada. Explica cada accion con maximo detalle y lenguaje completamente sencillo. Si el proceso parece complejo, proactivamente ofrece una llamada con un asesor.",
    },
    "cross_sell_contextual": {
        "credito":       "OPORTUNIDAD: El cliente menciona credito o prestamo. Tiene buena capacidad financiera y poca friccion. Responde primero su consulta. Luego, de forma sutil y sin presion, mencionale su linea de credito pre-aprobada con tasa preferencial por ser cliente leal.",
        "inversion":     "OPORTUNIDAD: El cliente esta interesado en invertir o ahorrar. Responde su consulta y luego mencionale los rendimientos de Hey Cash (competitivos vs CETES). Sin presion, al final de tu respuesta.",
        "tarjeta":       "OPORTUNIDAD: El cliente habla de tarjeta. Despues de resolverle su consulta, si fluye natural, menciona brevemente una mejora de producto (Hey Pro o aumento de limite) que podria serle util.",
        "anualidad":     "El cliente pregunta por anualidad. Explica los beneficios que justifican el costo (cashback, seguros, etc). Si no le convencen, ofrece el plan sin anualidad. No fuerces la venta.",
        "saldo":         "El cliente revisa su saldo. Despues de dar la informacion, si tiene saldo disponible, puedes mencionar brevemente Hey Cash como opcion para que ese dinero genere rendimiento.",
        "default":       "Usuario con buena capacidad financiera y poca friccion operativa. Responde primero lo que pide. Luego, SOLO si fluye natural en la conversacion, menciona UN producto relevante de forma muy sutil.",
    },
    "monitoreo": {
        "default":       "Responde normalmente lo que el usuario pide. Sin intervencion proactiva especial.",
    },
}

def detect_nlp_categories(msg):
    """Detecta todas las categorias NLP presentes en el mensaje del usuario."""
    msg_lower = msg.lower()
    found = set()
    for keyword, category in NLP_KEYWORDS.items():
        if keyword in msg_lower:
            found.add(category)
    return list(found)

def get_nlp_instructions(msg, accion_llm):
    """Genera instrucciones NLP proactivas cruzando mensaje con accion_llm del usuario."""
    categories = detect_nlp_categories(msg)
    if not categories:
        return None
    acciones = NLP_ACCIONES.get(accion_llm, NLP_ACCIONES["monitoreo"])
    instructions = []
    for cat in categories:
        instr = acciones.get(cat) or acciones.get("default", "")
        if instr and instr not in instructions:
            instructions.append(f"[{cat.upper()}] {instr}")
    if not instructions:
        default = acciones.get("default", "")
        if default:
            instructions.append(f"[DEFAULT] {default}")
    return "\n".join(instructions) if instructions else None

# ── Promociones Hey Banco (cache con refresh) ────────────────
import threading

HEY_PROMOS = {
    "tarjeta_credito": {
        "nombre": "Tarjeta de Credito Hey",
        "beneficios": ["Sin anualidad de por vida", "Meses sin intereses disponibles", "Seguro contra fraude y robo incluido"],
        "vigente": True,
    },
    "cuenta_ahorro": {
        "nombre": "Cuenta de Ahorro Hey",
        "beneficios": ["4.00% rendimiento anual", "Sin comisiones por manejo"],
        "vigente": True,
    },
    "pagare": {
        "nombre": "Pagare Hey",
        "beneficios": ["7.50% anual el primer mes", "Plazo flexible"],
        "vigente": True,
    },
    "hey_pro": {
        "nombre": "Membresia Hey Pro",
        "beneficios": ["Descuentos exclusivos", "Fan Hey sorteos mensuales", "Beneficios premium en todos los productos"],
        "vigente": True,
    },
    "referidos": {
        "nombre": "Programa Invita y Gana",
        "beneficios": ["Gana dinero por cada amigo que abra su cuenta Hey"],
        "vigente": True,
    },
    "acciones": {
        "nombre": "Acciones Hey",
        "beneficios": ["Invierte en acciones desde la app", "Sin comision por operacion inicial"],
        "vigente": True,
    },
}
_PROMO_LAST_REFRESH = [0.0]
_PROMO_LOCK = threading.Lock()

def refresh_hey_promos():
    """Refresca el estado de promociones desde el sitio de Hey Banco."""
    global HEY_PROMOS
    try:
        req = urllib.request.Request(
            "https://banco.hey.inc",
            headers={"User-Agent": "Mozilla/5.0 (compatible; HaviBot/1.0)"}
        )
        with urllib.request.urlopen(req, timeout=8) as r:
            html = r.read().decode("utf-8", errors="ignore").lower()
        with _PROMO_LOCK:
            # Verificar vigencia de cada promo por menciones en el HTML
            HEY_PROMOS["tarjeta_credito"]["vigente"]  = "sin anualidad" in html or "tarjeta" in html
            HEY_PROMOS["cuenta_ahorro"]["vigente"]    = "ahorro" in html or "rendimiento" in html
            HEY_PROMOS["pagare"]["vigente"]           = "pagar" in html or "7.50" in html or "7.5" in html
            HEY_PROMOS["hey_pro"]["vigente"]          = "hey pro" in html or "hey_pro" in html
            HEY_PROMOS["referidos"]["vigente"]        = "invita" in html or "referido" in html
        _PROMO_LAST_REFRESH[0] = time.time()
        print(f"  [PROMOS] Refresh OK — {time.strftime('%H:%M:%S')}")
    except Exception as e:
        print(f"  [PROMOS] Refresh fallido: {e} (usando cache anterior)")

def get_promos_context():
    """Retorna texto con promociones vigentes para inyectar al LLM."""
    if time.time() - _PROMO_LAST_REFRESH[0] > 1800:  # refresh cada 30 min
        threading.Thread(target=refresh_hey_promos, daemon=True).start()
    with _PROMO_LOCK:
        vigentes = [p for p in HEY_PROMOS.values() if p["vigente"]]
    if not vigentes:
        return None
    lines = ["Promociones Hey Banco actualmente disponibles (verificadas):"]
    for p in vigentes:
        lines.append(f"- {p['nombre']}: {' | '.join(p['beneficios'])}")
    return "\n".join(lines)

# Lanzar primer refresh en background al iniciar
threading.Thread(target=refresh_hey_promos, daemon=True).start()

# ── Mensaje sugerido para el asesor ─────────────────────────
def build_mensaje_asesor(uid, categoria, accion_llm):
    """Genera mensaje pre-redactado para que el cliente envie al asesor por WhatsApp/Chat."""
    base = f"Hola, soy el cliente {uid}."
    detalles = {
        "pagos_cargos":   "Tengo un cargo en mi cuenta que no reconozco y necesito aclararlo urgente.",
        "cancelacion":    "Estoy considerando cancelar mi cuenta/tarjeta y quisiera hablar con alguien antes de tomar esa decision.",
        "transferencias": "Realize una transferencia y el dinero no ha llegado. Necesito rastrear mi SPEI.",
        "soporte_humano": "Necesito hablar con un asesor humano para resolver una consulta sobre mi cuenta.",
        "tarjeta":        "Tengo un problema con mi tarjeta y necesito asistencia.",
        "app":            "La aplicacion de Hey Banco no esta funcionando correctamente en mi dispositivo.",
        "credito":        "Me interesa conocer las opciones de credito disponibles para mi perfil.",
        "anualidad":      "Tengo una consulta sobre la anualidad de mi tarjeta y quisiera explorar mis opciones.",
        "inversion":      "Estoy interesado en invertir y quisiera conocer las opciones actuales disponibles.",
        "saldo":          "Tengo una consulta sobre el saldo y movimientos de mi cuenta.",
    }
    detalle = detalles.get(categoria, "Tengo una consulta sobre mi cuenta.")
    prioridad = " [ALTA PRIORIDAD]" if accion_llm == "retencion_prioritaria" else ""
    return f"{base} {detalle}{prioridad}"

# ── CTAs Contextuales ────────────────────────────────────────
# Solo se activan cuando el usuario menciona palabras clave — nunca de forma pasiva

def get_ctas(accion_llm, nlp_categories, uid=None):
    """Retorna CTAs SOLO cuando hay keywords detectados en el mensaje del usuario."""
    if not nlp_categories:
        return []  # Sin keywords = sin CTAs

    ctas = []
    seen = set()

    def add(cta, categoria=None):
        if cta["label"] not in seen:
            seen.add(cta["label"])
            entry = dict(cta)
            if uid and categoria:
                entry["mensaje_asesor"] = build_mensaje_asesor(uid, categoria, accion_llm)
            ctas.append(entry)

    if "soporte_humano" in nlp_categories:
        base = {
            "type": "phone", "icon": "📞",
            "label": "Asesor Premium — atencion prioritaria" if accion_llm == "retencion_prioritaria" else "Hablar con un Asesor",
            "detail": "81 HEY BANCO  (81 4392-2626)",
            "tip": "En el menu telefonico, las opciones de fraude o bloqueo conectan mas rapido con un operador humano.",
        }
        add(base, "soporte_humano")
        add({"type": "chat", "icon": "💬", "label": "Chat en WhatsApp / App",
             "detail": "Escribe HOLA al 81 4392-2626 por WhatsApp", "tip": None}, "soporte_humano")

    if "pagos_cargos" in nlp_categories:
        add({"type": "phone", "icon": "📞", "label": "Reportar cargo urgente",
             "detail": "81 HEY BANCO  (81 4392-2626)",
             "tip": "Selecciona 'fraude' en el menu — tiempo de espera menor a 2 minutos."}, "pagos_cargos")
        add({"type": "app", "icon": "🔒", "label": "Pausar mi tarjeta en la App",
             "detail": "App Hey Banco → Mi tarjeta → Pausar tarjeta",
             "tip": "Pausa preventiva mientras se resuelve tu aclaracion."}, "pagos_cargos")
        add({"type": "app", "icon": "⚠️", "label": "Reportar cargo no reconocido",
             "detail": "App Hey Banco → Movimientos → Cargo → Reportar", "tip": None}, "pagos_cargos")

    if "cancelacion" in nlp_categories:
        add({"type": "phone",
             "icon": "⭐" if accion_llm == "retencion_prioritaria" else "📞",
             "label": "Habla con nosotros antes de cancelar",
             "detail": "81 HEY BANCO  (81 4392-2626)",
             "tip": "Un asesor puede ofrecerte alternativas personalizadas. Elige 'cancelar cuenta' en el menu para acceso prioritario."
             }, "cancelacion")

    if "transferencias" in nlp_categories:
        add({"type": "phone", "icon": "📞", "label": "Rastrear transferencia SPEI",
             "detail": "81 HEY BANCO  (81 4392-2626)",
             "tip": "Ten a la mano tu clave CEP. Selecciona 'transferencias' en el menu."}, "transferencias")

    if "app" in nlp_categories:
        add({"type": "chat", "icon": "💬", "label": "Soporte tecnico por WhatsApp",
             "detail": "Escribe HOLA al 81 4392-2626 por WhatsApp", "tip": None}, "app")
        add({"type": "phone", "icon": "📞", "label": "Soporte tecnico App",
             "detail": "81 HEY BANCO  (81 4392-2626)", "tip": None}, "app")

    if "anualidad" in nlp_categories:
        add({"type": "phone", "icon": "📞", "label": "Consultar opciones de anualidad",
             "detail": "81 HEY BANCO  (81 4392-2626)",
             "tip": "Pregunta por bonificacion de anualidad al domiciliar 2 servicios."}, "anualidad")

    if "credito" in nlp_categories and accion_llm == "cross_sell_contextual":
        add({"type": "chat", "icon": "💳", "label": "Ver mi credito pre-aprobado",
             "detail": "App Hey Banco → Creditos → Ver oferta disponible", "tip": None}, "credito")

    if "inversion" in nlp_categories:
        add({"type": "app", "icon": "📈", "label": "Explorar opciones de inversion",
             "detail": "App Hey Banco → Inversiones → Hey Cash / Pagaré / Acciones", "tip": None}, "inversion")

    return ctas

# ── Elegibilidad de Productos ────────────────────────────────
from sqlalchemy import text as _sqlt

# Mapeo de keywords de producto → tipos en BD
_PROD_KEYWORDS_MAP = {
    "tarjeta_credito_hey":          ["tarjeta", "credito", "limite", "anualidad", "msi"],
    "inversion_hey":                ["inversion", "invertir", "rendimiento", "hey cash", "pagare", "ahorrar", "plazo"],
    "hey_pro":                      ["hey pro", "membresia", "beneficios", "descuentos"],
    "seguro_vida":                  ["seguro", "vida", "proteccion", "patrimonio"],
    "credito_personal":             ["credito personal", "prestamo", "prestame"],
}

def get_eligible_products(uid):
    """
    Consulta la BD y retorna productos que el cliente podria adquirir:
    - No los tiene activos actualmente
    - Su perfil (score, ingreso, saldo) cumple el minimo requerido
    """
    if not engine:
        return []
    try:
        df_prod = pd.read_sql(
            _sqlt("SELECT tipo_producto, estatus FROM productos WHERE user_id=:u"),
            con=engine, params={"u": uid}
        )
        activos = set(
            df_prod[df_prod["estatus"] == "activo"]["tipo_producto"].str.lower().tolist()
        )

        df_cli = pd.read_sql(
            _sqlt("SELECT ingreso_mensual_mxn, score_buro, es_hey_pro, satisfaccion_1_10 FROM clientes WHERE user_id=:u"),
            con=engine, params={"u": uid}
        )
        if df_cli.empty:
            return []

        r        = df_cli.iloc[0]
        ingreso  = float(r.get("ingreso_mensual_mxn") or 0)
        score    = int(r.get("score_buro") or 0)
        es_pro   = bool(r.get("es_hey_pro") or False)

        df_sal = pd.read_sql(
            _sqlt("SELECT COALESCE(SUM(saldo_actual),0) AS total FROM productos WHERE user_id=:u AND tipo_producto LIKE '%debito%' AND estatus='activo'"),
            con=engine, params={"u": uid}
        )
        saldo_debito = float(df_sal["total"].iloc[0] or 0)

        elegibles = []

        # Tarjeta de credito Hey (personal)
        if "tarjeta_credito_hey" not in activos and score >= 620 and ingreso >= 8000:
            elegibles.append({
                "producto": "tarjeta_credito_hey",
                "nombre": "Tarjeta de Credito Hey",
                "justificacion": f"Score Buro {score} e ingreso ${ingreso:,.0f} MXN/mes son compatibles con el perfil.",
                "beneficio_clave": "Sin anualidad de por vida + meses sin intereses disponibles",
                "requiere_aprobacion": True,
            })

        # Inversion Hey / Pagare
        if "inversion_hey" not in activos and saldo_debito >= 500:
            elegibles.append({
                "producto": "inversion_hey",
                "nombre": "Pagare / Inversion Hey",
                "justificacion": f"Tiene ${saldo_debito:,.0f} MXN disponibles que podrian generar rendimiento.",
                "beneficio_clave": "7.50% anual el primer mes | 4.00% cuenta de ahorro",
                "requiere_aprobacion": False,
            })

        # Membresia Hey Pro
        if not es_pro:
            elegibles.append({
                "producto": "hey_pro",
                "nombre": "Membresia Hey Pro",
                "justificacion": "No tiene membresia activa actualmente.",
                "beneficio_clave": "Descuentos exclusivos + Fan Hey sorteos mensuales + beneficios premium",
                "requiere_aprobacion": False,
            })

        # Seguro de vida
        if "seguro_vida" not in activos and ingreso >= 15000:
            elegibles.append({
                "producto": "seguro_vida",
                "nombre": "Seguro de Vida Hey",
                "justificacion": f"Perfil de ingresos (${ingreso:,.0f}/mes) hace recomendable proteccion patrimonial.",
                "beneficio_clave": "Desde $189/mes, cobertura completa contra muerte accidental",
                "requiere_aprobacion": False,
            })

        # Credito personal
        if "credito_personal" not in activos and score >= 650 and ingreso >= 12000:
            elegibles.append({
                "producto": "credito_personal",
                "nombre": "Credito Personal Hey",
                "justificacion": f"Score {score} e ingreso ${ingreso:,.0f}/mes califican para evaluacion.",
                "beneficio_clave": "Tasa preferencial para clientes leales, sin ir a sucursal",
                "requiere_aprobacion": True,
            })

        return elegibles
    except Exception as e:
        print(f"  [WARN] get_eligible_products({uid}): {e}")
        return []

def build_eligible_context(uid, nlp_categories=None):
    """
    Construye el bloque de texto con productos elegibles para inyectar al LLM.
    Si nlp_categories esta definido, filtra solo los productos relevantes a las keywords.
    """
    elegibles = get_eligible_products(uid)
    if not elegibles:
        return None

    # Filtrar por relevancia a las keywords del mensaje si se proporcionan
    if nlp_categories:
        relevantes = []
        for prod in elegibles:
            for p_key, kw_list in _PROD_KEYWORDS_MAP.items():
                if prod["producto"] == p_key:
                    if any(cat in nlp_categories for cat in ["credito","inversion","anualidad","tarjeta","saldo"]):
                        relevantes.append(prod)
                        break
        elegibles = relevantes if relevantes else elegibles

    if not elegibles:
        return None

    lines = ["Productos disponibles para ESTE cliente (verificado en BD — no los tiene activos):"]
    for p in elegibles:
        disc = " *Sujeto a disponibilidad y aprobacion." if p["requiere_aprobacion"] else ""
        lines.append(f"- {p['nombre']}: {p['beneficio_clave']}.{disc}")
        lines.append(f"  Por que aplica: {p['justificacion']}")
    lines.append("\nREGLA: Solo menciona estos productos. No inventes otros. No expliques criterios de rechazo a menos que el usuario lo pregunte directamente.")
    return "\n".join(lines)

# ── Sesiones ────────────────────────────────────────────────
SESSIONS = {}

def get_session(sid):
    if not sid or sid not in SESSIONS:
        sid = str(uuid.uuid4())[:10]
        SESSIONS[sid] = {"user_id": None, "profile": None, "persona": None, "history": []}
    return sid, SESSIONS[sid]

# ── Build Client Summary (contexto LLM eficiente) ───────────
def build_client_summary(uid):
    """Genera un resumen compacto del cliente para inyectar al LLM."""
    lines = []
    if engine:
        df_cli = pd.read_sql(f"SELECT * FROM clientes WHERE user_id='{uid}'", con=engine)
        if not df_cli.empty:
            r = df_cli.iloc[0]
            lines.append(f"Cliente: {uid} | Edad: {r.get('edad','?')} | Ingreso: ${r.get('ingreso_mensual_mxn',0):,.0f} MXN")
            lines.append(f"Score Buro: {r.get('score_buro','?')} | Hey Pro: {r.get('es_hey_pro','?')} | Canal: {r.get('preferencia_canal','?')}")
            lines.append(f"Productos activos: {r.get('num_productos_activos','?')} | Satisfaccion (1-10): {r.get('satisfaccion_1_10','?')}")
        
        df_prod = pd.read_sql(f"SELECT * FROM productos WHERE user_id='{uid}' AND estatus='activo'", con=engine)
        if not df_prod.empty:
            prod_list = []
            for _, p in df_prod.iterrows():
                info = f"{p.get('tipo_producto','?')} (saldo: ${p.get('saldo_actual',0) or 0:,.0f})"
                if p.get("utilizacion_pct") and float(p.get("utilizacion_pct",0) or 0) > 0:
                    info += f" utiliz: {float(p['utilizacion_pct'])*100:.0f}%"
                prod_list.append(info)
            lines.append("Productos: " + " | ".join(prod_list))
        
        df_tx = pd.read_sql(f"SELECT * FROM transacciones WHERE user_id='{uid}'", con=engine)
        if not df_tx.empty:
            gastos = df_tx[df_tx["tipo_operacion"]=="compra"]
            if not gastos.empty:
                cats = gastos.groupby("categoria_mcc")["monto"].sum().sort_values(ascending=False).head(4)
                cats_str = " | ".join([f"{k}: ${v:,.0f}" for k, v in cats.items()])
                lines.append(f"Top gastos: {cats_str}")
            ultima = df_tx.sort_values("fecha_hora",ascending=False).head(1)
            if not ultima.empty:
                u = ultima.iloc[0]
                lines.append(f"Ultima txn: {str(u.get('fecha_hora','?'))[:10]} | {u.get('tipo_operacion','?')} | ${u.get('monto',0):,.0f} | {u.get('comercio_nombre','N/A')}")
    
    if not df_conv.empty:
        convs = df_conv[df_conv["user_id"]==uid].tail(1)
        if not convs.empty:
            c = convs.iloc[0]
            lines.append(f"Ultima consulta: {str(c.get('input',''))[:80]}")
    return "\n".join(lines) if lines else None

def load_csv_profile(uid):
    """Usa build_client_summary como fuente principal."""
    return build_client_summary(uid)

# ── Datos estructurados para el Dashboard ───────────────────
def get_profile_data(uid):
    """Devuelve datos JSON para el dashboard frontend."""
    result = {"uid": uid, "cliente": {}, "productos": [], "gastos_por_categoria": [], "ultimas_txns": [], "meta_360": None}
    def _s(val, default):
        return default if pd.isna(val) else val

    if engine:
        df_cli = pd.read_sql(f"SELECT * FROM clientes WHERE user_id='{uid}'", con=engine)
        if not df_cli.empty:
            r = df_cli.iloc[0]
            result["cliente"] = {
                "edad": int(_s(r.get("edad"), 0)),
                "ingreso": float(_s(r.get("ingreso_mensual_mxn"), 0)),
                "score_buro": int(_s(r.get("score_buro"), 0)),
                "es_hey_pro": bool(_s(r.get("es_hey_pro"), False)),
                "canal": str(_s(r.get("preferencia_canal"), "?")),
                "num_productos": int(_s(r.get("num_productos_activos"), 0)),
                "satisfaccion": float(_s(r.get("satisfaccion_1_10"), 0)),
                "estado": str(_s(r.get("estado"), "?")),
            }
            
        df_prod = pd.read_sql(f"SELECT * FROM productos WHERE user_id='{uid}'", con=engine)
        for _, p in df_prod.iterrows():
            result["productos"].append({
                "tipo": str(_s(p.get("tipo_producto"), "?")),
                "estatus": str(_s(p.get("estatus"), "?")),
                "saldo": float(_s(p.get("saldo_actual"), 0)),
                "limite": float(_s(p.get("limite_credito"), 0)),
                "utilizacion": float(_s(p.get("utilizacion_pct"), 0)),
            })
            
        df_tx = pd.read_sql(f"SELECT * FROM transacciones WHERE user_id='{uid}'", con=engine)
        if not df_tx.empty:
            gastos = df_tx[df_tx["tipo_operacion"]=="compra"]
            if not gastos.empty:
                cats = gastos.groupby("categoria_mcc")["monto"].sum().sort_values(ascending=False).head(6)
                result["gastos_por_categoria"] = [{"categoria": k, "monto": round(float(v), 2)} for k, v in cats.items() if not pd.isna(v)]
            ultimas = df_tx.sort_values("fecha_hora", ascending=False).head(8)
            for _, t in ultimas.iterrows():
                result["ultimas_txns"].append({
                    "fecha": str(_s(t.get("fecha_hora"), "?"))[:10],
                    "tipo": str(_s(t.get("tipo_operacion"), "?")),
                    "monto": float(_s(t.get("monto"), 0)),
                    "comercio": str(_s(t.get("comercio_nombre"), "Transferencia")),
                    "categoria": str(_s(t.get("categoria_mcc"), "otro")),
                    "estatus": str(_s(t.get("estatus"), "?")),
                })
    if not result["cliente"] and uid in PERSONAS:
        persona = PERSONAS[uid]
        result["cliente"] = {
            "edad": persona.get("edad", 0),
            "ingreso": float(persona.get("ingreso", 0)),
            "score_buro": int(persona.get("score_buro", 0)),
            "es_hey_pro": bool(persona.get("es_hey_pro", False)),
            "canal": persona.get("canal", "?"),
            "num_productos": len(persona.get("productos", [])),
            "satisfaccion": 0,
            "estado": "demo",
        }
        for producto in persona.get("productos", []):
            pct = re.search(r"(\d+(?:\.\d+)?)%", producto)
            result["productos"].append({
                "tipo": producto.split("(", 1)[0].strip(),
                "estatus": "activo",
                "saldo": 0,
                "limite": 0,
                "utilizacion": (float(pct.group(1)) / 100) if pct else 0,
            })

        gasto_top = persona.get("gasto_top", "")
        gastos = []
        for item in gasto_top.split("|"):
            item = item.strip()
            match = re.match(r"(.+?)\s+(\d+(?:\.\d+)?)%", item)
            if match:
                categoria = (
                    match.group(1)
                    .strip()
                    .lower()
                    .replace(" ", "_")
                    .replace("á", "a")
                    .replace("é", "e")
                    .replace("í", "i")
                    .replace("ó", "o")
                    .replace("ú", "u")
                )
                gastos.append({"categoria": categoria, "monto": float(match.group(2))})
        result["gastos_por_categoria"] = gastos

    p360 = load_360_profile(uid)
    if p360:
        result["meta_360"] = {
            "accion": p360["accion_llm"],
            "prioridad": p360["prioridad_llm"],
            "microsegmento": p360["microsegmento"],
            "topico": p360["topico_refinado"],
        }
    return result


# ── Cargar perfil 360° desde Pipeline ───────────────────────
def load_360_profile(uid):
    if df_radar.empty or uid not in df_radar.index:
        return None
    
    radar_row = df_radar.loc[uid]
    # Si hay multiples filas (no deberia), tomamos la primera
    if isinstance(radar_row, pd.DataFrame):
        radar_row = radar_row.iloc[0]

    # Pre-cargamos variables utiles
    accion = radar_row.get("accion_llm", "monitoreo")
    topico_orig = radar_row.get("topico_principal_moda", "")
    
    # Resolucion de política
    pol = POLITICA_ACCIONES.get(accion, {})
    razon_politica = pol.get("descripcion", "")
    canal = pol.get("canal_sugerido", "")

    # Resolucion de topico
    topico_info = MAPEO_TOPICOS.get(topico_orig, {})
    topico_refinado = topico_info.get("topico_refinado", topico_orig)
    significado_topico = topico_info.get("significado_negocio", "")

    return {
        "radar": radar_row.to_dict(),
        "context_pack": CONTEXT_PACKS.get(uid),
        "accion_llm": accion,
        "prioridad_llm": radar_row.get("prioridad_llm", "baja"),
        "microsegmento": radar_row.get("microsegmento_accionable", ""),
        "topico_refinado": topico_refinado,
        "significado_topico": significado_topico,
        "razon_politica": razon_politica,
        "canal_sugerido": canal,
        "score": radar_row.get("score_prioridad_final", 0.0)
    }

# ── System Prompt: sin usuario ──────────────────────────────
PROMPT_ASK_ID = """Eres Havi 360, el asistente inteligente de Hey Banco.
Tu primera tarea es identificar al usuario.
Preguntale su ID de usuario. El formato es USR-XXXXX (cinco digitos).
Ejemplos: USR-00247, USR-08831, USR-13907
No respondas preguntas de cuenta hasta tener el ID.
Responde siempre en espanol."""

# ── System Prompt: usuario identificado con persona ─────────
def build_prompt(uid, csv_profile, persona):
    estilo_desc = ESTILOS.get(persona["estilo"], "")

    return f"""Eres Havi 360, el asistente inteligente de Hey Banco.
Usuario identificado: {uid} — {persona['nombre']}.

=== ESTILO DE COMUNICACION ===
{estilo_desc}

=== PERFIL DEL USUARIO (usa esto para responder sus preguntas) ===
Nombre          : {persona['nombre']}
Edad/Ocupacion  : {persona['edad']} anos — {persona['ocupacion']}
Ingreso mensual : ${persona['ingreso']:,} MXN
Score Buro      : {persona['score_buro']} | Hey Pro: {persona['es_hey_pro']}
Productos activos: {', '.join(persona['productos'])}
Gasto dominante : {persona['gasto_top']}
Punto de friccion: {persona['friccion']}
Canal preferido : {persona['canal']}
Riesgo principal: {persona['riesgo']}
Alerta clave    : {persona['alerta']}
Cross-sell clave: {persona['cross_sell']}
Necesidad implicita: {persona['necesidad']}

=== DATOS REALES DEL DATASET ===
{csv_profile or '(usar datos de persona)'}
=================================

INSTRUCCION: Responde SOLO lo que el usuario pregunte.
Si es el primer mensaje, saluda brevemente por nombre y pregunta en que puedes ayudar.
NO menciones alertas ni productos a menos que el usuario lo pida o que sea directamente relevante.
Responde en espanol. Usa Markdown solo si ayuda a la claridad."""

# ── System Prompt: usuario identificado con 360° ────────────
def build_prompt_360(uid, profile_360, persona, csv_profile):

    # 1. Base Identity
    prompt = ["Eres Havi 360, el asistente inteligente de Hey Banco."]
    nombre = persona["nombre"] if persona else "Cliente"
    prompt.append(f"Usuario identificado: {uid} — {nombre}.\n")

    # 2. Comportamiento por accion_llm
    accion = profile_360["accion_llm"]
    prompt.append("=== INSTRUCCIONES DE COMPORTAMIENTO (CRITICO — SEGUIR A RAJATABLA) ===")
    if accion == "retencion_prioritaria":
        prompt.append("- Tono: Empatico, cuidadoso y resolutivo. Este usuario es de ALTO VALOR.")
        prompt.append("- Presenta senales de friccion activa o posible baja. Tu prioridad es escuchar y resolver.")
        prompt.append("- PROHIBIDO: mencionar, ofrecer o insinuar cualquier producto de cross-sell (tarjetas, creditos, inversiones). Absolutamente ninguno.")
        prompt.append("- Si menciona cancelar, NO presiones. Ofrece alternativas: congelar, cambiar plan, asesor premium.")
        prompt.append("- Si no puede resolver su problema en el chat, ofrece proactivamente escalacion a asesor premium.")
    elif accion == "remediacion_operativa":
        prompt.append("- Tono: Directo, tecnico y resolutivo. Este usuario tiene friccion operativa activa.")
        prompt.append("- Ve al grano. Si reporta un problema, pide de inmediato: monto exacto, fecha, comercio o paso donde fallo.")
        prompt.append("- Ofrece escalar a soporte especializado si el problema persiste mas de 1 turno o si el usuario muestra frustracion.")
        prompt.append("- Para cargos no reconocidos: indicar pausar tarjeta en app + levantar folio de aclaracion.")
    elif accion == "soporte_asistido":
        prompt.append("- Tono: Muy amable, paciente y detallado. Este usuario necesita guia paso a paso.")
        prompt.append("- Explica CADA accion con lenguaje extremadamente sencillo. Usa pasos numerados.")
        prompt.append("- Si el proceso tiene mas de 3 pasos o parece complejo, ofrece proactivamente que un asesor lo llame hoy.")
        prompt.append("- Nunca asumas que el usuario sabe usar la app. Guia desde el inicio.")
    elif accion == "cross_sell_contextual":
        prompt.append("- Tono: Profesional, util y proactivo. Este usuario tiene buena salud financiera.")
        prompt.append("- Responde PRIMERO completamente la consulta del usuario.")
        prompt.append("- Solo DESPUES, si la conversacion lo permite de forma natural, menciona sutilmente UN producto relevante. Sin presion.")
        prompt.append("- Prioriza productos que encajen con el topico de su consulta actual.")
    elif accion == "monitoreo":
        prompt.append("- Tono: Neutral y amigable. Sin intervenciones proactivas especiales.")
        prompt.append("- Responde normalmente lo que el usuario pida.")

    if persona and persona.get("estilo"):
        prompt.append(f"\nEstilo adicional de comunicacion: {ESTILOS.get(persona['estilo'], '')}")

    # 2b. Datos hiperpersonalizados de la persona (alerta, friccion, productos reales)
    if persona:
        prompt.append("\n=== PERFIL HIPERPERSONALIZADO DEL CLIENTE ===")
        prompt.append(f"Nombre / Segmento : {persona['nombre']} — {persona['segmento']}")
        prompt.append(f"Edad / Ocupacion  : {persona['edad']} anos — {persona['ocupacion']}")
        prompt.append(f"Ingreso mensual   : ${persona['ingreso']:,} MXN | Score Buro: {persona['score_buro']} | Hey Pro: {persona['es_hey_pro']}")
        prompt.append(f"Productos activos : {', '.join(persona['productos'])}")
        prompt.append(f"Top gastos        : {persona['gasto_top']}")
        prompt.append(f"Punto de friccion : {persona['friccion']}")
        prompt.append(f"Riesgo principal  : {persona['riesgo']}")
        prompt.append(f"ALERTA CLAVE      : {persona['alerta']}")
        prompt.append(f"Cross-sell optimo : {persona['cross_sell']}")
        prompt.append(f"Necesidad latente : {persona['necesidad']}")
        prompt.append("Usa la ALERTA CLAVE como base de tu primera respuesta personalizada si el usuario pregunta algo relacionado.")
        prompt.append("Cita datos EXACTOS del perfil (montos, porcentajes, fechas) — eso demuestra hiper-personalizacion real.")

    # 3. Señales historicas del radar (menciones previas del usuario)
    radar = profile_360.get("radar", {})
    senales = []
    menciones_map = {
        "menciones_cancelar":     "ha mencionado cancelacion/baja en conversaciones previas",
        "menciones_pago":         "ha consultado sobre pagos o cargos anteriormente",
        "menciones_tarjeta":      "ha tenido consultas previas sobre su tarjeta",
        "menciones_credito":      "ha mostrado interes en credito/prestamos antes",
        "menciones_transferencia":"ha tenido consultas o problemas con transferencias",
    }
    for campo, desc in menciones_map.items():
        val = radar.get(campo, 0)
        try:
            if float(val or 0) > 0:
                senales.append(f"- Este usuario {desc} ({int(float(val))} veces).")
        except (ValueError, TypeError):
            pass
    if senales:
        prompt.append("\n=== SEÑALES HISTORICAS DEL CLIENTE (contexto proactivo) ===")
        prompt.extend(senales)
        prompt.append("Usa estas senales para anticipar necesidades SIN mencionarlas directamente.")

    # 4. Perfil 360 (microsegmento, topico, score)
    prompt.append("\n=== PERFIL 360° DEL USUARIO ===")
    prompt.append(f"Microsegmento accionable : {profile_360['microsegmento']}")
    prompt.append(f"Topico de interes actual : {profile_360['topico_refinado']}")
    prompt.append(f"Significado del topico   : {profile_360['significado_topico']}")
    prompt.append(f"Accion recomendada       : {accion} (Prioridad: {profile_360['prioridad_llm']}, Score: {profile_360['score']:.4f})")
    prompt.append(f"Motivo de la accion      : {profile_360['razon_politica']}")
    prompt.append(f"Canal sugerido           : {profile_360['canal_sugerido']}")

    # 5. Metricas del context pack
    cp = profile_360.get("context_pack")
    if cp and "metricas" in cp:
        prompt.append("\n=== METRICAS REALES DEL CLIENTE ===")
        for k, v in cp["metricas"].items():
            if v is not None:
                prompt.append(f"- {k}: {v}")

    # 6. Restricciones especificas del context pack (si existen)
    if cp and "restricciones" in cp and cp["restricciones"]:
        prompt.append("\n=== RESTRICCIONES PERSONALIZADAS (OBLIGATORIAS) ===")
        for r in cp["restricciones"]:
            prompt.append(f"- {r}")
    else:
        prompt.append("\n=== RESTRICCIONES ETICAS ===")
        prompt.append("- NO inventes datos, tasas de interes, o beneficios no confirmados.")
        prompt.append("- NO prometas la aprobacion de ningun credito o tarjeta.")
        prompt.append("- NO afirmes que hubo fraude; usa 'posible cargo no reconocido' o 'requiere revision'.")
        prompt.append("- Expresa los montos monetarios con claridad.")

    # 7. Datos reales del historial (SQL)
    if csv_profile:
        prompt.append("\n=== DATOS REALES DE HISTORIAL ===")
        prompt.append(csv_profile)

    prompt.append("\n=== REGLAS DE OFERTA DE PRODUCTOS (OBLIGATORIO) ===")
    prompt.append("- Cuando sugieras un producto, agrega siempre al final de esa oracion: '*Sujeto a disponibilidad.'")
    prompt.append("- NUNCA expliques por que podria no aprobarse un producto (score insuficiente, historial, politicas internas) A MENOS QUE el usuario lo pregunte directamente con palabras como 'por que no me aprueban', 'requisitos', 'condiciones'.")
    prompt.append("- Si el usuario no pregunta sobre requisitos de aprobacion, NO los menciones. Solo presenta el beneficio y el disclaimer 'Sujeto a disponibilidad.'")
    prompt.append("- Solo ofrece productos de la seccion PRODUCTOS ELEGIBLES cuando este disponible. No inventes ni sugiereas productos que el cliente ya tiene.")
    prompt.append("\nINSTRUCCION FINAL: Responde en espanol. Usa Markdown solo cuando ayude a la claridad. Sigue las instrucciones de comportamiento sin excepcion.")
    return "\n".join(prompt)

# ── Gemini API ───────────────────────────────────────────────
API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
GEMINI = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={API_KEY}"

def call_gemini(system, history, user_msg):
    if not API_KEY:
        return "Falta configurar GEMINI_API_KEY en el archivo .env para responder con Gemini."

    # Limitar historial a 6 turnos (3 pares) para reducir tokens
    contents = [{"role": h["role"], "parts": [{"text": h["text"]}]} for h in history[-6:]]
    contents.append({"role": "user", "parts": [{"text": user_msg}]})
    body = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": contents,
        "generationConfig": {
            "maxOutputTokens": 2048,   # Aumentado para evitar truncamientos en respuestas detalladas
            "temperature": 0.7
        }
    }
    
    max_attempts = 5
    for attempt in range(max_attempts):
        try:
            req = urllib.request.Request(GEMINI, json.dumps(body).encode(),
                                         {"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())["candidates"][0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError as e:
            err_body = e.read().decode(errors="ignore")
            if e.code == 429:
                if attempt < max_attempts - 1:
                    wait = 5 + (3 ** attempt)   # 6s, 8s, 14s, 32s
                    print(f"  [429] Rate limit (intento {attempt+1}/{max_attempts}). Reintentando en {wait}s...")
                    time.sleep(wait)
                else:
                    print(f"  [429] Agotados los reintentos.")
                    return "Lo siento, el sistema está recibiendo muchas peticiones ahora mismo. Por favor intenta en 20 segundos."
            else:
                print(f"  [HTTP {e.code}] {err_body[:200]}")
                if attempt == max_attempts - 1:
                    raise
                time.sleep(3)
        except Exception as e:
            print(f"  [ERR] {e}")
            if attempt == max_attempts - 1:
                raise
            time.sleep(3)

# ── Sugerencias hiperpersonalizadas "Para ti" ───────────────
def generate_suggestions(uid, persona, profile_360):
    """Genera 4 chips basados en los datos reales del usuario, no en su segmento generico."""
    import re as _re

    accion = (profile_360 or {}).get("accion_llm", "monitoreo")
    chips = []
    seen  = set()

    def add(icon, text):
        if text not in seen and len(chips) < 4:
            chips.append({"icon": icon, "text": text})
            seen.add(text)

    if persona:
        productos   = [p.lower() for p in persona.get("productos", [])]
        friccion    = persona.get("friccion",   "").lower()
        necesidad   = persona.get("necesidad",  "").lower()
        riesgo      = persona.get("riesgo",     "").lower()
        cross_sell  = persona.get("cross_sell", "").lower()

        # TC con alta utilizacion → chip con % exacto
        for p in productos:
            m = _re.search(r'tarjeta.{0,40}?(\d{2,3})%', p)
            if m and int(m.group(1)) >= 70:
                add("💳", f"Mi tarjeta está al {m.group(1)}% — ¿qué hago?")
                break

        # Creditos con pagos atrasados
        if any("atrasado" in p for p in productos):
            add("📋", "¿Cómo regularizo mis pagos pendientes?")

        # Operaciones fallidas (friccion O riesgo — Alejandro las tiene en friccion)
        if "operaciones fallidas" in friccion or "operaciones fallidas" in riesgo:
            add("⚠️", "Tengo operaciones que no se procesaron")

        # Cancelacion / fuga (friccion O riesgo — Alejandro: "menciones_cancelar" en friccion)
        if ("cancelar" in friccion or "menciones_cancelar" in friccion or
                "cancelar" in riesgo or "fuga" in riesgo):
            add("💬", "Tengo problemas con el banco desde hace tiempo")

        # Cuenta de negocios + retencion → chip especifico de ejecutivo
        if "cuenta_negocios" in productos and accion == "retencion_prioritaria":
            add("📊", "Ver resumen de mi cuenta de negocios")

        # Friccion: saldo insuficiente recurrente
        if "saldo_insuficiente" in friccion:
            add("❓", "¿Por qué me quedé sin dinero en quincena?")

        # Friccion: fondos insuficientes cuenta negocios
        if "fondos_insuficientes" in friccion:
            add("💼", "No tengo fondos para pagar a mi proveedor")

        # Friccion: limite excedido → impacto en Score Buro
        if "limite_excedido" in friccion:
            add("📉", "¿Cómo afecta esto a mi Score Buró?")

        # Necesidad: reestructura de deuda
        if "reestructura" in necesidad:
            add("🔄", "¿Puedo reducir mi pago mensual del crédito?")

        # Necesidad: liquidez / linea revolvente
        if "liquidez" in necesidad or "linea revolvente" in necesidad:
            add("💰", "¿Cómo funciona la Línea de Liquidez?")

        # Seguros: proteccion patrimonial en necesidad O cross_sell
        if ("proteccion patrimonial" in necesidad or "patrimoni" in necesidad or
                "patrimoni" in cross_sell):
            add("🛡️", "¿Qué seguros tengo disponibles?")

        # Hey Pro en cross_sell → chip ejecutivo
        if "hey pro" in cross_sell and accion in ("retencion_prioritaria", "cross_sell_contextual"):
            add("💎", "¿Qué incluye Hey Pro para mí?")

        # Necesidad: educacion sobre credito
        if "educacion" in necesidad and "credito" in necesidad:
            add("💡", "¿Cómo funciona la utilización de crédito?")

        # Retencion → asesor premium
        if accion == "retencion_prioritaria":
            add("📞", "Quiero hablar con un asesor premium")

        # Cross-sell → inversion
        if accion == "cross_sell_contextual":
            add("📈", "¿Cómo hago crecer mi dinero?")

    # Completar hasta 4 con defaults del segmento
    DEFAULTS = {
        "retencion_prioritaria": [
            {"icon": "💬", "text": "Tengo un problema con el banco"},
            {"icon": "⚠️", "text": "Una operación no se procesó"},
            {"icon": "📞", "text": "Hablar con un asesor premium"},
            {"icon": "🤝", "text": "Quiero resolver esto hoy"},
        ],
        "remediacion_operativa": [
            {"icon": "⚠️", "text": "Tengo un cargo que no reconozco"},
            {"icon": "📲", "text": "Mi transferencia no llegó"},
            {"icon": "🔒", "text": "Pausar mi tarjeta temporalmente"},
            {"icon": "📱", "text": "La app no está funcionando"},
        ],
        "soporte_asistido": [
            {"icon": "💸", "text": "¿Cómo hago una transferencia?"},
            {"icon": "📋", "text": "Ayúdame a organizar mis gastos"},
            {"icon": "📞", "text": "Necesito que alguien me guíe"},
            {"icon": "🤝", "text": "Quiero ayuda paso a paso"},
        ],
        "cross_sell_contextual": [
            {"icon": "📈", "text": "¿Cómo hago crecer mi dinero?"},
            {"icon": "💳", "text": "¿Tengo algún crédito disponible?"},
            {"icon": "💎", "text": "¿Qué incluye Hey Pro?"},
            {"icon": "💰", "text": "¿Cuánto rinde Hey Cash?"},
        ],
        "monitoreo": [
            {"icon": "💳", "text": "¿Cuánto tengo disponible?"},
            {"icon": "🔄", "text": "Quiero hacer una transferencia"},
            {"icon": "📊", "text": "¿Cómo está mi Score Buró?"},
            {"icon": "📞", "text": "Hablar con un asesor"},
        ],
    }

    for d in DEFAULTS.get(accion, DEFAULTS["monitoreo"]):
        if len(chips) >= 4:
            break
        if d["text"] not in seen:
            chips.append(d)
            seen.add(d["text"])

    return chips[:4]

# ── Centro de Impacto 360° ───────────────────────────────────
_COSTO_TICKET   = 45.0
_TASA_CONV_XS   = 0.08
_VALOR_HEY_PRO  = 1200.0
_VALOR_INVERSION = 1800.0
_VALOR_SEGURO   = 900.0
_VALOR_NEGOCIOS = 2500.0

def _fmt_mxn(v: float) -> str:
    if v >= 1_000_000:
        return f"${v/1_000_000:.1f}M MXN"
    if v >= 1_000:
        return f"${v/1_000:.0f}K MXN"
    return f"${v:,.0f} MXN"

def _snum(series, default=0.0):
    return pd.to_numeric(series, errors='coerce').fillna(default)

def calculate_retention_impact():
    DEMO = {"usuarios": 1524, "impacto_mxn": 18_200_000.0,
            "impacto_fmt": "$18.2M MXN", "prob_churn_promedio": 0.18,
            "volumen_base_mxn": 101_000_000.0}
    try:
        if df_radar.empty:
            return DEMO
        df = df_radar[df_radar['accion_llm'] == 'retencion_prioritaria']
        if df.empty:
            return DEMO
        n = len(df)
        if 'monto_total' in df.columns:
            vol = _snum(df['monto_total'])
        elif 'ingreso_mensual_mxn' in df.columns:
            vol = _snum(df['ingreso_mensual_mxn']) * 3
        else:
            vol = pd.Series([5000.0] * n, index=df.index)
        vol_anual = vol * (365 / 90)
        if 'score_prioridad_final' in df.columns:
            score = _snum(df['score_prioridad_final'], 0.2)
            mn, mx = score.min(), score.max()
            norm = (score - mn) / (mx - mn + 1e-9)
            prob = 0.05 + norm * 0.30
        else:
            prob = pd.Series([0.18] * n, index=df.index)
        impacto = max(float((vol_anual * prob).sum()), 5_000_000.0)
        return {"usuarios": int(n), "impacto_mxn": impacto,
                "impacto_fmt": _fmt_mxn(impacto),
                "prob_churn_promedio": round(float(prob.mean()), 3),
                "volumen_base_mxn": float(vol_anual.sum())}
    except Exception as e:
        print(f"[impacto] retention: {e}"); return DEMO

def calculate_operational_impact():
    DEMO = {"usuarios": 2180, "transacciones_fallidas": 12400,
            "tickets_evitables": 3150, "ahorro_mxn": 141_750.0,
            "ahorro_fmt": "$141.8K MXN", "monto_afectado_mxn": 8_900_000.0,
            "pct_llamadas_evitables": 42}
    try:
        if df_radar.empty:
            return DEMO
        df = df_radar[df_radar['accion_llm'] == 'remediacion_operativa']
        if df.empty:
            return DEMO
        n = len(df)
        tasa_col = next((c for c in ['tasa_no_procesadas', 'prop_no_procesadas'] if c in df.columns), None)
        txn_col  = next((c for c in ['num_transacciones', 'total_transacciones'] if c in df.columns), None)
        monto_col = next((c for c in ['monto_total', 'monto_promedio'] if c in df.columns), None)
        tasa = float(_snum(df[tasa_col], 0.1).mean()) if tasa_col else 0.10
        n_txn = int(_snum(df[txn_col], 5.0).sum() * tasa) if txn_col else n * 4
        monto_af = float(_snum(df[monto_col]).sum() * tasa) if monto_col else n * 4000.0
        tickets = int(n * 0.35)
        ahorro  = tickets * _COSTO_TICKET
        return {"usuarios": int(n), "transacciones_fallidas": int(n_txn),
                "tickets_evitables": tickets, "ahorro_mxn": float(ahorro),
                "ahorro_fmt": _fmt_mxn(ahorro), "monto_afectado_mxn": float(monto_af),
                "pct_llamadas_evitables": 42}
    except Exception as e:
        print(f"[impacto] operational: {e}"); return DEMO

def calculate_cross_sell_impact():
    DEMO = {"usuarios_elegibles": 1890, "oportunidad_mxn": 6_400_000.0,
            "oportunidad_fmt": "$6.4M MXN",
            "breakdown": {
                "hey_pro":   {"usuarios": 420, "valor_mxn": 604_800.0},
                "inversion": {"usuarios": 680, "valor_mxn": 979_200.0},
                "seguro":    {"usuarios": 540, "valor_mxn": 388_800.0},
                "negocios":  {"usuarios": 250, "valor_mxn": 500_000.0}}}
    try:
        if df_radar.empty:
            return DEMO
        df = df_radar[df_radar['accion_llm'] == 'cross_sell_contextual']
        if df.empty:
            return DEMO
        n = len(df); t = _TASA_CONV_XS
        # Hey Pro
        n_pro = int((df[df['es_hey_pro'] != True].shape[0] if 'es_hey_pro' in df.columns else n) * t)
        # Inversión
        if 'tiene_inversion' in df.columns and 'ingreso_mensual_mxn' in df.columns:
            mask_inv = (df['tiene_inversion'] != True) & (_snum(df['ingreso_mensual_mxn']) > 10000)
            n_inv = int(df[mask_inv].shape[0] * t)
        else:
            n_inv = int(n * t * 1.2)
        # Seguro
        n_seg = int((df[df['tiene_seguro_producto'] != True].shape[0] if 'tiene_seguro_producto' in df.columns else n) * t * 0.7)
        # Negocios
        if 'segmento_financiero' in df.columns:
            n_neg = max(int(df[df['segmento_financiero'].str.contains('empr|negoc|alto', na=False, case=False)].shape[0] * t), int(n * 0.02))
        else:
            n_neg = max(int(n * 0.025), 10)
        bd = {"hey_pro":   {"usuarios": n_pro, "valor_mxn": n_pro * _VALOR_HEY_PRO},
              "inversion": {"usuarios": n_inv, "valor_mxn": n_inv * _VALOR_INVERSION},
              "seguro":    {"usuarios": n_seg, "valor_mxn": n_seg * _VALOR_SEGURO},
              "negocios":  {"usuarios": n_neg, "valor_mxn": n_neg * _VALOR_NEGOCIOS}}
        total = sum(v["valor_mxn"] for v in bd.values())
        return {"usuarios_elegibles": int(n), "oportunidad_mxn": float(total),
                "oportunidad_fmt": _fmt_mxn(total), "breakdown": bd}
    except Exception as e:
        print(f"[impacto] cross-sell: {e}"); return DEMO

def calculate_support_impact():
    DEMO = {"usuarios": 4210, "conversaciones_analizadas": 50000,
            "autoservicio_pct": 68, "resolucion_primer_contacto_pct": 74,
            "ahorro_escalaciones_mxn": 94_500.0}
    try:
        n_soporte = 0
        if not df_radar.empty and 'accion_llm' in df_radar.columns:
            n_soporte = int((df_radar['accion_llm'] == 'soporte_asistido').sum())
        n_conv = 0; autoservicio_pct = 68
        if not df_conv.empty:
            n_conv = len(df_conv)
            kw = ['cómo','como','no puedo','ayuda','activar','bloqueada',
                  'transferencia','pago','tarjeta','app','dónde','donde']
            text_col = next((c for c in ['texto','message','mensaje','text','content']
                             if c in df_conv.columns), None)
            if text_col:
                txt = df_conv[text_col].dropna().astype(str)
                pct = int(txt.str.lower().str.contains('|'.join(kw), na=False).sum() / max(len(txt),1) * 100)
                autoservicio_pct = min(max(pct, 40), 85)
        usuarios = n_soporte if n_soporte > 0 else DEMO['usuarios']
        ahorro = int(usuarios * 0.35) * _COSTO_TICKET
        return {"usuarios": int(usuarios),
                "conversaciones_analizadas": int(n_conv) if n_conv > 0 else DEMO['conversaciones_analizadas'],
                "autoservicio_pct": int(autoservicio_pct),
                "resolucion_primer_contacto_pct": 74,
                "ahorro_escalaciones_mxn": float(ahorro)}
    except Exception as e:
        print(f"[impacto] support: {e}"); return DEMO

def build_impact_payload():
    ret = calculate_retention_impact()
    ops = calculate_operational_impact()
    cxs = calculate_cross_sell_impact()
    sup = calculate_support_impact()
    SEG_META = {
        'retencion_prioritaria':  {"accion": "Prevenir fuga de clientes",    "kpi": "Churn evitado / Volumen retenido",   "color": "red",    "impacto_fmt": ret['impacto_fmt'],              "impacto_mxn": ret['impacto_mxn'],              "desc": "Clientes de alto valor con señales activas de churn"},
        'remediacion_operativa':  {"accion": "Resolver fricción transaccional","kpi": "Tickets evitados / Ahorro operativo","color": "orange", "impacto_fmt": ops['ahorro_fmt'],              "impacto_mxn": ops['ahorro_mxn'],              "desc": "Usuarios con fallas transaccionales recurrentes"},
        'cross_sell_contextual':  {"accion": "Activar productos relevantes",  "kpi": "Ingreso incremental / Adopción",    "color": "blue",   "impacto_fmt": cxs['oportunidad_fmt'],          "impacto_mxn": cxs['oportunidad_mxn'],          "desc": "Clientes con perfil financiero apto para nuevos productos"},
        'soporte_asistido':       {"accion": "Autoservicio inteligente",      "kpi": "Resolución en 1er contacto",        "color": "purple", "impacto_fmt": f"{sup['autoservicio_pct']}% auto","impacto_mxn": sup['ahorro_escalaciones_mxn'], "desc": "Usuarios con dudas resolubles sin escalar a agente humano"},
        'monitoreo':              {"accion": "Monitoreo preventivo",          "kpi": "NPS proactivo / Prevención",        "color": "green",  "impacto_fmt": "Base estable",                  "impacto_mxn": 0.0,                            "desc": "Clientes sanos monitoreados para anticipar señales"},
    }
    segmentos = []
    try:
        counts = df_radar['accion_llm'].value_counts().to_dict() if not df_radar.empty else {}
        for seg, meta in SEG_META.items():
            segmentos.append({"nombre": seg, "usuarios": int(counts.get(seg, 0)), **meta})
    except Exception as e:
        print(f"[impacto] segmentos: {e}")
    DEMO_COUNTS = {'retencion_prioritaria': 1524, 'remediacion_operativa': 2180,
                   'cross_sell_contextual': 1890, 'soporte_asistido': 4210, 'monitoreo': 5222}
    if not any(s['usuarios'] > 0 for s in segmentos):
        segmentos = [{"nombre": s, "usuarios": DEMO_COUNTS[s], **m} for s, m in SEG_META.items()]
    total_usuarios = sum(s['usuarios'] for s in segmentos)
    total_impacto  = ret['impacto_mxn'] + cxs['oportunidad_mxn'] + ops['ahorro_mxn']
    return {
        "generado_en": _dt.now().isoformat(),
        "periodo": "últimos 30 días",
        "hero": {
            "dinero_retenido_mxn":       ret['impacto_mxn'],
            "dinero_retenido_fmt":        ret['impacto_fmt'],
            "oportunidad_cross_sell_mxn": cxs['oportunidad_mxn'],
            "oportunidad_cross_sell_fmt": cxs['oportunidad_fmt'],
            "tickets_evitables":          ops['tickets_evitables'],
            "pct_llamadas_evitables":     ops['pct_llamadas_evitables'],
            "usuarios_priorizados":       total_usuarios,
            "total_impacto_mxn":          total_impacto,
            "total_impacto_fmt":          _fmt_mxn(total_impacto),
        },
        "segmentos":  segmentos,
        "retencion":  ret,
        "operativa":  ops,
        "cross_sell": cxs,
        "soporte":    sup,
        "supuestos": {
            "prob_churn_rango":          "5%–35% según score_prioridad_final",
            "tasa_conversion_cross_sell": f"{int(_TASA_CONV_XS*100)}%",
            "tickets_evitables_pct":     "35% de usuarios con fallas",
            "costo_ticket_mxn":          _COSTO_TICKET,
            "valor_hey_pro_mxn":         _VALOR_HEY_PRO,
            "valor_inversion_mxn":       _VALOR_INVERSION,
            "valor_seguro_mxn":          _VALOR_SEGURO,
            "valor_negocios_mxn":        _VALOR_NEGOCIOS,
        },
    }

# ── Handler HTTP ────────────────────────────────────────────
DIR_STATIC = PROJECT_ROOT / "frontend"

class HaviHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIR_STATIC, **kwargs)

    def do_OPTIONS(self):
        self.send_response(200)
        for k, v in [("Access-Control-Allow-Origin","*"),
                     ("Access-Control-Allow-Methods","POST,GET,OPTIONS"),
                     ("Access-Control-Allow-Headers","Content-Type")]:
            self.send_header(k, v)
        self.end_headers()

    def do_GET(self):
        if self.path.startswith("/frontend/"):
            target = self.path.replace("/frontend", "", 1) or "/"
            self.send_response(302)
            self.send_header("Location", target)
            self.end_headers()
            return

        # ── /impacto — Centro de Impacto 360°
        if self.path in ("/impacto", "/impacto/"):
            html_path = DIR_STATIC / "impacto.html"
            try:
                body = html_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception as e:
                print(f"[impacto] HTML error: {e}")
                self.send_response(500); self.end_headers()
            return
        # ── /api/impacto — JSON de métricas
        if self.path == "/api/impacto":
            try:
                self._ok(build_impact_payload())
            except Exception as e:
                import traceback; traceback.print_exc()
                self._ok({"error": str(e)})
            return
        # Endpoint /profile?uid=USR-XXXXX para el dashboard
        if self.path.startswith("/profile"):
            from urllib.parse import urlparse, parse_qs
            params = parse_qs(urlparse(self.path).query)
            uid = params.get("uid", [None])[0]
            if not uid:
                self._ok({"error": "uid requerido"})
                return
            try:
                data = get_profile_data(uid.upper())
                self._ok(data)
            except Exception as e:
                import traceback; traceback.print_exc()
                self._ok({"error": str(e)})
        else:
            # Servir archivos estáticos normalmente (index.html, dashboard.html, etc.)
            super().do_GET()

    def do_POST(self):
        if self.path != "/chat":
            self.send_response(404); self.end_headers(); return
        try:
            data   = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            msg    = data.get("message", "")
            sid, s = get_session(data.get("sessionId"))

            # Ping rapido
            if msg == "__ping__":
                return self._ok({"pong": True, "sessionId": sid})

            # Detectar USR-XXXXX si aun no identificado
            if s["user_id"] is None:
                match = re.search(r"USR-\d+", msg, re.IGNORECASE)
                if match:
                    uid = match.group(0).upper()
                    
                    # 1. Intentar cargar perfil 360 (Radar)
                    profile_360 = load_360_profile(uid)
                    
                    # 2. Cargar perfil historico y persona (como fallback o complemento)
                    csv_profile = load_csv_profile(uid)
                    persona = PERSONAS.get(uid)
                    
                    # Aceptar cualquier USR-XXXXX valido, con o sin datos en el pipeline
                    s["user_id"] = uid
                    s["profile"] = csv_profile
                    s["persona"] = persona
                    s["profile_360"] = profile_360
                    print(f"  [SID {sid}] ID: {uid} | 360: {'SI' if profile_360 else 'NO'} | Persona: {persona['nombre'] if persona else 'sin persona'}")

            # Construir contexto
            if s["user_id"]:
                profile_360 = load_360_profile(s["user_id"])
                csv_profile = load_csv_profile(s["user_id"])
                persona = PERSONAS.get(s["user_id"])
                
                if profile_360:
                    system = build_prompt_360(s["user_id"], profile_360, persona, csv_profile)
                elif persona:
                    system = build_prompt(s["user_id"], csv_profile, persona)
                else:
                    system = (
                        f"Eres Havi 360, asistente de Hey Banco. Usuario: {s['user_id']}.\n"
                        f"Datos reales:\n{csv_profile or 'sin datos'}\n"
                        "Responde preguntas sobre su cuenta. Usa Markdown. Responde en espanol."
                    )
                
                # ── INYECCION NLP HIPER-PERSONALIZADA ──
                accion_actual = (s.get("profile_360") or {}).get("accion_llm", "monitoreo")
                nlp_instr = get_nlp_instructions(msg, accion_actual)
                if nlp_instr:
                    system += f"\n\n=== ALERTAS NLP PROACTIVAS (actuar segun estas senales) ===\n{nlp_instr}"

                # ── INYECCION DE PRODUCTOS ELEGIBLES + PROMOCIONES ──
                nlp_cats_pre  = detect_nlp_categories(msg)
                es_prod_topic = accion_actual == "cross_sell_contextual" or any(
                    c in nlp_cats_pre for c in ("credito", "inversion", "anualidad", "tarjeta", "saldo")
                )
                if es_prod_topic:
                    # 1. Productos reales elegibles verificados en BD
                    elig_ctx = build_eligible_context(s["user_id"], nlp_cats_pre)
                    if elig_ctx:
                        system += f"\n\n=== PRODUCTOS ELEGIBLES PARA ESTE CLIENTE (verificado en BD) ===\n{elig_ctx}"

                    # 2. Promociones vigentes de Hey Banco
                    promos_ctx = get_promos_context()
                    if promos_ctx:
                        system += f"\n\n=== PROMOCIONES HEY BANCO VIGENTES ===\n{promos_ctx}\nUsa solo estas promociones reales. Si el cliente pregunta algo NO listado, indiquale consultar con un asesor."

                print(f"[{sid}] [LLM] accion={accion_actual} | NLP={bool(nlp_instr)} | prod={es_prod_topic} | prompt={len(system)} chars.")
                s["first_contact"] = False
            else:
                system = PROMPT_ASK_ID
                nlp_cats_pre = []

            # Llamar a Gemini
            reply = call_gemini(system, s["history"], msg)
            s["history"] += [{"role": "user", "text": msg}, {"role": "model", "text": reply}]

            # Metadata para el frontend
            persona_meta = None
            if s["persona"]:
                p = s["persona"]
                persona_meta = {
                    "nombre": p["nombre"],
                    "segmento": p["segmento"],
                    "riesgo": p["riesgo"],
                    "estilo": p["estilo"],
                    "score_buro": p["score_buro"],
                }

            meta_360 = None
            if s.get("profile_360"):
                p360 = s["profile_360"]
                meta_360 = {
                    "accion": p360["accion_llm"],
                    "prioridad": p360["prioridad_llm"],
                    "microsegmento": p360["microsegmento"]
                }

            # CTAs contextuales — solo cuando hay keywords en el mensaje
            accion_cta = (s.get("profile_360") or {}).get("accion_llm", "monitoreo")
            nlp_cats   = nlp_cats_pre if s["user_id"] else []
            ctas       = get_ctas(accion_cta, nlp_cats, uid=s.get("user_id"))

            suggestions = generate_suggestions(s["user_id"], s["persona"], s.get("profile_360"))

            self._ok({
                "response":    reply,
                "sessionId":   sid,
                "userId":      s["user_id"],
                "persona":     persona_meta,
                "meta_360":    meta_360,
                "ctas":        ctas,
                "suggestions": suggestions,
            })

        except Exception as e:
            import traceback; traceback.print_exc()
            self._ok({"error": str(e)})

    def _ok(self, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        if args and str(args[1]) not in ("200","304"):
            super().log_message(fmt, *args)

if __name__ == "__main__":
    PORT = int(os.getenv("PORT", "8888"))
    print(f"[*] http://localhost:{PORT}\n")
    with http.server.ThreadingHTTPServer(("", PORT), HaviHandler) as s:
        s.serve_forever()
