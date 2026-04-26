import os
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
import time

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.env import database_url, load_env, resolve_path

load_env(PROJECT_ROOT / ".env")

# Datasets
DIR_TX = resolve_path(
    os.getenv("TRANSACTIONS_DATA_DIR"),
    PROJECT_ROOT / "data" / "raw" / "temp_transacciones" / "dataset_transacciones",
    PROJECT_ROOT,
)
CLI_CSV = os.path.join(DIR_TX, "hey_clientes.csv")
PROD_CSV = os.path.join(DIR_TX, "hey_productos.csv")
TX_CSV = os.path.join(DIR_TX, "hey_transacciones.csv")

def main():
    print("[*] Conectando a la base de datos configurada en .env...")
    engine = create_engine(database_url(required=True))
    
    try:
        # Prueba de conexion
        with engine.connect() as conn:
            print("[OK] Conexion exitosa a Cloud SQL!")
            
        print("\n[*] Migrando Clientes...")
        df_cli = pd.read_csv(CLI_CSV)
        # Reemplazar NaNs con Nones o manejar string nulos
        df_cli.to_sql("clientes", con=engine, if_exists="replace", index=False)
        print(f"    -> {len(df_cli)} registros insertados en 'clientes'.")
        
        print("\n[*] Migrando Productos...")
        df_prod = pd.read_csv(PROD_CSV)
        df_prod.to_sql("productos", con=engine, if_exists="replace", index=False)
        print(f"    -> {len(df_prod)} registros insertados en 'productos'.")
        
        print("\n[*] Migrando Transacciones (Esto puede tomar un minuto)...")
        df_tx = pd.read_csv(TX_CSV)
        df_tx.to_sql("transacciones", con=engine, if_exists="replace", index=False, chunksize=5000)
        print(f"    -> {len(df_tx)} registros insertados en 'transacciones'.")
        
        # Para mejorar el performance del backend en Cloud SQL, crear indices
        print("\n[*] Creando indices para busquedas rapidas...")
        with engine.connect() as conn:
            conn.execute(text("CREATE INDEX idx_user_clientes ON clientes (user_id);"))
            conn.execute(text("CREATE INDEX idx_user_productos ON productos (user_id);"))
            conn.execute(text("CREATE INDEX idx_user_txns ON transacciones (user_id);"))
            conn.execute(text("CREATE INDEX idx_fecha_txns ON transacciones (fecha_hora);"))
            conn.commit()
            
        print("\n[OK] MIGRACION A CLOUD SQL COMPLETADA CON EXITO!")

    except Exception as e:
        print("\n[ERROR] Falla al conectar o subir datos a Cloud SQL.")
        print("Detalle del error:", e)
        print("\nPor favor verifica:")
        print("1. Has creado la base de datos 'havi_db'")
        print("2. Has configurado DB_USER, DB_PASSWORD, DB_HOST y DB_NAME en .env")
        print("3. Has autorizado tu IP en Cloud SQL si aplica")

if __name__ == "__main__":
    main()
