import os
from pathlib import Path
from urllib.parse import quote_plus


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_env(env_path=None):
    path = Path(env_path) if env_path else PROJECT_ROOT / ".env"
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip().lstrip("\ufeff")
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def resolve_path(value, default, root=PROJECT_ROOT):
    path = Path(value) if value else Path(default)
    return path if path.is_absolute() else Path(root) / path


def database_url(required=False):
    direct_url = os.getenv("DATABASE_URL")
    if direct_url:
        return direct_url

    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    host = os.getenv("DB_HOST")
    name = os.getenv("DB_NAME")
    port = os.getenv("DB_PORT", "3306")

    if all([user, password, host, name]):
        return (
            f"mysql+pymysql://{quote_plus(user)}:{quote_plus(password)}"
            f"@{host}:{port}/{name}"
        )

    if required:
        raise RuntimeError(
            "Configura DATABASE_URL o DB_USER, DB_PASSWORD, DB_HOST y DB_NAME en .env"
        )
    return None
