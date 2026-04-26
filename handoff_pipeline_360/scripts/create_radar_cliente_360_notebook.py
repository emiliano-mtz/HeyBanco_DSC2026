import json
from pathlib import Path


BASE_DIR = Path("/home/rmontanez97/HeyBanco/datathon_2026")
NOTEBOOK_PATH = BASE_DIR / "04_radar_cliente_360_llm_accionable.ipynb"


def md(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": source.strip("\n").splitlines(keepends=True),
    }


def code(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.strip("\n").splitlines(keepends=True),
    }


cells = [
    md(
        r"""
# 04 · Radar Cliente 360: LLM accionable sobre clusters, tópicos y reglas

## Qué estamos construyendo

Los notebooks anteriores descubrieron segmentos, microsegmentos, tópicos conversacionales y oportunidades.  
Este notebook convierte esos descubrimientos en una **capa de acción** para un LLM.

La idea no es que el LLM “invente” qué hacer. La idea es que el LLM:

- conozca el contexto del usuario,
- lea su segmento financiero,
- lea su microsegmento accionable,
- lea su tópico NLP principal,
- lea métricas de valor y fricción,
- respete una política de decisión,
- produzca una recomendación clara, segura y auditable.

## Visión de producto

Nombre conceptual: **Radar Cliente 360**

Un motor interno para Hey Banco que prioriza usuarios y genera acciones explicables para:

- retención proactiva,
- reducción de fricción operativa,
- soporte asistido,
- cross-sell contextual,
- monitoreo sin acción inmediata.

## Principio rector

El LLM no reemplaza la segmentación.  
El LLM **opera sobre la segmentación**.
"""
    ),
    code(
        r"""
from __future__ import annotations

from pathlib import Path
import json
import re
import textwrap
import warnings

import numpy as np
import pandas as pd

from IPython.display import display, Markdown

warnings.filterwarnings("ignore")
pd.set_option("display.max_columns", 180)
pd.set_option("display.max_colwidth", 220)
pd.set_option("display.max_rows", 200)

BASE_DIR = Path("/home/rmontanez97/HeyBanco/datathon_2026")
OUTPUT_DIR = BASE_DIR / "outputs"
DEEP_DIR = OUTPUT_DIR / "exploracion_profunda"
RADAR_DIR = OUTPUT_DIR / "radar_cliente_360"
RADAR_DIR.mkdir(parents=True, exist_ok=True)

print(f"Radar output dir: {RADAR_DIR}")
"""
    ),
    md(
        r"""
## 1. Cargar insumos del 02 y 03

Este notebook depende de los outputs generados por:

- notebook 02: segmentación accionable,
- notebook 03: exploración profunda de perfiles, tópicos y oportunidades.

Si alguno falta, hay que ejecutar primero esos notebooks.
"""
    ),
    code(
        r"""
def read_required_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"No existe {path}. Ejecuta los notebooks previos.")
    df = pd.read_csv(path)
    print(f"[OK] {path.name}: {df.shape}")
    return df


def read_optional_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        print(f"[WARN] No existe {path.name}")
        return pd.DataFrame()
    df = pd.read_csv(path)
    print(f"[OK] {path.name}: {df.shape}")
    return df


df_users = read_required_csv(OUTPUT_DIR / "dataset_maestro_segmentado.csv")
persona_cards = read_optional_csv(DEEP_DIR / "persona_cards_segmentos.csv")
opportunities = read_optional_csv(DEEP_DIR / "ranking_oportunidades_negocio.csv")
archetypes = read_optional_csv(DEEP_DIR / "usuarios_arquetipo_storytelling.csv")
topic_value = read_optional_csv(DEEP_DIR / "valor_y_friccion_por_topico.csv")

print(f"\nUsuarios disponibles para radar: {len(df_users):,}")
display(df_users.head())
"""
    ),
    md(
        r"""
## 2. Refinar tópicos para que el LLM entienda mejor

Los tópicos no supervisados son útiles, pero sus nombres automáticos pueden mezclar conceptos.  
Aquí creamos una tabla de traducción de tópicos a lenguaje de negocio.

Esta tabla es clave: es la capa humana que convierte NLP exploratorio en contexto entendible para el LLM.
"""
    ),
    code(
        r"""
TOPIC_RENAME = {
    "Tarjeta": "Gestión y problemas de tarjeta",
    "Cancelación / retención": "Cuenta, estado de cuenta y posible baja",
    "Transferencias": "Token y seguridad para transferencias",
    "Pagos y cargos": "Pagos, cargos y cargos no reconocidos",
    "Tema emergente": "Solicitud de asesor humano u otro tema emergente",
    "Sin tema": "Sin tema conversacional claro",
}

TOPIC_BUSINESS_MEANING = {
    "Gestión y problemas de tarjeta": "El usuario habla de activación, bloqueo, funcionamiento, vencimiento o uso de tarjeta.",
    "Cuenta, estado de cuenta y posible baja": "El usuario habla de cuenta, migración, estado de cuenta o señales que podrían relacionarse con baja/retención.",
    "Token y seguridad para transferencias": "El usuario necesita resolver token, acceso seguro o pasos para transferir.",
    "Pagos, cargos y cargos no reconocidos": "El usuario habla de cobros, pagos, cargos no reconocidos o potencial disputa.",
    "Solicitud de asesor humano u otro tema emergente": "El usuario busca hablar con asesor o trae un tema no clasificado de forma estable.",
    "Sin tema conversacional claro": "No hay suficiente señal textual para inferir tópico.",
}

topic_mapping = pd.DataFrame(
    [
        {
            "topico_original": original,
            "topico_refinado": refined,
            "significado_negocio": TOPIC_BUSINESS_MEANING[refined],
        }
        for original, refined in TOPIC_RENAME.items()
    ]
)
display(topic_mapping)

df_users["topico_refinado"] = (
    df_users.get("topico_principal_nlp", "Sin tema")
    .fillna("Sin tema")
    .map(TOPIC_RENAME)
    .fillna(df_users.get("topico_principal_nlp", "Sin tema").fillna("Sin tema"))
)
df_users["significado_topico"] = df_users["topico_refinado"].map(TOPIC_BUSINESS_MEANING).fillna("Tema pendiente de validar.")
"""
    ),
    md(
        r"""
## 3. Política de decisión para el LLM

El LLM debe actuar dentro de una política.  
Esta política define la jerarquía de decisiones y evita recomendaciones inconsistentes.

### Jerarquía recomendada

1. Alto valor + fricción conversacional o tópico sensible → **retención prioritaria**.
2. Fricción operativa alta, errores, bloqueos o no procesadas → **remediación operativa**.
3. Voz intensiva o solicitud de asesor → **soporte asistido**.
4. Buen score + interés de producto + pocos productos → **cross-sell contextual**.
5. Sin señales fuertes → **monitoreo**.
"""
    ),
    code(
        r"""
def q(series: pd.Series, quantile: float, default: float) -> float:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if clean.empty:
        return default
    return float(clean.quantile(quantile))


THRESHOLDS = {
    "monto_alto": q(df_users.get("monto_total", pd.Series(dtype=float)), 0.70, 500000),
    "satisfaccion_baja": q(df_users.get("satisfaccion_1_10", pd.Series(dtype=float)), 0.25, 7),
    "tasa_no_procesadas_alta": q(df_users.get("tasa_no_procesadas", pd.Series(dtype=float)), 0.75, 0.05),
    "interacciones_altas": q(df_users.get("total_interacciones", pd.Series(dtype=float)), 0.75, 4),
    "friccion_textual_alta": q(df_users.get("score_friccion_textual", pd.Series(dtype=float)), 0.75, 2),
    "friccion_nlp_alta": q(df_users.get("score_friccion_no_supervisada", pd.Series(dtype=float)), 0.75, 0.5),
    "score_buro_bueno": q(df_users.get("score_buro", pd.Series(dtype=float)), 0.60, 650),
    "ingreso_medio_alto": q(df_users.get("ingreso_mensual_mxn", pd.Series(dtype=float)), 0.60, 30000),
    "pocos_productos": q(df_users.get("productos_activos", pd.Series(dtype=float)), 0.40, 2),
}

display(pd.DataFrame([THRESHOLDS]).T.rename(columns={0: "umbral"}))


ACTION_POLICY = pd.DataFrame(
    [
        {
            "accion_llm": "retencion_prioritaria",
            "descripcion": "Cliente valioso con señales tempranas de desgaste, cancelación, baja satisfacción o fricción conversacional.",
            "canal_sugerido": "Asesor premium / contacto proactivo",
            "objetivo": "Proteger valor y prevenir deterioro de relación.",
            "kpi": "Churn, satisfacción, contactos repetidos, monto retenido.",
        },
        {
            "accion_llm": "remediacion_operativa",
            "descripcion": "Usuario con fallas, reintentos, operaciones no procesadas, errores, bloqueo o cargo no reconocido.",
            "canal_sugerido": "Mensaje contextual en app + soporte asistido si persiste",
            "objetivo": "Resolver causa raíz y reducir fricción.",
            "kpi": "No procesadas, tickets, reintentos, operación completada.",
        },
        {
            "accion_llm": "soporte_asistido",
            "descripcion": "Usuario con uso intensivo de voz, solicitud de asesor o señales de que el autoservicio no basta.",
            "canal_sugerido": "Voz, callback o escalamiento inteligente",
            "objetivo": "Resolver rápido y reducir esfuerzo del cliente.",
            "kpi": "Tiempo de resolución, escalaciones, contactos repetidos.",
        },
        {
            "accion_llm": "cross_sell_contextual",
            "descripcion": "Usuario con capacidad financiera, pocos productos y señales de interés en tarjeta, crédito, inversión o pagos.",
            "canal_sugerido": "App / campaña personalizada / asesor digital",
            "objetivo": "Aumentar productos por cliente sin forzar venta ante fricción.",
            "kpi": "Conversión, productos por cliente, ingreso por usuario.",
        },
        {
            "accion_llm": "monitoreo",
            "descripcion": "Usuario sin señal suficientemente fuerte para intervención inmediata.",
            "canal_sugerido": "Sin contacto proactivo o comunicación educativa ligera",
            "objetivo": "Evitar sobrecontacto y seguir acumulando señales.",
            "kpi": "Engagement, satisfacción, evolución de señales.",
        },
    ]
)
display(ACTION_POLICY)
"""
    ),
    md(
        r"""
## 4. Motor determinístico de decisión

Antes de conectar un LLM, necesitamos una decisión base reproducible.  
El LLM puede redactar, explicar, resumir y adaptar tono, pero la acción base debe venir de reglas auditables.
"""
    ),
    code(
        r"""
SENSITIVE_TOPICS = {
    "Cuenta, estado de cuenta y posible baja",
    "Pagos, cargos y cargos no reconocidos",
}
PRODUCT_TOPICS = {
    "Gestión y problemas de tarjeta",
    "Pagos, cargos y cargos no reconocidos",
    "Token y seguridad para transferencias",
}


def has_col(row: pd.Series, col: str) -> bool:
    return col in row.index and pd.notna(row[col])


def decide_action(row: pd.Series) -> dict:
    monto_alto = row.get("monto_total", 0) >= THRESHOLDS["monto_alto"]
    alto_valor = row.get("segmento_financiero", "") == "Alto valor" or monto_alto
    satisfaccion_baja = row.get("satisfaccion_1_10", 10) <= THRESHOLDS["satisfaccion_baja"]
    friccion_textual = row.get("score_friccion_textual", 0) >= THRESHOLDS["friccion_textual_alta"]
    friccion_nlp = row.get("score_friccion_no_supervisada", 0) >= THRESHOLDS["friccion_nlp_alta"]
    no_proc_alta = row.get("tasa_no_procesadas", 0) >= THRESHOLDS["tasa_no_procesadas_alta"]
    voz = row.get("segmento_conversacional", "") == "Voz intensiva" or row.get("porcentaje_voz", 0) >= 0.30
    asesor = row.get("topico_refinado", "") == "Solicitud de asesor humano u otro tema emergente"
    producto_interes = row.get("topico_refinado", "") in PRODUCT_TOPICS
    buen_score = row.get("score_buro", 0) >= THRESHOLDS["score_buro_bueno"]
    ingreso_ok = row.get("ingreso_mensual_mxn", 0) >= THRESHOLDS["ingreso_medio_alto"]
    pocos_productos = row.get("productos_activos", 99) <= THRESHOLDS["pocos_productos"]
    menciona_cancelar = row.get("menciones_cancelar", 0) > 0
    menciona_error = row.get("menciones_error", 0) > 0
    menciona_bloqueo = row.get("menciones_bloqueo", 0) > 0
    menciona_fraude = row.get("menciones_fraude", 0) > 0

    reasons = []

    if alto_valor and (satisfaccion_baja or friccion_textual or friccion_nlp or menciona_cancelar or row.get("topico_refinado") in SENSITIVE_TOPICS):
        reasons.append("cliente de alto valor con señal de fricción, tema sensible o posible deterioro de relación")
        return {
            "accion_llm": "retencion_prioritaria",
            "prioridad_llm": "alta",
            "razon_politica": "; ".join(reasons),
        }

    if no_proc_alta or menciona_error or menciona_bloqueo or menciona_fraude or row.get("topico_refinado") == "Pagos, cargos y cargos no reconocidos":
        reasons.append("señales operativas: no procesadas, error, bloqueo, fraude o cargo no reconocido")
        return {
            "accion_llm": "remediacion_operativa",
            "prioridad_llm": "alta",
            "razon_politica": "; ".join(reasons),
        }

    if voz or asesor:
        reasons.append("uso intensivo de voz o solicitud de asesor humano")
        return {
            "accion_llm": "soporte_asistido",
            "prioridad_llm": "media",
            "razon_politica": "; ".join(reasons),
        }

    if buen_score and ingreso_ok and pocos_productos and producto_interes and not no_proc_alta:
        reasons.append("capacidad financiera e interés contextual en producto con baja fricción operativa")
        return {
            "accion_llm": "cross_sell_contextual",
            "prioridad_llm": "media",
            "razon_politica": "; ".join(reasons),
        }

    return {
        "accion_llm": "monitoreo",
        "prioridad_llm": "baja",
        "razon_politica": "no hay señal suficiente para intervención proactiva",
    }


policy_decisions = df_users.apply(decide_action, axis=1, result_type="expand")
df_radar = pd.concat([df_users.copy(), policy_decisions], axis=1)
df_radar = df_radar.merge(ACTION_POLICY, on="accion_llm", how="left")

display(df_radar["accion_llm"].value_counts().to_frame("usuarios"))
display(df_radar[["user_id", "accion_llm", "prioridad_llm", "razon_politica", "segmento_financiero", "microsegmento_accionable", "topico_refinado"]].head(20))
"""
    ),
    md(
        r"""
## 5. Score de prioridad para ordenar colas

La acción define qué hacer.  
El score define **a quién atender primero**.

El score combina:

- valor financiero,
- fricción operativa,
- fricción conversacional,
- intensidad de contacto,
- baja satisfacción.
"""
    ),
    code(
        r"""
def normalize(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce").fillna(0)
    lo, hi = s.min(), s.max()
    if hi == lo:
        return pd.Series(0, index=s.index)
    return (s - lo) / (hi - lo)


df_radar["score_valor_norm"] = normalize(df_radar.get("monto_total", 0))
df_radar["score_no_proc_norm"] = normalize(df_radar.get("tasa_no_procesadas", 0))
df_radar["score_chat_norm"] = normalize(df_radar.get("total_interacciones", 0))
df_radar["score_friccion_textual_norm"] = normalize(df_radar.get("score_friccion_textual", 0))
df_radar["score_friccion_nlp_norm"] = normalize(df_radar.get("score_friccion_no_supervisada", 0))
df_radar["score_satisfaccion_riesgo_norm"] = 1 - normalize(df_radar.get("satisfaccion_1_10", 10))

df_radar["score_prioridad_360"] = (
    0.25 * df_radar["score_valor_norm"]
    + 0.20 * df_radar["score_no_proc_norm"]
    + 0.20 * df_radar["score_friccion_textual_norm"]
    + 0.15 * df_radar["score_friccion_nlp_norm"]
    + 0.10 * df_radar["score_chat_norm"]
    + 0.10 * df_radar["score_satisfaccion_riesgo_norm"]
)

priority_multiplier = {
    "alta": 1.00,
    "media": 0.75,
    "baja": 0.45,
}
df_radar["score_prioridad_final"] = df_radar["score_prioridad_360"] * df_radar["prioridad_llm"].map(priority_multiplier).fillna(0.5)

queue_preview = (
    df_radar.sort_values(["prioridad_llm", "score_prioridad_final"], ascending=[True, False])
    [["user_id", "accion_llm", "prioridad_llm", "score_prioridad_final", "monto_total", "satisfaccion_1_10", "tasa_no_procesadas", "total_interacciones", "topico_refinado", "microsegmento_accionable"]]
    .head(30)
)
display(queue_preview)
"""
    ),
    md(
        r"""
## 6. Context pack para el LLM

El LLM debe recibir contexto compacto, estructurado y sin ruido.  
Este contexto es el contrato entre el motor analítico y el LLM.

El LLM debe devolver una respuesta en JSON, no texto libre.
"""
    ),
    code(
        r"""
def money(value) -> str:
    return f"${float(value):,.0f}" if pd.notna(value) else "N/D"


def pct_fmt(value) -> str:
    return f"{100 * float(value):.1f}%" if pd.notna(value) else "N/D"


def context_pack(row: pd.Series) -> dict:
    return {
        "user_id": row.get("user_id"),
        "segmentos": {
            "financiero": row.get("segmento_financiero"),
            "conversacional": row.get("segmento_conversacional"),
            "microsegmento": row.get("microsegmento_accionable"),
            "topico_nlp": row.get("topico_refinado"),
            "significado_topico": row.get("significado_topico"),
        },
        "metricas": {
            "monto_total": money(row.get("monto_total", 0)),
            "ingreso_mensual": money(row.get("ingreso_mensual_mxn", 0)),
            "score_buro": int(row.get("score_buro", 0)) if pd.notna(row.get("score_buro", np.nan)) else None,
            "satisfaccion_1_10": float(row.get("satisfaccion_1_10", 0)) if pd.notna(row.get("satisfaccion_1_10", np.nan)) else None,
            "tasa_no_procesadas": pct_fmt(row.get("tasa_no_procesadas", 0)),
            "interacciones": int(row.get("total_interacciones", 0)),
            "productos_activos": float(row.get("productos_activos", 0)),
            "friccion_textual": float(row.get("score_friccion_textual", 0)),
            "friccion_nlp": float(row.get("score_friccion_no_supervisada", 0)),
        },
        "decision_base": {
            "accion_llm": row.get("accion_llm"),
            "prioridad": row.get("prioridad_llm"),
            "razon_politica": row.get("razon_politica"),
            "canal_sugerido": row.get("canal_sugerido"),
            "objetivo": row.get("objetivo"),
            "kpi": row.get("kpi"),
            "score_prioridad": round(float(row.get("score_prioridad_final", 0)), 4),
        },
        "restricciones": [
            "No inventar productos, tasas, beneficios o aprobaciones.",
            "No prometer aprobación de crédito.",
            "No afirmar fraude; usar lenguaje de revisión o posible cargo no reconocido.",
            "No contactar si la acción base es monitoreo, salvo comunicación educativa ligera.",
            "Explicar la recomendación con señales observadas, no con suposiciones sensibles.",
        ],
    }


example_contexts = [
    context_pack(row)
    for _, row in df_radar.sort_values("score_prioridad_final", ascending=False).head(5).iterrows()
]

print(json.dumps(example_contexts[0], ensure_ascii=False, indent=2))
"""
    ),
    md(
        r"""
## 7. Prompt base para el LLM

Este prompt convierte el contexto estructurado en una acción auditable.

Importante: el LLM debe obedecer la acción base. Si quiere cambiarla, debe justificarlo con una señal fuerte y marcarlo como `requiere_revision_humana = true`.
"""
    ),
    code(
        r"""
SYSTEM_PROMPT = '''
Eres un asistente interno de estrategia y experiencia del cliente para Hey Banco.
Tu trabajo es convertir señales analíticas en una recomendación accionable, clara y segura.
No inventes datos. No prometas aprobaciones, beneficios no confirmados ni resultados.
Debes responder únicamente en JSON válido.
'''

DEVELOPER_PROMPT = '''
Recibirás un context_pack de un usuario.
Respeta la decision_base salvo que haya una contradicción clara.
Si cambias la acción, marca requiere_revision_humana=true y explica por qué.

El JSON de salida debe tener:
{
  "user_id": "...",
  "accion_final": "...",
  "prioridad": "alta|media|baja",
  "canal": "...",
  "mensaje_interno": "...",
  "razon_explicable": ["...", "..."],
  "siguiente_mejor_accion": "...",
  "kpi_objetivo": "...",
  "requiere_revision_humana": true|false,
  "riesgos_o_cuidados": ["...", "..."]
}
'''


def build_llm_prompt(pack: dict) -> str:
    return (
        "SYSTEM:\n"
        + SYSTEM_PROMPT.strip()
        + "\n\nDEVELOPER:\n"
        + DEVELOPER_PROMPT.strip()
        + "\n\nUSER_CONTEXT:\n"
        + json.dumps(pack, ensure_ascii=False, indent=2)
    )


prompt_examples = [build_llm_prompt(pack) for pack in example_contexts]
print(prompt_examples[0][:3000])
"""
    ),
    md(
        r"""
## 8. Simulación local de respuesta del LLM

Esta simulación no reemplaza a un LLM real.  
Sirve para probar el contrato de salida, revisar calidad de contexto y generar ejemplos para presentación.
"""
    ),
    code(
        r"""
ACTION_TEXT = {
    "retencion_prioritaria": {
        "next": "Asignar a retención prioritaria para revisión de causa raíz y contacto personalizado.",
        "care": "Cuidar tono: el usuario puede no haber expresado enojo explícito; hablar de apoyo, no de alarma.",
    },
    "remediacion_operativa": {
        "next": "Abrir revisión operativa, detectar falla probable y enviar guía contextual en app.",
        "care": "No afirmar que hubo fraude o error del banco sin validación.",
    },
    "soporte_asistido": {
        "next": "Ofrecer ruta asistida por voz, callback o escalamiento inteligente según disponibilidad.",
        "care": "Evitar sobreautomatizar si el usuario ya pidió asesor.",
    },
    "cross_sell_contextual": {
        "next": "Mostrar recomendación educativa y oferta contextual alineada al tópico de interés.",
        "care": "No prometer aprobación ni condiciones comerciales no confirmadas.",
    },
    "monitoreo": {
        "next": "Mantener monitoreo y no activar contacto proactivo de alta intensidad.",
        "care": "Evitar sobrecontacto.",
    },
}


def simulated_llm_response(pack: dict) -> dict:
    decision = pack["decision_base"]
    action = decision["accion_llm"]
    action_text = ACTION_TEXT.get(action, ACTION_TEXT["monitoreo"])
    reasons = [
        f"Pertenece al microsegmento {pack['segmentos']['microsegmento']}.",
        f"El tópico principal es {pack['segmentos']['topico_nlp']}: {pack['segmentos']['significado_topico']}",
        f"La política base recomienda {action} por: {decision['razon_politica']}.",
    ]
    if pack["metricas"]["friccion_textual"] or pack["metricas"]["friccion_nlp"]:
        reasons.append(
            f"Presenta fricción conversacional: textual={pack['metricas']['friccion_textual']}, NLP={pack['metricas']['friccion_nlp']}."
        )

    return {
        "user_id": pack["user_id"],
        "accion_final": action,
        "prioridad": decision["prioridad"],
        "canal": decision["canal_sugerido"],
        "mensaje_interno": f"Usuario priorizado por Radar Cliente 360 con acción {action}.",
        "razon_explicable": reasons,
        "siguiente_mejor_accion": action_text["next"],
        "kpi_objetivo": decision["kpi"],
        "requiere_revision_humana": action in {"retencion_prioritaria", "remediacion_operativa"},
        "riesgos_o_cuidados": [
            action_text["care"],
            "Usar esta recomendación como apoyo interno, no como comunicación literal al cliente.",
        ],
    }


simulated_actions = [simulated_llm_response(pack) for pack in example_contexts]
print(json.dumps(simulated_actions[0], ensure_ascii=False, indent=2))
"""
    ),
    md(
        r"""
## 9. Generar colas accionables

Las colas son la salida operativa:

- una cola para retención,
- una cola para fricción operativa,
- una cola para soporte asistido,
- una cola para cross-sell,
- una cola de monitoreo.
"""
    ),
    code(
        r"""
radar_cols = [
    "user_id", "accion_llm", "prioridad_llm", "score_prioridad_final",
    "segmento_financiero", "segmento_conversacional", "microsegmento_accionable",
    "topico_refinado", "monto_total", "ingreso_mensual_mxn", "score_buro",
    "satisfaccion_1_10", "tasa_no_procesadas", "total_interacciones",
    "score_friccion_textual", "score_friccion_no_supervisada",
    "canal_sugerido", "objetivo", "kpi", "razon_politica",
]
radar_cols = [c for c in radar_cols if c in df_radar.columns]

queues = {}
for action in ACTION_POLICY["accion_llm"]:
    queue = (
        df_radar[df_radar["accion_llm"] == action]
        .sort_values("score_prioridad_final", ascending=False)
        [radar_cols]
        .copy()
    )
    queues[action] = queue
    display(Markdown(f"### Cola: {action} ({len(queue):,} usuarios)"))
    display(queue.head(10))
"""
    ),
    md(
        r"""
## 10. Experimentos sugeridos

Cada acción debe conectarse con un experimento medible.  
El objetivo del datathon no debería ser “recomendar”; debería ser demostrar cómo la recomendación movería una métrica.
"""
    ),
    code(
        r"""
EXPERIMENTS = pd.DataFrame(
    [
        {
            "accion_llm": "retencion_prioritaria",
            "experimento": "Contactar top usuarios alto valor con fricción conversacional y ofrecer revisión personalizada.",
            "grupo_control": "Usuarios similares sin contacto proactivo.",
            "kpi_primario": "Retención / churn proxy",
            "kpi_secundario": "Satisfacción, contactos repetidos, monto retenido.",
            "horizonte": "30-60 días",
        },
        {
            "accion_llm": "remediacion_operativa",
            "experimento": "Enviar guía contextual y abrir revisión operativa para usuarios con no procesadas o tópicos de cargo/error.",
            "grupo_control": "Usuarios con fricción similar sin intervención contextual.",
            "kpi_primario": "Reducción de no procesadas",
            "kpi_secundario": "Tickets, reintentos, operación completada.",
            "horizonte": "7-30 días",
        },
        {
            "accion_llm": "soporte_asistido",
            "experimento": "Ofrecer callback o escalamiento inteligente para usuarios voz/asesor.",
            "grupo_control": "Usuarios que siguen flujo normal de autoservicio.",
            "kpi_primario": "Resolución en primer contacto",
            "kpi_secundario": "Tiempo de resolución, satisfacción post-atención.",
            "horizonte": "7-30 días",
        },
        {
            "accion_llm": "cross_sell_contextual",
            "experimento": "Mostrar oferta/educación contextual de tarjeta, crédito, inversión o pagos a usuarios elegibles.",
            "grupo_control": "Usuarios elegibles sin oferta personalizada.",
            "kpi_primario": "Conversión a producto",
            "kpi_secundario": "Productos por cliente, ingreso por usuario.",
            "horizonte": "30-90 días",
        },
    ]
)
display(EXPERIMENTS)
"""
    ),
    md(
        r"""
## 11. Exportar artefactos para conectar con un LLM

Se exportan:

- dataset priorizado,
- colas por acción,
- context packs JSONL,
- ejemplos de prompt,
- respuestas simuladas,
- política de decisión,
- experimentos.
"""
    ),
    code(
        r"""
df_radar.sort_values("score_prioridad_final", ascending=False).to_csv(
    RADAR_DIR / "radar_cliente_360_priorizado.csv",
    index=False,
)

ACTION_POLICY.to_csv(RADAR_DIR / "politica_acciones_llm.csv", index=False)
topic_mapping.to_csv(RADAR_DIR / "mapeo_topicos_refinados.csv", index=False)
EXPERIMENTS.to_csv(RADAR_DIR / "experimentos_recomendados.csv", index=False)

for action, queue in queues.items():
    queue.to_csv(RADAR_DIR / f"cola_{action}.csv", index=False)

top_for_llm = df_radar.sort_values("score_prioridad_final", ascending=False).head(500)
context_jsonl = RADAR_DIR / "context_packs_llm_top500.jsonl"
with context_jsonl.open("w", encoding="utf-8") as f:
    for _, row in top_for_llm.iterrows():
        f.write(json.dumps(context_pack(row), ensure_ascii=False) + "\n")

prompt_md = RADAR_DIR / "prompt_examples_llm.md"
with prompt_md.open("w", encoding="utf-8") as f:
    for i, prompt in enumerate(prompt_examples, start=1):
        f.write(f"# Prompt example {i}\n\n```text\n{prompt}\n```\n\n")

simulated_jsonl = RADAR_DIR / "respuestas_simuladas_llm.jsonl"
with simulated_jsonl.open("w", encoding="utf-8") as f:
    for action in simulated_actions:
        f.write(json.dumps(action, ensure_ascii=False) + "\n")

for path in sorted(RADAR_DIR.glob("*")):
    print(f"Exportado: {path}")
"""
    ),
    md(
        r"""
## 12. Cierre ejecutivo

Este notebook convierte el análisis en una arquitectura de acción.

### Qué aporta

- Un radar priorizado de clientes.
- Una política auditable para decidir acciones.
- Context packs listos para un LLM.
- Prompts de ejemplo.
- Colas operativas por acción.
- Experimentos medibles.

### Qué debe hacer el LLM

El LLM no decide desde cero.  
El LLM recibe la decisión base, el contexto y las restricciones.  
Su rol es generar una recomendación clara, explicable, segura y accionable.

### Siguiente paso

Conectar estos `context_packs` a un LLM real y evaluar:

- consistencia de JSON,
- calidad de explicación,
- respeto a restricciones,
- utilidad para negocio,
- revisión humana en casos sensibles.
"""
    ),
]


notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "codemirror_mode": {"name": "ipython", "version": 3},
            "file_extension": ".py",
            "mimetype": "text/x-python",
            "name": "python",
            "nbconvert_exporter": "python",
            "pygments_lexer": "ipython3",
            "version": "3.12",
        },
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

NOTEBOOK_PATH.write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8")
print(NOTEBOOK_PATH)
