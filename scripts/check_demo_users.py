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

uids = ['USR-03713', 'USR-03146', 'USR-02196', 'USR-14307', 'USR-00247']

for uid in uids:
    df = pd.read_sql(
        "SELECT edad, ingreso_mensual_mxn, score_buro, es_hey_pro, satisfaccion_1_10, preferencia_canal "
        "FROM clientes WHERE user_id='" + uid + "'", con=engine)
    if not df.empty:
        r = df.iloc[0]
        prods = pd.read_sql(
            "SELECT tipo_producto, estatus, saldo_actual, utilizacion_pct FROM productos "
            "WHERE user_id='" + uid + "' AND estatus='activo'", con=engine)
        txns = pd.read_sql(
            "SELECT tipo_operacion, categoria_mcc, monto FROM transacciones "
            "WHERE user_id='" + uid + "' AND tipo_operacion='compra'", con=engine)

        top_cats = ""
        if not txns.empty:
            cats = txns.groupby("categoria_mcc")["monto"].sum().sort_values(ascending=False).head(3)
            top_cats = " | ".join([f"{k}:{v:.0f}" for k,v in cats.items()])

        prod_list = []
        for _, p in prods.iterrows():
            info = p['tipo_producto']
            if p['utilizacion_pct'] and float(p['utilizacion_pct'] or 0) > 0:
                info += f"({float(p['utilizacion_pct'])*100:.0f}%)"
            prod_list.append(info)

        # Contar transacciones fallidas
        df_fail = pd.read_sql(
            "SELECT COUNT(*) as cnt FROM transacciones WHERE user_id='" + uid + "' AND estatus='fallida'",
            con=engine)
        fallidas = int(df_fail['cnt'].iloc[0])

        print(f"\n{'='*60}")
        print(f"{uid}")
        print(f"  Edad: {r.edad} | Ingreso: ${r.ingreso_mensual_mxn:,.0f}/mes | Score: {r.score_buro}")
        print(f"  Hey Pro: {r.es_hey_pro} | Satisfaccion: {r.satisfaccion_1_10}/10 | Canal: {r.preferencia_canal}")
        print(f"  Productos: {prod_list}")
        print(f"  Top gastos: {top_cats}")
        print(f"  Transacciones fallidas: {fallidas}")
