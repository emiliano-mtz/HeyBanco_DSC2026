import pandas as pd
import sys
from pathlib import Path
from sqlalchemy import create_engine

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.env import database_url, load_env

load_env(PROJECT_ROOT / ".env")
engine = create_engine(database_url(required=True))
df = pd.read_csv(PROJECT_ROOT / "handoff_pipeline_360" / "pipeline_artifacts" / "radar_cliente_360_priorizado.csv")

# Top retencion_prioritaria con señales mas fuertes
ret = df[df["accion_llm"] == "retencion_prioritaria"].copy()
ret = ret.sort_values("score_prioridad_final", ascending=False)

# Excluir los 3 ya usados
excluir = {"USR-00247", "USR-08831", "USR-13907"}
ret = ret[~ret["user_id"].isin(excluir)]

# Top 10 con más señales de churn
cols = ["user_id","score_prioridad_final","menciones_cancelar","score_friccion_textual",
        "score_friccion_no_supervisada","satisfaccion_1_10","ingreso_mensual_mxn",
        "score_buro","monto_total","microsegmento_accionable"]
print("TOP 10 CHURN CANDIDATOS:")
print(ret[cols].head(10).to_string(index=False))

print("\n--- PERFIL DETALLADO TOP 5 ---")
for uid in ret["user_id"].head(5).tolist():
    # DB
    df_c = pd.read_sql("SELECT edad, ingreso_mensual_mxn, score_buro, es_hey_pro, satisfaccion_1_10, preferencia_canal FROM clientes WHERE user_id='" + uid + "'", con=engine)
    df_p = pd.read_sql("SELECT tipo_producto, estatus, saldo_actual, utilizacion_pct FROM productos WHERE user_id='" + uid + "' AND estatus='activo'", con=engine)
    df_t = pd.read_sql("SELECT tipo_operacion, categoria_mcc, monto FROM transacciones WHERE user_id='" + uid + "' AND tipo_operacion='compra'", con=engine)
    df_fail = pd.read_sql("SELECT COUNT(*) as cnt FROM transacciones WHERE user_id='" + uid + "' AND estatus IN ('fallida','no_procesada')", con=engine)

    r360 = ret[ret["user_id"] == uid].iloc[0]

    top_cats = ""
    if not df_t.empty:
        cats = df_t.groupby("categoria_mcc")["monto"].sum().sort_values(ascending=False).head(4)
        top_cats = " | ".join([f"{k}:{v:,.0f}" for k,v in cats.items()])

    prods = []
    for _, p in df_p.iterrows():
        info = p["tipo_producto"]
        u = float(p["utilizacion_pct"] or 0)
        if u > 0: info += f"({u*100:.0f}%)"
        prods.append(info)

    print(f"\n{'='*60}")
    print(f"  {uid}")
    if not df_c.empty:
        rc = df_c.iloc[0]
        print(f"  Edad:{rc.edad} Ingreso:${rc.ingreso_mensual_mxn:,.0f} Score:{rc.score_buro} Pro:{rc.es_hey_pro} Sat:{rc.satisfaccion_1_10} Canal:{rc.preferencia_canal}")
    print(f"  Productos: {prods}")
    print(f"  Top gastos: {top_cats}")
    print(f"  Fallidas: {int(df_fail['cnt'].iloc[0])}")
    print(f"  menciones_cancelar:{r360.menciones_cancelar} score_friccion:{r360.score_friccion_textual} nlp:{r360.score_friccion_no_supervisada:.2f}")
    print(f"  monto_total:${r360.monto_total:,.0f} microseg:{r360.microsegmento_accionable}")
