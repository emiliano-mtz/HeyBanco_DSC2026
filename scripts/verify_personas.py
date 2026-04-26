import json, os, sys, urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.env import load_env

load_env(PROJECT_ROOT / ".env")
BASE_URL = f"http://localhost:{os.getenv('PORT', '8888')}"

personas = {
    "USR-00247": "Diego",
    "USR-08831": "Valeria",
    "USR-13907": "Martin",
    "USR-03713": "Roberto",
    "USR-07553": "Alejandro",
}

for uid, nombre in personas.items():
    try:
        r = urllib.request.urlopen(f"{BASE_URL}/profile?uid={uid}", timeout=10)
        d = json.loads(r.read())
        m = d.get("meta_360") or {}
        err = d.get("error", "OK")
        accion = m.get("accion", "—")
        prioridad = m.get("prioridad", "—")
        micro = m.get("microsegmento", "—")[:40]
        print(f"[{uid}] {nombre}: accion={accion} | prioridad={prioridad} | {micro} | {err}")
    except Exception as e:
        print(f"[{uid}] {nombre}: ERROR — {e}")
