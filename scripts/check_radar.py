import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(PROJECT_ROOT / "handoff_pipeline_360" / "pipeline_artifacts" / "radar_cliente_360_priorizado.csv")
df.set_index("user_id", inplace=True)

uids = ['USR-03713', 'USR-03146', 'USR-02196', 'USR-14307', 'USR-00247']

cols = ['accion_llm','prioridad_llm','microsegmento_accionable','topico_principal_moda',
        'score_prioridad_final','menciones_cancelar','menciones_pago','menciones_tarjeta',
        'menciones_credito','menciones_transferencia']

for uid in uids:
    if uid in df.index:
        r = df.loc[uid]
        if isinstance(r, pd.DataFrame):
            r = r.iloc[0]
        print(f"\n{uid}")
        for c in cols:
            print(f"  {c}: {r.get(c,'N/A')}")
    else:
        print(f"\n{uid}: NO ESTÁ EN EL RADAR")
